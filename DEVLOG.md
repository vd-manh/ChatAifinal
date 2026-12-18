# DEVLOG — Study Sphere Legal Q&A

> Ghi lại tiến độ theo ngày: đã làm gì, sửa gì, xóa gì, còn gì chưa xong, sắp tới cần làm gì.

---

## 📌 NGHIÊN CỨU ĐÃ CHỐT

**Đề tài:** So sánh Rule-based Retrieval vs Traditional RAG cho hệ thống hỏi-đáp pháp luật hôn nhân Hàn-Việt

**Title (KCI):** *"한-베 국제결혼 법률 Q&A를 위한 이중언어 법률 문서 검색 시스템 비교 연구"*

**Title (English):** *"Cross-lingual Legal Q&A for Korean-Vietnamese International Couples: Comparing Rule-based Retrieval and Traditional RAG on Family Law Documents"*

**Motivation:** ~180,000 cặp hôn nhân Hàn-Việt (통계청 2023) → cần hệ thống Q&A hiểu luật hôn nhân cả 2 ngôn ngữ

**Corpus:**
- 🇰🇷 Korean: 민법 제4편 친족 — 혼인+부양편 (điều 807–979, ~170 điều, đã có trong DB)
- 🇻🇳 Vietnamese: Luật Hôn nhân và Gia đình 2014 — Luật số 52/2014/QH13 (~133 điều, **chưa có**)

**Target:** KCI journal — nộp tháng 9/2026

---

## 📅 SESSION LOG

---

### 2026-05-21 — Union Hybrid benchmark

#### ✅ Đã làm

**Implement Union Hybrid (LDB ∪ RAG)**
- Thêm `run_union_hybrid()` vào `scripts/benchmark.py`
- Logic: merge `ldb["retrieved_articles"] + rag["retrieved_articles"]`, deduped, LDB-first
- Benchmark 4-way: LDB / RAG / HYB (fallback) / UNI (union)

#### 📊 Kết quả benchmark 4-way (86 câu, `results/benchmark_20260521_185854.csv`)

| Type | N | LDB | RAG | HYB | **UNI** |
|---|---|---|---|---|---|
| Simple | 38 | **1.000** | 0.711 | **1.000** | **1.000** |
| Cross-ref | 20 | 0.467 | 0.633 | 0.467 | **0.800** |
| Multi-hop | 11 | 0.303 | 0.341 | 0.303 | **0.561** |
| Semantic | 17 | 0.373 | 0.559 | 0.431 | **0.667** |
| **OVERALL** | 86 | 0.663 | 0.615 | 0.674 | **0.831** |

- UNI thắng trên tất cả các loại câu hỏi không phải Simple
- UNI > LDB: 22/86 (26%) | UNI > RAG: 26/86 (30%) | UNI > cả hai: 7/86 (8%)
- HYB (FTS→RAG fallback) chỉ trigger 3% queries → gain nhỏ; Union approach hiệu quả hơn nhiều

#### 🔑 Key insight cho paper
- Combining both systems' retrieved articles significantly outperforms either alone
- Union hybrid is the **recall upper bound** — future work can focus on precision (ranking/reranking)
- For KCI paper: Union Hybrid là đóng góp mới nhất, bổ sung vào Section 4 (System Design)

#### 📁 Files changed
- `scripts/benchmark.py` — added `run_union_hybrid()`, 4th column `uni_*`, updated summary stats

---

### 2026-05-18 — Phiên làm việc hôm nay

#### ✅ Đã làm

**Benchmark đầy đủ lần đầu (LDB + RAG)**
- Fix `run_rag()` trong `scripts/benchmark.py` — dùng topic-specific Chroma (`vector_db/korean_family_law/`, `vector_db/viet_family_law/`) thay vì general vectorstore
- Chạy benchmark 52 câu (30 Korean + 22 Vietnamese)
- Kết quả lần 1: LDB 0.728 vs RAG 0.577 — LDB thắng overall +26%
- Tạo báo cáo chi tiết `results/benchmark_report_20260518.md`

**Mở rộng ground truth**
- Korean: 30 → 52 câu (thêm k031–k052: 8 simple + 7 crossref + 3 multihop + 6 semantic)
  - Điều mới cover: 812, 826, 830, 833, 846, 847, 869, 924, 925, 870, 871
- Vietnamese: 22 → 34 câu (thêm v023–v034: 5 simple + 3 crossref + 1 multihop + 3 semantic)
  - Điều mới cover: 21, 43, 63, 84, 123, 122+123, 59+63, 33+43+59+63
- Chạy lại benchmark 86 câu tổng

#### 📊 Kết quả Benchmark lần 2 (86 câu, đầy đủ hơn)

| Type | Count | LDB avg | RAG avg | Winner |
|---|---|---|---|---|
| Simple | 38 | **1.000** | 0.711 | **LDB** (+29%) |
| Cross-ref | 20 | 0.467 | **0.633** | **RAG** (+36%) |
| Multi-hop | 11 | 0.303 | **0.341** | **RAG** (+12%) |
| Semantic | 17 | 0.373 | **0.559** | **RAG** (+50%) |
| **Overall** | **86** | **0.663** | 0.615 | **LDB** (+8%) |

**Phân tích sự thay đổi so với lần 1:**
- Simple: LDB vẫn perfect, RAG tụt nhẹ (0.720 → 0.711) do thêm nhiều điều ít phổ biến
- Cross-ref: LDB tụt (0.583 → 0.467) — các câu mới k039, k042, k044 LDB miss vì cần semantic connection
- Semantic: RAG vượt lên mạnh (0.438 → 0.559) — k047/k048/k049/k051 LDB miss hoàn toàn, RAG tìm đúng
- **Insight quan trọng**: Dataset 52 câu ban đầu có bias về simple queries — dataset 86 câu cân bằng hơn, thể hiện RAG mạnh hơn ở complex/semantic

**RAG thắng rõ ở câu nào:**
- k039: "부부가 동거를 거부하는 경우" → RAG tìm [826, 840], LDB miss
- k042: "특유재산과 공동생활비용 연관" → RAG tìm [830, 833], LDB miss
- k044: "귀속불명 재산 이혼 시 분배" → RAG tìm [830, 833, 839], LDB miss  
- k047-k051: semantic paraphrase queries — RAG tìm đúng, LDB = 0

**LDB thắng rõ ở câu nào:**
- k003/k009/k011-k015/k032-k036: Simple điều ít phổ biến → RAG = 0, LDB = 1.0
- k052: "위자료" (위자료 = 843조) — LDB biết Hanja mapping, RAG miss

**Failure Case Analysis**
- Viết `results/failure_analysis.md` — phân tích 6 câu cả hai engine miss
- Phân loại thành 4 nguyên nhân gốc: L1 vocab gap, L2 keyword flood, L3 semantic-legal gap, L4 rank miss
- 3 claims cho paper Section 5

**Dọn dẹp kỹ thuật**
- Xóa `legal.db` ở root (548KB, file cũ không dùng) ✅
- Xóa `src/lightrag_engine.py` (deprecated, không import) ✅
- Cập nhật CLAUDE.md bỏ references đến 2 file đã xóa
- Cập nhật `data/topics.json` — giữ lại 2 topic cho paper (xóa korean_civil_law, viet_civil_law, topic_4, topic_5)

**Mismatch Detection — Redesign**
- Phát hiện vấn đề thiết kế: mismatch detection cũ block luôn cross-lingual queries hợp lệ (người Việt hỏi luật Hàn bằng tiếng Việt)
- Fix logic: chỉ warn khi user dùng sai format số điều ("Điều X" ở topic Hàn, "제X조" ở topic Việt)
- Cross-lingual semantic queries hoàn toàn hợp lệ — đây là core use case của paper

**Hybrid Retrieval — Cross-lingual Fallback (đóng góp mới)**
- Thêm `_rag_fallback()` trong `legal_db_engine.py`
- Logic: khi FTS trả về rỗng → fallback sang multilingual embedding (Chroma `paraphrase-multilingual-MiniLM-L12-v2`)
- Thêm cross-lingual prompt: bảo LLM trả lời đúng ngôn ngữ câu hỏi dù context khác ngôn ngữ
- Test: "Luật Hàn Quốc quy định tuổi kết hôn?" ở topic Korean → RAG fallback → tìm Article 807 ✓
- Test: "한국 이혼 후 재산 분할은?" ở topic Việt → RAG fallback → tìm Article 59 ✓

#### ❌ Chưa làm

- Chưa đánh giá Answer Quality (BERTScore hoặc human eval)
- Chưa benchmark lại sau khi thêm cross-lingual fallback
- Chưa vẽ biểu đồ so sánh cho paper

---

### 2026-05-14 — Phiên làm việc hôm nay

#### ✅ Đã làm

**`src/legal_db_engine.py`**
- Mở rộng `_HANJA_MAP`: thêm thuật ngữ hôn nhân-gia đình còn thiếu — "부양" (扶養), "재산분할" (財産分割), "친권" (親權), "양육" (養育), "인지" (認知), "친생자" (親生子), "근친혼" (近親婚), "중혼" (重婚), "위자료" (慰藉料), "친족" (親族), "혈족" (血族)
- Fix keyword extraction: Hangul terms dùng **prefix matching** (`term*`) thay vì exact phrase (`"term"`) → match compound words (손해배상 → 손해배상책임, 부양 → 부양의무)
- Sắp xếp lại `_HANJA_MAP` theo nhóm chủ đề (상속, 혼인·가족, 계약·채권)

**Import & Topics**
- Import Luật HN&GĐ 2014 (`viet_family_law`, 128 điều) từ file scan PDF qua OCR Google Docs
- Tạo topic `korean_family_law` (429 điều, điều 807–979) từ data Hàn đã có
- Cập nhật `data/topics.json` với 2 topic mới

**Ground Truth Dataset**
- Tạo `data/ground_truth_korean_family.json` — 30 câu (15 simple, 7 crossref, 4 multihop, 4 semantic)
- Tạo `data/ground_truth_viet_family.json` — 22 câu (10 simple, 5 crossref, 3 multihop, 4 semantic)
- Câu hỏi tập trung vào các chủ đề overlap Hàn-Việt: kết hôn, ly hôn, tài sản, quyền nuôi con, hôn nhân có yếu tố nước ngoài

**Benchmark Script**
- Tạo `scripts/benchmark.py` — chạy cả 2 engine (Legal DB + RAG), đo article hit rate theo loại câu hỏi, xuất CSV vào `results/`

**Research Direction**
- Chốt corpus: **Luật Hôn nhân** (thay vì Luật Thừa Kế) — motivation rõ hơn (~180,000 cặp hôn nhân Hàn-Việt)
- Cập nhật `CLAUDE.md` với title KCI đã chốt
- Tạo `DEVLOG.md` để theo dõi tiến độ

#### 📊 Kết quả Benchmark lần 1 (Legal DB only, RAG chưa có data)

| Type | Before fix | After fix | Ghi chú |
|---|---|---|---|
| Simple | 1.00 | 1.00 | Direct lookup hoàn hảo |
| Cross-ref | 0.39 | **0.58** | +49% sau khi thêm Hanja + prefix matching |
| Multi-hop | 0.19 | **0.36** | +89% |
| Semantic | 0.42 | 0.42 | Giữ nguyên — đây là điểm yếu của rule-based |
| **Overall** | 0.66 | **0.73** | |

**Phân tích failure cases còn lại:**
- Cross-ref miss: graph refs rỗng (843 content truncate → mất link 843→806)
- Semantic miss: "근친혼 범위", "친권자 변경" — không có article number, FTS không đủ
- Đây là **failure cases có chủ đích** cho paper — chứng minh RAG cần thiết cho semantic queries

#### ❌ Chưa làm / Còn lại

- RAG = 0.00 toàn bộ vì Chroma chưa có data luật hôn nhân → cần index riêng để so sánh công bằng
- Chưa test language mismatch detection trên app thật
- Chưa xóa `legal.db` ở root (file cũ 548KB)

---

### 2026-05-13 — Phiên làm việc này

#### ✅ Đã làm

**`src/legal_db_engine.py`**
- Thêm từ vào `_VIET_STOP_WORDS`: "điều", "luật", "khoản", "tất", "liên", "chuyện", "đến" và các dạng không dấu — tránh FTS match mọi điều luật vì các từ này xuất hiện khắp nơi
- Mở rộng `_VIET_LEGAL_TERMS`: thêm "vay mượn tài sản", "hợp đồng vay", "trách nhiệm liên đới", sắp xếp lại theo nhóm chủ đề
- Thêm function `_detect_context_lang(context)` — detect ngôn ngữ của context đã retrieve
- Thêm dict `_LANG_MISMATCH_MSG` — thông báo lỗi song ngữ khi user hỏi sai topic
- Thêm **language mismatch detection** trong `answer_query()` — khi câu hỏi tiếng Việt nhưng context là tiếng Hàn (hoặc ngược lại), trả về cảnh báo thay vì để LLM hallucinate
- Cải thiện fallback message khi không tìm thấy điều khoản — rõ ràng hơn

**`src/app.py`**
- Xóa dead code line 18: `LEGAL_DB_PATH = str(BASE_DIR / "legal.db")` (bị override bởi line 43 nhưng gây nhầm lẫn)

**`CLAUDE.md`**
- Viết lại hoàn toàn — bỏ LightRAG migration roadmap, cập nhật hướng nghiên cứu mới (Legal Q&A paper)
- Thêm benchmark plan, ground truth dataset format, KCI target

**Research direction**
- Chốt đề tài: **Luật Hôn nhân Hàn-Việt** (thay vì Luật Thừa Kế)
- Lý do: motivation thực tế rõ hơn (số liệu hôn nhân Hàn-Việt), cross-lingual angle mạnh hơn
- Xác định 4 loại câu hỏi cho ground truth: Simple / Cross-ref / Multi-hop / Semantic

#### 🐛 Bugs đã fix

| Bug | Nguyên nhân | Fix |
|-----|-------------|-----|
| "Điều 616" trả lời về "vay mượn" | User đang ở topic Korean law, Korean article 616 = 共同借主의連帶義務 (vay mượn liên đới), LLM dịch sang tiếng Việt | Language mismatch detection |
| "vay mượn tài sản" không trả lời được | FTS search từ tiếng Việt trong text tiếng Hàn → không match | Mismatch detection + cải thiện keyword extraction |
| FTS trả về nhiều kết quả nhiễu | "điều", "luật" không nằm trong stop words → match mọi article | Thêm vào `_VIET_STOP_WORDS` |

#### ✅ Cũng đã làm (cùng phiên)

**Import Luật HN&GĐ 2014**
- File gốc: `52_honnhan_gd.signed.pdf` — scan bằng HP Scanjet, không có text layer
- OCR bằng Google Docs → export `.md` → clean markdown artifacts (xóa `**`, `*`, unescape `\.`, xóa số trang OCR)
- Parse được **128/133 điều** (96%) — missing 1,2,4,5,34 do trang bìa + OCR merge
- Import vào `data/legal.db` với `topic_id = "viet_family_law"`
- Thêm topic vào `data/topics.json`
- Test retrieval: Điều 8 (điều kiện kết hôn), FTS "tuổi kết hôn" → kết quả đúng

#### ❌ Chưa làm được / Chưa test

- Chưa test language mismatch detection trên app thật (chỉ test bằng script Python)
- Chưa xóa file `legal.db` ở root (file cũ 548KB, không dùng — có thể xóa an toàn)
- Điều 1, 2, 4, 5, 34 bị missing do OCR — cần thêm thủ công nếu cần cho ground truth

---

### Trước 2026-05-13 — Tóm tắt các phiên trước

#### ✅ Đã làm (tổng hợp)

**System setup**
- Tạo `src/legal_db_engine.py` từ đầu — Korean + Vietnamese law parser, FTS5, graph traversal
- Tạo `.streamlit/config.toml` — tắt file watcher, ẩn lỗi torchvision
- Import Korean Civil Law (민법 전체, 1,655 điều) vào `data/legal.db`
- Import Vietnamese Inheritance Law PDF (54 điều, Điều 609–662) vào `data/legal.db`

**Cải thiện retrieval**
- Fix regex `[a-zA-Z]{3,}` → `\w+` để xử lý diacritics tiếng Việt đúng
- Fix `dict.fromkeys(words)[:8]` KeyError → `list(dict.fromkeys(words))[:8]`
- Tăng token budget: `_COMPLEX_MAX_ARTS = 6`, `_COMPLEX_MAX_CHARS = 9000`
- Thêm `_VIET_STOP_WORDS` và `_VIET_LEGAL_TERMS` ban đầu
- Cải thiện `_ANSWER_PROMPTS` — 4-step structured reasoning (Korean/Vietnamese/English)

**Loại bỏ LightRAG**
- Xóa `import lightrag_engine` khỏi `app.py`
- Xóa tất cả LightRAG branches trong upload/delete/query logic
- Modes: `["Traditional RAG", "LightRAG", "Legal DB"]` → `["Traditional RAG", "Legal DB"]`
- Xóa `lightrag_storage/` (đã corrupt do Groq API 401)
- `lightrag_engine.py` giữ lại nhưng không import

**Data**
- Xác nhận: `data/legal.db` (1.6MB) là file đúng, `legal.db` ở root (548KB) là file cũ

#### ❌ Abandoned

- **LightRAG migration** — bỏ vì tốn quá nhiều API token (Groq 100k/day hết nhanh), không ổn định với free tier
- **Gemini API** — quota per Google Cloud Project, không phải per key → không giải quyết được vấn đề token limit
- **실험군/통제군 experiment** — bỏ vì cần IRB + khó chuẩn bị câu hỏi khi user import tài liệu tùy ý

---

## 📋 TODO LIST

### 🔴 Ưu tiên cao — cần làm ngay (tháng 5/2026)

- [x] **Download + Import Luật HN&GĐ 2014** — `viet_family_law` (128 điều) ✅
- [x] **Tạo topic Korean family law** — `korean_family_law` (429 điều, 807–979) ✅
- [x] **Ground truth dataset** — 52 câu Korean + 34 câu Vietnamese ✅ (updated 2026-05-18)
- [x] **Benchmark script** — `scripts/benchmark.py`, kết quả vào `results/` ✅
- [x] **Benchmark đầy đủ LDB + RAG** — `results/benchmark_20260518_*.csv` ✅
- [ ] **Test language mismatch detection** trên app thật
- [x] **Xóa `legal.db` ở root** (file cũ 548KB) ✅ 2026-05-18
- [x] **Xóa `src/lightrag_engine.py`** (deprecated) ✅ 2026-05-18

### 🟡 Ưu tiên trung bình (tháng 6/2026)

- [x] **Index luật hôn nhân vào Chroma** — 432 Korean + 207 Vietnamese vectors ✅
- [x] **Chạy benchmark đầy đủ** — 86 câu, LDB 0.663 vs RAG 0.615 ✅
- [x] **Mở rộng ground truth** — 52 Korean + 34 Vietnamese ✅
- [x] **Xóa `lightrag_engine.py`** ✅ 2026-05-18
- [x] **Cross-lingual Hybrid Fallback** — `_rag_fallback()` trong legal_db_engine.py ✅ 2026-05-18
- [ ] **Benchmark lại sau cross-lingual fallback** — 3-way comparison (LDB / RAG / Hybrid)
- [ ] **Đánh giá Answer Quality** (BERTScore hoặc human eval)

### 🟢 Tương lai (tháng 7-9/2026)

- [ ] **Benchmark 3-way** (LDB / RAG / Hybrid) — sau khi có cross-lingual fallback
- [x] **Phân tích failure cases** ✅ 2026-05-18 → `results/failure_analysis.md`
- [ ] **Vẽ biểu đồ** so sánh (matplotlib hoặc seaborn)
- [ ] **Viết paper**
  - Section 1: Introduction (hôn nhân Hàn-Việt + vấn đề pháp lý)
  - Section 2: Related Work (Legal RAG, multilingual Q&A)
  - Section 3: System Architecture (2 engines)
  - Section 4: Dataset Construction
  - Section 5: Experiments & Results
  - Section 6: Analysis & Conclusion
- [ ] **Chọn KCI journal target**
  - 정보과학회논문지
  - 한국컴퓨터정보학회논문지
  - 한국정보처리학회 논문지
- [ ] **Submit** — target tháng 9/2026

---

## 🗂️ TRẠNG THÁI DATABASE

| Topic ID | Nội dung | Số điều | Trạng thái |
|----------|----------|---------|-----------|
| `korean_civil_law` | 민법 전체 (Hàn) | 1,655 | ✅ Active |
| `viet_civil_law` | Luật Thừa Kế VN (Điều 609–662) | 54 | ✅ Active (không dùng cho paper) |
| `korean_family_law` | 민법 친족편 (điều 807–979) | 429 | ✅ Created 2026-05-13 (copy từ korean_civil_law, nhiều sub-article 의N) |
| `viet_family_law` | Luật HN&GĐ 2014 | 128 | ✅ Imported 2026-05-13 |

---

## 🔑 GHI CHÚ KỸ THUẬT

| Vấn đề | Giải pháp |
|--------|-----------|
| Groq 100k token/day hết | Đổi `LLM_PROVIDER=gemini` trong `.env` |
| Gemini quota exhausted | Quota per GCP project, không phải per key |
| Import PDF lỗi encoding | Chạy Python với `PYTHONIOENCODING=utf-8` |
| FTS không tìm tiếng Việt | unicode61 tokenizer bỏ dấu → "quyền" = "quyen", search bình thường |
| LLM hallucinate | Thêm language mismatch check trước khi call LLM |

---

*Cập nhật lần cuối: 2026-05-14*
