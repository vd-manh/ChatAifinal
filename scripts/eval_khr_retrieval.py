"""
KHR Retrieval-based — 120 câu, KHÔNG dùng LLM.
Kiểm tra expected_keywords có xuất hiện trong văn bản các điều đã truy xuất không.
Metric: Retrieval Keyword Hit Rate (R-KHR).
Nhanh (~5 phút), không tốn API.

Output: results/khr_retrieval_YYYYMMDD_HHMMSS.csv
"""
import sys, io, os, re, json, csv, time, sqlite3, math
from pathlib import Path
from datetime import datetime
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

DB_PATH = str(ROOT / "data" / "legal.db")
OUTPUT_DIR = ROOT / "results"

DATASETS = [
    {"file": ROOT / "data" / "ground_truth_korean_family.json", "topic_id": "korean_family_law"},
    {"file": ROOT / "data" / "ground_truth_viet_family.json",   "topic_id": "viet_family_law"},
]

# ── helpers ───────────────────────────────────────────────────────────────────

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

def keyword_hit_rate(text: str, keywords: list) -> tuple:
    if not keywords:
        return 1.0, [], []
    t = text.lower()
    found  = [k for k in keywords if k.lower() in t]
    missed = [k for k in keywords if k.lower() not in t]
    return len(found) / len(keywords), found, missed

# ── LDB retrieval (no LLM) ────────────────────────────────────────────────────

import legal_db_engine

def ldb_retrieve_text(question: str, topic_id: str) -> tuple:
    """Use legal_db_engine.retrieve_context directly — no LLM call."""
    t0 = time.time()
    try:
        context, _ = legal_db_engine.retrieve_context(question, DB_PATH, topic_id)
        return context, (time.time() - t0) * 1000
    except Exception as e:
        return f"ERROR: {e}", (time.time() - t0) * 1000

# ── RAG retrieval (no LLM) ────────────────────────────────────────────────────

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

def rag_retrieve_text(question: str, topic_id: str) -> tuple:
    t0 = time.time()
    try:
        if topic_id not in _vs_cache:
            from langchain_chroma import Chroma
            _vs_cache[topic_id] = Chroma(
                persist_directory=str(ROOT / "vector_db" / topic_id),
                embedding_function=get_embeddings())
        vs   = _vs_cache[topic_id]
        docs = vs.similarity_search(question, k=8)
        rr   = get_reranker()
        if rr and len(docs) > 5:
            pairs  = [(question, d.page_content) for d in docs]
            scores = rr.predict(pairs)
            docs   = [d for _, d in sorted(zip(scores, docs), reverse=True)[:5]]
        text = "\n\n".join(d.page_content for d in docs)
        return text, (time.time() - t0) * 1000
    except Exception as e:
        return f"ERROR: {e}", (time.time() - t0) * 1000

# ── load questions ─────────────────────────────────────────────────────────────

all_qs = []
for ds in DATASETS:
    qs = load_json(ds["file"])
    for q in qs:
        q["topic_id"] = ds["topic_id"]
    all_qs.extend(qs)

print(f"Loaded {len(all_qs)} questions")

# ── main loop ─────────────────────────────────────────────────────────────────

fieldnames = [
    "id", "type", "topic_id", "expected_keywords",
    "ldb_khr", "ldb_found", "ldb_missed", "ldb_ms",
    "rag_khr", "rag_found", "rag_missed", "rag_ms",
    "winner",
]
rows = []

print("Running R-KHR (retrieval-based, no LLM)...")
print("=" * 60)

for i, q in enumerate(all_qs, 1):
    keywords = q.get("expected_keywords", [])
    if not keywords:
        continue

    ldb_text, ldb_ms = ldb_retrieve_text(q["question"], q["topic_id"])
    rag_text, rag_ms = rag_retrieve_text(q["question"], q["topic_id"])

    ldb_hr, ldb_found, ldb_miss = keyword_hit_rate(ldb_text, keywords)
    rag_hr, rag_found, rag_miss = keyword_hit_rate(rag_text, keywords)

    winner = "ldb" if ldb_hr > rag_hr else ("rag" if rag_hr > ldb_hr else "tie")

    rows.append({
        "id":               q["id"],
        "type":             q["type"],
        "topic_id":         q["topic_id"],
        "expected_keywords": ",".join(keywords),
        "ldb_khr":          round(ldb_hr, 3),
        "ldb_found":        ",".join(ldb_found),
        "ldb_missed":       ",".join(ldb_miss),
        "ldb_ms":           round(ldb_ms, 2),
        "rag_khr":          round(rag_hr, 3),
        "rag_found":        ",".join(rag_found),
        "rag_missed":       ",".join(rag_miss),
        "rag_ms":           round(rag_ms, 1),
        "winner":           winner,
    })

    if i % 20 == 0:
        print(f"  [{i}/{len(all_qs)}] done")

# ── save ──────────────────────────────────────────────────────────────────────

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
out_csv = OUTPUT_DIR / f"khr_retrieval_{timestamp}.csv"
with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

# ── summary ───────────────────────────────────────────────────────────────────

print(f"\n{'='*60}")
print(f"Saved: {out_csv}")
print(f"\n=== R-KHR Results (n={len(rows)}) ===")
print(f"{'Type':<14} {'n':>4}  {'LDB':>6}  {'RAG':>6}  Winner")
print("-" * 50)

by_ldb = defaultdict(list); by_rag = defaultdict(list)
for r in rows:
    by_ldb[r["type"]].append(r["ldb_khr"])
    by_rag[r["type"]].append(r["rag_khr"])

for t in ["simple", "crossref", "multihop", "semantic"]:
    lv = by_ldb.get(t, []); rv = by_rag.get(t, [])
    if not lv: continue
    n = len(lv)
    lm = sum(lv)/n; rm = sum(rv)/n
    w = "LDB" if lm > rm else ("RAG" if rm > lm else "TIE")
    print(f"  {t:<12} {n:>4}  {lm:.3f}  {rm:.3f}  {w}")

all_l = [r["ldb_khr"] for r in rows]
all_r = [r["rag_khr"] for r in rows]
n = len(rows)
lm = sum(all_l)/n; rm = sum(all_r)/n
std_l = math.sqrt(sum((v-lm)**2 for v in all_l)/n)
std_r = math.sqrt(sum((v-rm)**2 for v in all_r)/n)
print("-" * 50)
print(f"  {'Overall':<12} {n:>4}  {lm:.3f}  {rm:.3f}")
print(f"  Std:                  {std_l:.3f}  {std_r:.3f}")
ci_l = 1.96*std_l/math.sqrt(n); ci_r = 1.96*std_r/math.sqrt(n)
print(f"  95%CI:              ±{ci_l:.3f}  ±{ci_r:.3f}")

ldb_w = sum(1 for r in rows if r["winner"]=="ldb")
rag_w = sum(1 for r in rows if r["winner"]=="rag")
ties  = sum(1 for r in rows if r["winner"]=="tie")
print(f"\nWins: LDB={ldb_w}  RAG={rag_w}  Tie={ties}")
