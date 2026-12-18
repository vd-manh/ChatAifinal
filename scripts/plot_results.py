"""
Generate paper-quality figures from benchmark CSV.
Output: results/fig_hit_rate_by_type.png, results/fig_latency.png, results/fig_winner_dist.png
Run: python scripts/plot_results.py
"""

import csv
import sys
import io
from pathlib import Path
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT    = Path(__file__).resolve().parent.parent
CSV     = ROOT / "results" / "benchmark_20260908_181859.csv"
OUT_DIR = ROOT / "results"

# ── Load data ────────────────────────────────────────────────────────────────

rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig")))

ENGINES  = ["ldb", "rag", "hyb", "uni"]
LABELS   = ["Legal DB", "Trad. RAG", "Hybrid\n(fallback)", "Union\nHybrid"]
COLORS   = ["#2563eb", "#dc2626", "#d97706", "#16a34a"]
QTYPES   = ["simple", "crossref", "multihop", "semantic"]
QTYPE_LABELS = ["Simple\n(n=38)", "Cross-ref\n(n=20)", "Multi-hop\n(n=11)", "Semantic\n(n=17)"]

# ── Figure 1: Hit Rate by Question Type ─────────────────────────────────────

by_type = defaultdict(lambda: {e: [] for e in ENGINES})
for r in rows:
    t = r["type"]
    for e in ENGINES:
        by_type[t][e].append(float(r[f"{e}_hit_rate"]))

fig, ax = plt.subplots(figsize=(9, 5))

x     = np.arange(len(QTYPES))
width = 0.18
offsets = [-1.5, -0.5, 0.5, 1.5]

for i, (eng, label, color, off) in enumerate(zip(ENGINES, LABELS, COLORS, offsets)):
    means = [np.mean(by_type[t][eng]) for t in QTYPES]
    bars  = ax.bar(x + off * width, means, width, label=label, color=color,
                   alpha=0.88, edgecolor="white", linewidth=0.5)
    for bar, val in zip(bars, means):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.012,
                f"{val:.2f}", ha="center", va="bottom", fontsize=7.5, color=color, fontweight="bold")

# Overall dashed lines
for eng, color in zip(ENGINES, COLORS):
    overall = np.mean([float(r[f"{eng}_hit_rate"]) for r in rows])
    ax.axhline(overall, color=color, linestyle="--", linewidth=0.8, alpha=0.45)

ax.set_xticks(x)
ax.set_xticklabels(QTYPE_LABELS, fontsize=10)
ax.set_ylabel("Article Hit Rate", fontsize=11)
ax.set_title("Retrieval Performance by Question Type (86 questions)", fontsize=12, fontweight="bold")
ax.set_ylim(0, 1.15)
ax.legend(loc="upper right", fontsize=9, framealpha=0.9)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.yaxis.grid(True, alpha=0.3, linestyle="--")
ax.set_axisbelow(True)

# Overall bar annotation at bottom
for i, (eng, label, color, off) in enumerate(zip(ENGINES, LABELS, COLORS, offsets)):
    overall = np.mean([float(r[f"{eng}_hit_rate"]) for r in rows])
    ax.text(len(QTYPES) - 0.05 + off * width, 0.03, f"{overall:.3f}",
            ha="center", va="bottom", fontsize=6.5, color=color, style="italic")

plt.tight_layout()
out1 = OUT_DIR / "fig_hit_rate_by_type.png"
plt.savefig(out1, dpi=300, bbox_inches="tight")
plt.close()
print(f"Saved: {out1}")

# ── Figure 2: Latency Box Plot ───────────────────────────────────────────────

fig, axes = plt.subplots(1, 2, figsize=(10, 5))

for ax_idx, (dataset_prefix, title) in enumerate([("k", "Korean Family Law"), ("v", "Vietnamese Family Law")]):
    subset = [r for r in rows if r["id"].startswith(dataset_prefix)]

    ldb_ms = [float(r["ldb_retrieval_ms"]) for r in subset]
    rag_ms = [float(r["rag_retrieval_ms"]) for r in subset]
    hyb_ms = [float(r["hyb_retrieval_ms"]) for r in subset]
    uni_ms = [float(r["uni_retrieval_ms"])  for r in subset]

    ax = axes[ax_idx]
    bp = ax.boxplot([ldb_ms, rag_ms, hyb_ms, uni_ms],
                    tick_labels=["Legal\nDB", "Trad.\nRAG", "Hybrid\n(fallback)", "Union\nHybrid"],
                    patch_artist=True, medianprops={"color": "black", "linewidth": 2})

    for patch, color in zip(bp["boxes"], COLORS):
        patch.set_facecolor(color)
        patch.set_alpha(0.75)

    ax.set_yscale("log")
    ax.set_ylabel("Retrieval Time (ms, log scale)", fontsize=10)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)

    # Annotate medians
    for i, (data, color) in enumerate(zip([ldb_ms, rag_ms, hyb_ms, uni_ms], COLORS), 1):
        med = sorted(data)[len(data)//2]
        ax.text(i, med * 1.4, f"{med:.0f}ms", ha="center", va="bottom",
                fontsize=8, color=color, fontweight="bold")

fig.suptitle("Retrieval Latency Distribution", fontsize=13, fontweight="bold", y=1.01)
plt.tight_layout()
out2 = OUT_DIR / "fig_latency.png"
plt.savefig(out2, dpi=300, bbox_inches="tight")
plt.close()
print(f"Saved: {out2}")

# ── Figure 3: Winner Distribution Pie / Stacked Bar ─────────────────────────

fig, axes = plt.subplots(1, 2, figsize=(11, 5))

for ax_idx, (qtype, qtitle) in enumerate([
    (None, "All Questions (n=86)"),
    ("simple", None),
]):
    if qtype is None:
        subset = rows
        title  = qtitle
    else:
        subset = [r for r in rows if r["type"] == qtype]
        title  = f"Simple Questions only (n={len(subset)})"

    # Count how many questions each engine "wins" (appears in winner string)
    win_counts = {e: 0 for e in ENGINES}
    tie_both   = 0
    for r in subset:
        w = r["winner"]
        winners_in_row = w.split("+")
        for ww in winners_in_row:
            if ww in win_counts:
                win_counts[ww] += 1

    ax = axes[ax_idx]
    bars = ax.bar(LABELS, [win_counts[e] for e in ENGINES], color=COLORS, alpha=0.85,
                  edgecolor="white", linewidth=0.5)
    for bar, eng in zip(bars, ENGINES):
        h = bar.get_height()
        pct = 100 * h / len(subset)
        ax.text(bar.get_x() + bar.get_width()/2, h + 0.3,
                f"{h}\n({pct:.0f}%)", ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax.set_ylabel("# Questions where engine wins (ties counted for all)", fontsize=9)
    ax.set_title(title, fontsize=11, fontweight="bold")
    ax.set_ylim(0, len(subset) * 1.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)

fig.suptitle("Win Count by Engine (ties shared)", fontsize=13, fontweight="bold", y=1.01)
plt.tight_layout()
out3 = OUT_DIR / "fig_winner_dist.png"
plt.savefig(out3, dpi=300, bbox_inches="tight")
plt.close()
print(f"Saved: {out3}")

print("\nAll figures saved to results/")
