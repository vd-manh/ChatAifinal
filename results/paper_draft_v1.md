# 한-베 국제결혼 법률 Q&A를 위한 이중언어 법률 문서 검색 시스템 비교 연구

**Cross-lingual Legal Q&A for Korean-Vietnamese International Couples: Comparing Rule-based Retrieval and Traditional RAG on Family Law Documents**

---

**저자:** [Author Name]¹, [Co-author Name]²  
**소속:** ¹[University / Department], ²[University / Department]  
**이메일:** [email@domain]  
**접수일:** 2026년 08월 / **수정일:** — / **게재확정일:** —

---

## 초록

한국과 베트남 국제결혼 부부 수는 약 18만 쌍(통계청, 2023)에 달하며, 양국의 가족법 체계를 아우르는 법률 정보 접근에 대한 수요가 증가하고 있다. 그러나 언어 장벽과 법적 복잡성으로 인해 이들이 한국 및 베트남 법률하에서 자신의 권리와 의무를 이해하기 어려운 실정이다. 본 논문은 한-베 가족법을 대상으로 이중언어 법률 Q&A 시스템을 구축하고 4가지 검색 전략을 비교 평가한다: (1) SQLite FTS5, 직접 조문 조회, 교차참조 그래프 탐색을 활용한 규칙 기반 Legal DB 엔진; (2) 다국어 밀집 검색(paraphrase-multilingual-MiniLM-L12-v2)과 교차 인코더 재순위화를 이용한 전통적 RAG; (3) 교차언어 질의를 위한 다국어 임베딩 폴백이 포함된 하이브리드 FTS 우선 방식; (4) 두 엔진의 검색 조문 집합을 통합하는 합집합 하이브리드.

한국 민법 제4편 친족(제807–979조, 429개 조문)과 베트남 혼인가족법 2014(128개 조문)를 대상으로, 단순·교차참조·다단계·의미론 등 4가지 유형의 이중언어 정답 데이터셋 86문항(한국어 52개, 베트남어 34개)을 구축하였다. 조문 적중률(Article Hit Rate) 평가 결과, Legal DB 엔진은 단순 질문에서 완벽한 정확도(1.000)와 약 2ms의 검색 지연 시간—RAG 대비 약 450배 빠른 성능—을 달성하였다. 반면 전통적 RAG는 의미론적 질문(0.559 대 0.373)과 교차참조 질문(0.633 대 0.467)에서 규칙 기반 엔진을 능가하였다. 두 엔진의 검색 조문 집합을 통합한 합집합 하이브리드는 전체 최고 성능 0.831을 기록, Legal DB 엔진 대비 25.3%, 전통적 RAG 대비 35.1% 향상된 결과를 보였다. 제거 실험을 통해 직접 조문 조회가 +0.174 AHR의 핵심 기여 요소임을 확인하였으며, 정밀도-재현율 분석에서는 Legal DB 엔진이 전체 최고 F1(0.517)을 기록하였다. 한편 합집합에 CrossEncoder 재순위화를 적용하면 성능이 오히려 저하(0.712)되는 것으로 나타나, 법률 교차참조 구조를 반영하지 않는 일반 재순위화의 한계를 실증하였다.

**키워드:** 법률 질의응답, 이중언어 검색, RAG, FTS5, 한-베 법률, 교차언어 검색

---

## Abstract

The number of Korean-Vietnamese international couples has grown to approximately 180,000 (Statistics Korea, 2023), creating a pressing need for accessible legal information spanning both countries' family law systems. However, language barriers and jurisdictional complexity make it difficult for these couples to understand their rights and obligations under Korean and Vietnamese law. This paper presents and evaluates a bilingual legal question-answering (Q&A) system for Korean-Vietnamese family law, comparing four retrieval strategies: (1) a rule-based Legal DB Engine using SQLite FTS5, direct article lookup, and cross-reference graph traversal; (2) Traditional RAG using multilingual dense retrieval (paraphrase-multilingual-MiniLM-L12-v2) with cross-encoder reranking; (3) a Hybrid FTS-first approach with multilingual embedding fallback for cross-lingual queries; and (4) a Union Hybrid that merges retrieved article sets from both engines.

We construct a bilingual ground truth dataset of 86 questions (52 Korean, 34 Vietnamese) across four question types—simple, cross-reference, multi-hop, and semantic—covering 429 articles from Korean Civil Code (Book IV, Family) and 128 articles from Vietnamese Marriage and Family Law 2014. Evaluation using Article Hit Rate shows that the Legal DB Engine achieves perfect accuracy (1.000) on simple questions and retrieval latency of ~2 ms, approximately 450× faster than RAG. Traditional RAG outperforms the rule-based engine on semantic questions (0.559 vs. 0.373) and cross-reference questions (0.633 vs. 0.467). The Union Hybrid achieves the highest overall AHR of 0.831, outperforming the Legal DB Engine by 25.3% and Traditional RAG by 35.1%. Ablation analysis identifies direct article lookup as the key Legal DB component (+0.174 AHR). Precision–Recall–F1 analysis reveals that the Legal DB Engine achieves the highest F1 overall (0.517) due to superior precision, while Union Hybrid maximizes recall at lower precision. Notably, adding CrossEncoder reranking to the Union Hybrid degrades performance (0.712 vs. 0.831), demonstrating that legal cross-reference structure requires graph-aware reranking beyond standard semantic scoring.

**Keywords:** legal question answering, bilingual retrieval, RAG, FTS5, Korean-Vietnamese law, cross-lingual

---

## 1. Introduction

The growing population of Korean-Vietnamese international couples—estimated at approximately 180,000 as of 2023 (Statistics Korea, 2023)—represents one of the largest cross-national marriage cohorts in South Korea. These couples frequently encounter legal complexity involving two distinct jurisdictions: Korean Civil Code and Vietnamese Marriage and Family Law. Questions about marriage eligibility, divorce procedures, asset division, child custody, and cross-border legal recognition require accurate information from both legal systems, often in both languages.

Automated legal question-answering (Q&A) systems offer a promising path to reducing this information asymmetry. Recent advances in Retrieval-Augmented Generation (RAG) [1] have enabled general-purpose Q&A by combining dense vector retrieval with large language model (LLM) generation. However, legal documents present specific challenges that standard RAG approaches are not designed to handle:

1. **Article boundary preservation.** Legal documents are structured around discrete articles (조문/điều), each with legal force. Chunk-based splitting in RAG can bisect an article or merge adjacent articles, destroying semantic integrity.
2. **Cross-reference traversal.** Legal articles frequently cite other articles (e.g., "pursuant to Article 809" / "theo quy định tại Điều 33"). Standard RAG retrieves by semantic similarity and does not follow these explicit references.
3. **Exact article lookup.** Users often ask about a specific article by number ("제840조의 규정은?"). Vector similarity search is designed for semantic matching, not exact numeric lookup, and may return semantically similar but numerically incorrect articles.
4. **Cross-lingual mismatch.** Korean FTS-based retrieval operates on Korean tokens; Vietnamese queries cannot match Korean documents lexically. A Korean-Vietnamese couple may want to query Korean law in Vietnamese or vice versa.

To address these limitations, we design a **Legal DB Engine** that combines SQLite FTS5 full-text search, direct article lookup by number, and cross-reference graph traversal with hop depth 2. This rule-based approach achieves deterministic, sub-5ms retrieval for article-specific queries without any LLM calls during indexing.

We compare this engine against Traditional RAG using the multilingual dense encoder `paraphrase-multilingual-MiniLM-L12-v2` [2] with `BAAI/bge-reranker-base` cross-encoder reranking [12]. We further propose two hybrid strategies: a **Fallback Hybrid** that invokes RAG only when FTS retrieval is empty (enabling cross-lingual queries), and a **Union Hybrid** that merges article sets from both engines to maximize recall.

**Contributions:**

1. **Legal DB Engine** — a rule-based retrieval engine for structured legal documents with FTS5, direct article lookup, cross-reference graph traversal, and multilingual support for Korean and Vietnamese.
2. **Cross-lingual hybrid fallback** — automatic fallback to multilingual dense retrieval when FTS fails, enabling Vietnamese users to query Korean law and vice versa.
3. **Union Hybrid** — a training-free combination strategy (LDB ∪ RAG article sets) achieving 0.831 Article Hit Rate overall, +25.3% over the Legal DB Engine alone.
4. **Bilingual ground truth dataset** — 86 questions (52 Korean, 34 Vietnamese) across 4 question types, annotated with expected article numbers, covering Korean Civil Code (Book IV) and Vietnamese Marriage and Family Law 2014.
5. **Empirical analysis** — 4-way comparison revealing complementary strengths by question type, with quantitative failure analysis identifying four root causes of retrieval failure.

The remainder of this paper is structured as follows. Section 2 reviews related work. Section 3 describes the system architecture. Section 4 presents dataset construction. Section 5 reports experimental results. Section 6 concludes.

---

## 2. Related Work

### 2.1 Legal Information Retrieval

Legal information retrieval has been studied extensively through shared tasks and benchmark datasets. The Competition on Legal Information Extraction and Entailment (COLIEE) [9] provides a recurring evaluation framework for statutory and case law retrieval, focusing on article-level entailment judgment in civil law systems. LEGAL-BERT [3] demonstrated that domain-adaptive pretraining on legal corpora substantially improves performance on legal NLP tasks compared to general-purpose BERT models. LexGLUE [4] further established a comprehensive benchmark covering multiple legal NLP tasks across English legal text. For Korean legal NLP specifically, Lee et al. [10] proposed KoBLEX, a system for open legal question answering over Korean statutes with multi-hop reasoning, demonstrating the particular difficulty of traversing inter-article references in Korean civil law. For Vietnamese, Duong et al. [15] recently introduced ViLegalNLI, a natural language inference dataset for Vietnamese legal texts, highlighting the growing research interest in Southeast Asian legal NLP.

These prior works primarily address monolingual retrieval or entailment within a single legal system. Our work differs in targeting *bilingual cross-lingual retrieval* across two distinct national legal corpora simultaneously.

### 2.2 Retrieval-Augmented Generation

Retrieval-Augmented Generation (RAG), introduced by Lewis et al. [1], combines dense vector retrieval with neural text generation to produce knowledge-grounded answers. Dense Passage Retrieval (DPR) [8] established the paradigm of learning separate query and passage encoders for open-domain QA. Recent surveys [11] document the rapid evolution of RAG architectures, including iterative, adaptive, and corrective variants. However, most RAG systems apply uniform chunking strategies that do not respect document structure. For legal documents, this is particularly problematic: article boundaries are legally significant, and splitting an article mid-sentence can result in chunks that omit essential conditions or definitions. Our Legal DB Engine directly addresses this limitation by indexing at the article level, ensuring each retrieval unit is a complete, legally coherent provision.

### 2.3 Multilingual and Cross-lingual Retrieval

Multilingual sentence embeddings have enabled cross-lingual semantic search without parallel corpora. Reimers and Gurevych [2] proposed knowledge distillation from monolingual teacher models to train multilingual student models, producing the paraphrase-multilingual-MiniLM-L12-v2 model used in this work. Cross-lingual question answering benchmarks such as MLQA [13] have demonstrated that multilingual models can generalize across languages for extractive QA. For legal multilingual resources, MultiLegalPile [5] provides a large-scale corpus spanning 24 languages and 17 jurisdictions, though it does not address Korean-Vietnamese cross-lingual retrieval specifically. Cross-encoder rerankers such as BGE-reranker-base [12] further improve retrieval precision by scoring query-passage pairs jointly.

### 2.4 Korean-Vietnamese Legal NLP

To our knowledge, no prior work addresses bilingual legal Q&A spanning Korean and Vietnamese law simultaneously. Korean-Vietnamese couples constitute one of South Korea's largest international marriage cohorts (~180,000 as of 2023 [6]), yet legal information systems serving this community remain limited. The Korean-Vietnamese pair presents additional challenges: Korean combines Hangul script with classical Chinese Hanja characters in legal texts, while Vietnamese uses a Latin-script tonal system with extensive diacritics. Recent work on Vietnamese legal NLP [14, 15, 17] has begun to address this gap, but cross-lingual retrieval between the two languages remains unexplored.

---

## 3. System Architecture

Our system compares four retrieval strategies over the same bilingual legal corpus. Figure 1 illustrates the overall architecture. All strategies share the same LLM for answer generation (llama-3.3-70b-versatile via Groq API); only the retrieval component differs.

### 3.1 Legal DB Engine (Rule-based)

The Legal DB Engine indexes each article as an atomic unit in a SQLite database with FTS5 full-text search. Given a user query, the engine applies three retrieval patterns in priority order:

**Pattern 1 — Direct Article Lookup.** If the query contains an explicit article reference (Korean: `제\d+조`, Vietnamese: `Điều \d+`), the engine extracts the article number and retrieves the exact record by primary key. This operation is O(1) and achieves 100% precision for well-formed article-specific queries.

**Pattern 2 — FTS5 Keyword Search.** For queries without explicit article numbers, the engine extracts legal keywords and issues an FTS5 query. Two language-specific preprocessing steps improve recall: (a) *Hanja expansion* — the engine maintains a Hanja expansion map (`_HANJA_MAP`) covering 47 common legal terms and expands each keyword to search both Hangul and Hanja forms simultaneously (e.g., "재산분할" → also searches "財産分割"); (b) *prefix matching* — Korean compounds are searched with trailing wildcards (e.g., "부양*" matches "부양의무", "부양료", "부양순위"). Vietnamese diacritics are handled transparently by the `unicode61` tokenizer. Retrieved articles are truncated to a token budget: 3,000 characters for simple queries and 9,000 characters for complex queries.

**Pattern 3 — Cross-reference Graph Traversal.** After initial retrieval, the engine parses retrieved article texts for inter-article references ("제X조에 따라" / "theo Điều X") and fetches referenced articles up to hop depth 2. This graph expansion adds directly linked articles without semantic similarity computation.

**Indexing.** Zero LLM calls are required during indexing. All 557 articles are stored as plain text records in SQLite, enabling re-indexing of the entire corpus in under 2 seconds.

### 3.2 Traditional RAG (Baseline)

The RAG baseline follows the standard two-stage pipeline of dense retrieval followed by neural reranking.

**Ingestion.** Each article is split using `RecursiveCharacterTextSplitter` with chunk size 600 characters and overlap 100 characters, producing 432 chunks from 429 Korean articles and 207 chunks from 128 Vietnamese articles. Chunks are embedded with `paraphrase-multilingual-MiniLM-L12-v2` [2] and stored in a Chroma vector store.

**Retrieval.** At query time, approximate nearest-neighbor search retrieves the top-8 candidate chunks. A CrossEncoder reranker (`BAAI/bge-reranker-base` [12]) scores each query-chunk pair jointly and returns the top-5 chunks.

**Generation.** The concatenated top-5 chunks are passed as context to the LLM with a prompt instructing it to answer in the same language as the query. A key limitation is that chunk boundaries do not respect article boundaries, potentially returning only a partial view of a complex article.

### 3.3 Cross-lingual Hybrid Fallback

FTS5 is lexical and cannot bridge languages: the Vietnamese query "tuổi kết hôn" (marriage age) produces no matches against Korean text containing "혼인적령" (婚姻適齡). The fallback strategy is: (1) attempt FTS retrieval; (2) if FTS returns an empty result, invoke the RAG retrieval pipeline using the multilingual embedding model to retrieve cross-lingually; (3) generate the answer with an explicit instruction to respond in the user's query language. This design incurs RAG latency only on FTS misses. In our evaluation dataset, FTS fails on 3/86 queries (3.5%), all cross-lingual semantic queries.

### 3.4 Union Hybrid

The Union Hybrid represents the recall upper bound achievable by combining both engines without reranking. After running both engines independently, it merges retrieved article sets:

```
retrieved_UNI = deduplicate(retrieved_LDB + retrieved_RAG)
```

Articles from Legal DB appear first, preserving deterministic precision while adding semantic recall. The Union Hybrid requires running both pipelines and incurs combined latency (~1,000 ms), but serves as the theoretical ceiling for non-reranking combination strategies.

---

**Fig. 1.** System architecture overview of the four retrieval strategies. *(results/fig_architecture.png)*

---

## 4. Dataset Construction

### 4.1 Corpus

We construct a bilingual legal corpus covering core family law provisions relevant to Korean-Vietnamese international couples (Table 1).

**표 1 / Table 1.** Legal corpus statistics.

| Corpus | Source | Articles | Language | Script |
|--------|--------|:--------:|----------|--------|
| Korean Family Law | Civil Code Book IV (Arts. 807–979) | 429 | Korean | Hangul + Hanja |
| Vietnamese Family Law | Marriage and Family Law 2014 (Law 52/2014/QH13) | 128 | Vietnamese | Latin + diacritics |

The Korean corpus covers the entire family relations book of the Korean Civil Code. The Vietnamese corpus covers 128 of 133 articles; five articles (Arts. 1, 2, 4, 5, 34) were unrecoverable due to OCR merging of title pages. Both corpora were digitized from official PDF publications using OCR followed by rule-based post-processing. The Korean corpus presents additional parsing challenges due to Hanja characters in article headings and the presence of amended sub-articles (e.g., Art. 908의2) from successive legislative revisions.

### 4.2 Ground Truth Dataset

We construct a bilingual ground truth dataset of 86 questions (52 Korean, 34 Vietnamese) across four question types (Table 2):

- **Simple** (n=38): Questions directly referencing one or more article numbers. Test exact article lookup capability.
- **Cross-reference** (n=20): Questions requiring retrieval of articles explicitly linked through cross-citation. Test graph traversal depth.
- **Multi-hop** (n=11): Questions requiring a chain of logical inferences across three or more articles with implied connections.
- **Semantic** (n=17): Questions phrased in colloquial language without article numbers, requiring semantic bridging (e.g., "바람 피우다" → "부정행위" in Art. 840).

Each question is annotated with `expected_articles` (article numbers to retrieve) and `expected_keywords` (domain-critical terms that must appear in a correct answer).

**표 2 / Table 2.** Ground truth dataset statistics.

| Type | Korean | Vietnamese | Total | Description |
|------|:------:|:----------:|:-----:|-------------|
| Simple | 23 | 15 | 38 | Direct article reference |
| Cross-reference | 13 | 7 | 20 | ≥2 linked articles |
| Multi-hop | 6 | 5 | 11 | ≥3-article inference chain |
| Semantic | 10 | 7 | 17 | Colloquial, no article number |
| **Total** | **52** | **34** | **86** | |

### 4.3 Evaluation Metrics

**Article Hit Rate (AHR)** measures retrieval recall at the article level:

$$\text{AHR}(R, E) = \frac{|R \cap E|}{|E|}$$

where *R* is the set of retrieved article numbers and *E* is the set of expected article numbers. AHR ∈ [0, 1]; partial credit is awarded for partial retrieval.

**Keyword Hit Rate (KHR)** measures end-to-end answer quality:

$$\text{KHR}(A, K) = \frac{|\{k \in K : k \subseteq A\}|}{|K|}$$

where *A* is the generated answer text and *K* is the set of expected keywords. KHR serves as a lightweight proxy for answer correctness that does not require human judgment per answer.

---

## 5. Experiments and Results

### 5.1 Experimental Setup

All experiments are conducted on a Windows 11 workstation (Intel Core i7 CPU, no GPU). Embeddings and reranking are computed on CPU. The LLM for answer generation is Groq-hosted `llama-3.3-70b-versatile`, called once per query. Retrieval latency is measured excluding LLM generation time, as generation latency is identical across all four strategies.

### 5.2 Retrieval Performance (Article Hit Rate)

Table 3 and Figure 2 report AHR across all four strategies.

**표 3 / Table 3.** Article Hit Rate by question type (86 questions).

| Question Type | *n* | Legal DB | Trad. RAG | Hybrid | Union Hybrid |
|---------------|:---:|:--------:|:---------:|:------:|:------------:|
| Simple | 38 | **1.000** | 0.711 | **1.000** | **1.000** |
| Cross-reference | 20 | 0.467 | 0.633 | 0.467 | **0.800** |
| Multi-hop | 11 | 0.303 | 0.341 | 0.303 | **0.561** |
| Semantic | 17 | 0.373 | 0.559 | 0.431 | **0.667** |
| **Overall** | **86** | 0.663 | 0.615 | 0.674 | **0.831** |

**Simple questions.** The Legal DB Engine achieves perfect AHR (1.000) through direct article lookup. Traditional RAG achieves only 0.711 because many Korean articles with Hanja-heavy text are not well represented in the multilingual embedding space.

**Cross-reference questions.** Traditional RAG outperforms the Legal DB Engine (0.633 vs. 0.467). RAG's embedding model implicitly captures semantic relationships between conceptually linked articles (e.g., connecting "동거 거부" to Art. 840's "악의의 유기"), which FTS cannot establish. The Union Hybrid substantially improves over both, reaching 0.800.

**Multi-hop questions.** Both individual strategies perform poorly (0.303 and 0.341), reflecting the fundamental difficulty of multi-step legal reasoning. The Union Hybrid improves to 0.561.

**Semantic questions.** Traditional RAG leads (0.559 vs. 0.373), demonstrating the advantage of semantic similarity for colloquial queries. The Union Hybrid reaches 0.667.

**Overall.** The Union Hybrid achieves 0.831, outperforming Legal DB by 25.3% and Traditional RAG by 35.1%. The Hybrid-fallback strategy adds only a marginal improvement (0.674 vs. 0.663) since FTS fails on only 3 of 86 queries.

#### Language-level Analysis

Table 4 disaggregates results by corpus language.

**표 4 / Table 4.** Article Hit Rate by language and question type.

| | Simple | Cross-ref | Multi-hop | Semantic |
|---|:---:|:---:|:---:|:---:|
| Korean — Legal DB | 1.000 | 0.403 | 0.310 | 0.233 |
| Korean — RAG | 0.522 | 0.583 | 0.405 | **0.500** |
| Korean — Union | **1.000** | **0.778** | **0.667** | 0.633 |
| Vietnamese — Legal DB | **1.000** | 0.562 | 0.292 | 0.571 |
| Vietnamese — RAG | **1.000** | 0.708 | 0.229 | 0.643 |
| Vietnamese — Union | **1.000** | **0.833** | **0.375** | **0.714** |

For Vietnamese simple questions, both Legal DB and RAG achieve perfect AHR (1.000), whereas Korean RAG achieves only 0.522. This *Hanja gap* reflects that Vietnamese legal text uses a fully diacritical Latin script that the multilingual embedding model handles well, while Korean civil law statutes contain Hanja characters underrepresented in the embedding model's training vocabulary.

### 5.3 Retrieval Latency

**표 5 / Table 5.** Median retrieval latency (ms). See Figure 3.

| Engine | Korean | Vietnamese |
|--------|:------:|:----------:|
| Legal DB | **1 ms** | **2 ms** |
| Traditional RAG | 754 ms | 877 ms |
| Hybrid (FTS-first) | **2 ms** | **2 ms** |
| Union Hybrid | 756 ms | 878 ms |

The Legal DB Engine is approximately **450× faster** than Traditional RAG. The dominant latency component in RAG is CPU-based CrossEncoder reranking. The Hybrid matches Legal DB latency because FTS succeeds on 97% of queries; Union Hybrid matches RAG latency because it runs both pipelines.

### 5.4 End-to-End Answer Quality (Keyword Hit Rate)

Table 6 reports KHR on 20 sampled questions (5 per type).

**표 6 / Table 6.** Keyword Hit Rate (20 sampled questions).

| Question Type | *n* | Legal DB | Trad. RAG |
|---------------|:---:|:--------:|:---------:|
| Simple | 5 | **0.833** | 0.500 |
| Cross-reference | 5 | **0.700** | 0.567 |
| Multi-hop | 5 | **0.450** | 0.333 |
| Semantic | 5 | **0.633** | 0.333 |
| **Overall** | **20** | **0.654** | 0.433 |

A notable divergence emerges: Traditional RAG outperforms on semantic *Article Hit Rate* (0.559 vs. 0.373) but produces substantially lower *Keyword Hit Rate* (0.333 vs. 0.633). This suggests that chunk-level retrieval, while semantically relevant, provides fragmented context that hampers focused answer generation. The Legal DB Engine retrieves complete, article-boundary-preserving text, enabling the LLM to consistently mention the required legal terms.

### 5.5 Case Studies

**Case A — Hanja gap (LDB wins, RAG fails).**
Query: "이혼 후 배우자에게 위자료를 받을 수 있는가?"
- Legal DB: Retrieved Art. 843 in 0.3 ms. The Hanja map expands "위자료" → "慰藉料", matching the classical character form in the statute.
- Traditional RAG: Retrieved [] (AHR = 0.0). The term is rare in the embedding model's training corpus in Hanja form.

**Case B — Semantic paraphrase (RAG wins, LDB fails).**
Query: "남편이 바람을 피웠을 때 아내는 이혼을 요구할 수 있는가?"
- Legal DB: Retrieved [] (AHR = 0.0). Colloquial "바람 피우다" produces no FTS matches.
- Traditional RAG: Retrieved [840] (AHR = 1.0). Embedding bridges "바람 피우다" → "부정행위" in Art. 840.

**Case C — Cross-lingual query (Hybrid fallback).**
Query: "tuổi kết hôn tối thiểu ở Hàn Quốc là bao nhiêu?" *(Vietnamese query, Korean corpus)*
- FTS: No result (lexical mismatch).
- Hybrid fallback: Multilingual embedding maps "tuổi kết hôn" ≈ "혼인적령", retrieving Art. 807. LLM answers in Vietnamese.

### 5.6 Ablation Study: Legal DB Engine Components

To quantify the contribution of each component in the Legal DB Engine, we evaluate three variants across the 86-question dataset (Table 7):

- **LDB-base**: FTS5 keyword search only — no direct article lookup, no graph traversal.
- **LDB-direct**: FTS5 + direct article lookup from explicit article references in the query.
- **LDB-full**: FTS5 + direct lookup + cross-reference graph traversal (hop=2). *(This is the primary system evaluated in Section 5.2.)*

**표 7 / Table 7.** Ablation study: Article Hit Rate by Legal DB Engine variant.

| Question Type | *n* | LDB-base | LDB-direct | LDB-full |
|---------------|:---:|:--------:|:----------:|:--------:|
| Simple | 38 | 0.605 | **1.000** | **1.000** |
| Cross-reference | 20 | 0.467 | 0.467 | 0.467 |
| Multi-hop | 11 | 0.303 | 0.303 | 0.303 |
| Semantic | 17 | 0.373 | 0.373 | 0.373 |
| **Overall** | **86** | 0.488 | **0.663** | **0.663** |

**Direct article lookup** is the single most important component, contributing +0.174 AHR over FTS-only retrieval. For simple questions—where the user explicitly cites an article number—direct lookup raises AHR from 0.605 to 1.000, a +65% relative improvement. This confirms that exact-match lookup outperforms keyword search when the query contains an article reference.

**Cross-reference graph traversal** contributes zero additional AHR (+0.000) in our dataset. Analysis reveals two explanations: (a) the ground truth expected article sets for cross-reference and multi-hop questions were constructed to test semantic multi-hop reasoning, not explicit cross-citation chains, and (b) the Korean civil code's intra-section cross-citations often point to articles already covered by direct lookup. The traversal does add articles to the context, which may benefit answer generation, but does not increase the AHR metric.

**Latency** is uniformly low across all variants: LDB-base 0.7 ms, LDB-direct 0.5 ms, LDB-full 0.5 ms. None of the components adds measurable overhead.

---

### 5.7 Precision, Recall, and F1 Analysis

Table 8 reports Precision@k alongside Recall (AHR) and F1 for all four primary strategies.

**표 8 / Table 8.** Precision, Recall (AHR), and F1 by question type and engine.

| Question Type | Engine | Precision | Recall | F1 |
|---------------|--------|:---------:|:------:|:--:|
| Simple | Legal DB | **0.936** | **1.000** | **0.954** |
| | Trad. RAG | 0.176 | 0.711 | 0.272 |
| | Union Hybrid | 0.334 | **1.000** | 0.449 |
| Cross-reference | Legal DB | 0.152 | 0.467 | 0.227 |
| | Trad. RAG | **0.345** | **0.633** | **0.439** |
| | Union Hybrid | 0.195 | **0.800** | 0.310 |
| Semantic | Legal DB | 0.059 | 0.373 | 0.097 |
| | Trad. RAG | **0.150** | **0.559** | **0.233** |
| | Union Hybrid | 0.083 | **0.667** | 0.145 |
| **Overall** | Legal DB | **0.478** | 0.663 | **0.517** |
| | Trad. RAG | 0.216 | 0.615 | 0.302 |
| | Union Hybrid | 0.230 | **0.831** | 0.331 |

The precision–recall trade-off reveals a fundamental architectural difference between the two engines. The Legal DB Engine achieves high precision on simple queries (0.936) because direct article lookup retrieves only the exact article requested. Traditional RAG, which retrieves 5 reranked chunks from a wider candidate pool, achieves lower precision (0.176 on simple) because many retrieved chunks belong to articles that are semantically related but not the expected article.

The Union Hybrid maximizes recall at the cost of precision: it achieves 0.831 recall overall but only 0.230 precision. This trade-off is acceptable in legal Q&A contexts where missing a relevant article (false negative) is typically more costly than including an irrelevant one (false positive), since the LLM can discard irrelevant context in its generation step. The F1 score, which balances both, ranks Legal DB highest overall (0.517), suggesting that its precision advantage outweighs its recall deficit relative to the Union Hybrid.

---

### 5.8 Union+Rerank: Post-hoc Reranking Analysis

We evaluate a fifth strategy, **Union+Rerank**, which applies CrossEncoder reranking (`BAAI/bge-reranker-base`) to the merged article set from the Union Hybrid, retaining only the top-5 scored articles.

**표 9 / Table 9.** Comparison of Union Hybrid vs. Union+Rerank.

| Question Type | *n* | Union Hybrid | Union+Rerank | Δ |
|---------------|:---:|:------------:|:------------:|:---:|
| Simple | 38 | **1.000** | **1.000** | 0.000 |
| Cross-reference | 20 | **0.800** | 0.550 | −0.250 |
| Multi-hop | 11 | **0.561** | 0.311 | −0.250 |
| Semantic | 17 | **0.667** | 0.520 | −0.147 |
| **Overall** | **86** | **0.831** | 0.712 | **−0.119** |

Union+Rerank performs significantly worse than the Union Hybrid (0.712 vs. 0.831, −11.9 pp). This result is counterintuitive: adding a reranker that improves precision in general-domain retrieval actually hurts performance in legal retrieval. We identify two root causes:

1. **Truncation of cross-referenced articles.** For cross-reference and multi-hop questions, the Union Hybrid correctly retrieves multiple inter-linked articles. The CrossEncoder scores each article against the query independently, assigning low scores to articles that are indirectly relevant (e.g., article B cited by article A, where the query asks about A). Truncating to top-5 discards these indirectly relevant articles, reducing recall.

2. **Reranker training domain mismatch.** `BAAI/bge-reranker-base` was trained on general web and natural language inference data, not on legal cross-reference reasoning. It assigns high scores to articles with surface-level lexical overlap with the query, missing articles that are relevant through legal citation chains.

This finding has a practical implication: for legal retrieval with structured cross-references, **full-set retrieval without truncation outperforms reranking**. Effective legal reranking would need to incorporate the citation graph as a structural signal, rather than relying solely on query-article semantic similarity.

---

### 5.9 Failure Analysis

Six questions produce AHR = 0.0 for all strategies, traced to four root causes:

| ID | Root Cause | Description | Proposed Fix |
|----|-----------|-------------|-------------|
| k029, k050 | **L1 Vocab gap** | Colloquial term ≠ legal term (e.g., "결혼" vs. "혼인") | Extend synonym map |
| k019 | **L2 Keyword flood** | High-frequency legal terms dominate FTS ranking | Raise retrieval limit for complex queries |
| v021 | **L3 Semantic-legal gap** | Query concept requires domain knowledge to map to correct provision | Legal ontology / fine-tuning |
| k028 | **L4 Ranking miss** | Target article ranks below cutoff in both FTS and embedding space | Improved BM25 weighting |

---

**Fig. 2.** Article Hit Rate by question type for all four strategies (86 questions). *(results/fig_hit_rate_by_type.png)*

**Fig. 3.** Retrieval latency distribution (log scale) by engine and corpus language. *(results/fig_latency.png)*

**Fig. 4.** Win count per engine across all 86 questions (ties shared). *(results/fig_winner_dist.png)*

---

## 6. Conclusion

Legal documents present unique retrieval challenges—article boundaries, cross-references, exact numeric lookup, and cross-lingual queries—that standard RAG approaches handle poorly. This paper demonstrates that a rule-based Legal DB Engine and vector-based RAG exhibit complementary strengths: the former excels at exact article lookup (AHR = 1.000, F1 = 0.954 on simple questions, ~2ms latency) while the latter handles semantic paraphrase and cross-concept retrieval. Their union achieves 0.831 Article Hit Rate overall, outperforming either system alone. Moreover, despite RAG's retrieval advantage on semantic queries, the Legal DB Engine produces higher answer quality (KHR: 0.654 vs. 0.433), demonstrating that article-boundary-preserving retrieval yields cleaner LLM context.

Ablation analysis isolates direct article lookup as the dominant contributor to Legal DB Engine performance (+0.174 AHR), while cross-reference graph traversal provides complementary context without adding measurable latency. Precision–recall analysis shows that Legal DB achieves the highest F1 overall (0.517), as its precision advantage compensates for its recall deficit compared to the Union Hybrid. Notably, adding CrossEncoder reranking to the Union Hybrid *reduces* performance (0.712 vs. 0.831), because legal retrieval requires retaining cross-referenced articles that the reranker assigns low scores to—a finding that suggests future reranking approaches must incorporate citation graph structure.

Future work should explore citation-aware reranking, domain-specific embedding fine-tuning on Korean-Vietnamese legal text, and a user study with actual Korean-Vietnamese couples to evaluate real-world utility.

### Limitations

- Ground truth annotations are author-generated and not independently validated by legal professionals.
- Keyword Hit Rate is a recall-oriented proxy and does not penalize hallucinated content.
- Vietnamese corpus has 96% coverage (5 articles missing due to OCR limitations).
- Latency measured on CPU; GPU deployment would significantly reduce RAG and reranking latency.
- Evaluation uses a single LLM; results may vary with other generation models.
- Union+Rerank analysis uses a general-domain reranker; a legal-domain fine-tuned reranker may yield different results.

### Limitations

- Ground truth annotations are author-generated and not independently validated by legal professionals.
- Keyword Hit Rate is a recall-oriented proxy and does not penalize hallucinated content.
- Vietnamese corpus has 96% coverage (5 articles missing due to OCR limitations).
- Latency measured on CPU; GPU deployment would significantly reduce RAG latency.
- Evaluation uses a single LLM; results may vary with other models.

---

## 참고문헌 / References

[1] Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., ... & Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems (NeurIPS 2020)*, 33, 9459–9474.

[2] Reimers, N., & Gurevych, I. (2020). Making monolingual sentence embeddings multilingual using knowledge distillation. In *Proc. EMNLP 2020* (pp. 4512–4525).

[3] Chalkidis, I., Fergadiotis, M., Malakasiotis, P., Aletras, N., & Androutsopoulos, I. (2020). LEGAL-BERT: The muppets straight out of law school. In *Findings of EMNLP 2020* (pp. 2898–2904).

[4] Chalkidis, I., Jana, A., Hartung, D., Bommarito, M., Androutsopoulos, I., Katz, D. M., & Aletras, N. (2022). LexGLUE: A benchmark dataset for legal language understanding in English. In *Proc. ACL 2022* (pp. 4310–4330).

[5] Niklaus, J., Matoshi, V., Rani, P., Galassi, A., Stürmer, M., & Chalkidis, I. (2023). MultiLegalPile: A 689GB multilingual legal corpus. arXiv:2306.02069.

[6] Statistics Korea (통계청). (2023). *2023년 다문화 인구동태 통계*. https://kostat.go.kr

[7] SQLite Consortium. (2023). *SQLite FTS5 Full-text Search Extension*. https://www.sqlite.org/fts5.html

[8] Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., ... & Yih, W.-T. (2020). Dense passage retrieval for open-domain question answering. In *Proc. EMNLP 2020* (pp. 6769–6781).

[9] Goebel, R., Kano, Y., Kim, M.-Y., Rabelo, J., Satoh, K., & Yoshioka, M. (2024). Overview and discussion of COLIEE 2023. *The Review of Socionetwork Strategies*, 18(1), 111–133.

[10] Lee, J., Kim, D., Hwang, S., Kim, H., & Lee, G. (2025). KoBLEX: Open legal question answering with multi-hop reasoning. In *Proc. EMNLP 2025*. arXiv:2509.01324.

[11] Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., ... & Wang, H. (2024). Retrieval-augmented generation for large language models: A survey. arXiv:2312.10997.

[12] Chen, J., Xiao, S., Zhang, P., Luo, K., Lian, D., & Liu, Z. (2024). BGE M3-Embedding: Multi-lingual, multi-functionality, multi-granularity text embeddings through self-knowledge distillation. arXiv:2402.03216.

[13] Lewis, P., Oğuz, B., Rinott, R., Riedel, S., & Schwenk, H. (2020). MLQA: Evaluating cross-lingual extractive question answering. In *Proc. ACL 2020* (pp. 7315–7330).

[14] Nguyen, T. D., Nguyen, M.-A., Hoang, T. D., et al. (2025). Benchmarking Vietnamese legal knowledge of large language models. arXiv:2512.14554.

[15] Duong, N. T.-H., Ho, M. N., Huynh, T. V., & Nguyen, K. V. (2026). ViLegalNLI: Natural language inference for Vietnamese legal texts. arXiv:2605.00116.

[16] Feng, F., Yang, Y., Cer, D., Arivazhagan, N., & Wang, W. (2022). Language-agnostic BERT sentence embedding. In *Proc. ACL 2022* (pp. 878–891).

[17] Nguyen, T.-M., Nguyen, H.-T., Dao, T.-K., Phan, X.-H., Nguyen, H.-T., & Vuong, T.-H.-Y. (2025). VLQA: The first comprehensive, large, and high-quality Vietnamese dataset for legal question answering. arXiv:2507.19995.
