"""
Ablation study for Legal DB Engine components.
Tests 3 variants:
  LDB_base   — FTS5 keyword search only (no direct lookup, no graph traversal)
  LDB_direct — FTS5 + direct article lookup (no graph traversal)
  LDB_full   — FTS5 + direct lookup + graph traversal (current engine)

Output: results/ablation_results.csv
"""
import sys, io, csv, json, re, sqlite3, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from legal_db_engine import (
    _get_conn, _extract_article_nums, _fts_search,
    _extract_keywords, _classify_question, _detect_lang,
    _build_context, _SIMPLE_MAX_ARTS, _COMPLEX_MAX_ARTS,
    _SIMPLE_MAX_CHARS, _COMPLEX_MAX_CHARS,
)

DB_PATH   = str(ROOT / "data" / "legal.db")
GT_KOREAN = ROOT / "data" / "ground_truth_korean_family.json"
GT_VIET   = ROOT / "data" / "ground_truth_viet_family.json"
OUT       = ROOT / "results" / "ablation_results.csv"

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

# ── Retrieval variants ────────────────────────────────────────────────────────

def _rows_to_arts(rows, qtype):
    """Build context string from rows, then extract article numbers from it.
    Matches benchmark.py methodology: retrieved_arts = _extract_article_nums(context).
    """
    use_summary = (qtype == "simple") and any(r["summary"] for r in rows)
    max_chars   = _SIMPLE_MAX_CHARS if use_summary else _COMPLEX_MAX_CHARS
    context     = _build_context(rows, use_summary, max_chars)
    return _extract_article_nums(context)


def retrieve_base(question, topic_id):
    """FTS5 only — no direct lookup, no graph."""
    conn  = _get_conn(DB_PATH)
    lang  = _detect_lang(question)
    qtype = _classify_question(question, lang)
    limit = _COMPLEX_MAX_ARTS if qtype == "complex" else _SIMPLE_MAX_ARTS

    t0   = time.perf_counter()
    rows = _fts_search(conn, question, topic_id, limit)
    ms   = (time.perf_counter() - t0) * 1000
    conn.close()

    return _rows_to_arts(rows, qtype), ms


def retrieve_direct(question, topic_id):
    """Direct lookup + FTS5 — no graph traversal."""
    conn  = _get_conn(DB_PATH)
    lang  = _detect_lang(question)
    qtype = _classify_question(question, lang)
    limit = _COMPLEX_MAX_ARTS if qtype == "complex" else _SIMPLE_MAX_ARTS

    t0   = time.perf_counter()
    seed = _extract_article_nums(question)

    if seed:
        placeholders = ",".join("?" * len(seed))
        rows = conn.execute(
            f"SELECT article_num, content, summary FROM articles "
            f"WHERE topic_id = ? AND article_num IN ({placeholders}) "
            f"ORDER BY CAST(article_num AS INTEGER) LIMIT {limit}",
            [topic_id, *seed],
        ).fetchall()
    else:
        rows = _fts_search(conn, question, topic_id, limit)

    ms = (time.perf_counter() - t0) * 1000
    conn.close()

    return _rows_to_arts(rows, qtype), ms


def retrieve_full(question, topic_id):
    """Full engine: direct lookup + FTS + graph traversal (hop=2)."""
    conn  = _get_conn(DB_PATH)
    lang  = _detect_lang(question)
    qtype = _classify_question(question, lang)
    limit = _COMPLEX_MAX_ARTS if qtype == "complex" else _SIMPLE_MAX_ARTS

    t0       = time.perf_counter()
    seed     = _extract_article_nums(question)
    visited  = set(seed)
    to_visit = set(seed)

    for _ in range(2):  # hop=2
        if not to_visit:
            break
        placeholders = ",".join("?" * len(to_visit))
        refs = conn.execute(
            f"SELECT to_article FROM article_refs "
            f"WHERE topic_id = ? AND from_article IN ({placeholders})",
            [topic_id, *to_visit],
        ).fetchall()
        next_hop = {r["to_article"] for r in refs} - visited
        visited.update(next_hop)
        to_visit = next_hop

    if not visited:
        rows = _fts_search(conn, question, topic_id, limit)
    else:
        placeholders = ",".join("?" * len(visited))
        rows = conn.execute(
            f"SELECT article_num, content, summary FROM articles "
            f"WHERE topic_id = ? AND article_num IN ({placeholders}) "
            f"ORDER BY CAST(article_num AS INTEGER) LIMIT {limit}",
            [topic_id, *visited],
        ).fetchall()

    ms = (time.perf_counter() - t0) * 1000
    conn.close()

    return _rows_to_arts(rows, qtype), ms


# ── AHR helper ────────────────────────────────────────────────────────────────
def hit_rate(retrieved, expected):
    if not expected:
        return 1.0
    exp_set = set(str(a) for a in expected)
    ret_set = set(str(a) for a in retrieved)
    return len(ret_set & exp_set) / len(exp_set)

# ── Run ablation ──────────────────────────────────────────────────────────────
VARIANTS = [
    ("base",   retrieve_base),
    ("direct", retrieve_direct),
    ("full",   retrieve_full),
]

rows_out = []
for i, q in enumerate(questions):
    question  = q["question"]
    expected  = [str(a) for a in q["expected_articles"]]
    topic_id  = q["topic_id"]
    qtype     = q.get("type", "simple")
    dataset   = q["dataset"]

    row = {"id": q["id"], "type": qtype, "dataset": dataset, "expected": ",".join(expected)}
    for name, fn in VARIANTS:
        arts, ms = fn(question, topic_id)
        ahr = hit_rate(arts, expected)
        row[f"{name}_retrieved"] = ",".join(arts)
        row[f"{name}_hit_rate"]  = round(ahr, 4)
        row[f"{name}_ms"]        = round(ms, 2)

    rows_out.append(row)
    if (i + 1) % 20 == 0:
        print(f"  {i+1}/{len(questions)} done")

# ── Save CSV ──────────────────────────────────────────────────────────────────
fieldnames = ["id", "type", "dataset", "expected"] + [
    f"{v}_{m}" for v in ["base", "direct", "full"] for m in ["retrieved", "hit_rate", "ms"]
]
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

print("\n" + "=" * 75)
print(f"{'Question Type':<16} {'LDB_base':>10} {'LDB_direct':>12} {'LDB_full':>10}")
print("=" * 75)
for qtype in QTYPES:
    subset = by_type.get(qtype, [])
    if not subset:
        continue
    vals = {v: [r[f"{v}_hit_rate"] for r in subset] for v in ["base", "direct", "full"]}
    avgs = {v: sum(vals[v]) / len(vals[v]) for v in ["base", "direct", "full"]}
    print(f"{qtype:<16} {avgs['base']:>10.3f} {avgs['direct']:>12.3f} {avgs['full']:>10.3f}")

all_base   = sum(r["base_hit_rate"]   for r in rows_out) / len(rows_out)
all_direct = sum(r["direct_hit_rate"] for r in rows_out) / len(rows_out)
all_full   = sum(r["full_hit_rate"]   for r in rows_out) / len(rows_out)
print("-" * 75)
print(f"{'Overall':<16} {all_base:>10.3f} {all_direct:>12.3f} {all_full:>10.3f}")
print("=" * 75)

# Latency
base_ms   = statistics.median(r["base_ms"]   for r in rows_out)
direct_ms = statistics.median(r["direct_ms"] for r in rows_out)
full_ms   = statistics.median(r["full_ms"]   for r in rows_out)
print(f"\nMedian latency — base: {base_ms:.1f}ms | direct: {direct_ms:.1f}ms | full: {full_ms:.1f}ms")

# Component contribution
print(f"\nComponent contributions (AHR gain):")
print(f"  Direct lookup  adds: {all_direct - all_base:+.3f} over FTS-only")
print(f"  Graph traversal adds: {all_full - all_direct:+.3f} over direct+FTS")
print(f"  Total full vs base:   {all_full - all_base:+.3f}")
print("\n✅ Ablation complete.")
