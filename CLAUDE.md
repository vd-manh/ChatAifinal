# Study Sphere - Legal Q&A Chatbot (KCI Research Project)

## 🎯 PROJECT CONTEXT

**Research Goal:** Xây dựng và đánh giá hệ thống hỏi-đáp văn bản pháp luật đa ngôn ngữ (Korean + Vietnamese) sử dụng hybrid retrieval — so sánh giữa **Legal DB Engine** (rule-based parsing + FTS + graph traversal) và **Traditional RAG** (vector similarity)

**KCI Paper Topic (đã chốt):**
- KR: *"한-베 국제결혼 법률 Q&A를 위한 이중언어 법률 문서 검색 시스템 비교 연구"*
- EN: *"Cross-lingual Legal Q&A for Korean-Vietnamese International Couples: Comparing Rule-based Retrieval and Traditional RAG on Family Law Documents"*

**Corpus (đã chốt):**
- 🇰🇷 Korean: 민법 제4편 친족 — 혼인편 (điều 807–979, ~170 điều, đã có trong DB)
- 🇻🇳 Vietnamese: Luật Hôn nhân và Gia đình 2014 — Luật số 52/2014/QH13 (~133 điều, **chưa import**)

**Current Status:** May 2026 — System Development & Data Collection

**Timeline:** 5-9/2026 (5 months)

---

## 📊 CURRENT SYSTEM (Thực tế đang chạy)

### Stack hiện tại
- **UI:** Streamlit (`app.py`)
- **Engine 1 — Traditional RAG** (`rag_engine.py`)
  - Vector DB: Chroma (local)
  - Embeddings: HuggingFace `paraphrase-multilingual-MiniLM-L12-v2`
  - LLM: Groq `llama-3.3-70b-versatile`
  - Reranker: CrossEncoder `BAAI/bge-reranker-base`
  - Retrieval: Similarity search (k=8) → Rerank (top 5)
- **Engine 2 — Legal DB Engine** (`legal_db_engine.py`) ✅ CORE CONTRIBUTION
  - Parsing: Rule-based regex (0 LLM calls khi ingest)
  - Storage: SQLite FTS5 với unicode61 tokenizer
  - Retrieval: Direct article lookup + cross-reference graph traversal (hop=2) + FTS fallback
  - LLM: Chỉ dùng 1 lần khi generate answer
- **User DB:** SQLite (`database.py`) — conversations, messages, files
- **Data:** `data/legal.db` — 1,655 điều luật Hàn + 54 điều luật Việt Nam
- **YouTube:** `get_yt_video.py` — gợi ý video học liên quan

### Files quan trọng
| File | Vai trò | Trạng thái |
|------|---------|-----------|
| `src/app.py` | Streamlit UI, 2 modes (Traditional RAG / Legal DB) | ✅ Active |
| `src/legal_db_engine.py` | Core: parse → FTS → graph retrieval → LLM answer | ✅ Active |
| `src/rag_engine.py` | Traditional RAG với Chroma | ✅ Active (baseline) |
| `src/database.py` | SQLite user/conversation management | ✅ Unchanged |
| `src/get_yt_video.py` | YouTube API integration | ✅ Unchanged |
| `data/legal.db` | Korean civil law + Vietnamese inheritance law | ✅ Active |
| `data/topics.json` | Topic config (korean_civil_law, viet_civil_law) | ✅ Active |

---

## 📄 RESEARCH DIRECTION (KCI Paper)

### Vấn đề nghiên cứu
Traditional RAG (chunking + vector similarity) có hạn chế khi áp dụng vào văn bản pháp luật:
1. Chunk boundaries cắt đứt điều khoản → mất context
2. Không biết cross-reference giữa các điều (e.g., Điều 620 dẫn chiếu Điều 615)
3. Semantic search không tốt cho truy vấn số điều cụ thể ("Điều 616 là gì?")
4. Ingest cần nhiều API tokens nếu dùng LLM-based parsing

### Đóng góp (Contribution)
Legal DB Engine giải quyết các vấn đề trên bằng:
1. **Rule-based parsing** — regex tìm đúng ranh giới điều khoản, 0 LLM calls khi ingest
2. **Direct article lookup** — extract số điều từ câu hỏi → lookup trực tiếp (chính xác 100%)
3. **Cross-reference graph traversal** — follow liên kết giữa điều khoản (hop=2)
4. **FTS5 fallback** — tìm kiếm từ khóa khi không có số điều rõ ràng
5. **Multilingual** — Korean (Hangul + Hanja) + Vietnamese (unicode61 diacritics)
6. **Language mismatch detection** — tự động cảnh báo khi câu hỏi sai ngôn ngữ với topic

### Comparison Metrics (để viết báo)
```python
metrics = {
    # Retrieval accuracy
    "article_hit_rate": float,       # % trả đúng điều khoản khi biết ground truth
    "cross_ref_recall": float,       # % tìm thấy điều liên quan qua graph traversal

    # Response quality
    "answer_relevance": float,       # human eval / ROUGE / BERTScore
    "hallucination_rate": float,     # % câu trả lời bịa nội dung ngoài điều khoản

    # Efficiency
    "ingest_time_ms": float,         # thời gian index tài liệu mới
    "retrieval_time_ms": float,      # thời gian tìm kiếm
    "llm_tokens_per_query": int,     # token consumption

    # Multilingual
    "korean_accuracy": float,
    "vietnamese_accuracy": float,
}
```

### Ground Truth Dataset (cần chuẩn bị)
- **Format:** `{question, expected_article_nums[], expected_answer}`
- **Korean:** 50–100 câu từ Bộ luật Dân sự Hàn (có thể tạo tự động + review)
- **Vietnamese:** 20–30 câu từ Luật Thừa Kế (Điều 609-662)
- **Types:** Simple (số điều cụ thể), Complex (suy luận đa điều), Cross-ref (điều dẫn chiếu)
- **Không cần IRB** vì chỉ đánh giá hệ thống, không có human subjects

---

## 🚀 ROADMAP (Cập nhật)

### Phase 1: System Complete (May 2026) — ✅ HOÀN THÀNH
- [x] Legal DB Engine với FTS + graph traversal
- [x] Multilingual support (Korean + Vietnamese)
- [x] Language mismatch detection
- [x] Traditional RAG mode giữ lại để so sánh
- [x] Import Vietnamese family law 2014 (128 điều — `viet_family_law`)
- [x] Build ground truth dataset — **86 câu** (52 KO + 34 VI), 4 loại câu
- [x] Viết benchmark script (`scripts/benchmark.py`) — chạy 4 engine song song

### Phase 2: Evaluation & Analysis (May–Jun 2026) — ✅ HOÀN THÀNH
- [x] Chạy benchmark trên 86 câu ground truth → `results/benchmark_20260521_185854.csv`
- [x] Mở rộng dataset lên **120 câu** (69 KO + 51 VI) → `results/benchmark_20260609_181207.csv`
- [x] Mở rộng tiếp lên **150 câu** (87 KO + 63 VI) → `results/benchmark_20260908_181859.csv` ← **FILE ĐÚNG CHO PAPER**
- [x] Article Hit Rate (AHR) theo loại câu và ngôn ngữ (n=150: simple=60, crossref=40, multihop=24, semantic=26)
- [x] Keyword Hit Rate (KHR) — 20 câu mẫu, so sánh LDB vs RAG
- [x] Phân tích Latency — LDB ~2ms, RAG ~750ms (~450× nhanh hơn)
- [x] **Ablation study** — LDB-base / LDB-direct / LDB-full
- [x] **Precision/Recall/F1** cho 4 engine (cập nhật 120 câu)
- [x] **Union+Rerank** (chiến lược thứ 5)
- [x] Tái vẽ 3 biểu đồ từ CSV mới (`fig_hit_rate_by_type.png`, `fig_latency.png`, `fig_winner_dist.png`)
- [x] Phân tích case studies (5 cases A–E)
- [x] Failure analysis (L1–L4 root causes)
- [x] **Inter-annotator agreement** — Cohen's κ=0.980 (20 câu mẫu)
- [x] **Hanja gap analysis** — Korean RAG simple = 0.538 vs Vietnamese = 1.000 (Table 4b)

### Phase 3: Paper Writing (Jun–Aug 2026) — 🔄 ĐANG LÀM
- [x] Viết full paper draft (`results/paper_draft_v1.md`) — 7 sections + Discussion
- [x] Viết Word .docx 2-column KCI format (`results/paper_kci_draft.docx`)
  - [x] KCI standard font sizes (10pt body, 10.5pt subheading, 12pt heading, 1.3× line spacing)
  - [x] Nhúng 4 figures tự động từ `results/fig_*.png`
  - [x] 9 bảng số liệu (Tables 1–9) + Table 4b (Hanja gap)
  - [x] Section 4.3 Inter-annotator Agreement + Section 6 Discussion
  - [x] Bản tiếng Việt (`results/paper_kci_draft_vi.docx`)
  - [x] **Cập nhật toàn bộ số liệu với 120 câu** (Jun 2026)
- [x] **Proofread tiếng Anh** — 9 lỗi ngữ pháp/từ vựng đã sửa (Jun 2026)
- [x] **Content review & fix** — 4 vấn đề nội dung đã sửa (Jun 2026):
  - [x] Ref [12] sai (BGE M3 → C-Pack arXiv:2309.07597 cho bge-reranker-base)
  - [x] Hanja gap: giải thích 17 câu bị loại khỏi phân loại nhị phân
  - [x] Table 7 overall nhất quán (LDB-base: 0.469 → 0.486 weighted)
  - [x] Limitations: thêm note về graph traversal chưa được đánh giá
- [x] **Đề xuất nghiên cứu mới** (`results/research_proposal_new.docx`) gửi thầy — timeline T5–T12/2026
- [ ] Điền tên tác giả, tổ chức, email vào paper header
- [ ] Xác nhận số trang đạt 10 trang (hiện ước tính ~10–11 trang)
- [ ] Chọn journal KCI cụ thể và tải template (ưu tiên: 정보과학회논문지 / KIISE)
- [ ] Submit (mục tiêu T8–T9/2026)

### Phase 4: Revision & Extension (Sep–Dec 2026)
- [ ] Revise theo reviewer comments (T9–T10/2026)
- [ ] Nộp bản sửa cuối → xác nhận đăng (T11–T12/2026)
- [ ] Thêm user study nếu cần (cần IRB)
- [ ] Mở rộng dataset nếu reviewer yêu cầu

---

## 🏗️ FILE STRUCTURE (Hiện tại)

```
chataiv2/
├── src/
│   ├── app.py                  # Streamlit UI (Traditional RAG + Legal DB modes)
│   ├── legal_db_engine.py      # CORE: parse → FTS+graph → LLM answer
│   ├── rag_engine.py           # Traditional RAG baseline (Chroma)
│   ├── database.py             # SQLite user/conversation (unchanged)
│   ├── get_yt_video.py         # YouTube integration (unchanged)
│   └── .env                    # API keys
│
├── data/
│   ├── legal.db                # Korean (1655 art) + Vietnamese (54 art)
│   ├── topics.json             # Topic config
│   └── storage/                # Uploaded files for Traditional RAG
│
├── vector_db/                  # Chroma vector store (Traditional RAG)
├── .streamlit/config.toml      # Suppress torchvision warnings
├── CLAUDE.md                   # This file
└── requirements.txt
```

---

## 🧪 BENCHMARK PLAN

### Script cần viết: `scripts/benchmark.py`
```python
# Chạy cùng 1 câu hỏi qua cả 2 engine, ghi kết quả
def run_benchmark(questions: list[dict], db_path: str, topic_id: str):
    for q in questions:
        # Engine 1: Legal DB
        t0 = time.time()
        ans_legal, cits_legal = legal_db_engine.answer_query(
            q["question"], db_path, topic_id)
        legal_time = time.time() - t0

        # Engine 2: Traditional RAG
        t0 = time.time()
        ans_rag, cits_rag = rag_engine.answer_query(...)
        rag_time = time.time() - t0

        # So sánh với ground truth
        article_hit = all(a in cits_legal[0]["articles"]
                         for a in q["expected_articles"])
        # ...log results
```

### Sample Ground Truth Format (`data/ground_truth_korean.json`)
```json
[
  {
    "id": "k001",
    "question": "제614조에서 규정하는 차용물의 반환 시기는?",
    "expected_articles": ["614"],
    "expected_keywords": ["반환", "기간", "약정"],
    "type": "simple"
  },
  {
    "id": "k002",
    "question": "차용인이 파산한 경우 대주는 어떤 권리를 행사할 수 있는가?",
    "expected_articles": ["614", "615"],
    "type": "complex_multihop"
  }
]
```

---

## 🔧 TECHNICAL NOTES

### Legal DB Engine — Key Design Decisions

**FTS Stop Words** (đã thêm để tránh noise):
- Thêm "điều", "luật", "khoản", "tất", "liên" vào stop words vì xuất hiện trong mọi điều luật
- Không dùng những từ này làm keyword phân biệt

**Keyword Extraction Priority:**
1. Korean Hangul/Hanja legal terms (`_HANJA_MAP`) → expand cả hai dạng
2. Vietnamese multi-word legal terms (`_VIET_LEGAL_TERMS`) → ưu tiên cụm dài
3. Fallback: Unicode words, filter stop words + digits

**Language Mismatch Detection:**
- Khi câu hỏi tiếng Việt nhưng topic là Korean → cảnh báo thay vì hallucinate
- Khi câu hỏi tiếng Hàn nhưng topic là Vietnamese → cảnh báo

**Token Budget:**
- Simple question: max 3000 chars context (~750 tokens)
- Complex question: max 9000 chars context (~2250 tokens)
- LLM: max 1024 output tokens

### API Keys & Limits
- **Groq:** 100k tokens/day free — đủ cho development, có thể hết khi benchmark nhiều
- **Gemini:** Quota per Google Cloud Project (không phải per API key) — thường bị exhausted nhanh
- **Fallback:** Khi hết Groq thì đổi `LLM_PROVIDER=gemini` trong `.env`

### Two legal.db Files (tránh nhầm lẫn)
- `data/legal.db` — **ĐÚNG**, 1.6MB, có cả Korean + Vietnamese
- `legal.db` (root) — CŨ, 548KB, chỉ có Korean — không dùng, có thể xóa

---

## 📞 HƯỚNG DẪN ĐẶT CÂU HỎI VỚI CLAUDE

### Tốt
✅ "Review `legal_db_engine.py` phần FTS search — có gì cần cải thiện không?"
✅ "Viết script benchmark so sánh 2 engine với ground truth dataset"
✅ "Giúp tôi tạo 20 câu ground truth từ Luật Thừa Kế Việt Nam"
✅ "Fix lỗi: [paste error message]"
✅ "Gợi ý KCI journal phù hợp với đề tài này"

### Tránh
❌ "Build toàn bộ hệ thống"
❌ "Sửa tất cả lỗi"
❌ "Làm cho nó tốt hơn" (không rõ tiêu chí)

---

## 🔗 RESOURCES

- **KCI Journals:** https://www.kci.go.kr
- **Groq API:** https://console.groq.com/docs/quickstart
- **SQLite FTS5:** https://www.sqlite.org/fts5.html
- **BERTScore (evaluation):** https://github.com/Tiiiger/bert_score
- **ROUGE (evaluation):** https://github.com/google-research/google-research/tree/master/rouge

---

## ⚠️ QUAN TRỌNG

1. **KHÔNG dùng LightRAG** — đã bỏ do tốn quá nhiều API token, không ổn định với free tier
2. **Giữ `rag_engine.py`** — dùng làm baseline để so sánh trong paper
3. **`data/legal.db` là file đúng** — không dùng `legal.db` ở root
4. **Topic selection quan trọng** — luôn chọn đúng topic (Korean/Vietnamese) trước khi hỏi
5. **IRB không cần** nếu chỉ đánh giá hệ thống với ground truth dataset (không có human subjects)

---

**Last Updated:** 2026-12-07
**Project Status:** Phase 3 — Paper hoàn thiện nội dung, proofread xong, content issues đã fix, số liệu đã verify toàn bộ từ CSV gốc (n=150)
**Next Milestone:** Điền tên tác giả/tổ chức/email, xác nhận số trang, chọn journal KIISE, submit
**KCI Target:** Nộp Aug–Sep 2026 → Xác nhận đăng Nov–Dec 2026
**Benchmark file chính xác:** `results/benchmark_20260908_181859.csv` (n=150: 87 KO + 63 VI)
