"""
Reciprocal Rank Fusion (RRF) experiment.
Combines BM25 + RAG rankings and LDB + RAG rankings using RRF formula.
RRF(d) = Σ 1/(k + rank(d)), k=60 (standard Cormack et al. 2009)

No LLM calls. Output: results/rrf_results.csv + console summary.
Run: python scripts/rrf_experiment.py
"""
import sys, io, os, re, json, csv, time, sqlite3, math
from pathlib import Path
from datetime import datetime
from collections import defaultdict
from rank_bm25 import BM25Okapi

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import legal_db_engine

DB_PATH = str(ROOT / "data" / "legal.db")
RRF_K   = 60   # standard RRF parameter

DATASETS = [
    {"file": ROOT / "data" / "ground_truth_korean_family.json", "topic_id": "korean_family_law"},
    {"file": ROOT / "data" / "ground_truth_viet_family.json",   "topic_id": "viet_family_law"},
]

# ── helpers ───────────────────────────────────────────────────────────────────

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

def tokenize(text):
    return re.findall(r'[\w가-힣]+', text.lower(), re.UNICODE)

def ahr(retrieved, expected):
    if not expected: return 1.0
    return sum(1 for a in expected if str(a) in retrieved) / len(expected)

def rrf_score(ranked_lists, k=RRF_K):
    """Combine multiple ranked article lists using RRF. Returns sorted article list."""
    scores = defaultdict(float)
    for ranked in ranked_lists:
        for rank, art in enumerate(ranked, 1):
            scores[art] += 1.0 / (k + rank)
    return [a for a, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)]

# ── BM25 index (per topic) ────────────────────────────────────────────────────

_bm25_cache = {}

def get_bm25(topic_id):
    if topic_id not in _bm25_cache:
        conn = sqlite3.connect(DB_PATH)
        rows = conn.execute(
            "SELECT article_num, content FROM articles WHERE topic_id=?", (topic_id,)
        ).fetchall()
        conn.close()
        arts = [{"num": str(r[0]), "content": r[1]} for r in rows]
        corpus = [tokenize(a["content"]) for a in arts]
        _bm25_cache[topic_id] = (BM25Okapi(corpus), arts)
        print(f"  [BM25 built: {topic_id}, {len(arts)} articles]")
    return _bm25_cache[topic_id]

def bm25_ranked(question, topic_id, top_n=20):
    bm25, arts = get_bm25(topic_id)
    scores = bm25.get_scores(tokenize(question))
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    return [arts[i]["num"] for i in ranked[:top_n] if scores[i] > 0]

# ── RAG retrieval (ranked) ────────────────────────────────────────────────────

_vs_cache   = {}
_embeddings = None
_reranker   = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        from langchain_huggingface import HuggingFaceEmbeddings
        _embeddings = HuggingFaceEmbeddings(
            model_name="paraphrase-multilingual-MiniLM-L12-v2")
        print("  [RAG embeddings loaded]")
    return _embeddings

def get_reranker():
    global _reranker
    if _reranker is None:
        from sentence_transformers import CrossEncoder
        _reranker = CrossEncoder("BAAI/bge-reranker-base")
        print("  [Reranker loaded]")
    return _reranker

def rag_ranked(question, topic_id, k=8, rerank_top=5):
    if topic_id not in _vs_cache:
        from langchain_chroma import Chroma
        _vs_cache[topic_id] = Chroma(
            persist_directory=str(ROOT / "vector_db" / topic_id),
            embedding_function=get_embeddings())
    vs   = _vs_cache[topic_id]
    docs = vs.similarity_search(question, k=k)
    rr   = get_reranker()
    if rr and len(docs) > rerank_top:
        pairs  = [(question, d.page_content) for d in docs]
        scs    = rr.predict(pairs)
        docs   = [d for _, d in sorted(zip(scs, docs), key=lambda x: x[0], reverse=True)[:rerank_top]]
    arts = []
    for d in docs:
        an = d.metadata.get("article_num")
        if an:
            arts.append(str(an))
        else:
            arts.extend(legal_db_engine._extract_article_nums(d.page_content))
    return list(dict.fromkeys(arts))

# ── LDB retrieval (ranked) ────────────────────────────────────────────────────

def ldb_ranked(question, topic_id):
    try:
        context, _ = legal_db_engine.retrieve_context(question, DB_PATH, topic_id)
        return legal_db_engine._extract_article_nums(context)
    except:
        return []

# ── load questions ─────────────────────────────────────────────────────────────

all_qs = []
for ds in DATASETS:
    qs = load_json(ds["file"])
    for q in qs: q["topic_id"] = ds["topic_id"]
    all_qs.extend(qs)
print(f"Loaded {len(all_qs)} questions")

# ── run experiment ────────────────────────────────────────────────────────────

fieldnames = [
    "id", "type", "topic_id",
    "bm25_ahr", "rag_ahr", "ldb_ahr",
    "rrf_bm25_rag_ahr",   # RRF(BM25 + RAG)
    "rrf_ldb_rag_ahr",    # RRF(LDB + RAG)
    "rrf_all_ahr",        # RRF(BM25 + RAG + LDB)
    "union_ldb_rag_ahr",  # Union LDB+RAG (recomputed for comparison)
]

rows = []
print("\nRunning RRF experiment...")
print("=" * 60)

for i, q in enumerate(all_qs, 1):
    qid      = q["id"]
    question = q["question"]
    topic_id = q["topic_id"]
    expected = [str(a) for a in q["expected_articles"]]

    bm25_r = bm25_ranked(question, topic_id)
    rag_r  = rag_ranked(question, topic_id)
    ldb_r  = ldb_ranked(question, topic_id)

    # Union LDB+RAG (deduplicated, LDB first)
    union = list(dict.fromkeys(ldb_r + [a for a in rag_r if a not in ldb_r]))

    # RRF combinations
    rrf_br  = rrf_score([bm25_r, rag_r])
    rrf_lr  = rrf_score([ldb_r,  rag_r])
    rrf_all = rrf_score([bm25_r, ldb_r, rag_r])

    rows.append({
        "id":               qid,
        "type":             q["type"],
        "topic_id":         topic_id,
        "bm25_ahr":         round(ahr(bm25_r, expected), 4),
        "rag_ahr":          round(ahr(rag_r,  expected), 4),
        "ldb_ahr":          round(ahr(ldb_r,  expected), 4),
        "rrf_bm25_rag_ahr": round(ahr(rrf_br[:8], expected), 4),
        "rrf_ldb_rag_ahr":  round(ahr(rrf_lr[:8], expected), 4),
        "rrf_all_ahr":      round(ahr(rrf_all[:8], expected), 4),
        "union_ldb_rag_ahr":round(ahr(union[:8], expected), 4),
    })

    if i % 20 == 0:
        print(f"  [{i}/{len(all_qs)}] done")

# ── save ──────────────────────────────────────────────────────────────────────

OUT = ROOT / "results" / "rrf_results.csv"
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

# ── summary ───────────────────────────────────────────────────────────────────

def mean(vals): return sum(vals)/len(vals) if vals else 0
def std(vals):
    m = mean(vals)
    return math.sqrt(sum((v-m)**2 for v in vals)/len(vals)) if vals else 0

cols = ["bm25_ahr","ldb_ahr","rag_ahr","union_ldb_rag_ahr",
        "rrf_bm25_rag_ahr","rrf_ldb_rag_ahr","rrf_all_ahr"]
labels = ["BM25","LDB","RAG","Union(LDB+RAG)","RRF(BM25+RAG)","RRF(LDB+RAG)","RRF(All 3)"]

print(f"\n{'='*65}")
print(f"{'Strategy':<20} {'Overall':>8}  {'Simple':>7}  {'Crossref':>8}  {'Multihop':>8}  {'Semantic':>8}")
print("-"*65)

type_order = ["simple","crossref","multihop","semantic"]
by_type = defaultdict(list)
for r in rows: by_type[r["type"]].append(r)

for col, label in zip(cols, labels):
    overall = mean([r[col] for r in rows])
    by_t = [mean([r[col] for r in by_type.get(t,[])]) for t in type_order]
    marker = " ★" if label.startswith("RRF") else ""
    print(f"  {label:<18}{marker}  {overall:.3f}     " +
          "  ".join(f"{v:.3f}" for v in by_t))

print(f"\nSaved: {OUT}")
print("\nNote: RRF uses k=60 (Cormack et al. 2009), top-8 retrieved per strategy.")
