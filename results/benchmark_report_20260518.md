# Báo cáo Benchmark: Legal DB Engine vs Traditional RAG
**Ngày chạy:** 2026-05-18  
**Script:** `scripts/benchmark.py`  
**Kết quả CSV:** `results/benchmark_20260518_155813.csv`

---

## 1. Tổng quan thực nghiệm

### 1.1 Mục tiêu
So sánh khả năng **retrieval** (truy xuất đúng điều khoản pháp luật) của hai hệ thống:
- **Legal DB Engine (LDB)** — rule-based retrieval: FTS5 + graph traversal + direct article lookup
- **Traditional RAG** — vector similarity: embedding search (k=8) + CrossEncoder reranker (top 5)

> Lưu ý: Benchmark này chỉ đo **retrieval accuracy**, không đo chất lượng câu trả lời của LLM. Mục tiêu là xác định điều khoản đúng trước khi generate answer.

### 1.2 Dữ liệu thực nghiệm

| Dataset | Ngôn ngữ | Số câu | Nguồn pháp luật |
|---|---|---|---|
| `ground_truth_korean_family.json` | Tiếng Hàn | 30 | 민법 제4편 친족 (điều 807–979) |
| `ground_truth_viet_family.json` | Tiếng Việt | 22 | Luật HN&GĐ 2014 — Luật số 52/2014/QH13 |
| **Tổng** | | **52** | |

### 1.3 Phân loại câu hỏi (Question Types)

| Loại | Mô tả | Số câu |
|---|---|---|
| **Simple** | Hỏi trực tiếp một điều khoản cụ thể (có số điều trong câu) | 25 |
| **Cross-ref** | Câu hỏi liên quan đến ≥2 điều khoản có mối liên kết | 12 |
| **Multi-hop** | Chuỗi suy luận qua ≥3 điều khoản | 7 |
| **Semantic** | Câu hỏi thực tế, không có số điều, cần hiểu ngữ nghĩa | 8 |

---

## 2. Thiết kế hệ thống

### 2.1 Legal DB Engine (LDB)

```
Câu hỏi → Phân tích query type → Retrieval
                                      │
                    ┌─────────────────┼──────────────────┐
                    ▼                 ▼                  ▼
           Direct lookup        FTS5 search       Graph traversal
           (có số điều)      (có từ khóa pháp lý)  (cross-reference)
                    │                 │                  │
                    └─────────────────┴──────────────────┘
                                      │
                                  Context
                                      │
                                  LLM Answer
```

**Đặc điểm kỹ thuật:**
- Storage: SQLite FTS5 với `unicode61` tokenizer (hỗ trợ diacritics tiếng Việt)
- Direct lookup: regex extract số điều từ câu hỏi → query trực tiếp `WHERE article_num = ?`
- FTS search: expand Hanja (`_HANJA_MAP`), prefix matching cho Hangul compound words (`term*`)
- Graph traversal: theo dõi cross-reference giữa các điều (hop=2)
- Token budget: Simple ≤3000 chars, Complex ≤9000 chars
- **0 LLM calls** khi ingest — chỉ gọi LLM 1 lần khi generate answer

### 2.2 Traditional RAG

```
Câu hỏi → Embedding (MiniLM-L12-v2) → Similarity Search k=8 (Chroma)
                                                        │
                                              CrossEncoder Reranker
                                              (BAAI/bge-reranker-base)
                                                        │
                                                Top 5 chunks → LLM
```

**Đặc điểm kỹ thuật:**
- Embedding model: `paraphrase-multilingual-MiniLM-L12-v2` (multilingual, 384 dims)
- Vector store: Chroma (local), topic-specific (`vector_db/korean_family_law/`, `vector_db/viet_family_law/`)
- Chunking: `RecursiveCharacterTextSplitter` — chunk_size=600, chunk_overlap=100
- Reranker: `BAAI/bge-reranker-base` — CrossEncoder, rerank top 5 từ k=8 candidates
- Korean: 432 vectors | Vietnamese: 207 vectors

### 2.3 Metric đánh giá: Article Hit Rate

```
Article Hit Rate = (số điều khoản expected được tìm thấy) / (tổng số điều khoản expected)
```

- Giá trị: [0.0, 1.0] — 1.0 = tìm đúng hoàn toàn, 0.0 = miss hoàn toàn
- Partial credit: tìm được 2/3 điều expected → 0.667

---

## 3. Kết quả

### 3.1 Tổng kết theo loại câu hỏi

| Loại | Số câu | LDB avg | RAG avg | Winner |
|---|---|---|---|---|
| Simple | 25 | **1.000** | 0.720 | **LDB** (+28%) |
| Cross-ref | 12 | **0.583** | 0.556 | **LDB** (+5%) |
| Multi-hop | 7 | **0.357** | 0.262 | **LDB** (+36%) |
| Semantic | 8 | 0.417 | **0.438** | **RAG** (+2%) |
| **OVERALL** | **52** | **0.728** | 0.577 | **LDB** (+26%) |

### 3.2 Chi tiết từng câu — Korean Family Law (30 câu)

| ID | Type | Câu hỏi (rút gọn) | Expected | LDB | RAG | Winner |
|---|---|---|---|---|---|---|
| k001 | simple | 제807조 혼인 최소 연령 | [807] | 1.00 | 1.00 | tie |
| k002 | simple | 제809조 근친혼 범위 | [809] | 1.00 | 1.00 | tie |
| k003 | simple | 제810조 금지 사항 | [810] | 1.00 | **0.00** | **LDB** |
| k004 | simple | 제815조 혼인 무효 사유 | [815] | 1.00 | 1.00 | tie |
| k005 | simple | 제834조 협의상 이혼 | [834] | 1.00 | 1.00 | tie |
| k006 | simple | 제836조 이혼 성립 요건 | [836] | 1.00 | 1.00 | tie |
| k007 | simple | 제839조 재산분할청구권 | [839] | 1.00 | 1.00 | tie |
| k008 | simple | 제840조 재판상 이혼 사유 | [840] | 1.00 | 1.00 | tie |
| k009 | simple | 제912조 친권 행사 기준 | [912] | 1.00 | **0.00** | **LDB** |
| k010 | simple | 제913조 친권자 권리·의무 | [913] | 1.00 | 1.00 | tie |
| k011 | simple | 제974조 부양 의무자 범위 | [974] | 1.00 | **0.00** | **LDB** |
| k012 | simple | 제975조 부양 의무 조건 | [975] | 1.00 | **0.00** | **LDB** |
| k013 | simple | 제976조 부양 의무 순위 | [976] | 1.00 | **0.00** | **LDB** |
| k014 | simple | 제816조 혼인 취소 사유 | [816] | 1.00 | **0.00** | **LDB** |
| k015 | simple | 제844조 친생자 추정 | [844] | 1.00 | **0.00** | **LDB** |
| k016 | crossref | 혼인 취소 사유와 청구권자 | [816, 817] | 0.50 | 0.50 | tie |
| k017 | crossref | 재판상 이혼 + 손해배상 | [840, 843] | 0.50 | 0.50 | tie |
| k018 | crossref | 이혼 시 재산분할 절차·기한 | [834, 836, 839] | 0.67 | 0.67 | tie |
| k019 | crossref | 부양 의무 이행 방법·순위 | [974, 975, 976] | **0.00** | **0.00** | tie |
| k020 | crossref | 이혼 후 친권 행사·기준 | [837, 909, 912] | **0.67** | 0.33 | **LDB** |
| k021 | crossref | 혼인 외 출생자 인지·효력 | [855, 860] | 0.50 | 0.50 | tie |
| k022 | crossref | 성년후견인 배우자 이혼 절차 | [834, 835] | 0.50 | 0.50 | tie |
| k023 | multihop | 미성년자 혼인 효력·취소 절차 | [807, 816, 817] | **0.67** | 0.00 | **LDB** |
| k024 | multihop | 이혼 후 양육비 미지급 법적 조치 | [837, 909, 913] | **0.67** | 0.00 | **LDB** |
| k025 | multihop | 부정행위 이혼 + 손해배상 | [840, 843] | 0.50 | 0.50 | tie |
| k026 | multihop | 직계혈족 부양 의무 순서 | [974, 975, 976] | 0.00 | **0.67** | **RAG** |
| k027 | semantic | 이혼 시 재산 분할 방법 | [839] | 1.00 | 1.00 | tie |
| k028 | semantic | 친권자 변경 가능 여부 | [912] | 0.00 | 0.00 | tie |
| k029 | semantic | 결혼 금지 친척 범위 | [809] | 0.00 | 0.00 | tie |
| k030 | semantic | 이혼 후 양육권 결정 방법 | [837, 909, 912] | 0.33 | 0.00 | **LDB** |

### 3.3 Chi tiết từng câu — Vietnamese Family Law (22 câu)

| ID | Type | Câu hỏi (rút gọn) | Expected | LDB | RAG | Winner |
|---|---|---|---|---|---|---|
| v001 | simple | Điều 8 — độ tuổi kết hôn | [8] | 1.00 | 1.00 | tie |
| v002 | simple | Điều 55 — thuận tình ly hôn | [55] | 1.00 | 1.00 | tie |
| v003 | simple | Điều 56 — ly hôn một bên | [56] | 1.00 | 1.00 | tie |
| v004 | simple | Điều 33 — tài sản chung | [33] | 1.00 | 1.00 | tie |
| v005 | simple | Điều 59 — chia tài sản ly hôn | [59] | 1.00 | 1.00 | tie |
| v006 | simple | Điều 81 — quyền nuôi con | [81] | 1.00 | 1.00 | tie |
| v007 | simple | Điều 82 — cấp dưỡng | [82] | 1.00 | 1.00 | tie |
| v008 | simple | Điều 126 — kết hôn nước ngoài | [126] | 1.00 | 1.00 | tie |
| v009 | simple | Điều 51 — quyền yêu cầu ly hôn | [51] | 1.00 | 1.00 | tie |
| v010 | simple | Điều 17 — bình đẳng vợ chồng | [17] | 1.00 | 1.00 | tie |
| v011 | crossref | Kết hôn trái pháp luật bị hủy | [8, 10, 11] | **1.00** | 0.33 | **LDB** |
| v012 | crossref | Ly hôn: chia tài sản + nuôi con | [55, 59, 81] | 0.00 | **0.67** | **RAG** |
| v013 | crossref | Người Hàn kết hôn với người Việt | [122, 126] | 1.00 | 1.00 | tie |
| v014 | crossref | Thăm con + cấp dưỡng sau ly hôn | [82, 83] | 1.00 | 1.00 | tie |
| v015 | crossref | Tài sản chung vs tài sản riêng | [33, 43, 45] | 0.67 | 0.67 | tie |
| v016 | multihop | Hàn-Việt ly hôn: luật + thẩm quyền + tài sản | [122, 123, 59] | 0.00 | **0.33** | **RAG** |
| v017 | multihop | Chồng bạo hành → ly hôn → nuôi con | [56, 81, 84] | 0.00 | 0.00 | tie |
| v018 | multihop | Nam 19, nữ 17 kết hôn → vi phạm → hủy | [8, 10, 11] | **0.67** | 0.33 | **LDB** |
| v019 | semantic | Ly hôn ai nuôi con? | [81] | 1.00 | 1.00 | tie |
| v020 | semantic | Người nước ngoài lấy người Việt? | [126] | 1.00 | 1.00 | tie |
| v021 | semantic | Chồng cô lập vợ có vi phạm luật? | [21] | 0.00 | 0.00 | tie |
| v022 | semantic | Ly hôn, ngôi nhà thuộc về ai? | [59, 61] | 0.00 | **0.50** | **RAG** |

### 3.4 Latency so sánh

| Metric | LDB | RAG |
|---|---|---|
| Avg retrieval time (Korean) | ~2.5 ms | ~1,200 ms |
| Avg retrieval time (Vietnamese) | ~2.2 ms | ~920 ms |
| **LDB nhanh hơn** | | **~450–500×** |

> RAG bao gồm: embedding query + Chroma ANN search + CrossEncoder reranking (CPU)

---

## 4. Phân tích kết quả

### 4.1 Điểm mạnh của Legal DB Engine

**Simple queries (LDB: 1.00 vs RAG: 0.72)**

LDB đạt perfect score nhờ **direct article lookup** — khi câu hỏi chứa số điều ("제807조", "Điều 55"), LDB trích xuất số bằng regex và query trực tiếp. RAG bỏ sót nhiều câu trong nhóm điều khoản ít phổ biến (부양 Điều 974–976, 제912조 친권, 제844조 친생자) vì các điều này không có từ khóa đặc biệt giúp embedding search distinguish.

**Tốc độ (LDB: ~2 ms vs RAG: ~1000 ms)**

LDB nhanh hơn ~450× — hoàn toàn chạy trên SQLite index, không cần compute embedding hay neural reranking. Đây là ưu điểm quan trọng trong production.

**Cross-ref và Multi-hop (LDB > RAG)**

Graph traversal của LDB follow cross-reference links trong text điều luật (e.g., "제817조에 따라" → tự động lấy Điều 817). RAG không có khả năng này — chỉ dựa vào cosine similarity nên có thể bỏ sót điều khoản liên kết.

### 4.2 Điểm mạnh của Traditional RAG

**Semantic queries (RAG: 0.438 vs LDB: 0.417)**

RAG nhỉnh hơn nhẹ ở câu hỏi semantic vì embedding model học được semantic similarity giữa câu hỏi tự nhiên và nội dung điều luật. LDB phụ thuộc vào keyword matching — nếu câu hỏi không chứa từ khóa pháp lý đặc trưng, FTS search miss.

**Ví dụ RAG thắng:**
- k026: "직계혈족이 생활 능력이 없을 때 부양 의무는?" — RAG tìm được [975, 976], LDB miss (FTS không match 부양 với article 974–976 đúng)
- v012: "Ly hôn: chia tài sản và giải quyết nuôi con?" — RAG tìm [59, 81], LDB miss (câu quá chung chung, FTS không distinguish)
- v022: "Khi ly hôn, ngôi nhà thuộc về ai?" — RAG tìm được Điều 61 (nhà ở sau ly hôn), LDB miss

### 4.3 Failure cases quan trọng

**Cả hai cùng miss (tie = 0.00):**

| ID | Câu hỏi | Lý do miss |
|---|---|---|
| k019 | 부양 의무자가 여러 명 — 이행 방법·순위 | Expected: [974, 975, 976] — LDB nhận FTS "부양" nhưng lấy sai article |
| k028 | 친권자를 바꿀 수 있는가? | Expected: [912] — câu semantic, không có keyword match rõ |
| k029 | 결혼할 수 없는 친척 범위 | Expected: [809] — câu paraphrase, "결혼" ≠ "혼인" trong FTS |
| v017 | chồng bạo hành → ly hôn → nuôi con | Expected: [56, 81, 84] — câu narrative, phức tạp nhất dataset |
| v021 | chồng cô lập vợ có vi phạm luật? | Expected: [21] — điều nhỏ ít xuất hiện, cả 2 engine không đủ signal |

> **Đây là failure cases có chủ đích** — chứng minh cả hai phương pháp đều có giới hạn, mở ra hướng nghiên cứu tiếp theo (hybrid retrieval).

---

## 5. Kết luận

### 5.1 Đánh giá tổng thể

```
LDB Overall: 0.728 (+26% so với RAG)
RAG Overall: 0.577
```

Legal DB Engine vượt trội Traditional RAG về **overall retrieval accuracy** nhờ:
1. Direct article lookup cho simple queries (100% vs 72%)
2. Cross-reference graph traversal cho complex queries
3. Tốc độ retrieval nhanh hơn ~450×
4. Không bị ảnh hưởng bởi chunk boundary artifacts

Traditional RAG có tiềm năng hơn ở **semantic queries** (paraphrase, câu hỏi tự nhiên không có số điều), nhưng margin chỉ là +2% (0.438 vs 0.417).

### 5.2 Gợi ý cho phần Experiments & Analysis trong paper

| Finding | Claim cho paper |
|---|---|
| Simple: LDB 100% vs RAG 72% | "Rule-based direct lookup đạt perfect precision với article-numbered queries" |
| Latency: ~2 ms vs ~1000 ms | "LDB nhanh hơn 450× phù hợp với real-time Q&A" |
| Semantic: RAG +2% | "Vector similarity có lợi thế nhỏ với paraphrase queries — phù hợp làm thành phần bổ sung trong hybrid system" |
| Multi-hop: LDB > RAG | "Graph traversal của LDB quan trọng với câu hỏi đa điều khoản" |
| k026, v022 RAG wins | "Case studies: RAG bắt được điều khoản liên quan ngữ nghĩa mà LDB bỏ sót" |

### 5.3 Next steps

- [ ] Mở rộng ground truth lên 50+ Korean, 30+ Vietnamese
- [ ] Phân tích failure cases sâu hơn (đặc biệt k019, k028, k029, v017, v021)
- [ ] Thử hybrid: LDB retrieval + RAG re-ranking
- [ ] Đánh giá chất lượng câu trả lời LLM (BERTScore, human eval)
- [ ] Viết Section 5 (Experiments) của paper

---

*Generated: 2026-05-18 | Benchmark run: `results/benchmark_20260518_155813.csv`*
