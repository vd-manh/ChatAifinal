"""
Answer Quality Evaluation — Keyword Hit Rate
Chọn 20 câu đại diện (5 per type), generate answers từ LDB + RAG,
đo % expected_keywords xuất hiện trong câu trả lời.

Run: python scripts/eval_answer_quality.py
Output: results/answer_quality_YYYYMMDD.csv + console summary
"""

import sys, io, os, re, json, csv, time, random
from pathlib import Path
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / "src" / ".env")

import legal_db_engine

DB_PATH = str(ROOT / "data" / "legal.db")
OUTPUT_DIR = ROOT / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

random.seed(42)

# ── Load questions ────────────────────────────────────────────────────────────

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

korean = load_json(ROOT / "data" / "ground_truth_korean_family.json")
viet   = load_json(ROOT / "data" / "ground_truth_viet_family.json")

# Label each with topic_id
for q in korean: q["topic_id"] = "korean_family_law"
for q in viet:   q["topic_id"] = "viet_family_law"

all_qs = korean + viet

# Sample 5 per type, balanced Korean/Vietnamese
def sample_questions(qs, n_per_type=5):
    by_type = {}
    for q in qs:
        by_type.setdefault(q["type"], []).append(q)
    selected = []
    for qtype, items in by_type.items():
        k = min(n_per_type, len(items))
        # prefer diverse: take from both languages when possible
        kr = [x for x in items if x["topic_id"] == "korean_family_law"]
        vn = [x for x in items if x["topic_id"] == "viet_family_law"]
        pick = []
        # alternating
        for i in range(k):
            pool = vn if i % 2 == 1 and vn else kr if kr else vn
            if pool:
                pick.append(pool.pop(0))
        selected.extend(pick[:k])
    return selected

SAMPLE = sample_questions(all_qs, n_per_type=5)
print(f"Selected {len(SAMPLE)} questions for answer quality eval")
by_type = {}
for q in SAMPLE:
    by_type.setdefault(q["type"], []).append(q["id"])
for t, ids in sorted(by_type.items()):
    print(f"  {t}: {ids}")

# ── Keyword Hit Rate ──────────────────────────────────────────────────────────

def keyword_hit_rate(answer: str, keywords: list[str]) -> tuple[float, list[str], list[str]]:
    """Returns (rate, found_kws, missed_kws)."""
    if not keywords:
        return 1.0, [], []
    answer_lower = answer.lower()
    found  = [k for k in keywords if k.lower() in answer_lower]
    missed = [k for k in keywords if k.lower() not in answer_lower]
    return len(found) / len(keywords), found, missed

# ── LDB answer ───────────────────────────────────────────────────────────────

def get_ldb_answer(question: str, topic_id: str) -> tuple[str, float]:
    t0 = time.time()
    try:
        answer, citations = legal_db_engine.answer_query(question, DB_PATH, topic_id)
    except Exception as e:
        answer = f"ERROR: {e}"
    return answer, (time.time() - t0) * 1000

# ── RAG answer (bypass Streamlit cache) ──────────────────────────────────────

_rag_vectorstores = {}
_rag_embeddings   = None
_rag_reranker     = None

def _get_rag_embeddings():
    global _rag_embeddings
    if _rag_embeddings is None:
        from langchain_huggingface import HuggingFaceEmbeddings
        _rag_embeddings = HuggingFaceEmbeddings(model_name="paraphrase-multilingual-MiniLM-L12-v2")
    return _rag_embeddings

def _get_rag_reranker():
    global _rag_reranker
    if _rag_reranker is None:
        from sentence_transformers import CrossEncoder
        _rag_reranker = CrossEncoder("BAAI/bge-reranker-base")
    return _rag_reranker

def _get_rag_vectorstore(topic_id: str):
    if topic_id not in _rag_vectorstores:
        from langchain_chroma import Chroma
        vector_dir = str(ROOT / "vector_db" / topic_id)
        _rag_vectorstores[topic_id] = Chroma(
            persist_directory=vector_dir,
            embedding_function=_get_rag_embeddings(),
        )
    return _rag_vectorstores[topic_id]

def _rag_generate(question: str, context: str) -> str:
    """Call LLM with RAG context (same provider as legal_db_engine)."""
    from openai import OpenAI
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "groq":
        client = OpenAI(api_key=os.getenv("GROQ_API_KEY", ""),
                        base_url="https://api.groq.com/openai/v1")
        model  = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    else:
        client = OpenAI(api_key=os.getenv("GEMINI_API_KEY", ""),
                        base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
        model  = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

    prompt = (
        "You are a legal assistant. Answer the question based ONLY on the context below. "
        "Be concise and accurate. Answer in the same language as the question.\n\n"
        f"Context:\n{context[:3000]}\n\nQuestion: {question}\n\nAnswer:"
    )
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=512,
        temperature=0,
    )
    return resp.choices[0].message.content.strip()

def get_rag_answer(question: str, topic_id: str) -> tuple[str, float]:
    t0 = time.time()
    try:
        vs   = _get_rag_vectorstore(topic_id)
        docs = vs.similarity_search(question, k=8)

        reranker = _get_rag_reranker()
        if reranker and docs:
            pairs  = [(question, d.page_content) for d in docs]
            scores = reranker.predict(pairs)
            docs   = [d for _, d in sorted(zip(scores, docs), reverse=True)[:5]]

        context = "\n\n".join(d.page_content for d in docs)
        if not context.strip():
            return "no_context", (time.time() - t0) * 1000

        answer = _rag_generate(question, context)
    except Exception as e:
        answer = f"ERROR: {e}"
    return answer, (time.time() - t0) * 1000

# ── Main ──────────────────────────────────────────────────────────────────────

fieldnames = [
    "id", "type", "topic_id", "question",
    "expected_keywords",
    # LDB
    "ldb_answer_snippet", "ldb_kw_hit_rate", "ldb_found_kw", "ldb_missed_kw", "ldb_ms",
    # RAG
    "rag_answer_snippet", "rag_kw_hit_rate", "rag_found_kw", "rag_missed_kw", "rag_ms",
    # Winner
    "winner",
]

rows    = []
ldb_all = []
rag_all = []

print(f"\n{'='*70}")
print(f"Generating answers for {len(SAMPLE)} questions...")
print(f"{'='*70}")

for i, q in enumerate(SAMPLE, 1):
    qid      = q["id"]
    question = q["question"]
    topic_id = q["topic_id"]
    keywords = q.get("expected_keywords", [])
    qtype    = q["type"]

    print(f"\n[{i:02d}/{len(SAMPLE)}] {qid} ({qtype}) — {question[:55]}")

    ldb_ans, ldb_ms = get_ldb_answer(question, topic_id)
    rag_ans, rag_ms = get_rag_answer(question, topic_id)

    ldb_hr, ldb_found, ldb_miss = keyword_hit_rate(ldb_ans, keywords)
    rag_hr, rag_found, rag_miss = keyword_hit_rate(rag_ans, keywords)

    ldb_all.append(ldb_hr)
    rag_all.append(rag_hr)

    if ldb_hr > rag_hr:       winner = "ldb"
    elif rag_hr > ldb_hr:     winner = "rag"
    else:                      winner = "tie"

    print(f"  LDB  kw={ldb_hr:.2f} ({ldb_ms:.0f}ms) found={ldb_found} miss={ldb_miss}")
    print(f"  RAG  kw={rag_hr:.2f} ({rag_ms:.0f}ms) found={rag_found} miss={rag_miss}")

    rows.append({
        "id":                qid,
        "type":              qtype,
        "topic_id":          topic_id,
        "question":          question[:80],
        "expected_keywords": ",".join(keywords),
        "ldb_answer_snippet": ldb_ans[:200].replace("\n", " "),
        "ldb_kw_hit_rate":   round(ldb_hr, 3),
        "ldb_found_kw":      ",".join(ldb_found),
        "ldb_missed_kw":     ",".join(ldb_miss),
        "ldb_ms":            round(ldb_ms, 1),
        "rag_answer_snippet": rag_ans[:200].replace("\n", " "),
        "rag_kw_hit_rate":   round(rag_hr, 3),
        "rag_found_kw":      ",".join(rag_found),
        "rag_missed_kw":     ",".join(rag_miss),
        "rag_ms":            round(rag_ms, 1),
        "winner":            winner,
    })

# ── Save CSV ──────────────────────────────────────────────────────────────────
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
out_csv   = OUTPUT_DIR / f"answer_quality_{timestamp}.csv"
with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

# ── Summary ───────────────────────────────────────────────────────────────────
print(f"\n{'='*70}")
print(f"Results: {out_csv}")
print(f"\n── Keyword Hit Rate Summary ──")
from collections import defaultdict
by_type_ldb = defaultdict(list)
by_type_rag = defaultdict(list)
for r in rows:
    by_type_ldb[r["type"]].append(r["ldb_kw_hit_rate"])
    by_type_rag[r["type"]].append(r["rag_kw_hit_rate"])

print(f"{'Type':<12} {'N':>3} {'LDB_kw':>8} {'RAG_kw':>8}  Winner")
print("-" * 45)
for qtype in sorted(by_type_ldb.keys()):
    n       = len(by_type_ldb[qtype])
    ldb_avg = sum(by_type_ldb[qtype]) / n
    rag_avg = sum(by_type_rag[qtype]) / n
    w       = "LDB" if ldb_avg > rag_avg else ("RAG" if rag_avg > ldb_avg else "tie")
    print(f"{qtype:<12} {n:>3} {ldb_avg:>8.3f} {rag_avg:>8.3f}  {w}")

n_total  = len(rows)
ldb_over = sum(ldb_all) / n_total
rag_over = sum(rag_all) / n_total
print("-" * 45)
print(f"{'OVERALL':<12} {n_total:>3} {ldb_over:>8.3f} {rag_over:>8.3f}")

ldb_wins = sum(1 for r in rows if r["winner"] == "ldb")
rag_wins = sum(1 for r in rows if r["winner"] == "rag")
ties     = sum(1 for r in rows if r["winner"] == "tie")
print(f"\nWins: LDB={ldb_wins} RAG={rag_wins} Tie={ties}")
print(f"\nNote: Keyword Hit Rate measures whether generated answer MENTIONS")
print(f"      expected keywords. Complements Article Hit Rate (retrieval).")
