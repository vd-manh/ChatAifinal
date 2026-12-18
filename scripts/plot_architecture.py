"""
Generate Figure 1: System Architecture diagram
Output: results/fig_architecture.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "results" / "fig_architecture.png"

fig, ax = plt.subplots(figsize=(16, 10))
ax.set_xlim(0, 16)
ax.set_ylim(-2.0, 9.5)
ax.axis("off")

# ── Color palette ──────────────────────────────────────────────
C_BLUE   = "#2563eb"
C_RED    = "#dc2626"
C_ORANGE = "#d97706"
C_GREEN  = "#16a34a"
C_GRAY   = "#6b7280"
C_LIGHT  = "#e5e7eb"
C_SHARED = "#7c3aed"

# ── Layout constants ───────────────────────────────────────────
CW   = 3.0    # column width
GAP  = 0.7    # gap between columns
# 4*3.0 + 3*0.7 = 14.1  → margin = (16-14.1)/2 = 0.95
COLS = [0.95, 0.95 + CW + GAP, 0.95 + 2*(CW+GAP), 0.95 + 3*(CW+GAP)]
# COLS = [0.95, 4.65, 8.35, 12.05]
CTR  = [c + CW/2 for c in COLS]   # column centers: [2.45, 6.15, 9.85, 13.55]
MID  = (CTR[0] + CTR[3]) / 2      # 8.0 — midpoint of all columns

# Row y-positions (top of each box)
R = {
    "title":   8.9,
    "query":   8.1,   # h=0.65
    "header":  7.1,   # h=0.70
    "step1":   6.1,   # h=0.65
    "step2":   5.2,   # h=0.65
    "step3":   4.3,   # h=0.65
    "step4":   3.4,   # h=0.65
    "ctx":     2.4,   # h=0.60  — context boxes
    "llm":    -1.4,   # h=0.65  — shared LLM
}
BH = 0.65   # standard box height
CH = 0.60   # context box height
LH = 0.65   # LLM box height
HH = 0.70   # header height

# ── Helpers ────────────────────────────────────────────────────
def box(x, y, w, h, color, label, fs=8.5, bold=False, tc="white", alpha=0.92):
    rect = FancyBboxPatch((x, y), w, h,
                          boxstyle="round,pad=0.07",
                          facecolor=color, edgecolor="white",
                          linewidth=1.4, alpha=alpha, zorder=2)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h/2, label,
            ha="center", va="center", fontsize=fs,
            color=tc, fontweight="bold" if bold else "normal",
            multialignment="center", zorder=3)

def arr(x1, y1, x2, y2, color=C_GRAY, lw=1.5):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                mutation_scale=10,
                                connectionstyle="arc3,rad=0"),
                zorder=4)

def mid_arr(x, y_top, y_bot, color, lw=1.5):
    """Vertical arrow from bottom of a box to top of next box."""
    arr(x, y_top, x, y_bot + BH, color, lw)

# ══════════════════════════════════════════════════════════════
# TITLE
ax.text(MID, R["title"], "System Architecture: Four Retrieval Strategies",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#1f2937")

# USER QUERY BOX  (centered over all columns)
qw = 3.6
qx = MID - qw/2
qy = R["query"]
box(qx, qy, qw, BH, C_SHARED, "User Query\n(Korean / Vietnamese)", fs=9, bold=True)

# Branch arrows: from bottom-center of User Query → top-center of each header
for cx in CTR:
    ax.annotate("", xy=(cx, R["header"] + HH), xytext=(MID, qy),
                arrowprops=dict(arrowstyle="-|>", color=C_GRAY, lw=1.3,
                                mutation_scale=9,
                                connectionstyle="arc3,rad=0"),
                zorder=4)

# COLUMN HEADERS
colors  = [C_BLUE, C_RED, C_ORANGE, C_GREEN]
titles  = ["① Legal DB\nEngine",
           "② Traditional\nRAG",
           "③ Hybrid\n(Fallback)",
           "④ Union\nHybrid"]
for i in range(4):
    box(COLS[i], R["header"], CW, HH, colors[i], titles[i], fs=9.5, bold=True)

# ══════════════════════════════════════════════════════════════
# COLUMN 1 — Legal DB Engine
c = 0; cx = CTR[c]
box(COLS[c], R["step1"], CW, BH, C_BLUE,
    "Article # in query?", fs=8, alpha=0.75)
# YES → Direct Lookup (straight down)
ax.text(cx - 0.05, R["step1"] - 0.18, "YES", fontsize=7, color=C_BLUE,
        ha="center", va="center")
arr(cx, R["step1"], cx, R["step2"] + BH, C_BLUE)

box(COLS[c], R["step2"], CW, BH, C_BLUE,
    "Direct Lookup\n(O(1), 100% precision)", fs=8)
arr(cx, R["step2"], cx, R["step3"] + BH, C_BLUE)

box(COLS[c], R["step3"], CW, BH, C_BLUE,
    "FTS5 Search\n(Hanja expand + prefix*)", fs=8)
arr(cx, R["step3"], cx, R["step4"] + BH, C_BLUE)

box(COLS[c], R["step4"], CW, BH, C_BLUE,
    "Graph Traversal\n(cross-ref, hop=2)", fs=8)
arr(cx, R["step4"], cx, R["ctx"] + CH, C_BLUE)

box(COLS[c], R["ctx"], CW, CH, C_BLUE,
    "Context  (~2 ms)", fs=8.5, bold=True)

# NO label (goes right → skips Direct Lookup)
ax.annotate("", xy=(COLS[c]+CW+0.05, R["step3"]+BH/2),
            xytext=(COLS[c]+CW+0.05, R["step1"]+BH/2),
            arrowprops=dict(arrowstyle="-|>", color=C_BLUE, lw=1.0,
                            mutation_scale=8,
                            connectionstyle="arc3,rad=0"),
            zorder=4)
ax.text(COLS[c]+CW+0.18, R["step1"]+BH/2 - 0.3,
        "NO", fontsize=7, color=C_BLUE, ha="left", va="center")

# ══════════════════════════════════════════════════════════════
# COLUMN 2 — Traditional RAG
c = 1; cx = CTR[c]
box(COLS[c], R["step1"], CW, BH, C_RED,
    "Multilingual Embed\n(MiniLM-L12-v2, 384-dim)", fs=8)
arr(cx, R["step1"], cx, R["step2"] + BH, C_RED)

box(COLS[c], R["step2"], CW, BH, C_RED,
    "ANN Search  Chroma\n(top-k = 8)", fs=8)
arr(cx, R["step2"], cx, R["step3"] + BH, C_RED)

box(COLS[c], R["step3"], CW, BH, C_RED,
    "CrossEncoder Rerank\n(BGE-reranker, top-5)", fs=8)
arr(cx, R["step3"], cx, R["step4"] + BH, C_RED)

box(COLS[c], R["step4"], CW, BH, C_LIGHT,
    "Chunks  (600-char splits)", fs=8, tc="#374151", alpha=0.9)
arr(cx, R["step4"], cx, R["ctx"] + CH, C_RED)

box(COLS[c], R["ctx"], CW, CH, C_RED,
    "Context  (~800 ms)", fs=8.5, bold=True)

# ══════════════════════════════════════════════════════════════
# COLUMN 3 — Hybrid Fallback
c = 2; cx = CTR[c]
box(COLS[c], R["step1"], CW, BH, C_ORANGE,
    "FTS5 Search\n(Legal DB Engine)", fs=8)
arr(cx, R["step1"], cx, R["step2"] + BH, C_ORANGE)

box(COLS[c], R["step2"], CW, BH, C_ORANGE,
    "FTS hit?", fs=9, alpha=0.8)

# YES → LDB Context
ax.text(cx - 0.05, R["step2"] - 0.18,
        "YES (~97%)", fontsize=7, color=C_ORANGE, ha="center")
arr(cx, R["step2"], cx, R["step3"] + BH, C_ORANGE)
box(COLS[c], R["step3"], CW, BH, C_ORANGE,
    "LDB Context\n(direct result)", fs=8)
arr(cx, R["step3"], cx, R["ctx"] + CH, C_ORANGE)

# NO → small side annotation + RAG Fallback box
ax.text(COLS[c]+CW+0.1, R["step2"]+BH/2,
        "NO\n(~3%)", fontsize=7, color=C_ORANGE, ha="left", va="center")
ax.annotate("", xy=(cx, R["step4"]+BH),
            xytext=(COLS[c]+CW+0.05, R["step2"]+BH/2),
            arrowprops=dict(arrowstyle="-|>", color=C_ORANGE, lw=1.0,
                            mutation_scale=8,
                            connectionstyle="arc3,rad=-0.3"),
            zorder=4)
box(COLS[c], R["step4"], CW, BH, C_ORANGE,
    "RAG Fallback\n(multilingual embed)", fs=8, alpha=0.75)
arr(cx, R["step4"], cx, R["ctx"] + CH, C_ORANGE)

box(COLS[c], R["ctx"], CW, CH, C_ORANGE,
    "Context  (~2 ms / ~800 ms)", fs=8, bold=True)

# ══════════════════════════════════════════════════════════════
# COLUMN 4 — Union Hybrid
c = 3; cx = CTR[c]

# Two parallel sub-paths from step1 header, then merge
box(COLS[c], R["step1"], CW, BH, C_GREEN,
    "Run Legal DB + RAG\n(parallel)", fs=8)

# Fork arrow down
arr(cx, R["step1"], cx, R["step2"] + BH, C_GREEN)

# Two result boxes side by side within the column
hw = CW/2 - 0.08
box(COLS[c],        R["step2"], hw, BH, C_GREEN, "LDB\narticles", fs=7.5, alpha=0.8)
box(COLS[c]+hw+0.08, R["step2"], hw, BH, C_GREEN, "RAG\narticles", fs=7.5, alpha=0.8)

# Arrows from both sub-boxes down to Union Merge
arr(COLS[c]+hw/2,        R["step2"], cx-0.3, R["step3"]+BH, C_GREEN, lw=1.2)
arr(COLS[c]+hw+0.08+hw/2, R["step2"], cx+0.3, R["step3"]+BH, C_GREEN, lw=1.2)

box(COLS[c], R["step3"], CW, BH, C_GREEN,
    "Union Merge\n(LDB ∪ RAG, dedup)", fs=8, bold=True)
arr(cx, R["step3"], cx, R["ctx"] + CH, C_GREEN)

box(COLS[c], R["ctx"], CW, CH, C_GREEN,
    "Context  (~800 ms)", fs=8.5, bold=True)

# ══════════════════════════════════════════════════════════════
# SHARED LLM BLOCK AT BOTTOM
llm_x = 2.5
llm_w = 11.0
llm_y = R["llm"]
box(llm_x, llm_y, llm_w, LH, C_SHARED,
    "LLM Answer Generation  ·  llama-3.3-70b-versatile  ·  shared across all strategies",
    fs=8.5, bold=True)

# Arrows from each context box down to LLM
llm_top = llm_y + LH
for i, cx in enumerate(CTR):
    # vertical drop from context box bottom
    ctx_bot = R["ctx"]
    ax.annotate("", xy=(cx, llm_top),
                xytext=(cx, ctx_bot),
                arrowprops=dict(arrowstyle="-|>", color=colors[i], lw=1.3,
                                mutation_scale=9,
                                connectionstyle="arc3,rad=0"),
                zorder=4)

# ══════════════════════════════════════════════════════════════
# LEGEND
legend_elements = [
    mpatches.Patch(color=C_BLUE,   label="Legal DB Engine"),
    mpatches.Patch(color=C_RED,    label="Traditional RAG"),
    mpatches.Patch(color=C_ORANGE, label="Hybrid (Fallback)"),
    mpatches.Patch(color=C_GREEN,  label="Union Hybrid"),
    mpatches.Patch(color=C_SHARED, label="Shared: Query / LLM"),
]
ax.legend(handles=legend_elements,
          loc="lower center", bbox_to_anchor=(0.5, -0.01),
          ncol=5, fontsize=8.5,
          framealpha=0.95, edgecolor="#d1d5db")

plt.tight_layout(pad=0.5)
plt.savefig(OUT, dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print(f"Saved: {OUT}")
