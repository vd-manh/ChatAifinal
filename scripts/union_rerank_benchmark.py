"""
Option B: Union+Rerank — 5th strategy.
Takes the Union Hybrid merged article set and applies CrossEncoder reranking.
Top-K articles by relevance score are kept.

Output: results/union_rerank_results.csv
"""
import sys, io, csv, json, re, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import legal_db_engine

DB_PATH   = str(ROOT / "data" / "legal.db")
GT_KOREAN = ROOT / "data" / "ground_truth_korean_family.json"
GT_VIET   = ROOT / "data" / "ground_truth_viet_family.json"
BENCH_CSV = ROOT / "results" / "benchmark_20260908_181859.csv"
OUT       = ROOT / "results" / "union_rerank_results.csv"

TOP_K = 5  # Keep top-5 articles after reranking (same as RAG)

# ── Load CrossEncoder reranker ────────────────────────────────────────────────
print("Loading CrossEncoder reranker (BAAI/bge-reranker-base)...")
try:
    import rag_engine
    reranker = rag_engine.get_reranker()
    if reranker is None:
        print("WARNING: CrossEncoder not available. Will use Union without reranking.")
    else:
        print("  Reranker loaded.")
except Exception as e:
    print(f"WARNING: Could not load reranker: {e}")
    reranker = None

# ── Load ground truth ─────────────────────────────────────────────────────────
def load_gt(path):
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'//[^\n]*', '', text)
    return json.loads(text)

questions = []
for q in load_gt(GT_KOREAN):
    q["dataset"] = "korean"; q["topic_id"] = "korean_family_law"; questions.append(q)
for q in load_gt(GT_VIET):
    q["dataset"] = "viet";   q["topic_id"] = "viet_family_law";   questions.append(q)
print(f"Loaded {len(questions)} questions")

# ── Load existing benchmark results (for LDB + RAG retrieved articles) ────────
bench = {}
for r in csv.DictReader(BENCH_CSV.open(encoding="utf-8-sig")):
    bench[r["id"]] = r

def parse_arts(s):
    s = s.strip().strip("[]")
    return [x.strip() for x in s.split(",") if x.strip()] if s else []

# ── AHR helper ────────────────────────────────────────────────────────────────
def hit_rate(retrieved, expected):
    if not expected:
        return 1.0
    exp_set = set(str(a) for a in expected)
    ret_set = set(str(a) for a in retrieved)
    return len(ret_set & exp_set) / len(exp_set)

# ── Fetch article full texts from DB ─────────────────────────────────────────
import sqlite3

def fetch_articles(article_nums, topic_id):
    """Return {article_num: content_text} dict."""
    if not article_nums:
        return {}
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    placeholders = ",".join("?" * len(article_nums))
    rows = conn.execute(
        f"SELECT article_num, content FROM articles "
        f"WHERE topic_id=? AND article_num IN ({placeholders})",
        [topic_id, *article_nums]
    ).fetchall()
    conn.close()
    return {r["article_num"]: r["content"] for r in rows}

# ── Run Union+Rerank ──────────────────────────────────────────────────────────
rows_out = []
for i, q in enumerate(questions):
    qid      = q["id"]
    question = q["question"]
    expected = [str(a) for a in q["expected_articles"]]
    topic_id = q["topic_id"]
    qtype    = q.get("type", "simple")
    b        = bench.get(qid, {})

    # Get union articles from existing benchmark
    ldb_arts = parse_arts(b.get("ldb_retrieved", ""))
    rag_arts = parse_arts(b.get("rag_retrieved", ""))
    union_arts = list(dict.fromkeys(ldb_arts + rag_arts))  # dedup, LDB first

    # Union baseline AHR
    uni_ahr = hit_rate(union_arts, expected)
    uni_ms  = float(b.get("uni_retrieval_ms", 0))

    # Union+Rerank: score each article against query, keep top-K
    t0 = time.perf_counter()
    if reranker and union_arts:
        art_texts = fetch_articles(union_arts, topic_id)
        pairs     = [(question, art_texts.get(a, "")) for a in union_arts]
        scores    = reranker.predict(pairs)
        ranked    = sorted(zip(scores, union_arts), reverse=True)
        reranked_arts = [a for _, a in ranked[:TOP_K]]
    else:
        reranked_arts = union_arts[:TOP_K]
    rerank_ms = (time.perf_counter() - t0) * 1000 + uni_ms

    rerank_ahr = hit_rate(reranked_arts, expected)

    rows_out.append({
        "id":             qid,
        "type":           qtype,
        "dataset":        q["dataset"],
        "expected":       ",".join(expected),
        "uni_retrieved":  ",".join(union_arts),
        "uni_hit_rate":   round(uni_ahr, 4),
        "uni_ms":         round(uni_ms, 1),
        "rerank_retrieved": ",".join(reranked_arts),
        "rerank_hit_rate":  round(rerank_ahr, 4),
        "rerank_ms":        round(rerank_ms, 1),
        "n_union_arts":     len(union_arts),
        "n_reranked_arts":  len(reranked_arts),
    })
    if (i + 1) % 20 == 0:
        print(f"  {i+1}/{len(questions)} done")

# ── Save ──────────────────────────────────────────────────────────────────────
fieldnames = ["id", "type", "dataset", "expected",
              "uni_retrieved", "uni_hit_rate", "uni_ms",
              "rerank_retrieved", "rerank_hit_rate", "rerank_ms",
              "n_union_arts", "n_reranked_arts"]
with OUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows_out)
print(f"\nSaved: {OUT}")

# ── Summary ───────────────────────────────────────────────────────────────────
from collections import defaultdict
import statistics

QTYPES = ["simple", "crossref", "multihop", "semantic"]
by_type = defaultdict(list)
for r in rows_out:
    by_type[r["type"]].append(r)

print("\n" + "=" * 65)
print(f"{'Question Type':<16} {'Union':>10} {'Union+Rerank':>14} {'Delta':>8}")
print("=" * 65)
for qtype in QTYPES:
    subset = by_type.get(qtype, [])
    if not subset:
        continue
    uni_avg    = sum(r["uni_hit_rate"]    for r in subset) / len(subset)
    rerank_avg = sum(r["rerank_hit_rate"] for r in subset) / len(subset)
    delta      = rerank_avg - uni_avg
    print(f"{qtype:<16} {uni_avg:>10.3f} {rerank_avg:>14.3f} {delta:>+8.3f}")

all_uni    = sum(r["uni_hit_rate"]    for r in rows_out) / len(rows_out)
all_rerank = sum(r["rerank_hit_rate"] for r in rows_out) / len(rows_out)
delta_all  = all_rerank - all_uni
print("-" * 65)
print(f"{'Overall':<16} {all_uni:>10.3f} {all_rerank:>14.3f} {delta_all:>+8.3f}")
print("=" * 65)

# Latency
uni_med    = statistics.median(r["uni_ms"]    for r in rows_out)
rerank_med = statistics.median(r["rerank_ms"] for r in rows_out)
print(f"\nMedian latency — Union: {uni_med:.0f}ms | Union+Rerank: {rerank_med:.0f}ms")
print(f"Avg union set size: {sum(r['n_union_arts'] for r in rows_out)/len(rows_out):.1f} articles → reranked to top-{TOP_K}")
print("\n✅ Union+Rerank complete.")
