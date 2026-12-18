"""
KHR Full Evaluation — tất cả 120 câu hỏi (không sample).
Gọi LDB + RAG để generate answer, đo Keyword Hit Rate.
~240 Groq API calls — chạy ~30-40 phút.

Run: python scripts/eval_khr_full.py
Output: results/khr_full_YYYYMMDD_HHMMSS.csv
"""
import sys, io, os, re, json, csv, time
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import math

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / "src" / ".env")

import legal_db_engine

DB_PATH = str(ROOT / "data" / "legal.db")
OUTPUT_DIR = ROOT / "results"

DATASETS = [
    {"file": ROOT / "data" / "ground_truth_korean_family.json", "topic_id": "korean_family_law"},
    {"file": ROOT / "data" / "ground_truth_viet_family.json",   "topic_id": "viet_family_law"},
]

# ── helpers ──────────────────────────────────────────────────────────────────

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

def keyword_hit_rate(answer: str, keywords: list) -> tuple:
    if not keywords:
        return 1.0, [], []
    ans = answer.lower()
    found  = [k for k in keywords if k.lower() in ans]
    missed = [k for k in keywords if k.lower() not in ans]
    return len(found) / len(keywords), found, missed

# ── LDB ──────────────────────────────────────────────────────────────────────

def get_ldb_answer(question, topic_id):
    t0 = time.time()
    try:
        answer, _ = legal_db_engine.answer_query(question, DB_PATH, topic_id)
    except Exception as e:
        answer = f"ERROR: {e}"
    return answer, (time.time() - t0) * 1000

# ── RAG setup (load once) ─────────────────────────────────────────────────────

_vs_cache    = {}
_embeddings  = None
_reranker    = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        from langchain_huggingface import HuggingFaceEmbeddings
        _embeddings = HuggingFaceEmbeddings(
            model_name="paraphrase-multilingual-MiniLM-L12-v2")
    return _embeddings

def get_reranker():
    global _reranker
    if _reranker is None:
        from sentence_transformers import CrossEncoder
        _reranker = CrossEncoder("BAAI/bge-reranker-base")
    return _reranker

def get_vectorstore(topic_id):
    if topic_id not in _vs_cache:
        from langchain_chroma import Chroma
        _vs_cache[topic_id] = Chroma(
            persist_directory=str(ROOT / "vector_db" / topic_id),
            embedding_function=get_embeddings(),
        )
    return _vs_cache[topic_id]

def llm_generate(question, context):
    from openai import OpenAI
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "groq":
        client = OpenAI(api_key=os.getenv("GROQ_API_KEY", ""),
                        base_url="https://api.groq.com/openai/v1")
        model  = os.getenv("GROQ_MODEL", "qwen/qwen3.6-27b")
    else:
        client = OpenAI(api_key=os.getenv("GEMINI_API_KEY", ""),
                        base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
        model  = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    prompt = (
        "You are a legal assistant. Answer the question based ONLY on the context below. "
        "Be concise and accurate. Answer in the same language as the question.\n\n"
        f"Context:\n{context[:3000]}\n\nQuestion: {question}\n\nAnswer:"
    )
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=512, temperature=0,
    )
    return resp.choices[0].message.content.strip()

def get_rag_answer(question, topic_id):
    t0 = time.time()
    try:
        vs   = get_vectorstore(topic_id)
        docs = vs.similarity_search(question, k=8)
        rr   = get_reranker()
        if rr and len(docs) > 5:
            pairs  = [(question, d.page_content) for d in docs]
            scores = rr.predict(pairs)
            docs   = [d for _, d in sorted(zip(scores, docs), reverse=True)[:5]]
        context = "\n\n".join(d.page_content for d in docs)
        if not context.strip():
            return "no_context", (time.time() - t0) * 1000
        answer = llm_generate(question, context)
    except Exception as e:
        answer = f"ERROR: {e}"
    return answer, (time.time() - t0) * 1000

# ── load all 120 questions ────────────────────────────────────────────────────

all_qs = []
for ds in DATASETS:
    qs = load_json(ds["file"])
    for q in qs:
        q["topic_id"] = ds["topic_id"]
    all_qs.extend(qs)

# Only evaluate questions that have expected_keywords
eval_qs = [q for q in all_qs if q.get("expected_keywords")]
skip_qs = [q for q in all_qs if not q.get("expected_keywords")]
print(f"Total: {len(all_qs)} questions")
print(f"With keywords: {len(eval_qs)}  |  Without: {len(skip_qs)} (skipped for KHR)")

# ── main loop ─────────────────────────────────────────────────────────────────

fieldnames = [
    "id", "type", "topic_id", "question", "expected_keywords",
    "ldb_kw_hit_rate", "ldb_found_kw", "ldb_missed_kw", "ldb_ms",
    "rag_kw_hit_rate", "rag_found_kw", "rag_missed_kw", "rag_ms",
    "winner",
]
rows = []

print(f"\nRunning KHR on {len(eval_qs)} questions (LDB + RAG)...")
print("=" * 60)

for i, q in enumerate(eval_qs, 1):
    qid      = q["id"]
    question = q["question"]
    topic_id = q["topic_id"]
    keywords = q.get("expected_keywords", [])
    qtype    = q["type"]

    print(f"[{i:03d}/{len(eval_qs)}] {qid} ({qtype})")

    ldb_ans, ldb_ms = get_ldb_answer(question, topic_id)
    rag_ans, rag_ms = get_rag_answer(question, topic_id)

    ldb_hr, ldb_found, ldb_miss = keyword_hit_rate(ldb_ans, keywords)
    rag_hr, rag_found, rag_miss = keyword_hit_rate(rag_ans, keywords)

    if ldb_hr > rag_hr:   winner = "ldb"
    elif rag_hr > ldb_hr: winner = "rag"
    else:                  winner = "tie"

    print(f"  LDB kw={ldb_hr:.2f}  RAG kw={rag_hr:.2f}  winner={winner}")

    rows.append({
        "id":               qid,
        "type":             qtype,
        "topic_id":         topic_id,
        "question":         question[:80],
        "expected_keywords": ",".join(keywords),
        "ldb_kw_hit_rate":  round(ldb_hr, 3),
        "ldb_found_kw":     ",".join(ldb_found),
        "ldb_missed_kw":    ",".join(ldb_miss),
        "ldb_ms":           round(ldb_ms, 1),
        "rag_kw_hit_rate":  round(rag_hr, 3),
        "rag_found_kw":     ",".join(rag_found),
        "rag_missed_kw":    ",".join(rag_miss),
        "rag_ms":           round(rag_ms, 1),
        "winner":           winner,
    })

# ── save ─────────────────────────────────────────────────────────────────────

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
out_csv = OUTPUT_DIR / f"khr_full_{timestamp}.csv"
with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

# ── summary ───────────────────────────────────────────────────────────────────

print(f"\n{'='*60}")
print(f"Saved: {out_csv}")
print(f"\n=== KHR Full Results (n={len(rows)}) ===")
print(f"{'Type':<14} {'n':>4}  {'LDB':>6}  {'RAG':>6}  Winner")
print("-" * 48)

by_type_ldb = defaultdict(list)
by_type_rag = defaultdict(list)
for r in rows:
    by_type_ldb[r["type"]].append(r["ldb_kw_hit_rate"])
    by_type_rag[r["type"]].append(r["rag_kw_hit_rate"])

type_order = ["simple", "crossref", "multihop", "semantic"]
for t in type_order:
    ldb_v = by_type_ldb.get(t, [])
    rag_v = by_type_rag.get(t, [])
    if not ldb_v:
        continue
    n = len(ldb_v)
    lm = sum(ldb_v)/n
    rm = sum(rag_v)/n
    w  = "LDB" if lm > rm else ("RAG" if rm > lm else "TIE")
    print(f"  {t:<12} {n:>4}  {lm:.3f}  {rm:.3f}  {w}")

all_ldb = [r["ldb_kw_hit_rate"] for r in rows]
all_rag = [r["rag_kw_hit_rate"] for r in rows]
n = len(rows)
lm = sum(all_ldb)/n
rm = sum(all_rag)/n

def std(vals):
    m = sum(vals)/len(vals)
    return math.sqrt(sum((v-m)**2 for v in vals)/len(vals))

print("-" * 48)
print(f"  {'Overall':<12} {n:>4}  {lm:.3f}  {rm:.3f}")
print(f"  Std dev:        LDB={std(all_ldb):.3f}  RAG={std(all_rag):.3f}")
ci = 1.96 * std(all_ldb) / math.sqrt(n)
print(f"  95% CI LDB: ±{ci:.3f}  RAG: ±{1.96*std(all_rag)/math.sqrt(n):.3f}")

ldb_wins = sum(1 for r in rows if r["winner"] == "ldb")
rag_wins = sum(1 for r in rows if r["winner"] == "rag")
ties     = sum(1 for r in rows if r["winner"] == "tie")
print(f"\nWins: LDB={ldb_wins}  RAG={rag_wins}  Tie={ties}")
