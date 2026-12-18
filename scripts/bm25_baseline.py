"""
BM25 baseline evaluation against 120-question ground truth.
No LLM calls, no vector embeddings — pure lexical BM25 retrieval.

Run: python scripts/bm25_baseline.py
Output: results/bm25_baseline.csv
"""
import sys, io, os, json, re, csv, time, sqlite3
from pathlib import Path
from rank_bm25 import BM25Okapi

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "legal.db"

DATASETS = [
    {"file": ROOT / "data" / "ground_truth_korean_family.json", "topic_id": "korean_family_law"},
    {"file": ROOT / "data" / "ground_truth_viet_family.json",   "topic_id": "viet_family_law"},
]

RERANK_TOP = 5   # match RAG setting

# ── helpers ──────────────────────────────────────────────────────────────────

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

def tokenize(text: str) -> list[str]:
    """Simple whitespace + punctuation tokenizer, lowercase."""
    text = text.lower()
    tokens = re.findall(r'[\w가-힣]+', text, re.UNICODE)
    return tokens

def article_hit_rate(retrieved, expected):
    if not expected:
        return 1.0
    hits = sum(1 for a in expected if str(a) in retrieved)
    return hits / len(expected)

# ── load articles from DB ─────────────────────────────────────────────────────

def load_articles(topic_id: str) -> list[dict]:
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(
        "SELECT article_num, content FROM articles WHERE topic_id = ?",
        (topic_id,)
    )
    rows = cur.fetchall()
    conn.close()
    return [{"article_num": str(r[0]), "content": r[1]} for r in rows]

# ── build BM25 per topic ──────────────────────────────────────────────────────

bm25_cache = {}

def get_bm25(topic_id: str):
    if topic_id not in bm25_cache:
        articles = load_articles(topic_id)
        corpus = [tokenize(a["content"]) for a in articles]
        bm25 = BM25Okapi(corpus)
        bm25_cache[topic_id] = (bm25, articles)
        print(f"  Built BM25 index: {topic_id} ({len(articles)} articles)")
    return bm25_cache[topic_id]

def run_bm25(question: str, topic_id: str, top_k: int = RERANK_TOP) -> dict:
    t0 = time.time()
    bm25, articles = get_bm25(topic_id)
    query_tokens = tokenize(question)
    scores = bm25.get_scores(query_tokens)
    # get top_k indices sorted by score desc
    ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
    ms = (time.time() - t0) * 1000
    retrieved = [articles[i]["article_num"] for i in ranked if scores[i] > 0]
    return {"retrieved": retrieved, "ms": round(ms, 3)}

# ── main ──────────────────────────────────────────────────────────────────────

all_questions = []
for ds in DATASETS:
    qs = load_json(ds["file"])
    for q in qs:
        q["topic_id"] = ds["topic_id"]
    all_questions.extend(qs)

print(f"Loaded {len(all_questions)} questions")

OUT = ROOT / "results" / "bm25_baseline.csv"
fieldnames = ["id", "dataset", "type", "question", "expected_articles",
              "bm25_retrieved", "bm25_hit_rate", "bm25_ms"]

results = []
for i, q in enumerate(all_questions):
    expected = [str(a) for a in q["expected_articles"]]
    r = run_bm25(q["question"], q["topic_id"])
    ahr = article_hit_rate(r["retrieved"], expected)
    row = {
        "id":               q["id"],
        "dataset":          q["topic_id"],
        "type":             q["type"],
        "question":         q["question"],
        "expected_articles": "|".join(expected),
        "bm25_retrieved":  "|".join(r["retrieved"]),
        "bm25_hit_rate":   round(ahr, 4),
        "bm25_ms":         r["ms"],
    }
    results.append(row)
    if (i + 1) % 20 == 0:
        print(f"  [{i+1}/{len(all_questions)}] done")

with open(OUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

# ── summary ───────────────────────────────────────────────────────────────────
import math

def stats(vals):
    n = len(vals)
    mean = sum(vals) / n
    std  = math.sqrt(sum((v - mean)**2 for v in vals) / n)
    return mean, std

print(f"\n=== BM25 Baseline Results (n={len(results)}) ===")
print(f"{'Type':<14} {'n':>4}  {'AHR':>6}  {'±std':>6}")

by_type = {}
for r in results:
    by_type.setdefault(r["type"], []).append(r)

type_order = ["simple", "crossref", "multihop", "semantic"]
for t in type_order:
    rows_t = by_type.get(t, [])
    if not rows_t:
        continue
    vals = [r["bm25_hit_rate"] for r in rows_t]
    mean, std = stats(vals)
    print(f"  {t:<12} {len(rows_t):>4}  {mean:.3f}  ±{std:.3f}")

all_ahr = [r["bm25_hit_rate"] for r in results]
mean_all, std_all = stats(all_ahr)
ms_vals = [r["bm25_ms"] for r in results]
mean_ms = sum(ms_vals) / len(ms_vals)
med_ms  = sorted(ms_vals)[len(ms_vals)//2]

print(f"\n  Overall        {len(results):>4}  {mean_all:.3f}  ±{std_all:.3f}")
print(f"\nLatency: mean={mean_ms:.2f}ms  median={med_ms:.2f}ms")
print(f"\nSaved: {OUT}")
