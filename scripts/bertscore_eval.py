"""
BERTScore evaluation for answer quality.
Uses Gemini to generate answers for a sample of 30 questions,
then computes BERTScore against article content as reference.

Metric: BERTScore F1 (multilingual-e5-base) — measures semantic alignment
between LLM-generated answer and the ground-truth article text.

Output: results/bertscore_results.csv
"""
import sys, io, os, re, json, csv, time, sqlite3, math
from pathlib import Path
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / "src" / ".env")

DB_PATH = str(ROOT / "data" / "legal.db")
SAMPLE_SIZE = 10  # number of questions to evaluate (keep fast)

# ── Load ground truth ─────────────────────────────────────────────────────────

DATASETS = [
    {"file": ROOT / "data" / "ground_truth_korean_family.json", "topic_id": "korean_family_law"},
    {"file": ROOT / "data" / "ground_truth_viet_family.json",   "topic_id": "viet_family_law"},
]

def load_json(path):
    text = re.sub(r'//[^\n]*', '', Path(path).read_text(encoding="utf-8"))
    return json.loads(text)

all_qs = []
for ds in DATASETS:
    qs = load_json(ds["file"])
    for q in qs: q["topic_id"] = ds["topic_id"]
    all_qs.extend(qs)

# Sample: 15 KO + 15 VI, balanced by type
import random
random.seed(42)
ko_qs = [q for q in all_qs if q["id"].startswith("k")]
vi_qs = [q for q in all_qs if q["id"].startswith("v")]
sample = random.sample(ko_qs, 5) + random.sample(vi_qs, 5)
sample.sort(key=lambda q: q["id"])
print(f"Loaded {len(all_qs)} questions, evaluating sample of {len(sample)}")

# ── Get article text from DB ──────────────────────────────────────────────────

def get_article_text(article_nums, topic_id):
    conn = sqlite3.connect(DB_PATH)
    texts = []
    for num in article_nums:
        rows = conn.execute(
            "SELECT content FROM articles WHERE topic_id=? AND article_num=? LIMIT 1",
            (topic_id, str(num))
        ).fetchall()
        if rows:
            texts.append(rows[0][0])
    conn.close()
    return "\n\n".join(texts) if texts else ""

# ── Gemini LLM answer generation ─────────────────────────────────────────────

from google import genai as genai_new

GEMINI_KEY  = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
if "3.6" in GEMINI_MODEL:   # gemini-3.6-flash is not a real model name
    GEMINI_MODEL = "gemini-2.0-flash"
_gclient = genai_new.Client(api_key=GEMINI_KEY)

def _gemini(prompt: str) -> str:
    resp = _gclient.models.generate_content(model=GEMINI_MODEL, contents=prompt)
    return resp.text.strip()

import legal_db_engine

def generate_ldb_answer(question, topic_id):
    t0 = time.time()
    try:
        context, _ = legal_db_engine.retrieve_context(question, DB_PATH, topic_id)
        if not context.strip():
            return "No context retrieved.", (time.time()-t0)*1000
        prompt = (
            f"You are a legal assistant. Answer the following question based ONLY on the provided legal text.\n\n"
            f"Legal text:\n{context[:3000]}\n\n"
            f"Question: {question}\n\n"
            f"Answer concisely in the same language as the question:"
        )
        return _gemini(prompt), (time.time()-t0)*1000
    except Exception as e:
        return f"ERROR: {e}", (time.time()-t0)*1000

def generate_rag_answer(question, topic_id):
    t0 = time.time()
    try:
        vs = _vs_cache.get(topic_id)
        if vs is None:
            from langchain_chroma import Chroma
            vs = Chroma(persist_directory=str(ROOT / "vector_db" / topic_id),
                        embedding_function=get_embeddings())
            _vs_cache[topic_id] = vs
        docs = vs.similarity_search(question, k=8)
        rr = get_reranker()
        pairs = [(question, d.page_content) for d in docs]
        scs = rr.predict(pairs)
        docs = [d for _, d in sorted(zip(scs, docs), key=lambda x: x[0], reverse=True)[:5]]
        context = "\n\n".join(d.page_content for d in docs)
        prompt = (
            f"You are a legal assistant. Answer the following question based ONLY on the provided legal text.\n\n"
            f"Legal text:\n{context[:3000]}\n\n"
            f"Question: {question}\n\n"
            f"Answer concisely in the same language as the question:"
        )
        return _gemini(prompt), (time.time()-t0)*1000
    except Exception as e:
        return f"ERROR: {e}", (time.time()-t0)*1000

# ── BERTScore ─────────────────────────────────────────────────────────────────

from bert_score import score as bert_score_fn

def compute_bertscore(hypotheses, references, lang="multilingual"):
    P, R, F1 = bert_score_fn(
        hypotheses, references,
        model_type="bert-base-multilingual-cased",
        lang=lang,
        verbose=False,
        device="cpu",
    )
    return P.tolist(), R.tolist(), F1.tolist()

# ── Main evaluation loop ──────────────────────────────────────────────────────

rows = []
ldb_hyps, rag_hyps, refs = [], [], []

print("\nGenerating answers...")
print("="*60)

_rag_loaded = {}  # cache embeddings/reranker

for i, q in enumerate(sample, 1):
    qid      = q["id"]
    question = q["question"]
    topic_id = q["topic_id"]
    expected = q.get("expected_articles", [])

    ref_text = get_article_text(expected, topic_id)
    if not ref_text:
        print(f"  [{i:02d}/{len(sample)}] {qid} SKIP (no article text)")
        continue

    print(f"  [{i:02d}/{len(sample)}] {qid} | {question[:50]}...")
    ldb_ans, ldb_ms = generate_ldb_answer(question, topic_id)
    rag_ans, rag_ms = generate_rag_answer(question, topic_id)

    ldb_hyps.append(ldb_ans)
    rag_hyps.append(rag_ans)
    refs.append(ref_text[:1000])  # cap reference length

    rows.append({
        "id": qid, "type": q["type"], "topic_id": topic_id,
        "question": question,
        "ldb_answer": ldb_ans[:300],
        "rag_answer": rag_ans[:300],
        "reference": ref_text[:300],
        "ldb_ms": round(ldb_ms, 1),
        "rag_ms": round(rag_ms, 1),
    })
    time.sleep(1.0)  # rate limit

print(f"\nComputing BERTScore for {len(rows)} questions...")
ldb_P, ldb_R, ldb_F1 = compute_bertscore(ldb_hyps, refs)
rag_P, rag_R, rag_F1 = compute_bertscore(rag_hyps, refs)

for j, row in enumerate(rows):
    row["ldb_bs_p"]  = round(ldb_P[j], 4)
    row["ldb_bs_r"]  = round(ldb_R[j], 4)
    row["ldb_bs_f1"] = round(ldb_F1[j], 4)
    row["rag_bs_p"]  = round(rag_P[j], 4)
    row["rag_bs_r"]  = round(rag_R[j], 4)
    row["rag_bs_f1"] = round(rag_F1[j], 4)
    row["winner_bs"] = "ldb" if ldb_F1[j] > rag_F1[j] else ("rag" if rag_F1[j] > ldb_F1[j] else "tie")

# ── Save ──────────────────────────────────────────────────────────────────────

OUT = ROOT / "results" / f"bertscore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
fieldnames = ["id","type","topic_id","question","ldb_answer","rag_answer","reference",
              "ldb_ms","rag_ms","ldb_bs_p","ldb_bs_r","ldb_bs_f1",
              "rag_bs_p","rag_bs_r","rag_bs_f1","winner_bs"]
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(rows)

# ── Summary ───────────────────────────────────────────────────────────────────

def mean(v): return sum(v)/len(v) if v else 0
def ci95(v):
    m = mean(v); std = math.sqrt(sum((x-m)**2 for x in v)/len(v))
    return 1.96*std/math.sqrt(len(v)) if len(v)>1 else 0

lf1 = [r["ldb_bs_f1"] for r in rows]
rf1 = [r["rag_bs_f1"] for r in rows]

print(f"\n{'='*55}")
print(f"BERTScore F1 Results (n={len(rows)}, bert-base-multilingual-cased)")
print(f"{'='*55}")
print(f"  Legal DB:        {mean(lf1):.4f} ± {ci95(lf1):.4f}")
print(f"  Traditional RAG: {mean(rf1):.4f} ± {ci95(rf1):.4f}")
print(f"  LDB wins: {sum(1 for r in rows if r['winner_bs']=='ldb')}/{len(rows)}")
print(f"  RAG wins: {sum(1 for r in rows if r['winner_bs']=='rag')}/{len(rows)}")
print(f"  Ties:     {sum(1 for r in rows if r['winner_bs']=='tie')}/{len(rows)}")

from collections import defaultdict
print(f"\n  By type:")
by_type = defaultdict(list)
for r in rows: by_type[r["type"]].append(r)
for t in ["simple","crossref","multihop","semantic"]:
    rs = by_type.get(t, [])
    if not rs: continue
    lv = [r["ldb_bs_f1"] for r in rs]
    rv = [r["rag_bs_f1"] for r in rs]
    print(f"    {t:<12} n={len(rs):>2}  LDB={mean(lv):.4f}  RAG={mean(rv):.4f}")

print(f"\nSaved: {OUT}")
