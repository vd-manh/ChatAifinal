"""
Benchmark script: so sánh Legal DB Engine vs Traditional RAG vs Hybrid
Chạy: python scripts/benchmark.py
Output: results/benchmark_YYYYMMDD.csv + summary in console
"""

import sys
import io
import os
import json
import time
import csv
import re
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import legal_db_engine

# ── Config ────────────────────────────────────────────────────────────────

DB_PATH = str(ROOT / "data" / "legal.db")

DATASETS = [
    {
        "file":     ROOT / "data" / "ground_truth_korean_family.json",
        "topic_id": "korean_family_law",
        "lang":     "korean",
    },
    {
        "file":     ROOT / "data" / "ground_truth_viet_family.json",
        "topic_id": "viet_family_law",
        "lang":     "vietnamese",
    },
]

OUTPUT_DIR = ROOT / "results"
OUTPUT_DIR.mkdir(exist_ok=True)


# ── Helpers ────────────────────────────────────────────────────────────────

def load_questions(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'//[^\n]*', '', text)
    return json.loads(text)


def article_hit_rate(retrieved: list[str], expected: list[str]) -> float:
    if not expected:
        return 1.0
    hits = sum(1 for a in expected if a in retrieved)
    return hits / len(expected)


def run_legal_db(question: str, topic_id: str) -> dict:
    t0 = time.time()
    context, qtype = legal_db_engine.retrieve_context(question, DB_PATH, topic_id)
    retrieval_ms = (time.time() - t0) * 1000
    retrieved_arts = legal_db_engine._extract_article_nums(context)
    return {
        "retrieved_articles": retrieved_arts,
        "retrieval_ms":       round(retrieval_ms, 1),
        "context_len":        len(context),
        "qtype":              qtype,
        "used_fallback":      False,
    }


def run_rag(question: str, topic_id: str) -> dict:
    try:
        import rag_engine
        vector_dir  = str(ROOT / "vector_db" / topic_id)
        vectorstore = rag_engine.load_vectorstore(vector_dir)
        if vectorstore is None:
            return {"retrieved_articles": [], "retrieval_ms": 0,
                    "error": f"no_vectorstore at {vector_dir}"}

        t0   = time.time()
        docs = vectorstore.similarity_search(question, k=8)

        reranker = rag_engine.get_reranker()
        if reranker:
            pairs  = [(question, d.page_content) for d in docs]
            scores = reranker.predict(pairs)
            ranked = sorted(zip(scores, docs), reverse=True)
            docs   = [d for _, d in ranked[:5]]

        retrieval_ms = (time.time() - t0) * 1000

        retrieved_arts = []
        for d in docs:
            art = d.metadata.get("article_num")
            if art:
                retrieved_arts.append(str(art))
            else:
                retrieved_arts.extend(legal_db_engine._extract_article_nums(d.page_content))
        retrieved_arts = list(dict.fromkeys(retrieved_arts))

        return {
            "retrieved_articles": retrieved_arts,
            "retrieval_ms":       round(retrieval_ms, 1),
            "context_len":        sum(len(d.page_content) for d in docs),
        }
    except Exception as e:
        return {"retrieved_articles": [], "retrieval_ms": 0, "error": str(e)}


def run_union_hybrid(ldb_result: dict, rag_result: dict) -> dict:
    """
    Union Hybrid: merge LDB_articles ∪ RAG_articles (recall upper bound).
    Latency = LDB + RAG (both engines must run).
    """
    ldb_arts = ldb_result["retrieved_articles"]
    rag_arts = rag_result.get("retrieved_articles", [])
    merged   = list(dict.fromkeys(ldb_arts + rag_arts))  # LDB-first, deduped
    return {
        "retrieved_articles": merged,
        "retrieval_ms":       ldb_result["retrieval_ms"] + rag_result.get("retrieval_ms", 0),
    }


def run_hybrid(question: str, topic_id: str) -> dict:
    """
    Hybrid: LDB FTS first. If empty → RAG fallback (multilingual embedding).
    Mirrors the logic in legal_db_engine._rag_fallback().
    """
    t0 = time.time()

    # Step 1: LDB FTS
    context, qtype = legal_db_engine.retrieve_context(question, DB_PATH, topic_id)
    used_fallback  = False

    # Step 2: RAG fallback if FTS returned nothing
    if not context.strip():
        context       = legal_db_engine._rag_fallback(question, DB_PATH, topic_id)
        used_fallback = bool(context.strip())

    retrieval_ms   = (time.time() - t0) * 1000
    retrieved_arts = legal_db_engine._extract_article_nums(context)

    # Also pull article_num from RAG chunk metadata when available
    if used_fallback and not retrieved_arts:
        try:
            import rag_engine
            vector_dir  = str(ROOT / "vector_db" / topic_id)
            vs = rag_engine.load_vectorstore(vector_dir)
            if vs:
                docs = vs.similarity_search(question, k=5)
                for d in docs:
                    art = d.metadata.get("article_num")
                    if art:
                        retrieved_arts.append(str(art))
                retrieved_arts = list(dict.fromkeys(retrieved_arts))
        except Exception:
            pass

    return {
        "retrieved_articles": retrieved_arts,
        "retrieval_ms":       round(retrieval_ms, 1),
        "context_len":        len(context),
        "qtype":              qtype,
        "used_fallback":      used_fallback,
    }


# ── Main ────────────────────────────────────────────────────────────────────

def run_benchmark():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_csv   = OUTPUT_DIR / f"benchmark_{timestamp}.csv"

    fieldnames = [
        "dataset", "id", "type", "question",
        "expected_articles",
        # Legal DB
        "ldb_retrieved", "ldb_hit_rate", "ldb_retrieval_ms", "ldb_qtype",
        # RAG
        "rag_retrieved", "rag_hit_rate", "rag_retrieval_ms",
        # Hybrid (FTS-first, RAG fallback)
        "hyb_retrieved", "hyb_hit_rate", "hyb_retrieval_ms", "hyb_used_fallback",
        # Union Hybrid (LDB ∪ RAG)
        "uni_retrieved", "uni_hit_rate", "uni_retrieval_ms",
        # Winner
        "winner",
    ]

    all_rows = []

    for ds in DATASETS:
        if not ds["file"].exists():
            print(f"[SKIP] {ds['file']} not found")
            continue

        questions = load_questions(ds["file"])
        print(f"\n{'='*65}")
        print(f"Dataset: {ds['file'].name} ({len(questions)} questions)")
        print(f"Topic:   {ds['topic_id']}")
        print(f"{'='*65}")

        for q in questions:
            qid      = q["id"]
            qtext    = q["question"]
            expected = q["expected_articles"]
            qtype    = q["type"]

            ldb = run_legal_db(qtext, ds["topic_id"])
            rag = run_rag(qtext, ds["topic_id"])
            hyb = run_hybrid(qtext, ds["topic_id"])
            uni = run_union_hybrid(ldb, rag)

            ldb_hit = article_hit_rate(ldb["retrieved_articles"], expected)
            rag_hit = article_hit_rate(rag.get("retrieved_articles", []), expected)
            hyb_hit = article_hit_rate(hyb["retrieved_articles"], expected)
            uni_hit = article_hit_rate(uni["retrieved_articles"], expected)

            best = max(ldb_hit, rag_hit, hyb_hit, uni_hit)
            tied = []
            if ldb_hit == best: tied.append("ldb")
            if rag_hit == best: tied.append("rag")
            if hyb_hit == best: tied.append("hyb")
            if uni_hit == best: tied.append("uni")
            winner = tied[0] if len(tied) == 1 else "+".join(tied)

            row = {
                "dataset":            ds["file"].name,
                "id":                 qid,
                "type":               qtype,
                "question":           qtext[:80],
                "expected_articles":  ",".join(expected),
                "ldb_retrieved":      ",".join(ldb["retrieved_articles"]),
                "ldb_hit_rate":       round(ldb_hit, 3),
                "ldb_retrieval_ms":   ldb["retrieval_ms"],
                "ldb_qtype":          ldb.get("qtype", ""),
                "rag_retrieved":      ",".join(rag.get("retrieved_articles", [])),
                "rag_hit_rate":       round(rag_hit, 3),
                "rag_retrieval_ms":   rag.get("retrieval_ms", 0),
                "hyb_retrieved":      ",".join(hyb["retrieved_articles"]),
                "hyb_hit_rate":       round(hyb_hit, 3),
                "hyb_retrieval_ms":   hyb["retrieval_ms"],
                "hyb_used_fallback":  hyb["used_fallback"],
                "uni_retrieved":      ",".join(uni["retrieved_articles"]),
                "uni_hit_rate":       round(uni_hit, 3),
                "uni_retrieval_ms":   uni["retrieval_ms"],
                "winner":             winner,
            }
            all_rows.append(row)

            icon = "OK" if ldb_hit == 1.0 else ("~" if ldb_hit > 0 else "MISS")
            fb   = "F" if hyb["used_fallback"] else " "
            print(f"[{qid}] {icon:4} LDB={ldb_hit:.2f} RAG={rag_hit:.2f} HYB={hyb_hit:.2f}[{fb}] UNI={uni_hit:.2f} ({winner}) | {qtext[:40]}")

    # Write CSV
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"\n{'='*65}")
    print(f"Results saved: {out_csv}")

    # Summary by type
    print("\n── Summary by question type ──")
    from collections import defaultdict
    by_type = defaultdict(lambda: {"ldb": [], "rag": [], "hyb": [], "uni": []})
    for r in all_rows:
        by_type[r["type"]]["ldb"].append(r["ldb_hit_rate"])
        by_type[r["type"]]["rag"].append(r["rag_hit_rate"])
        by_type[r["type"]]["hyb"].append(r["hyb_hit_rate"])
        by_type[r["type"]]["uni"].append(r["uni_hit_rate"])

    print(f"{'Type':<12} {'N':>4} {'LDB':>7} {'RAG':>7} {'HYB':>7} {'UNI':>7}  Winner")
    print("-" * 65)
    for qtype, scores in sorted(by_type.items()):
        n       = len(scores["ldb"])
        ldb_avg = sum(scores["ldb"]) / n
        rag_avg = sum(scores["rag"]) / n
        hyb_avg = sum(scores["hyb"]) / n
        uni_avg = sum(scores["uni"]) / n
        best    = max(ldb_avg, rag_avg, hyb_avg, uni_avg)
        w_parts = []
        if ldb_avg == best: w_parts.append("LDB")
        if rag_avg == best: w_parts.append("RAG")
        if hyb_avg == best: w_parts.append("HYB")
        if uni_avg == best: w_parts.append("UNI")
        w = "+".join(w_parts)
        print(f"{qtype:<12} {n:>4} {ldb_avg:>7.3f} {rag_avg:>7.3f} {hyb_avg:>7.3f} {uni_avg:>7.3f}  {w}")

    overall_ldb = sum(r["ldb_hit_rate"] for r in all_rows) / len(all_rows)
    overall_rag = sum(r["rag_hit_rate"] for r in all_rows) / len(all_rows)
    overall_hyb = sum(r["hyb_hit_rate"] for r in all_rows) / len(all_rows)
    overall_uni = sum(r["uni_hit_rate"] for r in all_rows) / len(all_rows)
    print("-" * 65)
    print(f"{'OVERALL':<12} {len(all_rows):>4} {overall_ldb:>7.3f} {overall_rag:>7.3f} {overall_hyb:>7.3f} {overall_uni:>7.3f}")

    # Fallback usage stats
    fallback_used   = sum(1 for r in all_rows if r["hyb_used_fallback"])
    fallback_helped = sum(1 for r in all_rows
                          if r["hyb_used_fallback"] and r["hyb_hit_rate"] > r["ldb_hit_rate"])
    uni_beats_both  = sum(1 for r in all_rows
                          if r["uni_hit_rate"] > r["ldb_hit_rate"] and r["uni_hit_rate"] > r["rag_hit_rate"])
    uni_beats_ldb   = sum(1 for r in all_rows if r["uni_hit_rate"] > r["ldb_hit_rate"])
    uni_beats_rag   = sum(1 for r in all_rows if r["uni_hit_rate"] > r["rag_hit_rate"])

    print(f"\n── Hybrid fallback stats ──")
    print(f"  Fallback triggered: {fallback_used}/{len(all_rows)} queries ({100*fallback_used/len(all_rows):.0f}%)")
    if fallback_used:
        print(f"  Fallback helped:    {fallback_helped}/{fallback_used} times ({100*fallback_helped/fallback_used:.0f}% of triggers)")
    else:
        print("  No fallbacks triggered")

    print(f"\n── Union Hybrid stats ──")
    print(f"  UNI > LDB:          {uni_beats_ldb}/{len(all_rows)} queries ({100*uni_beats_ldb/len(all_rows):.0f}%)")
    print(f"  UNI > RAG:          {uni_beats_rag}/{len(all_rows)} queries ({100*uni_beats_rag/len(all_rows):.0f}%)")
    print(f"  UNI > both:         {uni_beats_both}/{len(all_rows)} queries ({100*uni_beats_both/len(all_rows):.0f}%)")

    return out_csv


if __name__ == "__main__":
    run_benchmark()
