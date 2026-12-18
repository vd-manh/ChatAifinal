# Failure Case Analysis — Both Engines Miss
**Dataset:** 86 câu (52 Korean + 34 Vietnamese)  
**Tiêu chí:** `ldb_hit_rate = 0` AND `rag_hit_rate = 0`  
**Số lượng:** 6 câu (k019, k028, k029, k050, v017, v021)

---

## Phân loại nguyên nhân thất bại

Qua phân tích từng câu, các failure cases rơi vào **4 nguyên nhân gốc**:

| Loại | Mô tả | Số câu |
|---|---|---|
| **L1** Vocabulary gap (colloquial ≠ legal) | Câu hỏi dùng từ thông thường, luật dùng thuật ngữ pháp lý | 2 (k029, k050) |
| **L2** Keyword flood (dominant term hijack) | 1 từ nổi bật chiếm toàn bộ FTS, embedding search lạc topic | 2 (k019, v017) |
| **L3** Semantic-legal gap | Hành vi mô tả ≠ khái niệm pháp lý tương ứng | 1 (v021) |
| **L4** Synonym + rank miss | Đúng keyword nhưng rank thấp, bị đẩy xuống dưới threshold | 1 (k028) |

---

## Phân tích chi tiết từng câu

---

### k028 — Loại L4: Synonym + rank miss

**Câu hỏi:** "자녀의 이익을 위해 친권자를 바꿀 수 있는가?"  
**Expected:** [912] — `제912조(친권 행사와 친권자 지정의 기준)`

**Điều gì xảy ra:**
```
LDB: qtype=simple, keywords=친권* OR "親權"
  → FTS returns: [948, 909, 908, 924, 925, 927, 946, 928]
  → Article 912 NOT in top results

RAG: retrieved [913, 837, 906, 908]
  → Article 912 also NOT found
```

**Nguyên nhân gốc:**
1. `친권*` prefix match trả về hàng chục articles — 912 bị lấn át bởi các article có mật độ từ "친권" cao hơn
2. **Synonym gap**: câu hỏi dùng "바꾸다" (thay đổi), nhưng article 912 không chứa từ này — 912 nói về *tiêu chí* ("자의 복리"), không phải *thay đổi*. Việc thay đổi thực sự ở 909.
3. RAG miss vì embedding "자녀의 이익" ≠ "자의 복리" không đủ gần để rank 912 vào top-5

**Ý nghĩa:** Expected article không sai (912 là tiêu chí để quyết định có "thay đổi" hay không) nhưng cả 2 engine đều hiểu câu hỏi là "thủ tục thay đổi" → tìm 909 thay vì 912.

---

### k029 — Loại L1: Vocabulary gap (결혼 ≠ 혼인)

**Câu hỏi:** "한국 법에서 결혼할 수 없는 친척 관계의 범위는?"  
**Expected:** [809] — `제809조(근친혼 등의 금지)`

**Điều gì xảy ra:**
```
LDB: qtype=complex, keywords="법에서" OR "결혼할" OR "관계의" OR "범위는"
  → FTS returns: [] (empty!)

RAG: retrieved [810, 817, 909, 813, 814]
  → 809 NOT in results
```

**Nguyên nhân gốc:**
1. **Colloquial "결혼" ≠ Legal "혼인"**: Luật dân sự Hàn Quốc dùng thuật ngữ pháp lý "혼인" (婚姻), nhưng câu hỏi dùng từ thông dụng "결혼". FTS không tìm được gì vì "결혼" không xuất hiện trong văn bản luật.
2. Không có Hanja/legal term nào được extract từ câu hỏi → rơi vào fallback tokenize thông thường
3. RAG cũng miss: embedding "결혼할 수 없는 친척" gần với 810 (중혼 금지) hơn là 809 (근친혼 범위)

**Đây là failure case quan trọng nhất cho paper:** Chứng minh cả rule-based (FTS) lẫn vector similarity đều không xử lý được **lexical gap** giữa ngôn ngữ thông dụng và ngôn ngữ pháp lý.

---

### k019 — Loại L2: Keyword flood (부양 hijacks FTS rank)

**Câu hỏi:** "부양 의무자가 여러 명인 경우 부양 의무 이행 방법과 순위는?"  
**Expected:** [974, 975, 976]

**Điều gì xảy ra:**
```
LDB: qtype=complex, keywords=부양* OR "扶養" OR 이행* OR "履行"
  → FTS returns: [867, 908, 959, 973]
  → 974, 975, 976 NOT in results

RAG: retrieved [837, 927, 955, 909]
  → Completely off-topic
```

**Nguyên nhân gốc:**
1. Articles 974-976 được viết **hoàn toàn bằng Hanja cổ** (VD: "扶養의義務는扶養을받을者가自己의資力으로..."). FTS unicode61 tokenizer tách các token nhưng BM25 ranking đặt 867 (부양료 quan련) và 908 cao hơn.
2. Article 973 = **đã xóa** (`삭제 <2011.3.7>`) nhưng vẫn được index và xuất hiện trong results — gây nhiễu
3. LDB giới hạn số article trả về (`_COMPLEX_MAX_ARTS`), 974-976 bị cắt
4. RAG miss hoàn toàn — vector của câu hỏi không gần vector của các chunk từ 974-976 (nội dung quá ngắn, toàn Hanja)

**Gợi ý fix:** Xóa bỏ article "삭제" khỏi FTS index; tăng 부양 semantic group trong `_HANJA_MAP` để include range 974-979.

---

### k050 — Loại L1: Vocabulary gap (친자 ≠ 친생자)

**Câu hỏi:** "아이를 낳지 않았는데 남편이 친자가 아니라고 주장하면?"  
**Expected:** [844, 846, 847]

**Điều gì xảy ra:**
```
LDB: qtype=simple, keywords="아이를" OR "않았는데" OR "남편이" OR "친자가" OR "아니라고" OR "주장하면"
  → FTS returns: [] (empty!)

RAG: retrieved [849, 852, 908, 810]
  → None are expected articles
```

**Nguyên nhân gốc:**
1. **Colloquial "친자" ≠ Legal "친생자"**: Luật dùng "친생자" (親生子), câu hỏi dùng "친자" — 2 chuỗi ký tự khác nhau, FTS không match
2. Không có legal term nào trong câu → toàn bộ keyword đều là từ thông thường ("아이", "남편", "주장"), FTS trả về rỗng
3. RAG miss vì embedding "친자가 아니라고 주장하면" không đủ gần "친생부인" (paternity denial) — concept gap, không phải synonym gap

**Đây là điển hình của failure type "paraphrase + legal jargon gap"**: Người dùng mô tả hành vi/tình huống, không biết thuật ngữ pháp lý tương ứng.

---

### v017 — Loại L2: Keyword flood (국적 hijacks retrieval)

**Câu hỏi:** "Người chồng Hàn Quốc bạo hành vợ Việt Nam, vợ muốn ly hôn đơn phương và giành quyền nuôi con"  
**Expected:** [56, 81, 84]

**Điều gì xảy ra:**
```
LDB: qtype=complex, keywords="chồng" OR "Hàn" OR "Quốc" OR "bạo" OR "hành" OR "Việt" OR "Nam" OR "muốn"
  → FTS returns: [126, 130, 133, 2, 121, 127, 5, 122]  ← all international marriage articles

RAG: retrieved [122, 124, 123, 121, 127]  ← also all international marriage articles
```

**Nguyên nhân gốc:**
1. **"Hàn Quốc" và "Việt Nam"** là exact string match với nội dung chương luật quốc tịch nước ngoài (Điều 121-130) → chiếm toàn bộ FTS ranking
2. Cả FTS lẫn embedding đều bị kéo về topic "hôn nhân có yếu tố nước ngoài", bỏ sót các điều về **nội dung thực chất** của câu hỏi (ly hôn = 56, nuôi con = 81, thay đổi nuôi con = 84)
3. Cụm "bạo hành" bị tokenizer tách thành "bạo" và "hành" riêng lẻ → mất đi ý nghĩa "bạo lực gia đình"

**Đây là structural failure**: Khi câu hỏi chứa cả context (quốc tịch) lẫn substance (ly hôn, nuôi con), cả 2 engine đều bị context hijack — không phân biệt được phần nào là trọng tâm.

---

### v021 — Loại L3: Semantic-legal gap

**Câu hỏi:** "Chồng không cho vợ tiếp xúc với gia đình thì có vi phạm luật không?"  
**Expected:** [21] — `Điều 21. Tôn trọng danh dự, nhân phẩm, uy tín`

**Điều gì xảy ra:**
```
LDB: qtype=complex, keywords="vi phạm"  ← chỉ 1 keyword!
  → FTS returns: [50, 100, 8, 37, 7, 110, 45, 10, 2, 44]  ← scattered, noise

RAG: retrieved [55, 14, 67, 26, 115]
  → Điều 21 NOT found
```

**Nguyên nhân gốc:**
1. **Semantic-legal gap**: Hành vi "không cho tiếp xúc với gia đình" = cô lập = vi phạm quyền tự do cá nhân = **vi phạm danh dự, nhân phẩm** (Điều 21). Nhưng Article 21 chỉ có 2 câu ("Vợ, chồng có nghĩa vụ tôn trọng, giữ gìn và bảo vệ danh dự, nhân phẩm, uy tín cho nhau") — không mention "tiếp xúc", "gia đình", hay "cô lập"
2. Cần **legal reasoning**: tiếp xúc → tự do → nhân phẩm → Điều 21. Đây là chuỗi suy luận mà không rule-based hay vector similarity nào có thể làm.
3. RAG miss vì embedding "tiếp xúc với gia đình" ≠ "danh dự, nhân phẩm" — khoảng cách semantic quá lớn
4. LDB: "vi phạm luật" (stop word-like) bị lọc thành keyword rỗng, "tiếp xúc" không phải legal term

**Đây là failure case không thể fix** bằng keyword expansion hay better chunking — cần legal reasoning / ontology.

---

## Tổng hợp cho paper

### Bảng phân loại failure cases

| ID | Type | Nguyên nhân | LDB fix? | RAG fix? |
|---|---|---|---|---|
| k028 | L4: Rank miss | "바꾸다" ≠ bất kỳ từ nào trong 912 | Thêm synonym | Thêm data |
| k029 | L1: 결혼≠혼인 | Colloquial ≠ legal term | Thêm synonym map | Khó — cần data augmentation |
| k019 | L2: Keyword flood + Hanja rank | 부양* match quá nhiều, 974-976 bị cắt | Tăng COMPLEX_MAX_ARTS | Khó — chunk quá ngắn |
| k050 | L1: 친자≠친생자 | Colloquial ≠ legal term | Thêm synonym map | Khó |
| v017 | L2: Nationality hijack | "Hàn Quốc/Việt Nam" flood FTS + embedding | Query rewriting | Query rewriting |
| v021 | L3: Semantic-legal gap | Hành vi ≠ khái niệm pháp lý | Không thể | Không thể |

### Claims cho paper

> **Finding 1 (L1 — Vocabulary Gap):** Both engines fail when users use colloquial vocabulary (결혼, 친자, tiếp xúc) while legal texts use formal terminology (혼인, 친생자, nhân phẩm). This affects 2/6 failure cases (33%) and is a fundamental limitation of both lexical and semantic matching.

> **Finding 2 (L2 — Context Hijacking):** When queries contain both contextual information (nationality, names) and substantive legal questions, FTS and embedding models are misled by the dominant context terms. This is especially critical for Korean-Vietnamese cross-lingual couples who naturally mention nationalities.

> **Finding 3 (L3 — Semantic-Legal Gap):** Some failure cases require legal reasoning beyond pattern matching — connecting described behavior (isolation from family) to its legal classification (violation of personal dignity). Neither retrieval paradigm can resolve this without a legal ontology or chain-of-thought reasoning.

> **Finding 4 (L4 — Rank Threshold):** LDB's hard limit on returned articles causes edge cases where the correct article scores just below the cutoff.

### Hướng giải quyết cho future work

| Loại | Giải pháp |
|---|---|
| L1 Vocabulary gap | **Legal synonym dictionary** — map colloquial ↔ legal terms. Có thể xây từ Wikipedia hoặc legal dictionaries |
| L2 Context hijack | **Query decomposition** — tách context từ substance trước khi search |
| L3 Semantic-legal gap | **Legal ontology + chain-of-thought** — cần LLM ở bước retrieval, không chỉ ở bước generation |
| L4 Rank miss | Tăng `_COMPLEX_MAX_ARTS`, hoặc dùng hybrid score (BM25 + graph distance) |

---

*Generated: 2026-05-18 | Based on benchmark_20260518_163452.csv*
