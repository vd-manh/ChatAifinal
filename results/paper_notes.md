# Paper Notes — KCI Submission
**Tiêu đề:** *"한-베 국제결혼 법률 Q&A를 위한 이중언어 법률 문서 검색 시스템 비교 연구"*  
**English:** *"Cross-lingual Legal Q&A for Korean-Vietnamese International Couples: Comparing Rule-based Retrieval and Traditional RAG on Family Law Documents"*  
**Target:** KCI journal — nộp tháng 9/2026  
**Cập nhật lần cuối:** 2026-05-21

---

## Section 1 — Introduction

### Motivation (số liệu cần trích dẫn)
- ~180,000 cặp hôn nhân Hàn-Việt (통계청/Statistics Korea, 2023)
- Nhu cầu hiểu pháp luật hôn nhân của cả 2 quốc gia — kết hôn, ly hôn, tài sản, quyền nuôi con, hôn nhân có yếu tố nước ngoài
- Rào cản ngôn ngữ + rào cản pháp lý → cần hệ thống Q&A tự động

### Research Gap
- Traditional RAG không được thiết kế cho văn bản pháp luật: chunk boundary cắt đứt điều khoản, không theo cross-reference, không handle số điều cụ thể
- Không có hệ thống nào so sánh rule-based vs RAG cho **bilingual legal Q&A** trên cùng corpus pháp luật gia đình Hàn-Việt

### Contribution
1. **Legal DB Engine** — rule-based retrieval: FTS5 + direct article lookup + cross-reference graph traversal. 0 LLM calls khi ingest.
2. **Bilingual ground truth dataset** — 86 câu hỏi (52 Korean + 34 Vietnamese), 4 loại: Simple / Cross-ref / Multi-hop / Semantic
3. **Cross-lingual hybrid fallback** — khi FTS fails, tự động fallback sang multilingual embedding (paraphrase-multilingual-MiniLM-L12-v2)
4. **Union Hybrid** — LDB_articles ∪ RAG_articles; đạt 0.831 overall (+25% vs LDB alone, +35% vs RAG alone)
5. **Empirical comparison** — 4-way: LDB / RAG / HYB (fallback) / UNI (union), article hit rate by question type, latency, failure analysis

---

## Section 2 — Related Work (gợi ý references)

### Legal NLP & Retrieval
- `LexGLUE` (Chalkidis et al., 2022) — benchmark cho Legal NLP
- `LEGAL-BERT` (Chalkidis et al., 2020) — domain-specific BERT cho luật
- `COLIEE` — competition về legal information extraction và entailment

### RAG cho Legal Documents
- `LegalRAG` / các paper về RAG + pháp luật — tìm trên ACL Anthology
- Highlight limitation: chunking destroys article boundaries

### Multilingual Legal NLP
- `MultiLegalPile` (Niklaus et al., 2023) — multilingual legal corpus
- Korean legal NLP: 논문 검색 trên KIISE / KIPS journals

### Cross-lingual Retrieval
- `paraphrase-multilingual-MiniLM-L12-v2` (Reimers & Gurevych, 2020) — sentence-transformers
- Multilingual embedding cho retrieval — tìm references từ EMNLP/ACL

---

## Section 3 — System Architecture

### 3.1 Legal DB Engine (Rule-based)

```
Query
  │
  ├── [Pattern 1] Số điều rõ ràng → Direct Article Lookup
  │     (regex: 제\d+조, Điều \d+)           O(1), 100% precision
  │
  ├── [Pattern 2] Từ khóa pháp lý → FTS5 Search
  │     (Hanja expansion, prefix matching)    ~2ms
  │
  └── [Pattern 3] Cross-reference → Graph Traversal
        (follow 제X조에 따라, theo Điều X)    hop=2
```

**Key design choices cần giải thích trong paper:**
- SQLite FTS5 với `unicode61` tokenizer: tự động bỏ dấu tiếng Việt → "quyền" ≡ "quyen" khi search
- Hanja expansion: "재산분할" → FTS cũng search "財産分割" → match điều luật viết bằng Hanja cổ
- Prefix matching (`term*`): "부양*" match "부양의무", "부양료", "부양순위"
- Token budget: Simple ≤3000 chars, Complex ≤9000 chars

### 3.2 Traditional RAG (Baseline)

```
Query → Embedding (MiniLM-L12-v2) → Chroma ANN Search (k=8)
      → CrossEncoder Reranker (BAAI/bge-reranker-base) → Top 5
      → LLM (llama-3.3-70b / gemini-2.0-flash)
```

**Chunking strategy:**
- `RecursiveCharacterTextSplitter`: chunk_size=600, chunk_overlap=100
- Korean: 432 chunks từ 429 articles
- Vietnamese: 207 chunks từ 128 articles

### 3.3 Cross-lingual Hybrid Fallback (Novel Contribution)

```
Query
  │
  ├── FTS search (Legal DB Engine)
  │     ├── Hit → LDB answer (in query language)
  │     └── Miss (cross-lingual query) → RAG Fallback
  │               ↓
  │         Multilingual embedding search
  │               ↓
  │         LLM answer (explicitly in query language)
```

**Motivation:** FTS là lexical matching — "tuổi kết hôn" không match "혼인적령". Multilingual embedding map cả 2 về cùng vector space → cross-lingual retrieval tự nhiên.

---

## Section 4 — Dataset Construction

### 4.1 Corpus

| Topic | Nguồn | Số điều | Ngôn ngữ |
|---|---|---|---|
| Korean Family Law | 민법 제4편 친족 (điều 807–979) | 429 | Korean (Hangul + Hanja) |
| Vietnamese Family Law | Luật HN&GĐ 2014 — 52/2014/QH13 | 128 | Vietnamese |

**Lưu ý quan trọng cho paper:**
- Vietnamese corpus thu được qua OCR (Google Docs) từ PDF scan — parse được 128/133 điều (96%)
- Missing: Điều 1, 2, 4, 5, 34 (trang bìa + OCR merge) → không ảnh hưởng ground truth vì không có câu hỏi về các điều này
- Korean corpus: nhiều điều có sub-articles (e.g., 908의2, 908의3) do luật sửa đổi nhiều lần

### 4.2 Ground Truth Dataset

**Tổng: 86 câu hỏi** (52 Korean + 34 Vietnamese)

| Type | Mô tả | Korean | Vietnamese | Tổng |
|---|---|---|---|---|
| Simple | Hỏi trực tiếp 1 điều (có số điều) | 23 | 15 | 38 |
| Cross-ref | ≥2 điều có mối liên kết | 13 | 7 | 20 |
| Multi-hop | Chuỗi suy luận ≥3 điều | 6 | 5 | 11 |
| Semantic | Câu hỏi thực tế, không có số điều | 10 | 7 | 17 |

**Quy trình tạo ground truth:**
1. Chọn điều khoản quan trọng (kết hôn, ly hôn, tài sản, nuôi con, cross-border)
2. Viết câu hỏi theo từng type
3. Annotate `expected_articles` — danh sách điều khoản phải retrieve được
4. Review: đảm bảo expected articles thực sự chứa câu trả lời

**File:** `data/ground_truth_korean_family.json`, `data/ground_truth_viet_family.json`

### 4.3 Evaluation Metric: Article Hit Rate

```
Hit Rate = |retrieved ∩ expected| / |expected|
```

- Range: [0, 1] — 1.0 = perfect, 0.0 = miss hoàn toàn
- Partial credit: tìm được 2/3 expected → 0.667
- Chỉ đo retrieval accuracy, không đo LLM answer quality

---

## Section 5 — Experiments & Results

### 5.1 Main Results (86 câu) — 4-way comparison

| Question Type | Count | LDB | RAG | HYB | **UNI** | Winner |
|---|---|---|---|---|---|---|
| Simple | 38 | **1.000** | 0.711 | **1.000** | **1.000** | LDB+HYB+UNI |
| Cross-ref | 20 | 0.467 | 0.633 | 0.467 | **0.800** | UNI (+16.7%) |
| Multi-hop | 11 | 0.303 | 0.341 | 0.303 | **0.561** | UNI (+22.0%) |
| Semantic | 17 | 0.373 | 0.559 | 0.431 | **0.667** | UNI (+10.8%) |
| **Overall** | **86** | 0.663 | 0.615 | 0.674 | **0.831** | **UNI (+16.8%)** |

*HYB = FTS-first fallback hybrid; UNI = LDB_articles ∪ RAG_articles (union merge)*

**Latency (avg retrieval time):**
| Engine | Korean | Vietnamese |
|---|---|---|
| Legal DB (FTS) | ~2.5 ms | ~2.2 ms |
| Traditional RAG (embed + rerank) | ~1,200 ms | ~920 ms |
| **Speedup** | **~480×** | **~418×** |

### 5.2 Dataset Bias Effect

Benchmark lần 1 (52 câu — dataset chưa cân bằng):
- Overall: LDB **0.728** vs RAG 0.577 → LDB +26%

Benchmark lần 2 (86 câu — dataset cân bằng hơn):
- Overall: LDB **0.663** vs RAG 0.615 → LDB +8%

**Lesson:** Dataset thiên về simple queries overstate LDB advantage. Paper cần dùng dataset 86 câu (lần 2) vì phân bố balanced hơn.

### 5.3 Phân tích theo ngôn ngữ

*(Tính từ `results/benchmark_20260521_185854.csv`)*

**Korean Family Law (n=52):**
| Type | N | LDB | RAG | UNI | Notes |
|------|---|-----|-----|-----|-------|
| Simple | 23 | **1.000** | 0.522 | **1.000** | RAG kém hơn vì Hanja terms |
| Cross-ref | 12 | 0.403 | 0.583 | **0.778** | RAG bridge cross-concepts tốt hơn |
| Multi-hop | 7 | 0.310 | 0.405 | **0.667** | Cả hai kém; UNI merge giúp |
| Semantic | 10 | 0.233 | **0.500** | 0.633 | Colloquial Korean → RAG thắng rõ |

**Vietnamese Family Law (n=34):**
| Type | N | LDB | RAG | UNI | Notes |
|------|---|-----|-----|-----|-------|
| Simple | 15 | **1.000** | **1.000** | **1.000** | Cả hai perfect — Vietnamese FTS và embedding đều tốt |
| Cross-ref | 8 | 0.562 | 0.708 | **0.833** | RAG thắng; UNI cải thiện thêm |
| Multi-hop | 4 | 0.292 | 0.229 | **0.375** | LDB thắng RAG; UNI lead |
| Semantic | 7 | 0.571 | 0.643 | **0.714** | Gần ngang; UNI top |

**Key observation:** Vietnamese RAG simple = 1.000 (vs Korean RAG simple = 0.522) — Vietnamese legal terms ít Hanja cổ hơn nên embedding model capture được tốt hơn. Đây là interesting finding cho paper Section 5.3.

### 5.4 Case Studies — LDB thắng

**Case 1: Direct article lookup (simple)**
- Q: "제974조에서 규정하는 부양 의무자의 범위는?"
- LDB: retrieved [974], hit=1.0 trong 1.3ms
- RAG: retrieved [] (empty), hit=0.0
- Lý do: Article 974 viết hoàn toàn bằng Hanja cổ, embedding model không capture được

**Case 2: Hanja term mapping**
- Q: "이혼 후 배우자에게 위자료를 받을 수 있는가?"
- LDB: retrieved [843], hit=1.0 — "위자료"→"慰藉料"→ FTS match article 843
- RAG: retrieved [], hit=0.0 — "위자료" không appear trong chunk text đủ nổi bật
- Lý do: `_HANJA_MAP` mapping cho phép LDB bridge Hangul↔Hanja

### 5.5 Case Studies — RAG thắng

**Case 1: Semantic paraphrase**
- Q: "남편이 바람을 피웠을 때 아내는 이혼을 요구할 수 있는가?"
- LDB: retrieved [], hit=0.0 — "바람" không phải legal term
- RAG: retrieved [840], hit=1.0 — embedding "바람 피우다" ≈ "부정행위"
- Lý do: Colloquial "바람 피우다" (have affair) → legal "부정행위" (infidelity) — RAG bridge semantic gap

**Case 2: Cross-concept connection**
- Q: "부부가 동거를 거부하는 경우 상대방은 어떤 권리를 행사할 수 있는가?"
- LDB: hit=0.0 (FTS "동거*" không link được đến 840)
- RAG: retrieved [826, 840], hit=1.0
- Lý do: Embedding kết nối "동거 거부" → "악의의 유기" (abandonment) → Điều 840 — cross-concept không có trong FTS

**Case 3: Vietnamese cross-lingual**
- Q: "Sau khi ly hôn, vợ chồng chia tài sản và giải quyết quyền nuôi con theo nguyên tắc nào?"
- LDB: retrieved articles về tài sản nhưng FTS chỉ match 1 concept, miss [81]
- RAG: retrieved [59, 81], hit=0.67

### 5.6 Answer Quality Evaluation — Keyword Hit Rate

#### Methodology
- **Metric:** Keyword Hit Rate = |expected_keywords ∩ answer_tokens| / |expected_keywords|
- **Tại sao không dùng BERTScore:** Cần download pretrained model (~1.3GB), tốn thời gian; Keyword Hit Rate đơn giản hơn và dễ interpret hơn cho legal domain
- **Tại sao dùng Keyword Hit Rate:** Mỗi câu hỏi đã có `expected_keywords` — các thuật ngữ pháp lý quan trọng PHẢI xuất hiện trong câu trả lời đúng (VD: k001 = ["18세", "혼인적령"]). Nếu answer không mention "18세" thì answer sai.
- **Sample:** 20 câu đại diện (5 per type: simple/crossref/multihop/semantic), balanced Korean/Vietnamese
- **Setup:** LDB Engine và RAG đều dùng cùng LLM (Gemini 2.0-flash via OpenAI-compatible API)
- **Script:** `scripts/eval_answer_quality.py`

#### Distinction từ Article Hit Rate
| Metric | Đo gì | Ai chịu trách nhiệm |
|--------|-------|---------------------|
| Article Hit Rate | Retrieval accuracy — tìm đúng điều luật? | Retrieval engine |
| Keyword Hit Rate | Answer accuracy — trả lời đúng nội dung? | Retrieval engine + LLM |

Pattern phân tích:
- Hit_retrieval=1.0, Hit_keyword=1.0 → **Perfect** (cả retrieve lẫn generate đúng)
- Hit_retrieval=1.0, Hit_keyword<1.0 → **LLM failure** (retrieve đúng nhưng LLM bỏ sót keyword)
- Hit_retrieval=0.0, Hit_keyword>0.0 → **LLM hallucination** (retrieve sai nhưng LLM đoán đúng)
- Hit_retrieval=0.0, Hit_keyword=0.0 → **Full miss** (cả hai fail)

#### Results
*(từ `results/answer_quality_20260525_171638.csv`, 20 câu, Groq llama-3.3-70b-versatile)*

| Type | N | LDB_kw | RAG_kw | Winner |
|------|---|--------|--------|--------|
| Simple | 5 | **0.833** | 0.500 | LDB +33% |
| Cross-ref | 5 | **0.700** | 0.567 | LDB +13% |
| Multi-hop | 5 | **0.450** | 0.333 | LDB +12% |
| Semantic | 5 | **0.633** | 0.333 | LDB +30% |
| **Overall** | **20** | **0.654** | 0.433 | **LDB +51%** |

Wins: LDB=8, RAG=1, Tie=11

#### Key Insight — Retrieval gap ≠ Answer quality gap
**Quan sát bất ngờ nhất:** RAG retrieves better on semantic (Article Hit Rate: 0.559 vs 0.373) nhưng answer quality kém hơn (Keyword Hit Rate: 0.333 vs 0.633).

**Giải thích:** LDB trả về toàn bộ nội dung điều khoản với ranh giới rõ ràng → LLM có context sạch, đầy đủ. RAG trả về chunks cắt ngang điều khoản → context phân mảnh, LLM khó tổng hợp keyword cần thiết.

→ **Claim cho paper Section 5.6:** *"Improved chunk-level retrieval (RAG) does not necessarily translate to improved answer quality. The article-boundary-preserving context of the Legal DB Engine enables more focused LLM generation, as evidenced by higher Keyword Hit Rate across all question types (0.654 vs 0.433, +51%)."*

#### Writing guidance (Section 5.6 trong paper)
- Đặt tên: *"5.2 End-to-End Answer Quality"*
- Cross-reference với retrieval results: "While RAG outperforms the Legal DB Engine on semantic Article Hit Rate (0.559 vs 0.373), the reverse holds for answer quality (0.633 vs 0.333). This divergence suggests that chunk-level retrieval imprecision in RAG leads to fragmented context that hampers answer generation."
- Limitation: "Keyword Hit Rate is a recall-oriented proxy evaluated on 20 sampled questions; it does not penalize hallucinated content. Full-scale human evaluation is left for future work."

---

### 5.7 Failure Cases — Both Miss

| ID | Type | Root Cause | Fix |
|---|---|---|---|
| k029 | L1 Vocab gap | "결혼" ≠ "혼인" — colloquial vs legal | Synonym dictionary |
| k050 | L1 Vocab gap | "친자" ≠ "친생자" | Synonym dictionary |
| k019 | L2 Keyword flood | 부양* matches too many articles, 974-976 below rank cutoff | Tăng COMPLEX_MAX_ARTS |
| v017 | L2 Context hijack | "Hàn Quốc/Việt Nam" flood FTS + embedding | Query decomposition |
| v021 | L3 Semantic-legal | "tiếp xúc gia đình" → "nhân phẩm" (Điều 21) — needs legal reasoning | Legal ontology |
| k028 | L4 Rank miss | "바꾸다" không match trong article 912, ranking thấp | Better BM25 scoring |

---

## Section 6 — Analysis & Conclusion

### Key Findings

**Finding 1: LDB dominates simple queries (100% vs 71%)**
Direct article lookup với số điều cụ thể đạt perfect precision. Đây là strong point của LDB không thể bị RAG beat vì là deterministic lookup.

**Finding 2: RAG better for semantic/paraphrase queries**
Khi người dùng dùng ngôn ngữ thông dụng (바람 피우다, cô lập vợ, ai được nuôi con), embedding model bridge được semantic gap mà FTS không thể. RAG lead semantic: 0.559 vs 0.373.

**Finding 3: Speed gap is critical for real-time applications**
LDB ~2ms vs RAG ~1000ms — 450× faster. Với hệ thống Q&A interactive, latency LDB rõ ràng superior. RAG latency dominated bởi CrossEncoder reranking (CPU).

**Finding 4: Cross-lingual is the core challenge**
Korean-Vietnamese couples cần query Korean law trong tiếng Việt và ngược lại. FTS hoàn toàn fail (lexical mismatch); multilingual embedding tự nhiên handle được. → Motivation cho hybrid architecture.

**Finding 5: Dataset composition matters**
52-câu dataset (bias simple) → LDB lead +26%. 86-câu dataset (balanced) → LDB lead chỉ +8%. Paper nên report cả hai để thể hiện tính robust.

### Conclusions
- **Không có engine nào tốt nhất tuyệt đối** — LDB tốt cho structured queries, RAG tốt cho semantic
- **Hybrid approach** (LDB first → RAG fallback) là hướng thực tế nhất cho production
- **Cross-lingual fallback** là contribution quan trọng cho bilingual legal Q&A

### Limitations
1. Ground truth nhỏ (86 câu) — cần expand để statistical significance
2. Answer quality chưa đo (BERTScore, human eval) — chỉ đo retrieval
3. Vietnamese OCR quality — missing 5/133 điều
4. RAG latency test trên CPU — GPU sẽ khác
5. LLM evaluation phụ thuộc vào token quota (Groq/Gemini free tier)

### Future Work
- Expand ground truth lên 200+ câu
- Add answer quality evaluation (BERTScore, ROUGE, human eval)
- Build legal synonym dictionary (결혼↔혼인, 친자↔친생자)
- Query decomposition để handle L2 context hijacking
- User study với actual Korean-Vietnamese couples

---

## Gợi ý viết Abstract (KCI format)

```
본 논문은 한-베 국제결혼 부부를 위한 이중언어 법률 Q&A 시스템을 구축하고, 
규칙 기반 검색(Legal DB Engine)과 전통적 RAG(Retrieval-Augmented Generation)를 
비교 평가한다. 

[Corpus] 한국 민법 친족편(807-979조, 429개 조문)과 베트남 혼인·가족법 2014
(128개 조문)을 구축하였으며, 4가지 질문 유형(단순/교차참조/다단계/의미론)으로 
구성된 86개 문항의 이중언어 Ground Truth 데이터셋을 제작하였다.

[Results] 실험 결과, Legal DB Engine은 조문 번호가 명시된 단순 질문에서 
완벽한 정확도(1.000)를 달성하고 평균 응답 시간 2ms로 RAG 대비 450배 빠른 성능을 
보였다. 반면 의미론적 질문에서는 RAG(0.559)가 Legal DB(0.373)를 능가하였다.

[Contribution] FTS 검색 실패 시 다국어 임베딩으로 자동 전환하는 
Cross-lingual Hybrid Fallback을 제안하여, 베트남어로 한국법을 조회하거나 
한국어로 베트남법을 조회하는 언어 교차 질의를 지원한다.

키워드: 법률 QA, RAG, 규칙기반 검색, 다국어 법률 문서, 한-베 국제결혼
```

---

## Files quan trọng

| File | Nội dung |
|---|---|
| `results/benchmark_20260521_185854.csv` | Raw benchmark data — 86 câu, 4-way (LDB/RAG/HYB/UNI) |
| `results/benchmark_report_20260518.md` | Báo cáo benchmark lần 1 (52 câu, 2-way) |
| `results/failure_analysis.md` | Phân tích 6 failure cases chi tiết |
| `data/ground_truth_korean_family.json` | 52 Korean questions với expected articles |
| `data/ground_truth_viet_family.json` | 34 Vietnamese questions với expected articles |
| `src/legal_db_engine.py` | Core Legal DB Engine — FTS + graph + cross-lingual fallback |
| `scripts/benchmark.py` | Benchmark runner |
| `scripts/index_for_rag.py` | Index articles vào Chroma |

---

## TODO trước khi submit

- [ ] Tính lại metrics theo ngôn ngữ (Korean vs Vietnamese) từ CSV
- [ ] Benchmark lại sau khi thêm cross-lingual fallback — 3-way comparison (LDB / RAG / Hybrid)
- [ ] Vẽ biểu đồ: bar chart by question type, latency comparison
- [ ] Đánh giá answer quality (ít nhất human eval 20-30 câu)
- [ ] Expand ground truth lên 100+ câu nếu reviewer yêu cầu
- [ ] Viết Related Work — tìm 15-20 references từ ACL/EMNLP/KIISE
- [ ] Chọn journal và format theo template KCI

*Cập nhật lần cuối: 2026-05-18*
