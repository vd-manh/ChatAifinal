"""
Top-k sensitivity analysis for RAG retrieval.
Tests k = 3, 5, 8, 10, 15, 20 for the similarity_search step.
No LLM calls needed — retrieval only.

Run: python scripts/topk_sensitivity.py
Output: results/topk_sensitivity.csv
"""
import sys, io, os, json, re, csv, time
from pathlib import Path
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import legal_db_engine

DB_PATH = str(ROOT / "data" / "legal.db")
K_VALUES = [3, 5, 8, 10, 15, 20]
RERANK_TOP = 5   # always rerank to top-5

DATASETS = [
    {"file": ROOT / "data" / "ground_truth_korean_family.json", "topic_id": "korean_family_law"},
    {"file": ROOT / "data" / "ground_truth_viet_family.json",   "topic_id": "viet_family_law"},
]

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

def article_hit_rate(retrieved, expected):
    if not expected: return 1.0
    hits = sum(1 for a in expected if a in retrieved)
    return hits / len(expected)

def run_rag_k(question, topic_id, k):
    try:
        import rag_engine
        vector_dir  = str(ROOT / "vector_db" / topic_id)
        vectorstore = rag_engine.load_vectorstore(vector_dir)
        if vectorstore is None:
            return {"retrieved": [], "ms": 0, "error": "no vectorstore"}

        t0   = time.time()
        docs = vectorstore.similarity_search(question, k=k)

        reranker = rag_engine.get_reranker()
        if reranker and len(docs) > RERANK_TOP:
            pairs  = [(question, d.page_content) for d in docs]
            scores = reranker.predict(pairs)
            ranked = sorted(zip(scores, docs), reverse=True)
            docs   = [d for _, d in ranked[:RERANK_TOP]]

        ms = (time.time() - t0) * 1000

        arts = []
        for d in docs:
            art = d.metadata.get("article_num")
            if art:
                arts.append(str(art))
            else:
                arts.extend(legal_db_engine._extract_article_nums(d.page_content))
        arts = list(dict.fromkeys(arts))
        return {"retrieved": arts, "ms": round(ms, 1)}
    except Exception as e:
        return {"retrieved": [], "ms": 0, "error": str(e)}

# Load all questions
all_questions = []
for ds in DATASETS:
    qs = load_json(ds["file"])
    for q in qs:
        q["topic_id"] = ds["topic_id"]
    all_questions.extend(qs)

print(f"Loaded {len(all_questions)} questions")

OUT = ROOT / "results" / "topk_sensitivity.csv"
fieldnames = ["id", "type", "topic_id"] + [f"k{k}_ahr" for k in K_VALUES] + [f"k{k}_ms" for k in K_VALUES]

results = []
for i, q in enumerate(all_questions):
    row = {"id": q["id"], "type": q["type"], "topic_id": q["topic_id"]}
    expected = [str(a) for a in q["expected_articles"]]

    for k in K_VALUES:
        r = run_rag_k(q["question"], q["topic_id"], k)
        ahr = article_hit_rate(r["retrieved"], expected)
        row[f"k{k}_ahr"] = round(ahr, 4)
        row[f"k{k}_ms"]  = r["ms"]

    results.append(row)
    if (i+1) % 10 == 0:
        print(f"  [{i+1}/{len(all_questions)}] {q['id']}")

# Write CSV
with open(OUT, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

# Summary
print("\n=== Top-k AHR Summary (n=120) ===")
print(f"{'k':>4}  {'AHR':>6}  {'AvgMs':>7}")
for k in K_VALUES:
    ahr_vals = [r[f"k{k}_ahr"] for r in results]
    ms_vals  = [r[f"k{k}_ms"]  for r in results]
    mean_ahr = sum(ahr_vals) / len(ahr_vals)
    mean_ms  = sum(ms_vals) / len(ms_vals)
    print(f"  k={k:2d}  AHR={mean_ahr:.3f}  ms={mean_ms:.0f}")

print(f"\nSaved: {OUT}")
