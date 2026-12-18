"""
Generate a 2-column KCI-style Word document from paper_draft_v1.md
Output: results/paper_kci_draft_test.docx
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import re

ROOT = Path(__file__).resolve().parent.parent
OUT  = ROOT / "results" / "paper_kci_draft_test.docx"

# ── Helpers ───────────────────────────────────────────────────────────────────

def set_two_columns(section):
    """Enable 2-column layout on a section."""
    sectPr = section._sectPr
    # Remove any existing cols element first
    for existing in sectPr.findall(qn('w:cols')):
        sectPr.remove(existing)
    cols = OxmlElement('w:cols')
    cols.set(qn('w:num'), '2')
    cols.set(qn('w:space'), '425')  # ~0.3 inch gap between columns
    sectPr.append(cols)

def insert_continuous_2col_break(doc):
    """Insert a continuous section break that switches to 2-column layout.
    In OOXML, a sectPr inside a paragraph's pPr terminates the PREVIOUS section.
    The final document sectPr (already set to 2 cols) defines the NEW section.
    """
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(0)

    # Build pPr/sectPr for the ENDING single-column section
    pPr = p._p.get_or_add_pPr()
    sectPr = OxmlElement('w:sectPr')

    # Continuous break — no page break
    secType = OxmlElement('w:type')
    secType.set(qn('w:val'), 'continuous')
    sectPr.append(secType)

    # 1-column (single) for this ending section
    cols1 = OxmlElement('w:cols')
    cols1.set(qn('w:num'), '1')
    sectPr.append(cols1)

    # Page size & margins (must match document defaults)
    pgSz = OxmlElement('w:pgSz')
    pgSz.set(qn('w:w'), '11906')  # A4 width in twips (210mm)
    pgSz.set(qn('w:h'), '16838')  # A4 height in twips (297mm)
    sectPr.append(pgSz)

    pgMar = OxmlElement('w:pgMar')
    # 1.91 cm left/right = 1080 twips; 2.54 cm top/bottom = 1440 twips
    pgMar.set(qn('w:top'),    '1440')
    pgMar.set(qn('w:right'),  '1080')
    pgMar.set(qn('w:bottom'), '1440')
    pgMar.set(qn('w:left'),   '1080')
    pgMar.set(qn('w:header'), '709')
    pgMar.set(qn('w:footer'), '709')
    sectPr.append(pgMar)

    pPr.append(sectPr)
    return p

def set_margins(section, top=2.54, bottom=2.54, left=1.91, right=1.91):
    """Set page margins in cm."""
    section.top_margin    = Cm(top)
    section.bottom_margin = Cm(bottom)
    section.left_margin   = Cm(left)
    section.right_margin  = Cm(right)

def para_fmt(para, size=10, space_before=0, space_after=4, line_spacing=None, justify=True):
    fmt = para.paragraph_format
    fmt.space_before = Pt(space_before)
    fmt.space_after  = Pt(space_after)
    if line_spacing:
        from docx.shared import Pt as _Pt
        fmt.line_spacing = _Pt(line_spacing)
    if justify:
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for run in para.runs:
        run.font.size = Pt(size)
        run.font.name = 'Times New Roman'

def add_heading(doc, text, level=1, size=12, bold=True, center=False, space_before=12, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    fmt = p.paragraph_format
    fmt.space_before = Pt(space_before)
    fmt.space_after  = Pt(space_after)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    return p

def add_body(doc, text, size=10, italic=False, bold=False, indent=0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt = p.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after  = Pt(4)
    if indent:
        fmt.left_indent = Cm(indent)
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    run.italic = italic
    run.bold   = bold
    return p

def add_table_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fmt = p.paragraph_format
    fmt.space_before = Pt(8)
    fmt.space_after  = Pt(2)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(9)
    run.font.name = 'Times New Roman'

def add_simple_table(doc, headers, rows, font_size=8.5):
    """Add a simple Word table."""
    n_cols = len(headers)
    table = doc.add_table(rows=1 + len(rows), cols=n_cols)
    table.style = 'Table Grid'
    # Header row
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(font_size)
            run.font.name = 'Times New Roman'
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    # Data rows
    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.text = str(val)
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(font_size)
                run.font.name = 'Times New Roman'
            if c_idx > 0:
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    # Space after table
    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    return table

# ── Build document ─────────────────────────────────────────────────────────────

doc = Document()

# Page setup
section = doc.sections[0]
set_margins(section, top=2.54, bottom=2.54, left=1.91, right=1.91)

# ── TITLE (single column, centered) ──────────────────────────────────────────
# Title in Korean
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after  = Pt(4)
run = p.add_run("한-베 국제결혼 법률 Q&A를 위한")
run.bold = True; run.font.size = Pt(16); run.font.name = 'Times New Roman'

p2 = doc.add_paragraph()
p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
p2.paragraph_format.space_before = Pt(0)
p2.paragraph_format.space_after  = Pt(4)
run2 = p2.add_run("이중언어 법률 문서 검색 시스템 비교 연구")
run2.bold = True; run2.font.size = Pt(16); run2.font.name = 'Times New Roman'

# English subtitle
p3 = doc.add_paragraph()
p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
p3.paragraph_format.space_before = Pt(4)
p3.paragraph_format.space_after  = Pt(8)
run3 = p3.add_run("Cross-lingual Legal Q&A for Korean-Vietnamese International Couples:\nComparing Rule-based Retrieval and Traditional RAG on Family Law Documents")
run3.italic = True; run3.font.size = Pt(11); run3.font.name = 'Times New Roman'

# Author line
p4 = doc.add_paragraph()
p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
p4.paragraph_format.space_before = Pt(4)
p4.paragraph_format.space_after  = Pt(4)
run4 = p4.add_run("[Author Name]¹,  [Co-author Name]²")
run4.font.size = Pt(11); run4.font.name = 'Times New Roman'; run4.bold = True

p5 = doc.add_paragraph()
p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
p5.paragraph_format.space_before = Pt(0)
p5.paragraph_format.space_after  = Pt(2)
run5 = p5.add_run("¹[University / Department],  ²[University / Department]")
run5.font.size = Pt(9); run5.font.name = 'Times New Roman'

p6 = doc.add_paragraph()
p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
p6.paragraph_format.space_before = Pt(0)
p6.paragraph_format.space_after  = Pt(16)
run6 = p6.add_run("[email@domain]")
run6.font.size = Pt(9); run6.font.name = 'Times New Roman'

# ── HORIZONTAL RULE ───────────────────────────────────────────────────────────
p_hr = doc.add_paragraph('─' * 80)
p_hr.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_hr.paragraph_format.space_before = Pt(0)
p_hr.paragraph_format.space_after  = Pt(8)
for run in p_hr.runs:
    run.font.size = Pt(8)

# ── ABSTRACTS (single column) ─────────────────────────────────────────────────
add_heading(doc, "초록", level=1, size=11, center=True, space_before=4, space_after=4)

korean_abstract = (
    "한국과 베트남 국제결혼 부부 수는 약 18만 쌍(통계청, 2023)에 달하며, 양국의 가족법 체계를 "
    "아우르는 법률 정보 접근에 대한 수요가 증가하고 있다. 그러나 언어 장벽과 법적 복잡성으로 "
    "인해 이들이 한국 및 베트남 법률하에서 자신의 권리와 의무를 이해하기 어려운 실정이다. "
    "본 논문은 한-베 가족법을 대상으로 이중언어 법률 Q&A 시스템을 구축하고 4가지 검색 전략을 "
    "비교 평가한다: (1) SQLite FTS5, 직접 조문 조회, 교차참조 그래프 탐색을 활용한 규칙 기반 "
    "Legal DB 엔진; (2) 다국어 밀집 검색과 교차 인코더 재순위화를 이용한 전통적 RAG; "
    "(3) 교차언어 질의를 위한 다국어 임베딩 폴백이 포함된 하이브리드 FTS 우선 방식; "
    "(4) 두 엔진의 검색 조문 집합을 통합하는 합집합 하이브리드. "
    "한국 민법 제4편 친족(제807–979조, 429개 조문)과 베트남 혼인가족법 2014(128개 조문)를 대상으로, "
    "86문항(한국어 52개, 베트남어 34개)의 이중언어 정답 데이터셋을 구축하였다. "
    "조문 적중률 평가 결과, Legal DB 엔진은 단순 질문에서 완벽한 정확도(1.000)와 약 2ms의 "
    "검색 지연 시간—RAG 대비 약 450배 빠른 성능—을 달성하였다. 반면 전통적 RAG는 의미론적 "
    "질문(0.559 대 0.373)과 교차참조 질문(0.633 대 0.467)에서 규칙 기반 엔진을 능가하였다. "
    "합집합 하이브리드는 전체 최고 성능 0.831을 기록하였다."
)
add_body(doc, korean_abstract)

p_kw = doc.add_paragraph()
p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_kw.paragraph_format.space_before = Pt(4)
p_kw.paragraph_format.space_after  = Pt(12)
run_kw = p_kw.add_run("핵심어: ")
run_kw.bold = True; run_kw.font.size = Pt(9); run_kw.font.name = 'Times New Roman'
run_kw2 = p_kw.add_run("법률 질의응답, 이중언어 검색, RAG, FTS5, 한-베 법률, 교차언어 검색")
run_kw2.font.size = Pt(9); run_kw2.font.name = 'Times New Roman'

add_heading(doc, "Abstract", level=1, size=11, center=True, space_before=4, space_after=4)

english_abstract = (
    "The number of Korean-Vietnamese international couples has grown to approximately 180,000 "
    "(Statistics Korea, 2023), creating a pressing need for accessible legal information spanning "
    "both countries' family law systems. This paper presents and evaluates a bilingual legal "
    "question-answering (Q&A) system for Korean-Vietnamese family law, comparing four retrieval "
    "strategies: (1) a rule-based Legal DB Engine using SQLite FTS5, direct article lookup, and "
    "cross-reference graph traversal; (2) Traditional RAG using multilingual dense retrieval "
    "(paraphrase-multilingual-MiniLM-L12-v2) with cross-encoder reranking; "
    "(3) a Hybrid FTS-first approach with multilingual embedding fallback; and "
    "(4) a Union Hybrid that merges retrieved article sets from both engines. "
    "We construct a bilingual ground truth dataset of 86 questions (52 Korean, 34 Vietnamese) "
    "across four question types covering 429 articles from Korean Civil Code (Book IV) and "
    "128 articles from Vietnamese Marriage and Family Law 2014. The Legal DB Engine achieves "
    "perfect accuracy (1.000) on simple questions at ~2 ms latency, approximately 450× faster "
    "than RAG. Traditional RAG outperforms on semantic (0.559 vs. 0.373) and cross-reference "
    "questions (0.633 vs. 0.467). The Union Hybrid achieves the highest overall performance "
    "of 0.831, outperforming the Legal DB Engine by 25.3% and Traditional RAG by 35.1%."
)
add_body(doc, english_abstract)

p_kwe = doc.add_paragraph()
p_kwe.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_kwe.paragraph_format.space_before = Pt(4)
p_kwe.paragraph_format.space_after  = Pt(16)
run_kwe = p_kwe.add_run("Keywords: ")
run_kwe.bold = True; run_kwe.font.size = Pt(9); run_kwe.font.name = 'Times New Roman'
run_kwe2 = p_kwe.add_run("legal question answering, bilingual retrieval, RAG, FTS5, Korean-Vietnamese law, cross-lingual")
run_kwe2.font.size = Pt(9); run_kwe2.font.name = 'Times New Roman'

# ── START 2-COLUMN LAYOUT ─────────────────────────────────────────────────────
# Set the document's final section to 2-column (this covers everything after the break)
final_section = doc.sections[-1]
set_margins(final_section, top=2.54, bottom=2.54, left=1.91, right=1.91)
set_two_columns(final_section)

# Insert a continuous section break paragraph — this ends the single-column section
# for title/abstracts. Everything after this paragraph is in the 2-column section above.
insert_continuous_2col_break(doc)

# ── SECTION 1: INTRODUCTION ───────────────────────────────────────────────────
add_heading(doc, "1. Introduction", size=11, space_before=10, space_after=4)

intro_paras = [
    ("The growing population of Korean-Vietnamese international couples—estimated at approximately "
     "180,000 as of 2023 (Statistics Korea, 2023)—represents one of the largest cross-national "
     "marriage cohorts in South Korea. These couples frequently encounter legal complexity involving "
     "two distinct jurisdictions: Korean Civil Code and Vietnamese Marriage and Family Law. Questions "
     "about marriage eligibility, divorce procedures, asset division, and child custody require "
     "accurate information from both legal systems, often in both languages."),
    ("Automated legal question-answering (Q&A) systems offer a promising path to reducing this "
     "information asymmetry. Recent advances in Retrieval-Augmented Generation (RAG) [1] have "
     "enabled general-purpose Q&A by combining dense vector retrieval with large language model "
     "(LLM) generation. However, legal documents present specific challenges that standard RAG "
     "approaches are not designed to handle:"),
]
for p_text in intro_paras:
    add_body(doc, p_text)

# Numbered list of challenges
challenges = [
    "Article boundary preservation. Legal documents are structured around discrete articles "
    "(조문/điều), each with legal force. Chunk-based splitting can bisect an article, destroying semantic integrity.",
    "Cross-reference traversal. Legal articles frequently cite other articles. Standard RAG does "
    "not follow these explicit references.",
    "Exact article lookup. Users often ask about a specific article by number. Vector similarity "
    "is designed for semantic matching, not exact numeric lookup.",
    "Cross-lingual mismatch. Korean FTS-based retrieval cannot match Vietnamese queries against "
    "Korean text lexically.",
]
for i, ch in enumerate(challenges, 1):
    p_ch = doc.add_paragraph()
    p_ch.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_ch.paragraph_format.space_before = Pt(0)
    p_ch.paragraph_format.space_after  = Pt(3)
    p_ch.paragraph_format.left_indent  = Cm(0.5)
    run_num = p_ch.add_run(f"({i}) ")
    run_num.bold = True; run_num.font.size = Pt(10); run_num.font.name = 'Times New Roman'
    run_ch = p_ch.add_run(ch)
    run_ch.font.size = Pt(10); run_ch.font.name = 'Times New Roman'

add_body(doc,
    "To address these limitations, we design a Legal DB Engine that combines SQLite FTS5 "
    "full-text search, direct article lookup, and cross-reference graph traversal with hop depth 2. "
    "We compare this engine against Traditional RAG using paraphrase-multilingual-MiniLM-L12-v2 [2] "
    "with BAAI/bge-reranker-base cross-encoder reranking [12]. We further propose two hybrid "
    "strategies: a Fallback Hybrid (invokes RAG only when FTS is empty) and a Union Hybrid "
    "(merges article sets from both engines)."
)

add_heading(doc, "Contributions:", size=10, bold=True, space_before=6, space_after=2)
contribs = [
    "Legal DB Engine — rule-based retrieval with FTS5, direct article lookup, and cross-reference graph traversal.",
    "Cross-lingual hybrid fallback — automatic fallback enabling Vietnamese queries against Korean law.",
    "Union Hybrid — training-free combination (LDB ∪ RAG) achieving 0.831 Article Hit Rate, +25.3% over LDB alone.",
    "Bilingual ground truth dataset — 86 questions (52 KO, 34 VI) across 4 question types.",
    "Empirical analysis — 4-way comparison revealing complementary strengths with failure analysis.",
]
for c in contribs:
    p_c = doc.add_paragraph(style='List Bullet')
    p_c.paragraph_format.space_before = Pt(0)
    p_c.paragraph_format.space_after  = Pt(2)
    run_c = p_c.add_run(c)
    run_c.font.size = Pt(9.5); run_c.font.name = 'Times New Roman'

# ── SECTION 2: RELATED WORK ───────────────────────────────────────────────────
add_heading(doc, "2. Related Work", size=11, space_before=10, space_after=4)

add_heading(doc, "2.1 Legal Information Retrieval", size=10, space_before=6, space_after=3)
add_body(doc,
    "Legal information retrieval has been studied through shared tasks such as COLIEE [9], which "
    "provides evaluation for statutory and case law retrieval. LEGAL-BERT [3] demonstrated that "
    "domain-adaptive pretraining substantially improves legal NLP performance. LexGLUE [4] "
    "established a comprehensive benchmark across multiple legal NLP tasks. For Korean legal NLP, "
    "Lee et al. [10] proposed KoBLEX for open legal QA with multi-hop reasoning over Korean statutes. "
    "For Vietnamese, Duong et al. [15] introduced ViLegalNLI, an NLI dataset for Vietnamese legal texts. "
    "Our work differs in targeting bilingual cross-lingual retrieval across two national legal corpora."
)

add_heading(doc, "2.2 Retrieval-Augmented Generation", size=10, space_before=6, space_after=3)
add_body(doc,
    "RAG, introduced by Lewis et al. [1], combines dense vector retrieval with neural text generation. "
    "DPR [8] established the paradigm of learning separate query and passage encoders. Recent surveys "
    "[11] document the rapid evolution of RAG architectures. For legal documents, uniform chunking "
    "is particularly problematic: article boundaries are legally significant, and splitting an article "
    "mid-sentence omits essential conditions. Our Legal DB Engine directly addresses this by indexing "
    "at the article level."
)

add_heading(doc, "2.3 Multilingual and Cross-lingual Retrieval", size=10, space_before=6, space_after=3)
add_body(doc,
    "Reimers and Gurevych [2] proposed knowledge distillation to train multilingual sentence embedding "
    "models, producing paraphrase-multilingual-MiniLM-L12-v2 used in this work. Cross-lingual QA "
    "benchmarks such as MLQA [13] demonstrate generalization across languages. MultiLegalPile [5] "
    "provides a large multilingual legal corpus spanning 24 languages, though without Korean-Vietnamese "
    "cross-lingual focus. BGE-reranker-base [12] further improves retrieval precision through "
    "cross-encoder reranking."
)

add_heading(doc, "2.4 Korean-Vietnamese Legal NLP", size=10, space_before=6, space_after=3)
add_body(doc,
    "To our knowledge, no prior work addresses bilingual legal Q&A spanning Korean and Vietnamese "
    "law simultaneously. Korean combines Hangul with classical Hanja characters in legal texts, "
    "while Vietnamese uses a diacritical Latin script. Recent work on Vietnamese legal NLP [14, 15, 17] "
    "has begun to address this gap, but cross-lingual retrieval between the two languages remains "
    "unexplored."
)

# ── SECTION 3: SYSTEM ARCHITECTURE ───────────────────────────────────────────
add_heading(doc, "3. System Architecture", size=11, space_before=10, space_after=4)
add_body(doc,
    "Our system compares four retrieval strategies over the same bilingual legal corpus. Fig. 1 "
    "illustrates the architecture. All strategies share the same LLM for answer generation "
    "(llama-3.3-70b-versatile via Groq API); only the retrieval component differs."
)

add_heading(doc, "3.1 Legal DB Engine (Rule-based)", size=10, space_before=6, space_after=3)
add_body(doc,
    "The Legal DB Engine indexes each article as an atomic unit in SQLite with FTS5 full-text search. "
    "Given a query, three retrieval patterns are applied in priority order."
)
add_body(doc,
    "Pattern 1 — Direct Article Lookup. If the query contains an explicit article reference "
    "(Korean: 제\\d+조, Vietnamese: Điều \\d+), the engine retrieves the exact record by primary key. "
    "This is O(1) and achieves 100% precision for article-specific queries.",
    indent=0.3
)
add_body(doc,
    "Pattern 2 — FTS5 Keyword Search. For queries without explicit article numbers, the engine "
    "extracts legal keywords and issues an FTS5 query. Hanja expansion covers 47 legal terms "
    "(e.g., '재산분할' → also searches '財産分割'). Prefix matching handles Korean compounds. "
    "Vietnamese diacritics are handled by the unicode61 tokenizer.",
    indent=0.3
)
add_body(doc,
    "Pattern 3 — Cross-reference Graph Traversal. After initial retrieval, the engine parses "
    "article texts for inter-article references and fetches linked articles up to hop depth 2.",
    indent=0.3
)
add_body(doc,
    "Indexing requires zero LLM calls. All 557 articles are stored as plain text, enabling "
    "re-indexing of the entire corpus in under 2 seconds."
)

add_heading(doc, "3.2 Traditional RAG (Baseline)", size=10, space_before=6, space_after=3)
add_body(doc,
    "Ingestion: Each article is split with chunk size 600 characters and overlap 100 characters, "
    "producing 432 chunks from 429 Korean articles and 207 chunks from 128 Vietnamese articles. "
    "Chunks are embedded with paraphrase-multilingual-MiniLM-L12-v2 and stored in Chroma."
)
add_body(doc,
    "Retrieval: ANN search retrieves top-8 candidate chunks. A CrossEncoder reranker "
    "(BAAI/bge-reranker-base) scores each query-chunk pair jointly and returns the top-5 chunks. "
    "A key limitation is that chunk boundaries do not respect article boundaries."
)

add_heading(doc, "3.3 Cross-lingual Hybrid Fallback", size=10, space_before=6, space_after=3)
add_body(doc,
    "FTS5 is lexical and cannot bridge languages: the Vietnamese query 'tuổi kết hôn' produces "
    "no matches against Korean text containing '혼인적령'. The fallback strategy: (1) attempt FTS; "
    "(2) if empty, invoke multilingual RAG; (3) instruct LLM to respond in the query language. "
    "This incurs RAG latency only on FTS misses (3/86 queries = 3.5%)."
)

add_heading(doc, "3.4 Union Hybrid", size=10, space_before=6, space_after=3)
add_body(doc,
    "The Union Hybrid merges retrieved article sets from both engines: "
    "retrieved_UNI = deduplicate(retrieved_LDB + retrieved_RAG). "
    "LDB articles appear first, preserving deterministic precision while adding semantic recall. "
    "This serves as the theoretical recall ceiling for non-reranking combination strategies."
)

# Figure 1 placeholder
p_fig = doc.add_paragraph()
p_fig.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_fig.paragraph_format.space_before = Pt(8)
p_fig.paragraph_format.space_after  = Pt(4)
run_fig = p_fig.add_run("[Fig. 1 — System Architecture (results/fig_architecture.png)]")
run_fig.italic = True; run_fig.font.size = Pt(9); run_fig.font.name = 'Times New Roman'

p_fig_cap = doc.add_paragraph()
p_fig_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_fig_cap.paragraph_format.space_before = Pt(0)
p_fig_cap.paragraph_format.space_after  = Pt(8)
run_fc = p_fig_cap.add_run("Fig. 1. System architecture overview of the four retrieval strategies.")
run_fc.font.size = Pt(8.5); run_fc.font.name = 'Times New Roman'

# ── SECTION 4: DATASET ────────────────────────────────────────────────────────
add_heading(doc, "4. Dataset Construction", size=11, space_before=10, space_after=4)

add_heading(doc, "4.1 Corpus", size=10, space_before=6, space_after=3)
add_body(doc,
    "We construct a bilingual legal corpus covering core family law provisions relevant to "
    "Korean-Vietnamese international couples (Table 1). The Korean corpus covers the entire "
    "family relations book of the Korean Civil Code. The Vietnamese corpus covers 128 of 133 "
    "articles; five articles were unrecoverable due to OCR title-page merging."
)

# Table 1
add_table_caption(doc, "표 1 / Table 1. Legal corpus statistics.")
add_simple_table(doc,
    ["Corpus", "Source", "Articles", "Language", "Script"],
    [
        ["Korean Family Law", "Civil Code Book IV (Arts. 807–979)", "429", "Korean", "Hangul + Hanja"],
        ["Vietnamese Family Law", "Marriage & Family Law 2014 (Law 52/2014)", "128", "Vietnamese", "Latin + diacritics"],
    ]
)

add_heading(doc, "4.2 Ground Truth Dataset", size=10, space_before=6, space_after=3)
add_body(doc,
    "We construct a bilingual ground truth dataset of 86 questions (52 Korean, 34 Vietnamese) "
    "across four question types (Table 2):"
)

qt_items = [
    ("Simple (n=38):", "Questions directly referencing one or more article numbers. Tests exact article lookup."),
    ("Cross-reference (n=20):", "Questions requiring retrieval of articles linked through cross-citation. Tests graph traversal."),
    ("Multi-hop (n=11):", "Questions requiring a chain of logical inference across three or more articles."),
    ("Semantic (n=17):", "Colloquial questions without article numbers (e.g., '바람 피우다' → Art. 840)."),
]
for label, desc in qt_items:
    p_qt = doc.add_paragraph()
    p_qt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_qt.paragraph_format.space_before = Pt(0)
    p_qt.paragraph_format.space_after  = Pt(2)
    p_qt.paragraph_format.left_indent  = Cm(0.4)
    r1 = p_qt.add_run(label + " ")
    r1.bold = True; r1.font.size = Pt(9.5); r1.font.name = 'Times New Roman'
    r2 = p_qt.add_run(desc)
    r2.font.size = Pt(9.5); r2.font.name = 'Times New Roman'

# Table 2
add_table_caption(doc, "표 2 / Table 2. Ground truth dataset statistics.")
add_simple_table(doc,
    ["Type", "Korean", "Vietnamese", "Total", "Description"],
    [
        ["Simple", "23", "15", "38", "Direct article reference"],
        ["Cross-reference", "13", "7", "20", "≥2 linked articles"],
        ["Multi-hop", "6", "5", "11", "≥3-article chain"],
        ["Semantic", "10", "7", "17", "Colloquial, no art. no."],
        ["Total", "52", "34", "86", ""],
    ]
)

add_heading(doc, "4.3 Evaluation Metrics", size=10, space_before=6, space_after=3)
add_body(doc,
    "Article Hit Rate (AHR) measures retrieval recall at the article level: "
    "AHR(R, E) = |R ∩ E| / |E|, where R is the set of retrieved article numbers and E is the "
    "set of expected article numbers. AHR ∈ [0, 1]; partial credit is awarded."
)
add_body(doc,
    "Keyword Hit Rate (KHR) measures end-to-end answer quality: "
    "KHR(A, K) = |{k ∈ K : k ⊆ A}| / |K|, where A is the generated answer and K is the set "
    "of expected domain keywords. KHR is a lightweight proxy for answer correctness."
)

# ── SECTION 5: EXPERIMENTS ────────────────────────────────────────────────────
add_heading(doc, "5. Experiments and Results", size=11, space_before=10, space_after=4)

add_heading(doc, "5.1 Experimental Setup", size=10, space_before=6, space_after=3)
add_body(doc,
    "All experiments run on a Windows 11 workstation (Intel Core i7 CPU, no GPU). Embeddings "
    "and reranking are computed on CPU. The LLM is Groq-hosted llama-3.3-70b-versatile, called "
    "once per query. Retrieval latency excludes LLM generation time, which is identical across "
    "all four strategies."
)

add_heading(doc, "5.2 Retrieval Performance (Article Hit Rate)", size=10, space_before=6, space_after=3)
add_body(doc, "Table 3 and Fig. 2 report AHR across all four strategies.")

# Table 3
add_table_caption(doc, "표 3 / Table 3. Article Hit Rate by question type (86 questions).")
add_simple_table(doc,
    ["Question Type", "n", "Legal DB", "Trad. RAG", "Hybrid", "Union"],
    [
        ["Simple", "38", "1.000", "0.711", "1.000", "1.000"],
        ["Cross-reference", "20", "0.467", "0.633", "0.467", "0.800"],
        ["Multi-hop", "11", "0.303", "0.341", "0.303", "0.561"],
        ["Semantic", "17", "0.373", "0.559", "0.431", "0.667"],
        ["Overall", "86", "0.663", "0.615", "0.674", "0.831"],
    ]
)

add_body(doc,
    "Simple questions: Legal DB achieves perfect AHR (1.000) via direct article lookup. "
    "Traditional RAG achieves only 0.711 due to the Hanja gap in Korean civil law text.",
    indent=0
)
add_body(doc,
    "Cross-reference questions: RAG outperforms Legal DB (0.633 vs. 0.467). RAG's embedding "
    "implicitly captures semantic relationships that FTS cannot establish. Union Hybrid reaches 0.800.",
)
add_body(doc,
    "Semantic questions: RAG leads (0.559 vs. 0.373), demonstrating the advantage of semantic "
    "similarity for colloquial queries. Union Hybrid reaches 0.667.",
)
add_body(doc,
    "Overall: Union Hybrid achieves 0.831, outperforming Legal DB by 25.3% and RAG by 35.1%. "
    "The Fallback Hybrid adds only marginal improvement (0.674 vs. 0.663) since FTS fails on "
    "only 3 of 86 queries.",
)

add_heading(doc, "Language-level Analysis", size=10, bold=False, space_before=6, space_after=3)
add_body(doc, "Table 4 disaggregates results by corpus language.")

# Table 4
add_table_caption(doc, "표 4 / Table 4. Article Hit Rate by language and question type.")
add_simple_table(doc,
    ["", "Simple", "Cross-ref", "Multi-hop", "Semantic"],
    [
        ["KO — Legal DB", "1.000", "0.403", "0.310", "0.233"],
        ["KO — RAG",      "0.522", "0.583", "0.405", "0.500"],
        ["KO — Union",    "1.000", "0.778", "0.667", "0.633"],
        ["VI — Legal DB", "1.000", "0.562", "0.292", "0.571"],
        ["VI — RAG",      "1.000", "0.708", "0.229", "0.643"],
        ["VI — Union",    "1.000", "0.833", "0.375", "0.714"],
    ]
)
add_body(doc,
    "Vietnamese RAG achieves 1.000 on simple questions while Korean RAG achieves only 0.522. "
    "This Hanja gap reflects that Korean civil law statutes contain classical Chinese characters "
    "underrepresented in the multilingual embedding model's training vocabulary."
)

add_heading(doc, "5.3 Retrieval Latency", size=10, space_before=6, space_after=3)

# Table 5
add_table_caption(doc, "표 5 / Table 5. Median retrieval latency (ms).")
add_simple_table(doc,
    ["Engine", "Korean", "Vietnamese"],
    [
        ["Legal DB", "1 ms", "2 ms"],
        ["Traditional RAG", "754 ms", "877 ms"],
        ["Hybrid (FTS-first)", "2 ms", "2 ms"],
        ["Union Hybrid", "756 ms", "878 ms"],
    ]
)
add_body(doc,
    "The Legal DB Engine is approximately 450× faster than Traditional RAG. The dominant latency "
    "component in RAG is CPU-based CrossEncoder reranking. See Fig. 3 for the full distribution."
)

add_heading(doc, "5.4 End-to-End Answer Quality (Keyword Hit Rate)", size=10, space_before=6, space_after=3)

# Table 6
add_table_caption(doc, "표 6 / Table 6. Keyword Hit Rate (20 sampled questions).")
add_simple_table(doc,
    ["Question Type", "n", "Legal DB", "Trad. RAG"],
    [
        ["Simple", "5", "0.833", "0.500"],
        ["Cross-reference", "5", "0.700", "0.567"],
        ["Multi-hop", "5", "0.450", "0.333"],
        ["Semantic", "5", "0.633", "0.333"],
        ["Overall", "20", "0.654", "0.433"],
    ]
)
add_body(doc,
    "A notable divergence emerges: Traditional RAG outperforms on semantic Article Hit Rate "
    "(0.559 vs. 0.373) but produces substantially lower Keyword Hit Rate (0.333 vs. 0.633). "
    "Chunk-level retrieval, while semantically relevant, provides fragmented context that hampers "
    "focused answer generation. The Legal DB Engine retrieves complete, article-boundary-preserving "
    "text, enabling the LLM to consistently mention required legal terms."
)

add_heading(doc, "5.5 Case Studies", size=10, space_before=6, space_after=3)
cases = [
    ("Case A — Hanja gap (LDB wins, RAG fails).",
     "Query: '이혼 후 배우자에게 위자료를 받을 수 있는가?' "
     "Legal DB retrieved Art. 843 in 0.3 ms via Hanja expansion ('위자료' → '慰藉料'). "
     "RAG retrieved nothing (AHR = 0.0): the term is rare in its training corpus in Hanja form."),
    ("Case B — Semantic paraphrase (RAG wins, LDB fails).",
     "Query: '남편이 바람을 피웠을 때 아내는 이혼을 요구할 수 있는가?' "
     "Legal DB: empty result. RAG retrieved [840] (AHR = 1.0) by bridging '바람 피우다' → '부정행위' in Art. 840."),
    ("Case C — Cross-lingual query (Hybrid fallback).",
     "Query: 'tuổi kết hôn tối thiểu ở Hàn Quốc là bao nhiêu?' (Vietnamese → Korean corpus). "
     "FTS: no result. Hybrid fallback mapped 'tuổi kết hôn' ≈ '혼인적령', retrieving Art. 807. LLM replied in Vietnamese."),
]
for title, body in cases:
    p_case = doc.add_paragraph()
    p_case.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_case.paragraph_format.space_before = Pt(3)
    p_case.paragraph_format.space_after  = Pt(3)
    r_t = p_case.add_run(title + " ")
    r_t.bold = True; r_t.font.size = Pt(9.5); r_t.font.name = 'Times New Roman'
    r_b = p_case.add_run(body)
    r_b.font.size = Pt(9.5); r_b.font.name = 'Times New Roman'

add_heading(doc, "5.6 Ablation Study: Legal DB Engine Components", size=10, space_before=6, space_after=3)
add_body(doc,
    "We evaluate three Legal DB Engine variants to isolate each component's contribution (Table 7): "
    "(a) LDB-base — FTS5 keyword search only; "
    "(b) LDB-direct — FTS5 + direct article lookup from explicit article references; "
    "(c) LDB-full — FTS5 + direct lookup + cross-reference graph traversal (hop=2)."
)

add_table_caption(doc, "표 7 / Table 7. Ablation: Article Hit Rate by Legal DB Engine variant.")
add_simple_table(doc,
    ["Question Type", "n", "LDB-base", "LDB-direct", "LDB-full"],
    [
        ["Simple",           "38", "0.605", "1.000", "1.000"],
        ["Cross-reference",  "20", "0.467", "0.467", "0.467"],
        ["Multi-hop",        "11", "0.303", "0.303", "0.303"],
        ["Semantic",         "17", "0.373", "0.373", "0.373"],
        ["Overall",          "86", "0.488", "0.663", "0.663"],
    ]
)

add_body(doc,
    "Direct article lookup is the single most important component, contributing +0.174 AHR overall "
    "and raising simple-question AHR from 0.605 to 1.000 (+65% relative). Cross-reference graph "
    "traversal adds +0.000 AHR in our dataset: the ground truth cross-reference questions were "
    "designed to test semantic multi-hop reasoning rather than explicit citation chains. All three "
    "variants operate at sub-1ms median latency, confirming that none of the components adds "
    "measurable retrieval overhead."
)

add_heading(doc, "5.7 Precision, Recall, and F1 Analysis", size=10, space_before=6, space_after=3)
add_body(doc,
    "Table 8 presents Precision@k alongside Recall (AHR) and F1 for the three primary strategies. "
    "Precision is computed as |retrieved ∩ expected| / |retrieved|."
)

add_table_caption(doc, "표 8 / Table 8. Precision / Recall / F1 by question type.")
add_simple_table(doc,
    ["Type", "Engine", "Precision", "Recall", "F1"],
    [
        ["Simple",  "Legal DB",    "0.936", "1.000", "0.954"],
        ["",        "Trad. RAG",   "0.176", "0.711", "0.272"],
        ["",        "Union",       "0.334", "1.000", "0.449"],
        ["X-ref",   "Legal DB",    "0.152", "0.467", "0.227"],
        ["",        "Trad. RAG",   "0.345", "0.633", "0.439"],
        ["",        "Union",       "0.195", "0.800", "0.310"],
        ["Semantic","Legal DB",    "0.059", "0.373", "0.097"],
        ["",        "Trad. RAG",   "0.150", "0.559", "0.233"],
        ["",        "Union",       "0.083", "0.667", "0.145"],
        ["Overall", "Legal DB",    "0.478", "0.663", "0.517"],
        ["",        "Trad. RAG",   "0.216", "0.615", "0.302"],
        ["",        "Union",       "0.230", "0.831", "0.331"],
    ]
)

add_body(doc,
    "The Legal DB Engine achieves the highest F1 overall (0.517) due to its precision advantage on "
    "simple queries (0.936). The Union Hybrid maximizes recall (0.831) at lower precision (0.230), "
    "a trade-off that is acceptable in legal Q&A where missing a relevant article is typically "
    "more costly than including an irrelevant one. Traditional RAG achieves balanced F1 on "
    "cross-reference queries (0.439), its strongest query type."
)

add_heading(doc, "5.8 Union+Rerank: Post-hoc Reranking Analysis", size=10, space_before=6, space_after=3)
add_body(doc,
    "We evaluate a fifth strategy, Union+Rerank, which applies CrossEncoder reranking "
    "(BAAI/bge-reranker-base) to the merged Union Hybrid article set, retaining the top-5 "
    "scored articles (Table 9)."
)

add_table_caption(doc, "표 9 / Table 9. Union Hybrid vs. Union+Rerank (Article Hit Rate).")
add_simple_table(doc,
    ["Question Type", "n", "Union Hybrid", "Union+Rerank", "Δ"],
    [
        ["Simple",          "38", "1.000", "1.000", "0.000"],
        ["Cross-reference", "20", "0.800", "0.550", "−0.250"],
        ["Multi-hop",       "11", "0.561", "0.311", "−0.250"],
        ["Semantic",        "17", "0.667", "0.520", "−0.147"],
        ["Overall",         "86", "0.831", "0.712", "−0.119"],
    ]
)

add_body(doc,
    "Union+Rerank degrades performance by 11.9 pp overall (0.712 vs. 0.831). Two root causes are "
    "identified: (1) Truncation to top-5 discards cross-referenced articles scored low by the "
    "CrossEncoder because they are indirectly relevant via citation chains rather than directly "
    "lexically similar to the query. (2) The reranker (trained on general-domain data) cannot "
    "model legal citation-graph relevance. This finding implies that effective legal reranking "
    "must incorporate citation graph structure as a structural signal, not only semantic similarity."
)

add_heading(doc, "5.9 Failure Analysis", size=10, space_before=6, space_after=3)
add_body(doc,
    "Six questions produce AHR = 0.0 for all strategies, traced to four root causes: "
    "(L1) vocabulary gap—colloquial term ≠ legal term (e.g., '결혼' vs. '혼인'); "
    "(L2) keyword flood—high-frequency legal terms dominate FTS ranking; "
    "(L3) semantic-legal gap—query concept requires domain knowledge to map to correct provision; "
    "(L4) ranking miss—target article ranks below cutoff in both FTS and embedding space."
)

# Figure placeholders
for fig_num, fig_desc, fig_file in [
    (2, "Article Hit Rate by question type (86 questions).", "fig_hit_rate_by_type.png"),
    (3, "Retrieval latency distribution (log scale).", "fig_latency.png"),
    (4, "Win count per engine across all 86 questions.", "fig_winner_dist.png"),
]:
    p_fi = doc.add_paragraph()
    p_fi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fi.paragraph_format.space_before = Pt(6)
    p_fi.paragraph_format.space_after  = Pt(2)
    r_fi = p_fi.add_run(f"[Fig. {fig_num} — results/{fig_file}]")
    r_fi.italic = True; r_fi.font.size = Pt(9); r_fi.font.name = 'Times New Roman'
    p_fc = doc.add_paragraph()
    p_fc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fc.paragraph_format.space_before = Pt(0)
    p_fc.paragraph_format.space_after  = Pt(8)
    r_fc = p_fc.add_run(f"Fig. {fig_num}. {fig_desc}")
    r_fc.font.size = Pt(8.5); r_fc.font.name = 'Times New Roman'

# ── SECTION 6: CONCLUSION ─────────────────────────────────────────────────────
add_heading(doc, "6. Conclusion", size=11, space_before=10, space_after=4)
add_body(doc,
    "Legal documents present unique retrieval challenges—article boundaries, cross-references, "
    "exact numeric lookup, and cross-lingual queries—that standard RAG approaches handle poorly. "
    "This paper demonstrates that a rule-based Legal DB Engine and vector-based RAG exhibit "
    "complementary strengths: the former excels at exact article lookup (AHR = 1.000, F1 = 0.954, "
    "~2ms latency) while the latter handles semantic paraphrase and cross-concept retrieval."
)
add_body(doc,
    "Their union achieves 0.831 Article Hit Rate overall. Despite RAG's retrieval advantage on "
    "semantic queries, the Legal DB Engine produces higher answer quality (KHR: 0.654 vs. 0.433), "
    "demonstrating that article-boundary-preserving retrieval yields cleaner LLM context. "
    "Ablation analysis isolates direct article lookup as the dominant contributor (+0.174 AHR), "
    "while Precision–Recall–F1 analysis confirms Legal DB achieves the highest F1 (0.517) overall."
)
add_body(doc,
    "Notably, applying CrossEncoder reranking to the Union Hybrid degrades performance "
    "(0.712 vs. 0.831), because legal cross-reference structure requires citation-graph-aware "
    "reranking beyond standard semantic scoring. Future work should explore citation-aware "
    "reranking, domain-specific embedding fine-tuning, and a user study with Korean-Vietnamese "
    "couples to evaluate real-world utility."
)

add_heading(doc, "Limitations", size=10, bold=True, space_before=6, space_after=3)
lims = [
    "Ground truth annotations are author-generated and not independently validated by legal professionals.",
    "Keyword Hit Rate is recall-oriented and does not penalize hallucinated content.",
    "Vietnamese corpus has 96% coverage (5 articles missing due to OCR limitations).",
    "Latency measured on CPU; GPU deployment would significantly reduce RAG latency.",
    "Evaluation uses a single LLM; results may vary with other models.",
]
for lim in lims:
    p_lim = doc.add_paragraph(style='List Bullet')
    p_lim.paragraph_format.space_before = Pt(0)
    p_lim.paragraph_format.space_after  = Pt(2)
    r_lim = p_lim.add_run(lim)
    r_lim.font.size = Pt(9.5); r_lim.font.name = 'Times New Roman'

# ── REFERENCES ────────────────────────────────────────────────────────────────
add_heading(doc, "참고문헌 / References", size=11, space_before=10, space_after=4)

references = [
    "[1] Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. NeurIPS 2020, 33, 9459–9474.",
    "[2] Reimers, N., & Gurevych, I. (2020). Making monolingual sentence embeddings multilingual using knowledge distillation. EMNLP 2020, 4512–4525.",
    "[3] Chalkidis, I., Fergadiotis, M., et al. (2020). LEGAL-BERT: The muppets straight out of law school. Findings of EMNLP 2020, 2898–2904.",
    "[4] Chalkidis, I., Jana, A., et al. (2022). LexGLUE: A benchmark dataset for legal language understanding. ACL 2022, 4310–4330.",
    "[5] Niklaus, J., Matoshi, V., et al. (2023). MultiLegalPile: A 689GB multilingual legal corpus. arXiv:2306.02069.",
    "[6] Statistics Korea (통계청). (2023). 2023년 다문화 인구동태 통계. https://kostat.go.kr",
    "[7] SQLite Consortium. (2023). SQLite FTS5 Full-text Search Extension. https://www.sqlite.org/fts5.html",
    "[8] Karpukhin, V., Oğuz, B., et al. (2020). Dense passage retrieval for open-domain QA. EMNLP 2020, 6769–6781.",
    "[9] Goebel, R., Kano, Y., et al. (2024). Overview and discussion of COLIEE 2023. The Review of Socionetwork Strategies, 18(1), 111–133.",
    "[10] Lee, J., Kim, D., et al. (2025). KoBLEX: Open legal question answering with multi-hop reasoning. EMNLP 2025. arXiv:2509.01324.",
    "[11] Gao, Y., Xiong, Y., et al. (2024). Retrieval-augmented generation for LLMs: A survey. arXiv:2312.10997.",
    "[12] Chen, J., Xiao, S., et al. (2024). BGE M3-Embedding: Multi-lingual, multi-functionality embeddings. arXiv:2402.03216.",
    "[13] Lewis, P., Oğuz, B., et al. (2020). MLQA: Evaluating cross-lingual extractive QA. ACL 2020, 7315–7330.",
    "[14] Nguyen, T. D., et al. (2025). Benchmarking Vietnamese legal knowledge of LLMs. arXiv:2512.14554.",
    "[15] Duong, N. T.-H., et al. (2026). ViLegalNLI: Natural language inference for Vietnamese legal texts. arXiv:2605.00116.",
    "[16] Feng, F., Yang, Y., et al. (2022). Language-agnostic BERT sentence embedding. ACL 2022, 878–891.",
    "[17] Nguyen, T.-M., et al. (2025). VLQA: Vietnamese dataset for legal question answering. arXiv:2507.19995.",
]
for ref in references:
    p_ref = doc.add_paragraph()
    p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_ref.paragraph_format.space_before = Pt(0)
    p_ref.paragraph_format.space_after  = Pt(3)
    p_ref.paragraph_format.left_indent  = Cm(0.5)
    p_ref.paragraph_format.first_line_indent = Cm(-0.5)
    r_ref = p_ref.add_run(ref)
    r_ref.font.size = Pt(8.5); r_ref.font.name = 'Times New Roman'

# ── Save ──────────────────────────────────────────────────────────────────────
doc.save(OUT)
print(f"Saved: {OUT}")
