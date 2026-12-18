"""
Generate RRF strategy comparison bar chart (Figure for Section 5.12).
Output: results/fig_rrf_comparison.png
Run: python scripts/plot_rrf_comparison.py
"""
import sys, io, csv, math
from pathlib import Path
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT    = Path(__file__).resolve().parent.parent
RRF_CSV = ROOT / "results" / "rrf_results.csv"
OUT_DIR = ROOT / "results"

rows = list(csv.DictReader(RRF_CSV.open(encoding="utf-8-sig")))

def mean(v): return sum(v)/len(v) if v else 0
def ci95(v):
    m = mean(v)
    std = math.sqrt(sum((x-m)**2 for x in v)/len(v))
    return 1.96*std/math.sqrt(len(v)) if len(v)>1 else 0

STRATEGIES = [
    ("BM25",           "bm25_ahr",          "#6b7280"),
    ("Legal DB",       "ldb_ahr",           "#2563eb"),
    ("Trad. RAG",      "rag_ahr",           "#dc2626"),
    ("Union",          "union_ldb_rag_ahr", "#16a34a"),
    ("RRF\n(BM25+RAG)","rrf_bm25_rag_ahr",  "#d97706"),
    ("RRF\n(LDB+RAG)★","rrf_ldb_rag_ahr",   "#7c3aed"),
    ("RRF\n(All 3)",   "rrf_all_ahr",       "#0891b2"),
]
QTYPES = ["simple", "crossref", "multihop", "semantic"]
QTYPE_LABELS = ["Simple", "Cross-ref", "Multi-hop", "Semantic"]

by_type = defaultdict(list)
for r in rows: by_type[r["type"]].append(r)

# ── Figure: grouped bar by question type + overall ───────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), gridspec_kw={"width_ratios": [3, 1]})

# ── Left panel: by question type ─────────────────────────────────────────────
ax = axes[0]
x = np.arange(len(QTYPES))
n = len(STRATEGIES)
width = 0.11
offsets = np.linspace(-(n-1)/2, (n-1)/2, n) * width

for i, (label, col, color) in enumerate(STRATEGIES):
    means = [mean([float(r[col]) for r in by_type.get(t, [])]) for t in QTYPES]
    bars = ax.bar(x + offsets[i], means, width, label=label.replace("\n"," "),
                  color=color, alpha=0.85, edgecolor="white", linewidth=0.4)
    for bar, val in zip(bars, means):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.008,
                f"{val:.2f}", ha="center", va="bottom", fontsize=5.5,
                color=color, fontweight="bold", rotation=90)

ax.set_xticks(x)
type_ns = [len(by_type.get(t,[])) for t in QTYPES]
ax.set_xticklabels([f"{l}\n(n={n})" for l, n in zip(QTYPE_LABELS, type_ns)], fontsize=10)
ax.set_ylabel("Article Hit Rate (AHR)", fontsize=11)
ax.set_title("Retrieval Performance by Question Type", fontsize=12, fontweight="bold")
ax.set_ylim(0, 1.30)
ax.legend(loc="upper right", fontsize=7.5, framealpha=0.9, ncol=2)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.yaxis.grid(True, alpha=0.3, linestyle="--")
ax.set_axisbelow(True)

# ── Right panel: overall ─────────────────────────────────────────────────────
ax2 = axes[1]
labels_short = [s[0].replace("\n"," ") for s in STRATEGIES]
colors = [s[2] for s in STRATEGIES]
cols   = [s[1] for s in STRATEGIES]

overall_means = [mean([float(r[c]) for r in rows]) for c in cols]
overall_ci    = [ci95([float(r[c]) for r in rows]) for c in cols]

y_pos = np.arange(len(STRATEGIES))
bars2 = ax2.barh(y_pos, overall_means, xerr=overall_ci, color=colors,
                 alpha=0.85, edgecolor="white", linewidth=0.5,
                 error_kw={"elinewidth": 1.2, "capsize": 3, "ecolor": "#374151"})
ax2.set_yticks(y_pos)
ax2.set_yticklabels(labels_short, fontsize=9)
ax2.set_xlabel("Overall AHR", fontsize=10)
ax2.set_title(f"Overall\n(n={len(rows)})", fontsize=11, fontweight="bold")
ax2.set_xlim(0, 1.05)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.xaxis.grid(True, alpha=0.3, linestyle="--")
ax2.set_axisbelow(True)

# Mark best with star
best_idx = overall_means.index(max(overall_means))
bars2[best_idx].set_edgecolor("#374151")
bars2[best_idx].set_linewidth(1.5)
ax2.text(overall_means[best_idx] + overall_ci[best_idx] + 0.01,
         y_pos[best_idx], f"{overall_means[best_idx]:.4f}★",
         va="center", fontsize=8, color=colors[best_idx], fontweight="bold")
for i, (v, e) in enumerate(zip(overall_means, overall_ci)):
    if i == best_idx: continue
    ax2.text(v + e + 0.01, y_pos[i], f"{v:.4f}",
             va="center", fontsize=7.5, color=colors[i])

plt.tight_layout()
out = OUT_DIR / "fig_rrf_comparison.png"
plt.savefig(out, dpi=300, bbox_inches="tight")
plt.close()
print(f"Saved: {out}")

# Print stats table
print(f"\n{'Strategy':<20} {'Overall':>8} {'Simple':>8} {'Cross-ref':>10} {'Multi-hop':>10} {'Semantic':>9}")
print("-"*67)
for label, col, _ in STRATEGIES:
    v = [float(r[col]) for r in rows]
    by_t = [mean([float(r[col]) for r in by_type.get(t,[])]) for t in QTYPES]
    marker = "★" if col == "rrf_ldb_rag_ahr" else " "
    print(f"{label.replace(chr(10),' '):<20}{marker} {mean(v):.4f}  {'  '.join(f'{x:.4f}' for x in by_t)}")
