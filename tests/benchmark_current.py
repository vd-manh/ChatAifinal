"""
Baseline Benchmark Script - Traditional RAG (Chroma + Groq)
Run: python tests/benchmark_current.py

Records retrieval time, generation time, confidence, chunk count.
Results saved to logs/benchmark_YYYYMMDD_HHMMSS.json for later comparison
with LightRAG.

Usage:
    # Basic run (uses default test queries)
    python tests/benchmark_current.py

    # Custom query
    python tests/benchmark_current.py --query "광합성이란 무엇인가?"

    # More retrieval iterations for stable timing
    python tests/benchmark_current.py --runs 5
"""

import argparse
import json
import math
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

# ── path setup ────────────────────────────────────────────────
_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(_ROOT / ".env")
load_dotenv(_ROOT / "src" / ".env", override=False)

# ── default test queries (Korean + English + Vietnamese) ──────
DEFAULT_QUERIES = [
    # Simple factual
    "What is the main topic of the uploaded documents?",
    "문서의 주요 주제는 무엇인가?",
    "Tài liệu này nói về chủ đề gì?",

    # Multi-hop (LightRAG advantage point)
    "How do the concepts in the document relate to each other?",
    "문서에서 개념들은 어떻게 서로 연관되어 있는가?",

    # Out-of-scope (should return fallback)
    "What is the weather in Seoul today?",
]


def _detect_language(text: str) -> str:
    if re.search(r'[가-힣]', text):
        return "korean"
    if re.search(r'[àáảãạăắặằẳẵâấậầẩẫèéẻẽẹ]', text):
        return "vietnamese"
    return "english"


def run_single(query: str, vectorstore, llm, reranker) -> dict:
    from rag_engine import _retrieve, _format_context, build_citations

    result: dict = {
        "query": query,
        "language": _detect_language(query),
        "retrieval_time_ms": 0.0,
        "generation_time_ms": 0.0,
        "total_time_ms": 0.0,
        "chunks_retrieved": 0,
        "rerank_top_n": 0,
        "confidence": 0.0,
        "answer_length_chars": 0,
        "fallback": False,
        "error": None,
    }

    try:
        # ── Retrieval + rerank ─────────────────────────────────
        t0 = time.perf_counter()
        scored_docs, confidence = _retrieve(vectorstore, query, reranker)
        retrieval_ms = (time.perf_counter() - t0) * 1000

        result["retrieval_time_ms"] = round(retrieval_ms, 2)
        result["chunks_retrieved"]  = len(scored_docs)
        result["rerank_top_n"]      = min(len(scored_docs), 5)
        result["confidence"]        = round(confidence, 4)

        if not scored_docs or confidence < 0.30:
            result["fallback"] = True
            result["answer_length_chars"] = 0
            result["total_time_ms"] = round(retrieval_ms, 2)
            return result

        context  = _format_context(scored_docs)
        citations = build_citations(scored_docs)

        lang_label = {"korean": "Korean (한국어)", "vietnamese": "Vietnamese (Tiếng Việt)"}.get(
            result["language"], "English"
        )
        prompt = (
            f"Answer in {lang_label} based only on the context below.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n\nAnswer:"
        )

        # ── LLM generation ─────────────────────────────────────
        t1 = time.perf_counter()
        response = llm.invoke(prompt)
        generation_ms = (time.perf_counter() - t1) * 1000

        result["generation_time_ms"]  = round(generation_ms, 2)
        result["total_time_ms"]       = round(retrieval_ms + generation_ms, 2)
        result["answer_length_chars"] = len(response.content)

    except Exception as exc:
        result["error"] = str(exc)

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Traditional RAG")
    parser.add_argument("--query",  default=None, help="Single query override")
    parser.add_argument("--runs",   type=int, default=1, help="Repeat each query N times")
    parser.add_argument("--output", default=None, help="Override output JSON path")
    args = parser.parse_args()

    # ── Imports ───────────────────────────────────────────────
    print("Loading RAG components...")
    try:
        import rag_engine
        vectorstore = rag_engine.load_vectorstore(str(_ROOT / "vector_db" / "studysphere_db"))
        llm         = rag_engine.get_llm()
        reranker    = rag_engine.get_reranker()
    except Exception as exc:
        print(f"ERROR loading RAG engine: {exc}")
        sys.exit(1)

    if vectorstore is None:
        print("ERROR: No vector store found. Upload documents first via the app.")
        sys.exit(1)

    queries = [args.query] if args.query else DEFAULT_QUERIES
    results = []

    print(f"\nRunning benchmark — {len(queries)} queries × {args.runs} run(s)\n")
    print(f"{'Query':<50} {'Ret(ms)':>8} {'Gen(ms)':>8} {'Total(ms)':>10} {'Conf':>6} {'Fallback'}")
    print("─" * 100)

    for query in queries:
        for run in range(args.runs):
            r = run_single(query, vectorstore, llm, reranker)
            results.append({**r, "run": run + 1})

            fallback_tag = "YES" if r["fallback"] else "no"
            error_tag    = f"ERR:{r['error'][:20]}" if r["error"] else ""
            print(
                f"{query[:49]:<50} "
                f"{r['retrieval_time_ms']:>8.1f} "
                f"{r['generation_time_ms']:>8.1f} "
                f"{r['total_time_ms']:>10.1f} "
                f"{r['confidence']:>6.3f} "
                f"{fallback_tag}  {error_tag}"
            )

    # ── Aggregate stats ───────────────────────────────────────
    non_fallback = [r for r in results if not r["fallback"] and not r["error"]]
    summary = {
        "timestamp": datetime.now().isoformat(),
        "engine": "traditional_rag",
        "stack": {
            "vector_db": "Chroma",
            "embed_model": rag_engine.EMBED_MODEL,
            "llm_model": rag_engine.LLM_MODEL,
            "reranker_model": rag_engine.RERANKER_MODEL,
            "chunk_size": rag_engine.CHUNK_SIZE,
            "chunk_overlap": rag_engine.CHUNK_OVERLAP,
            "retrieval_k": rag_engine.RETRIEVAL_K,
            "rerank_top_n": rag_engine.RERANK_TOP_N,
            "confidence_threshold": rag_engine.CONFIDENCE_THRESHOLD,
        },
        "total_queries": len(results),
        "fallback_count": sum(1 for r in results if r["fallback"]),
        "error_count": sum(1 for r in results if r["error"]),
        "avg_retrieval_ms": round(
            sum(r["retrieval_time_ms"] for r in non_fallback) / max(len(non_fallback), 1), 2
        ),
        "avg_generation_ms": round(
            sum(r["generation_time_ms"] for r in non_fallback) / max(len(non_fallback), 1), 2
        ),
        "avg_total_ms": round(
            sum(r["total_time_ms"] for r in non_fallback) / max(len(non_fallback), 1), 2
        ),
        "avg_confidence": round(
            sum(r["confidence"] for r in non_fallback) / max(len(non_fallback), 1), 4
        ),
        "results": results,
    }

    # ── Save ──────────────────────────────────────────────────
    logs_dir = _ROOT / "logs"
    logs_dir.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = Path(args.output) if args.output else logs_dir / f"benchmark_{ts}.json"

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n" + "─" * 100)
    print(f"Benchmark complete ({len(results)} runs)")
    print(f"  Avg retrieval : {summary['avg_retrieval_ms']} ms")
    print(f"  Avg generation: {summary['avg_generation_ms']} ms")
    print(f"  Avg total     : {summary['avg_total_ms']} ms")
    print(f"  Avg confidence: {summary['avg_confidence']}")
    print(f"  Fallbacks     : {summary['fallback_count']}/{len(results)}")
    print(f"\nResults saved → {out_path}")
    print("\nKeep this file as baseline. Compare with LightRAG benchmark later.")


if __name__ == "__main__":
    main()
