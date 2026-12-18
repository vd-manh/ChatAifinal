# -*- coding: utf-8 -*-
"""
Answer Quality Evaluation — LLM-as-Judge
So sánh LDB vs RAG về chất lượng câu trả lời cuối cùng (không chỉ retrieval).

Dimensions:
  relevance      (1-5) — Câu trả lời có đúng trọng tâm câu hỏi không?
  article_acc    (1-5) — Số điều được trích dẫn có chính xác không?
  completeness   (1-5) — Có đề cập đủ các điểm cần thiết không?
  faithfulness   (1-5) — Không bịa thông tin ngoài điều luật (5=hoàn toàn faithful)

Cách chạy:
  python scripts/answer_quality_eval.py
  python scripts/answer_quality_eval.py --dry-run   (chỉ retrieve, không generate/judge)
"""

import sys, io, os, json, time, re, argparse, sqlite3
from pathlib import Path
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv
load_dotenv(ROOT / "src" / ".env")

import legal_db_engine

DB_PATH    = str(ROOT / "data" / "legal.db")
OUTPUT_DIR = ROOT / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── Chọn 20 câu đại diện ──────────────────────────────────────────────────────
# 10 Korean: mix simple + crossref + semantic
KOREAN_IDS = [
    "k001",   # simple  — 제807조 혼인 연령
    "k003",   # simple  — 제810조 중혼 금지
    "k005",   # simple  — 제834조 협의이혼
    "k010",   # simple  — 제840조 재판상 이혼 사유
    "k020",   # crossref
    "k025",   # crossref
    "k040",   # semantic
    "k045",   # semantic
    "k050",   # complex/multihop
    "k055",   # complex/multihop
]
# 10 Vietnamese: mix
VIET_IDS = [
    "v001",   # simple
    "v003",   # simple
    "v005",   # simple
    "v010",   # simple
    "v020",   # crossref
    "v025",   # crossref
    "v030",   # semantic
    "v035",   # semantic
    "v040",   # multihop
    "v045",   # multihop
]

DATASETS = [
    {"file": ROOT/"data"/"ground_truth_korean_family.json",
     "topic_id": "korean_family_law", "ids": KOREAN_IDS},
    {"file": ROOT/"data"/"ground_truth_viet_family.json",
     "topic_id": "viet_family_law",   "ids": VIET_IDS},
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def load_gt(path: Path) -> list[dict]:
    text = re.sub(r'//[^\n]*', '', path.read_text(encoding="utf-8"))
    return json.loads(text)


def get_ref_content(db_path: str, topic_id: str, article_nums: list[str]) -> str:
    """Lấy nội dung ground-truth articles từ DB."""
    if not article_nums:
        return ""
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    ph = ",".join("?" * len(article_nums))
    rows = con.execute(
        f"SELECT article_num, content FROM articles "
        f"WHERE topic_id=? AND article_num IN ({ph}) "
        f"ORDER BY CAST(article_num AS INTEGER)",
        [topic_id, *article_nums]
    ).fetchall()
    con.close()
    parts = [f"[Điều {r['article_num']}]\n{r['content'][:800]}" for r in rows]
    return "\n\n".join(parts)


def call_llm(prompt: str, max_tokens: int = 512) -> str:
    """LLM call với retry — dùng Groq với model từ env."""
    from openai import OpenAI, RateLimitError
    client = OpenAI(api_key=os.getenv("GROQ_API_KEY",""),
                    base_url="https://api.groq.com/openai/v1")
    model = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

    for attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.0,
            )
            return resp.choices[0].message.content.strip()
        except RateLimitError:
            wait = 20 * (attempt + 1)
            print(f"    [rate limit] waiting {wait}s...", flush=True)
            time.sleep(wait)
        except Exception as e:
            print(f"    [LLM error] {e}", flush=True)
            time.sleep(5)
    return "[LLM unavailable]"


def judge_answer(question: str, answer: str, ref_content: str, lang: str) -> dict:
    """
    LLM judge: score answer on 4 dimensions.
    Returns dict with scores 1-5 and brief rationale.
    """
    if lang == "korean":
        judge_prompt = f"""당신은 법률 Q&A 시스템 평가 전문가입니다.
아래 질문과 답변, 그리고 참고 조문을 보고 답변을 4가지 기준으로 평가하세요.

[질문]
{question}

[참고 조문 (정답 기준)]
{ref_content[:1200]}

[평가할 답변]
{answer[:1200]}

다음 JSON 형식으로만 응답하세요 (다른 텍스트 없이):
{{
  "relevance": <1-5>,
  "article_acc": <1-5>,
  "completeness": <1-5>,
  "faithfulness": <1-5>,
  "comment": "<한 줄 설명>"
}}

평가 기준:
- relevance(관련성): 답변이 질문의 핵심을 다루는가 (5=완벽히 관련, 1=무관)
- article_acc(조문 정확성): 인용된 조문 번호가 정확한가 (5=모두 정확, 1=틀린 조문)
- completeness(완성도): 질문의 모든 측면을 다루는가 (5=완전, 1=매우 불완전)
- faithfulness(충실성): 조문에 없는 내용을 추가하지 않는가 (5=완전히 충실, 1=심한 환각)"""
    else:
        judge_prompt = f"""Bạn là chuyên gia đánh giá hệ thống Q&A pháp luật.
Hãy đánh giá câu trả lời bên dưới theo 4 tiêu chí.

[Câu hỏi]
{question}

[Điều khoản tham chiếu (đáp án chuẩn)]
{ref_content[:1200]}

[Câu trả lời cần đánh giá]
{answer[:1200]}

Chỉ trả lời theo định dạng JSON sau (không có text khác):
{{
  "relevance": <1-5>,
  "article_acc": <1-5>,
  "completeness": <1-5>,
  "faithfulness": <1-5>,
  "comment": "<giải thích ngắn>"
}}

Tiêu chí:
- relevance(liên quan): câu trả lời có đúng trọng tâm câu hỏi không (5=hoàn toàn, 1=không liên quan)
- article_acc(chính xác điều luật): số điều được trích dẫn có đúng không (5=tất cả đúng, 1=sai điều)
- completeness(đầy đủ): có đề cập đủ các khía cạnh câu hỏi không (5=đầy đủ, 1=thiếu nhiều)
- faithfulness(trung thực): không thêm thông tin ngoài điều khoản (5=hoàn toàn trung thực, 1=bịa nhiều)"""

    raw = call_llm(judge_prompt, max_tokens=256)

    # Parse JSON
    try:
        m = re.search(r'\{[^{}]+\}', raw, re.DOTALL)
        if m:
            return json.loads(m.group())
    except Exception:
        pass
    return {"relevance": 0, "article_acc": 0, "completeness": 0, "faithfulness": 0,
            "comment": f"parse_error: {raw[:100]}"}


def generate_rag_answer(question: str, topic_id: str) -> tuple[str, list[str]]:
    """Generate answer using RAG context + LLM."""
    try:
        import rag_engine
        vector_dir  = str(ROOT / "vector_db" / topic_id)
        vectorstore = rag_engine.load_vectorstore(vector_dir)
        if vectorstore is None:
            return "[RAG vectorstore not found]", []

        docs = vectorstore.similarity_search(question, k=8)
        reranker = rag_engine.get_reranker()
        if reranker:
            pairs  = [(question, d.page_content) for d in docs]
            scores = reranker.predict(pairs)
            ranked = sorted(zip(scores, docs), reverse=True)
            docs   = [d for _, d in ranked[:5]]

        # Build context
        parts, arts = [], []
        for d in docs:
            art = d.metadata.get("article_num", "")
            if art:
                parts.append(f"[Article {art}]\n{d.page_content}")
                arts.append(str(art))
            else:
                parts.append(d.page_content)
                arts.extend(legal_db_engine._extract_article_nums(d.page_content))
        context = "\n\n".join(parts)

        # Detect lang and use same prompt template as LDB
        lang           = legal_db_engine._detect_lang(question)
        prompt_template = legal_db_engine._ANSWER_PROMPTS.get(lang,
                           legal_db_engine._ANSWER_PROMPTS["english"])
        prompt = prompt_template.format(context=context, question=question)
        answer = call_llm(prompt, max_tokens=800)
        return answer, list(dict.fromkeys(arts))

    except Exception as e:
        return f"[RAG error: {e}]", []


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="只 retrieve, không generate/judge (test connectivity)")
    parser.add_argument("--max", type=int, default=20,
                        help="Max questions per dataset (default 20 total)")
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_json  = OUTPUT_DIR / f"answer_quality_{timestamp}.json"

    all_results = []
    q_count = 0

    for ds in DATASETS:
        if not ds["file"].exists():
            print(f"[SKIP] {ds['file']} not found")
            continue

        all_qs  = load_gt(ds["file"])
        # Try to pick selected IDs first; fallback to first N if not found
        id_set  = set(ds["ids"])
        picked  = [q for q in all_qs if q["id"] in id_set]
        # Fill up to 10 with any remaining questions if not enough picked
        if len(picked) < 10:
            remaining = [q for q in all_qs if q["id"] not in id_set]
            # Sort by type to get diversity
            by_type = {}
            for q in remaining:
                by_type.setdefault(q.get("type","?"), []).append(q)
            for t in ["simple","crossref","semantic","complex_multihop"]:
                for q in by_type.get(t, []):
                    if len(picked) >= 10: break
                    picked.append(q)
        picked = picked[:10]

        print(f"\n{'='*60}")
        print(f"Dataset: {ds['topic_id']} ({len(picked)} questions)")
        print(f"{'='*60}")

        for i, q in enumerate(picked):
            qid      = q["id"]
            question = q["question"]
            expected = q.get("expected_articles", [])
            qtype    = q.get("type", "?")
            lang     = "korean" if "korean" in ds["topic_id"] else "vietnamese"

            print(f"\n[{i+1}/{len(picked)}] {qid} ({qtype})")
            print(f"  Q: {question[:80]}")

            # 1. LDB retrieve (always — no LLM)
            t0 = time.time()
            ctx_ldb, _ = legal_db_engine.retrieve_context(question, DB_PATH, ds["topic_id"])
            ldb_ms_retrieve = round((time.time()-t0)*1000, 1)
            ldb_arts = legal_db_engine._extract_article_nums(ctx_ldb)
            print(f"  LDB retrieve ({ldb_ms_retrieve}ms): {ldb_arts[:5]}")

            if args.dry_run:
                all_results.append({"id": qid, "dry_run": True,
                                    "ldb_arts": ldb_arts, "expected": expected})
                q_count += 1
                continue

            # 1b. LDB generate answer
            t0 = time.time()
            ldb_answer, ldb_cits = legal_db_engine.answer_query(
                question, DB_PATH, ds["topic_id"])
            ldb_ms = round((time.time()-t0)*1000 + ldb_ms_retrieve, 1)
            if ldb_cits:
                ldb_arts = [c.get("article_num","") for c in ldb_cits if c.get("article_num")]
            if not ldb_arts:
                ldb_arts = legal_db_engine._extract_article_nums(ldb_answer)
            print(f"  LDB answer ({ldb_ms}ms): {ldb_arts[:5]}")
            time.sleep(1)  # rate limit buffer

            # 2. RAG answer
            t0 = time.time()
            rag_answer, rag_arts = generate_rag_answer(question, ds["topic_id"])
            rag_ms = round((time.time()-t0)*1000, 1)
            print(f"  RAG ({rag_ms}ms): {rag_arts[:5]}")

            time.sleep(1)

            # 3. Reference content (ground truth)
            ref_content = get_ref_content(DB_PATH, ds["topic_id"], expected)

            # 4. Judge LDB
            print(f"  Judging LDB...", end=" ", flush=True)
            ldb_scores = judge_answer(question, ldb_answer, ref_content, lang)
            ldb_avg = round(sum(v for k,v in ldb_scores.items()
                               if k != "comment" and isinstance(v, (int,float))) / 4, 2)
            print(f"avg={ldb_avg:.2f} | {ldb_scores.get('comment','')[:50]}")
            time.sleep(1)

            # 5. Judge RAG
            print(f"  Judging RAG...", end=" ", flush=True)
            rag_scores = judge_answer(question, rag_answer, ref_content, lang)
            rag_avg = round(sum(v for k,v in rag_scores.items()
                               if k != "comment" and isinstance(v, (int,float))) / 4, 2)
            print(f"avg={rag_avg:.2f} | {rag_scores.get('comment','')[:50]}")
            time.sleep(1)

            winner = "LDB" if ldb_avg > rag_avg else ("RAG" if rag_avg > ldb_avg else "tie")

            all_results.append({
                "id":          qid,
                "type":        qtype,
                "lang":        lang,
                "question":    question,
                "expected":    expected,
                # LDB
                "ldb_articles":  ldb_arts,
                "ldb_answer":    ldb_answer[:600],
                "ldb_ms":        ldb_ms,
                "ldb_relevance":    ldb_scores.get("relevance", 0),
                "ldb_article_acc":  ldb_scores.get("article_acc", 0),
                "ldb_completeness": ldb_scores.get("completeness", 0),
                "ldb_faithfulness": ldb_scores.get("faithfulness", 0),
                "ldb_avg":          ldb_avg,
                "ldb_comment":      ldb_scores.get("comment",""),
                # RAG
                "rag_articles":  rag_arts,
                "rag_answer":    rag_answer[:600],
                "rag_ms":        rag_ms,
                "rag_relevance":    rag_scores.get("relevance", 0),
                "rag_article_acc":  rag_scores.get("article_acc", 0),
                "rag_completeness": rag_scores.get("completeness", 0),
                "rag_faithfulness": rag_scores.get("faithfulness", 0),
                "rag_avg":          rag_avg,
                "rag_comment":      rag_scores.get("comment",""),
                # Winner
                "winner": winner,
            })
            q_count += 1

    # Save raw results
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\nSaved {q_count} results → {out_json}")

    if args.dry_run:
        print("Dry-run complete — no LLM calls made.")
        return

    # ── Summary table ─────────────────────────────────────────────────
    valid = [r for r in all_results if "ldb_avg" in r]
    if not valid:
        print("No valid results to summarize.")
        return

    print("\n" + "="*70)
    print("ANSWER QUALITY SUMMARY (LLM-as-Judge)")
    print("="*70)

    dims = ["relevance","article_acc","completeness","faithfulness"]

    def avg(lst): return round(sum(lst)/len(lst), 3) if lst else 0

    # By dimension
    print(f"\n{'Dimension':<20} {'LDB':>8} {'RAG':>8} {'Δ(LDB-RAG)':>12}")
    print("-"*52)
    for d in dims:
        ldb_vals = [r[f"ldb_{d}"] for r in valid if isinstance(r.get(f"ldb_{d}"), (int,float))]
        rag_vals = [r[f"rag_{d}"] for r in valid if isinstance(r.get(f"rag_{d}"), (int,float))]
        lv, rv = avg(ldb_vals), avg(rag_vals)
        delta = lv - rv
        flag = "↑" if delta > 0.1 else ("↓" if delta < -0.1 else "≈")
        print(f"  {d:<18} {lv:>8.3f} {rv:>8.3f}  {flag}{delta:>+8.3f}")

    ldb_avgs = [r["ldb_avg"] for r in valid]
    rag_avgs = [r["rag_avg"] for r in valid]
    print("-"*52)
    print(f"  {'Overall avg':<18} {avg(ldb_avgs):>8.3f} {avg(rag_avgs):>8.3f}  "
          f"{'↑' if avg(ldb_avgs)>avg(rag_avgs) else '↓'}{avg(ldb_avgs)-avg(rag_avgs):>+8.3f}")

    # By language
    print(f"\n{'Lang/Type':<22} {'n':>4} {'LDB':>8} {'RAG':>8}")
    print("-"*46)
    for lng in ["korean","vietnamese"]:
        sub = [r for r in valid if r.get("lang")==lng]
        if sub:
            print(f"  {lng:<20} {len(sub):>4} {avg([r['ldb_avg'] for r in sub]):>8.3f} "
                  f"{avg([r['rag_avg'] for r in sub]):>8.3f}")
    for tp in ["simple","crossref","semantic","complex_multihop"]:
        sub = [r for r in valid if r.get("type")==tp]
        if sub:
            print(f"  {tp:<20} {len(sub):>4} {avg([r['ldb_avg'] for r in sub]):>8.3f} "
                  f"{avg([r['rag_avg'] for r in sub]):>8.3f}")

    # Winner count
    winners = [r["winner"] for r in valid]
    n_ldb = winners.count("LDB")
    n_rag = winners.count("RAG")
    n_tie = winners.count("tie")
    print(f"\nWinner count: LDB={n_ldb}, RAG={n_rag}, Tie={n_tie} (n={len(valid)})")
    print(f"Results saved → {out_json}")


if __name__ == "__main__":
    main()
