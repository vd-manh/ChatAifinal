"""
Hop depth ablation study for Legal DB Engine.
Tests hop=0,1,2,3 across all 150 ground truth questions.
Output: results/hop_ablation.csv + console summary.
Run: python scripts/hop_ablation.py
"""
import sys, io, os, json, re, time, csv, math
from pathlib import Path
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import legal_db_engine

DB_PATH = str(ROOT / "data" / "legal.db")
HOP_VALUES = [0, 1, 2, 3]

DATASETS = [
    {"file": ROOT / "data" / "ground_truth_korean_family.json",
     "topic_id": "korean_family_law"},
    {"file": ROOT / "data" / "ground_truth_viet_family.json",
     "topic_id": "viet_family_law"},
]

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

all_qs = []
for ds in DATASETS:
    qs = load_json(ds["file"])
    for q in qs: q["topic_id"] = ds["topic_id"]
    all_qs.extend(qs)

print(f"Loaded {len(all_qs)} questions")

def article_hit_rate(retrieved, expected):
    if not expected: return 1.0
    return sum(1 for a in expected if a in retrieved) / len(expected)

def run_hop(question, topic_id, hop):
    t0 = time.time()
    context, qtype = legal_db_engine.retrieve_context(question, DB_PATH, topic_id, hop=hop)
    ms = (time.time()-t0)*1000
    retrieved = legal_db_engine._extract_article_nums(context)
    return retrieved, round(ms,1), qtype

# ── Run ablation ─────────────────────────────────────────────────────────────

results = []
total = len(all_qs)
for i, q in enumerate(all_qs):
    row = {"id": q["id"], "type": q["type"], "topic_id": q["topic_id"]}
    for hop in HOP_VALUES:
        retrieved, ms, qtype = run_hop(q["question"], q["topic_id"], hop)
        ahr = article_hit_rate(retrieved, q.get("expected_articles",[]))
        row[f"hop{hop}_ahr"] = round(ahr, 4)
        row[f"hop{hop}_ms"]  = ms
        row[f"hop{hop}_n_arts"] = len(retrieved)
    results.append(row)
    if (i+1) % 25 == 0:
        print(f"  [{i+1:3d}/{total}] done")

print(f"  [{total}/{total}] done")

# ── Save CSV ─────────────────────────────────────────────────────────────────

OUT = ROOT / "results" / "hop_ablation.csv"
fieldnames = (["id","type","topic_id"]
    + [f"hop{h}_{s}" for h in HOP_VALUES for s in ["ahr","ms","n_arts"]])
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(results)

# ── Summary ───────────────────────────────────────────────────────────────────

def mean(v): return sum(v)/len(v) if v else 0
def ci95(v):
    m = mean(v); std = math.sqrt(sum((x-m)**2 for x in v)/len(v))
    return 1.96*std/math.sqrt(len(v)) if len(v)>1 else 0

QTYPES = ["simple","crossref","multihop","semantic"]
by_type = defaultdict(list)
for r in results: by_type[r["type"]].append(r)

print(f"\n{'='*72}")
print(f"Hop Depth Ablation — Article Hit Rate (n={len(results)})")
print(f"{'='*72}")
header = f"{'Hop':>4} | {'Overall':>8} | " + " | ".join(f"{t:>9}" for t in QTYPES)
print(header)
print("-"*72)
for hop in HOP_VALUES:
    col = f"hop{hop}_ahr"
    overall_v = [r[col] for r in results]
    by_t = [mean([r[col] for r in by_type.get(t,[])]) for t in QTYPES]
    mark = " ★" if hop == 2 else "  "
    row_s = f"{hop:>4}{mark}| {mean(overall_v):.4f}±{ci95(overall_v):.4f} | "
    row_s += " | ".join(f"{x:.4f}" for x in by_t)
    print(row_s)

print(f"\n{'Latency (median ms)':>22}")
print(f"{'Hop':>4} | {'Overall':>8}")
print("-"*20)
for hop in HOP_VALUES:
    col = f"hop{hop}_ms"
    v = sorted([r[col] for r in results])
    med = v[len(v)//2]
    print(f"{hop:>4}   {med:>8.1f}")

print(f"\nSaved: {OUT}")
