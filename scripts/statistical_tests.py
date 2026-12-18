"""
Statistical significance tests — Wilcoxon signed-rank test cho tất cả cặp chiến lược.
Thêm vào paper để chứng minh RRF(LDB+RAG) > các baseline một cách có ý nghĩa thống kê.

Output: console + results/statistical_tests.csv
"""
import sys, io, csv, math
from pathlib import Path
from itertools import combinations

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

try:
    from scipy.stats import wilcoxon
except ImportError:
    print("Installing scipy...")
    import subprocess
    subprocess.run([sys.executable, "-m", "pip", "install", "scipy", "-q"])
    from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parent.parent

# Load benchmark (AHR per question)
with open(ROOT / "results" / "benchmark_20260908_181859.csv", encoding="utf-8-sig") as f:
    bench = list(csv.DictReader(f))

# Load RRF results
with open(ROOT / "results" / "rrf_results.csv", encoding="utf-8-sig") as f:
    rrf = list(csv.DictReader(f))

# Align by id (both have 120 rows in same order)
assert len(bench) == len(rrf), f"bench={len(bench)} rrf={len(rrf)}"

def mean(v): return sum(v)/len(v)
def ci95(v):
    m = mean(v); std = math.sqrt(sum((x-m)**2 for x in v)/len(v))
    return 1.96 * std / math.sqrt(len(v))

strategies = {
    "BM25":            [float(r["bm25_ahr"])         for r in rrf],
    "Legal DB":        [float(r["ldb_ahr"])           for r in rrf],
    "Traditional RAG": [float(r["rag_ahr"])           for r in rrf],
    "Union(LDB+RAG)":  [float(r["union_ldb_rag_ahr"]) for r in rrf],
    "RRF(BM25+RAG)":   [float(r["rrf_bm25_rag_ahr"])  for r in rrf],
    "RRF(LDB+RAG)":    [float(r["rrf_ldb_rag_ahr"])   for r in rrf],
    "RRF(All 3)":      [float(r["rrf_all_ahr"])        for r in rrf],
}

print(f"\n{'='*70}")
print("Strategy means (AHR ± 95% CI)")
print(f"{'='*70}")
for name, vals in strategies.items():
    print(f"  {name:<20}: {mean(vals):.4f} ± {ci95(vals):.4f}")

# ── Wilcoxon pairwise ─────────────────────────────────────────────────────────

print(f"\n{'='*70}")
print("Wilcoxon Signed-Rank Test (pairwise, two-tailed)")
print(f"{'='*70}")
print(f"  {'A vs B':<38} {'W':>8}  {'p-value':>10}  Sig?")
print(f"  {'-'*65}")

rows_out = []
names = list(strategies.keys())
for a, b in combinations(names, 2):
    va, vb = strategies[a], strategies[b]
    diff = [x - y for x, y in zip(va, vb)]
    if all(d == 0 for d in diff):
        stat, p = float("nan"), float("nan")
        sig = "—"
    else:
        try:
            stat, p = wilcoxon(va, vb, alternative="two-sided", zero_method="wilcox")
            sig = "***" if p < 0.001 else ("**" if p < 0.01 else ("*" if p < 0.05 else "n.s."))
        except Exception as e:
            stat, p = float("nan"), float("nan")
            sig = f"err:{e}"
    label = f"{a} vs {b}"
    winner = a if mean(va) > mean(vb) else b
    print(f"  {label:<38} {stat:>8.1f}  {p:>10.4f}  {sig}  [{winner} wins]")
    rows_out.append({
        "A": a, "B": b,
        "mean_A": round(mean(va), 4), "mean_B": round(mean(vb), 4),
        "W": round(stat, 2) if not math.isnan(stat) else "",
        "p_value": round(p, 5) if not math.isnan(p) else "",
        "significant": sig,
        "winner": winner,
    })

# ── Key comparisons highlighted ────────────────────────────────────────────────

print(f"\n{'='*70}")
print("Key comparisons for paper:")
key_pairs = [
    ("RRF(LDB+RAG)", "Union(LDB+RAG)"),
    ("RRF(LDB+RAG)", "Legal DB"),
    ("RRF(LDB+RAG)", "Traditional RAG"),
    ("RRF(LDB+RAG)", "BM25"),
    ("Union(LDB+RAG)", "Legal DB"),
    ("Union(LDB+RAG)", "Traditional RAG"),
]
for a, b in key_pairs:
    r = next(x for x in rows_out if (x["A"]==a and x["B"]==b) or (x["A"]==b and x["B"]==a))
    print(f"  {a} vs {b}: p={r['p_value']}  {r['significant']}")

# ── Save ──────────────────────────────────────────────────────────────────────

OUT = ROOT / "results" / "statistical_tests.csv"
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
    w.writeheader()
    w.writerows(rows_out)
print(f"\nSaved: {OUT}")
