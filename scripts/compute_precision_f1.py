"""
Compute Precision@k, Recall (AHR), and F1 for all 4 engines from existing benchmark CSV.
Output: results/precision_f1_results.csv  +  console summary table
"""
import csv
import sys
import io
import ast
from pathlib import Path
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
CSV  = ROOT / "results" / "benchmark_20260908_181859.csv"
OUT  = ROOT / "results" / "precision_f1_results.csv"

ENGINES = ["ldb", "rag", "hyb", "uni"]
LABELS  = ["Legal DB", "Trad. RAG", "Hybrid", "Union Hybrid"]
QTYPES  = ["simple", "crossref", "multihop", "semantic"]

rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig")))

def parse_list(s):
    """Parse comma-separated article numbers string to list."""
    s = s.strip().strip("[]")
    if not s:
        return []
    return [x.strip().strip("'\"") for x in s.split(",") if x.strip()]

def safe_f1(p, r):
    if p + r == 0:
        return 0.0
    return 2 * p * r / (p + r)

# ── Compute per-row metrics ───────────────────────────────────────────────────
results = []
for r in rows:
    expected = parse_list(r["expected_articles"])
    expected_set = set(str(a).strip() for a in expected)
    n_expected = max(len(expected_set), 1)

    row_result = {
        "id":       r["id"],
        "type":     r["type"],
        "dataset":  r["dataset"],
    }
    for eng in ENGINES:
        retrieved = parse_list(r[f"{eng}_retrieved"])
        retrieved_clean = [str(a).strip() for a in retrieved]
        retrieved_set   = set(retrieved_clean)
        n_retrieved = max(len(retrieved_set), 1)

        tp = len(retrieved_set & expected_set)

        recall    = tp / n_expected
        precision = tp / n_retrieved
        f1        = safe_f1(precision, recall)

        row_result[f"{eng}_precision"] = round(precision, 4)
        row_result[f"{eng}_recall"]    = round(recall,    4)
        row_result[f"{eng}_f1"]        = round(f1,        4)
    results.append(row_result)

# ── Save CSV ──────────────────────────────────────────────────────────────────
fieldnames = ["id", "type", "dataset"] + [
    f"{e}_{m}" for e in ENGINES for m in ["precision", "recall", "f1"]
]
with OUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)
print(f"Saved: {OUT}\n")

# ── Summary tables ────────────────────────────────────────────────────────────
TYPE_MAP = {"simple": "simple", "crossref": "crossref", "multihop": "multihop", "semantic": "semantic"}

def avg(lst):
    return sum(lst) / len(lst) if lst else 0.0

print("=" * 90)
print(f"{'Question Type':<16} {'Engine':<14} {'Precision':>10} {'Recall(AHR)':>12} {'F1':>8}")
print("=" * 90)

summary_rows = []
for qtype in QTYPES:
    subset = [r for r in results if r["type"] == qtype]
    for eng, label in zip(ENGINES, LABELS):
        p = avg([r[f"{eng}_precision"] for r in subset])
        r_ = avg([r[f"{eng}_recall"]   for r in subset])
        f1 = avg([r[f"{eng}_f1"]       for r in subset])
        print(f"{qtype:<16} {label:<14} {p:>10.3f} {r_:>12.3f} {f1:>8.3f}")
        summary_rows.append((qtype, label, p, r_, f1))
    print("-" * 90)

# Overall
print(f"{'Overall':<16} {'':>14}")
for eng, label in zip(ENGINES, LABELS):
    p  = avg([r[f"{eng}_precision"] for r in results])
    r_ = avg([r[f"{eng}_recall"]    for r in results])
    f1 = avg([r[f"{eng}_f1"]        for r in results])
    print(f"{'':16} {label:<14} {p:>10.3f} {r_:>12.3f} {f1:>8.3f}")
    summary_rows.append(("overall", label, p, r_, f1))

print("=" * 90)
print("\n✅ Precision/Recall/F1 computation complete.")

# Also print a compact table for paper
print("\n── Compact Table for Paper ───────────────────────────────────────────────────────")
print(f"{'':16} {'Legal DB':>20} {'Trad. RAG':>20} {'Hybrid':>20} {'Union Hybrid':>20}")
print(f"{'':16} {'P / R / F1':>20} {'P / R / F1':>20} {'P / R / F1':>20} {'P / R / F1':>20}")
print("-" * 100)
for qtype in QTYPES + ["overall"]:
    if qtype == "overall":
        subset = results
        label  = "Overall"
    else:
        subset = [r for r in results if r["type"] == qtype]
        n = len(subset)
        label = f"{qtype} (n={n})"
    line = f"{label:<16}"
    for eng in ENGINES:
        p  = avg([r[f"{eng}_precision"] for r in subset])
        r_ = avg([r[f"{eng}_recall"]    for r in subset])
        f1 = avg([r[f"{eng}_f1"]        for r in subset])
        line += f"  {p:.3f}/{r_:.3f}/{f1:.3f}  "
    print(line)
print("-" * 100)
