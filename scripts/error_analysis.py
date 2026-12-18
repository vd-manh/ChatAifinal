"""
Error Analysis — phân loại nguyên nhân thất bại của LDB và RAG.

Root cause taxonomy:
  L1 — Hanja/script gap: Korean simple question, RAG fails (ldb_hit<1, rag_hit<1 OR rag_hit<ldb_hit, type=simple, lang=ko)
  L2 — Cross-ref missing: LDB fails on crossref/multihop (graph traversal không đủ sâu)
  L3 — FTS noise: LDB fails on semantic (FTS trả về điều sai, không có số điều trong câu hỏi)
  L4 — Semantic mismatch: RAG fails on semantic/multihop (embedding không bắt được nghĩa)
  L5 — Both fail: cả hai đều miss (câu hỏi quá khó)

Output: results/error_analysis.csv + console summary
"""
import sys, io, csv, math, json, re
from pathlib import Path
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent

with open(ROOT / "results" / "benchmark_20260908_181859.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

def mean(v): return sum(v)/len(v) if v else 0
def ci95(v):
    if len(v) < 2: return 0
    m = mean(v)
    std = math.sqrt(sum((x-m)**2 for x in v)/len(v))
    return 1.96 * std / math.sqrt(len(v))

# ── classify each row ──────────────────────────────────────────────────────────

results = []
for r in rows:
    qid      = r["id"]
    lang     = "ko" if qid.startswith("k") else "vi"
    qtype    = r["type"]
    ldb_hit  = float(r["ldb_hit_rate"])
    rag_hit  = float(r["rag_hit_rate"])
    uni_hit  = float(r["uni_hit_rate"])
    expected = r["expected_articles"].split(",")
    ldb_ret  = r["ldb_retrieved"].split(",") if r["ldb_retrieved"] else []
    rag_ret  = r["rag_retrieved"].split(",") if r["rag_retrieved"] else []

    # Determine failure type
    ldb_fail = ldb_hit < 1.0
    rag_fail = rag_hit < 1.0
    both_fail = ldb_fail and rag_fail

    cause = "correct"  # both correct
    if both_fail:
        cause = "L5_both_fail"
    elif ldb_fail and not rag_fail:
        # LDB fails, RAG succeeds
        if qtype in ("crossref", "multihop"):
            cause = "L2_crossref_missing"
        elif qtype == "semantic":
            cause = "L3_fts_noise"
        else:
            cause = "L2_crossref_missing"
    elif rag_fail and not ldb_fail:
        # RAG fails, LDB succeeds
        if lang == "ko" and qtype == "simple":
            cause = "L1_hanja_gap"
        elif qtype == "semantic":
            cause = "L4_semantic_mismatch"
        else:
            cause = "L1_hanja_gap"
    elif ldb_fail and rag_fail:
        # partial fails on both
        if lang == "ko" and rag_hit < ldb_hit:
            cause = "L1_hanja_gap"
        elif qtype in ("crossref", "multihop") and ldb_hit < rag_hit:
            cause = "L2_crossref_missing"
        elif qtype == "semantic":
            cause = "L4_semantic_mismatch"
        else:
            cause = "L5_both_fail"

    results.append({
        "id": qid, "lang": lang, "type": qtype,
        "ldb_hit": ldb_hit, "rag_hit": rag_hit, "uni_hit": uni_hit,
        "ldb_fail": ldb_fail, "rag_fail": rag_fail,
        "root_cause": cause,
        "n_expected": len(expected),
        "n_ldb_ret": len(ldb_ret),
        "n_rag_ret": len(rag_ret),
    })

# ── save CSV ──────────────────────────────────────────────────────────────────

OUT = ROOT / "results" / "error_analysis.csv"
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    w.writeheader()
    w.writerows(results)

# ── summary ───────────────────────────────────────────────────────────────────

n = len(results)
print(f"\n{'='*65}")
print(f"Error Analysis — {n} questions")
print(f"{'='*65}")

# Count causes
cause_counts = defaultdict(int)
for r in results:
    cause_counts[r["root_cause"]] += 1

cause_labels = {
    "correct":             "Correct (both pass)",
    "L1_hanja_gap":        "L1 — Hanja/script gap (RAG fails on KO)",
    "L2_crossref_missing": "L2 — Cross-ref missing (LDB graph insufficient)",
    "L3_fts_noise":        "L3 — FTS noise (LDB semantic fail)",
    "L4_semantic_mismatch":"L4 — Semantic mismatch (RAG semantic/multihop fail)",
    "L5_both_fail":        "L5 — Both fail (hard question)",
}

print(f"\n{'Root Cause':<42} {'n':>4}  {'%':>6}")
print("-"*55)
for code, label in cause_labels.items():
    c = cause_counts.get(code, 0)
    print(f"  {label:<40} {c:>4}  {c/n*100:>5.1f}%")

# ── LDB failure breakdown ─────────────────────────────────────────────────────

print(f"\n--- LDB failures by type ---")
ldb_fails = [r for r in results if r["ldb_fail"]]
ldb_by_type = defaultdict(list)
for r in ldb_fails: ldb_by_type[r["type"]].append(r)
for t in ["simple","crossref","multihop","semantic"]:
    rs = ldb_by_type.get(t, [])
    print(f"  {t:<12}: {len(rs):>3} fails  avg_hit={mean([r['ldb_hit'] for r in rs]):.3f}")

# ── RAG failure breakdown ─────────────────────────────────────────────────────

print(f"\n--- RAG failures by type ---")
rag_fails = [r for r in results if r["rag_fail"]]
rag_by_type = defaultdict(list)
for r in rag_fails: rag_by_type[r["type"]].append(r)
for t in ["simple","crossref","multihop","semantic"]:
    rs = rag_by_type.get(t, [])
    print(f"  {t:<12}: {len(rs):>3} fails  avg_hit={mean([r['rag_hit'] for r in rs]):.3f}")

# ── By language ────────────────────────────────────────────────────────────────

print(f"\n--- Failure rate by language ---")
for lang in ["ko", "vi"]:
    sub = [r for r in results if r["lang"] == lang]
    lf = sum(1 for r in sub if r["ldb_fail"])
    rf = sum(1 for r in sub if r["rag_fail"])
    bf = sum(1 for r in sub if r["ldb_fail"] and r["rag_fail"])
    print(f"  {lang.upper()} (n={len(sub)}): LDB_fail={lf} ({lf/len(sub)*100:.0f}%)  RAG_fail={rf} ({rf/len(sub)*100:.0f}%)  Both_fail={bf}")

# ── Union coverage ─────────────────────────────────────────────────────────────

union_fail = [r for r in results if r["uni_hit"] < 1.0]
print(f"\n--- Union still fails: {len(union_fail)} / {n} ({len(union_fail)/n*100:.1f}%) ---")
for r in union_fail:
    print(f"  {r['id']} ({r['lang']}, {r['type']}): ldb={r['ldb_hit']:.2f} rag={r['rag_hit']:.2f} uni={r['uni_hit']:.2f}  [{r['root_cause']}]")

print(f"\nSaved: {OUT}")
