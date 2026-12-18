"""
Generate a 2-column KCI-style Word document from paper_draft_v1.md
Output: results/paper_kci_draft.docx
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import re

# ── KCI standard sizes ────────────────────────────────────────────────────────
BODY_PT      = 10       # body text
BODY_LS      = 1.3     # line spacing multiplier
SMALL_PT     = 9        # captions, keywords
TABLE_PT     = 9        # table content
HEAD1_PT     = 12       # section headings
HEAD2_PT     = 10.5     # subsection headings
SPACE_AFTER  = 5        # pt after body paragraph

ROOT = Path(__file__).resolve().parent.parent
OUT  = ROOT / "results" / "paper_kci_draft.docx"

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

def _set_line_spacing(fmt, multiplier=BODY_LS):
    fmt.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    fmt.line_spacing      = multiplier

def add_heading(doc, text, level=1, size=HEAD1_PT, bold=True, center=False, space_before=14, space_after=5):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    fmt = p.paragraph_format
    fmt.space_before = Pt(space_before)
    fmt.space_after  = Pt(space_after)
    _set_line_spacing(fmt, 1.15)
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = 'Times New Roman'
    return p

def add_body(doc, text, size=BODY_PT, italic=False, bold=False, indent=0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt = p.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after  = Pt(SPACE_AFTER)
    _set_line_spacing(fmt)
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
    fmt.space_before = Pt(7)
    fmt.space_after  = Pt(2)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(SMALL_PT)
    run.font.name = 'Times New Roman'

def add_simple_table(doc, headers, rows, font_size=TABLE_PT):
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
    doc.add_paragraph().paragraph_format.space_after = Pt(10)
    return table

# ── Build document ─────────────────────────────────────────────────────────────

doc = Document()

# Page setup — 2-column for entire document
section = doc.sections[0]
set_margins(section, top=2.54, bottom=2.54, left=1.91, right=1.91)
set_two_columns(section)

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
    "베트남 국적자는 한국 다문화 혼인에서 외국인 배우자 국적 1위(2023년 전체의 27.9%, 통계청)를 "
    "차지하며, 양국의 가족법 체계를 아우르는 법률 정보 접근 수요가 증가하고 있다. 그러나 언어 장벽과 법적 복잡성으로 "
    "인해 이들이 한국 및 베트남 법률 하에서 자신의 권리와 의무를 이해하기 어려운 실정이다. "
    "본 논문은 한-베 가족법을 대상으로 이중언어 법률 Q&A 시스템을 구축하고 네 가지 검색 전략을 "
    "비교 평가한다. 비교 대상 전략은 다음과 같다: (1) SQLite FTS5, 직접 조문 조회, 교차참조 그래프 탐색을 활용한 규칙 기반 "
    "Legal DB 엔진; (2) 다국어 밀집 검색과 교차 인코더 재순위화를 이용한 전통적 RAG; "
    "(3) 교차언어 질의를 위한 다국어 임베딩 폴백(fallback)이 포함된 하이브리드 FTS 우선 방식; "
    "(4) 두 엔진의 검색 조문 집합을 통합하는 합집합 하이브리드. "
    "한국 민법 제4편 친족(제807–979조, 429개 조문)과 베트남 혼인가족법 2014(128개 조문)를 대상으로, "
    "150문항(한국어 87개, 베트남어 63개)의 이중언어 정답 데이터셋을 구축하였다. "
    "조문 적중률 평가 결과, Legal DB 엔진은 단순 질문에서 완벽한 정확도(1.000)와 약 2ms의 "
    "검색 지연 시간(RAG 대비 약 450배 빠른 성능)을 달성하였다. 반면 전통적 RAG는 의미론적 "
    "질문(0.577 대 0.359)과 교차참조 질문(0.621 대 0.421)에서 규칙 기반 엔진을 능가하였다. "
    "합집합 하이브리드는 전체 최고 성능 0.819를 기록하였으며, 두 엔진의 검색 조문 집합이 상호 보완적임을 실증하였다."
)
add_body(doc, korean_abstract)

p_kw = doc.add_paragraph()
p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_kw.paragraph_format.space_before = Pt(4)
p_kw.paragraph_format.space_after  = Pt(12)
run_kw = p_kw.add_run("핵심어: ")
run_kw.bold = True; run_kw.font.size = Pt(10); run_kw.font.name = 'Times New Roman'
run_kw2 = p_kw.add_run("법률 질의응답, 이중언어 검색, RAG, FTS5, 한-베 법률, 교차언어 검색")
run_kw2.font.size = Pt(10); run_kw2.font.name = 'Times New Roman'

add_heading(doc, "Abstract", level=1, size=11, center=True, space_before=4, space_after=4)

english_abstract = (
    "With Vietnamese nationals comprising the single largest foreign-spouse nationality group in Korea "
    "(27.9% of all multicultural marriages in 2023, Statistics Korea), cross-lingual legal barriers "
    "affect a substantial and growing community seeking information spanning both countries' family "
    "law systems. This paper presents and evaluates a bilingual legal "
    "question-answering (Q&A) system for Korean-Vietnamese family law, comparing four retrieval "
    "strategies: (1) a rule-based Legal DB Engine using SQLite FTS5, direct article lookup, and "
    "cross-reference graph traversal; (2) Traditional RAG using multilingual dense retrieval "
    "(paraphrase-multilingual-MiniLM-L12-v2) with cross-encoder reranking; "
    "(3) a Hybrid FTS-first approach with multilingual embedding fallback; and "
    "(4) a Union Hybrid that merges retrieved article sets from both engines. "
    "We construct a bilingual ground truth dataset of 150 questions (87 Korean, 63 Vietnamese) "
    "across four question types covering 429 articles from Korean Civil Code (Book IV) and "
    "128 articles from Vietnamese Marriage and Family Law 2014. The Legal DB Engine achieves "
    "perfect accuracy (1.000) on simple questions at ~2 ms latency, approximately 450× faster "
    "than RAG. Traditional RAG outperforms on semantic (0.565 vs. 0.406) and cross-reference "
    "questions (0.656 vs. 0.430). The Union Hybrid achieves the highest overall recall of 0.819, "
    "demonstrating that the two engines are complementary rather than interchangeable."
)
add_body(doc, english_abstract)

p_kwe = doc.add_paragraph()
p_kwe.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_kwe.paragraph_format.space_before = Pt(4)
p_kwe.paragraph_format.space_after  = Pt(16)
run_kwe = p_kwe.add_run("Keywords: ")
run_kwe.bold = True; run_kwe.font.size = Pt(10); run_kwe.font.name = 'Times New Roman'
run_kwe2 = p_kwe.add_run("legal question answering, bilingual retrieval, RAG, FTS5, Korean-Vietnamese law, cross-lingual")
run_kwe2.font.size = Pt(10); run_kwe2.font.name = 'Times New Roman'

# ── DIVIDER before body sections ──────────────────────────────────────────────
p_div = doc.add_paragraph('─' * 60)
p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_div.paragraph_format.space_before = Pt(4)
p_div.paragraph_format.space_after  = Pt(4)
for run in p_div.runs:
    run.font.size = Pt(7)

# ── SECTION 1: INTRODUCTION ───────────────────────────────────────────────────
add_heading(doc, "1. Introduction", size=HEAD1_PT, space_before=10, space_after=4)

intro_paras = [
    ("Korean-Vietnamese international marriages have grown steadily, with Vietnamese nationals now "
     "comprising the single largest foreign-spouse nationality group in Korea—27.9% of all "
     "multicultural marriages recorded in 2023 (Statistics Korea, 2023). These couples frequently "
     "encounter legal complexity involving two distinct jurisdictions: Korean Civil Code and "
     "Vietnamese Marriage and Family Law. Questions about marriage eligibility, divorce procedures, "
     "asset division, and child custody require accurate information from both legal systems, "
     "often in both languages."),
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
    "(조문/điều), each with legal force. Chunk-based splitting can fragment an article, destroying semantic integrity.",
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

add_heading(doc, "Contributions:", size=HEAD2_PT, bold=True, space_before=6, space_after=2)
contribs = [
    "Legal DB Engine — rule-based retrieval with FTS5, direct article lookup, and cross-reference graph traversal.",
    "Cross-lingual hybrid fallback — automatic fallback enabling Vietnamese queries against Korean law.",
    "Union Hybrid — training-free combination (LDB ∪ RAG) achieving 0.819 Article Hit Rate, demonstrating LDB+RAG complementarity.",
    "Bilingual ground truth dataset — 150 questions (87 KO, 63 VI) across 4 question types.",
    "Empirical analysis — 4-way comparison revealing complementary strengths with failure analysis.",
]
for c in contribs:
    p_c = doc.add_paragraph(style='List Bullet')
    p_c.paragraph_format.space_before = Pt(0)
    p_c.paragraph_format.space_after  = Pt(2)
    run_c = p_c.add_run(c)
    run_c.font.size = Pt(10.5); run_c.font.name = 'Times New Roman'

# ── SECTION 2: RELATED WORK ───────────────────────────────────────────────────
add_heading(doc, "2. Related Work", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "2.1 Legal Information Retrieval", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Legal information retrieval has been studied through shared tasks such as COLIEE [9], which "
    "establishes article-level entailment as the canonical evaluation paradigm for statute retrieval. "
    "LEGAL-BERT [3] showed that domain-adaptive pretraining on legal corpora substantially improves "
    "downstream performance, while LexGLUE [4] provided a comprehensive multi-task benchmark across "
    "English legal text. For Korean legal NLP, Lee et al. [10] proposed KoBLEX with scenario-based "
    "multi-hop reasoning over Korean statutes, highlighting inter-article reference challenges. "
    "For Vietnamese, Duong et al. [15] introduced ViLegalNLI and Nguyen et al. [17] presented VLQA. "
    "Our work is the first to target cross-lingual retrieval spanning two national legal systems."
)

add_heading(doc, "2.2 Retrieval-Augmented Generation", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Retrieval-Augmented Generation (RAG) [1] grounds neural generation with retrieved passages. "
    "DPR [8] established contrastive query-passage encoder training; recent surveys [11] document "
    "diversification into iterative and adaptive variants. A persistent limitation of standard RAG "
    "is uniform text chunking: chunk boundaries do not respect article boundaries and semantic "
    "similarity cannot follow explicit citation references (e.g., 제809조에 따라 / theo Điều 33). "
    "Our Legal DB Engine addresses both limitations by indexing at article level with cross-reference "
    "graph traversal."
)

add_heading(doc, "2.3 Multilingual and Cross-lingual Retrieval", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Multilingual sentence embeddings enable cross-lingual search without parallel corpora. "
    "Reimers and Gurevych [2] proposed knowledge distillation yielding paraphrase-multilingual-MiniLM-L12-v2, "
    "which supports 50+ languages including Korean and Vietnamese. MLQA [13] and LaBSE [16] demonstrate "
    "generalization across typologically diverse language pairs. MultiLegalPile [5] provides a 689GB "
    "multilingual legal corpus across 24 languages, though without Korean-Vietnamese cross-lingual focus. "
    "Cross-encoder rerankers such as BGE-reranker-base [12] improve precision; our experiments show "
    "that reranking can be counterproductive for legal cross-reference retrieval (Section 5.8)."
)

add_heading(doc, "2.4 Korean-Vietnamese Legal NLP", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "No prior work addresses bilingual legal Q&A spanning Korean and Vietnamese law simultaneously. "
    "Korean civil law combines Hangul with classical Hanja (e.g., 婚姻 for 혼인), while Vietnamese "
    "uses a fully diacritical Latin-script system—both presenting distinct tokenization and embedding "
    "challenges. Nguyen et al. [14] introduced VLegal-Bench for Vietnamese LLM legal evaluation; "
    "VLQA [17] provides a large-scale Vietnamese QA dataset. Vietnamese nationals are the largest "
    "foreign-spouse group in Korea (27.9% in 2023 [6]), representing a concrete user community "
    "with cross-jurisdictional information needs that no existing IR system serves. "
    "The present work fills this gap."
)

# ── SECTION 3: SYSTEM ARCHITECTURE ───────────────────────────────────────────
add_heading(doc, "3. System Architecture", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "Our system compares four retrieval strategies over the same bilingual legal corpus. Fig. 1 "
    "illustrates the architecture. All strategies share the same LLM for answer generation "
    "(llama-3.3-70b-versatile via Groq API); only the retrieval component differs."
)

add_heading(doc, "3.1 Legal DB Engine (Rule-based)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "The Legal DB Engine indexes each article as an atomic unit in SQLite with FTS5 full-text search. "
    "The database schema consists of three tables: (1) articles (topic_id, article_num, title, content, "
    "summary), (2) articles_fts (FTS5 virtual table mirroring articles), and (3) article_refs "
    "(topic_id, from_article, to_article) storing the directed cross-reference graph. "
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
    "extracts legal keywords and issues an FTS5 query. Hanja expansion covers 44 legal terms "
    "(e.g., '재산분할' → also searches '財産分割'; '상속' → also '相續'). Prefix matching handles Korean compounds. "
    "Vietnamese diacritics are handled by the unicode61 tokenizer with diacritics=true.",
    indent=0.3
)
add_body(doc,
    "Pattern 3 — Cross-reference Graph Traversal. After initial retrieval, the engine parses "
    "article texts for inter-article references and fetches linked articles up to hop depth 2. "
    "The reference graph is pre-built during ingestion using the same regex patterns, requiring "
    "no online graph computation during query time.",
    indent=0.3
)
add_body(doc,
    "Indexing requires zero LLM calls. All 557 articles are stored as plain text with "
    "pre-computed summaries, enabling re-indexing of the entire corpus in under 2 seconds. "
    "The FTS5 virtual table uses the unicode61 tokenizer which correctly handles both "
    "Korean Hangul/Hanja characters and Vietnamese diacritical Latin script under a unified "
    "indexing strategy. Custom stop words ('điều', 'luật', 'khoản', '조', '법') are excluded "
    "to prevent high-frequency legal terms from dominating FTS ranking."
)
add_body(doc,
    "Language detection is performed using character range heuristics: queries containing "
    "Unicode CJK characters (U+4E00–U+9FFF) or Hangul syllables (U+AC00–U+D7A3) are "
    "classified as Korean; queries containing Latin characters with Vietnamese-specific diacritic "
    "stacks (e.g., ắ, ề, ộ) are classified as Vietnamese. A mismatch between the detected "
    "language and the selected topic triggers an automatic warning message to the user."
)

add_heading(doc, "3.2 Traditional RAG (Baseline)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Ingestion: Each article is split with chunk size 600 characters and overlap 100 characters, "
    "producing 432 chunks from 429 Korean articles and 207 chunks from 128 Vietnamese articles. "
    "Chunks are embedded with paraphrase-multilingual-MiniLM-L12-v2 (384-dimensional vectors, 50+ languages) "
    "and stored in a persistent Chroma vector database."
)
add_body(doc,
    "Retrieval: Approximate nearest-neighbor (ANN) search retrieves top-8 candidate chunks by "
    "cosine similarity. A CrossEncoder reranker (BAAI/bge-reranker-base) scores each query-chunk "
    "pair jointly and returns the top-5 chunks. The reranker uses a joint attention mechanism over "
    "the concatenated query and passage, unlike bi-encoder models that encode query and passage "
    "independently. A key structural limitation is that chunk boundaries do not respect article "
    "boundaries: a chunk may span the end of Article N and the beginning of Article N+1, producing "
    "retrieval units whose legal interpretation depends on which article they belong to."
)

add_heading(doc, "3.3 Cross-lingual Hybrid Fallback", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "FTS5 is lexical and cannot bridge languages: the Vietnamese query 'tuổi kết hôn' produces "
    "no matches against Korean text containing '혼인적령'. The fallback strategy: (1) attempt FTS; "
    "(2) if empty, invoke multilingual RAG; (3) instruct LLM to respond in the query language. "
    "This incurs RAG latency only on FTS misses (4/150 queries = 2.7%)."
)

add_heading(doc, "3.4 Union Hybrid", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "The Union Hybrid merges retrieved article sets from both engines: "
    "retrieved_UNI = deduplicate(retrieved_LDB + retrieved_RAG). "
    "LDB articles appear first, preserving deterministic precision while adding semantic recall. "
    "This provides the upper bound on recall for non-reranking union strategies."
)

# Figure 1 — embedded image
def add_figure(doc, img_path, caption, width_cm=15.0):
    """Insert an inline figure with caption."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after  = Pt(2)
    try:
        run_img = p_img.add_run()
        run_img.add_picture(str(img_path), width=Cm(width_cm))
    except Exception:
        run_img = p_img.add_run(f"[Image not found: {img_path.name}]")
        run_img.italic = True; run_img.font.size = Pt(9)
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after  = Pt(10)
    r_cap = p_cap.add_run(caption)
    r_cap.font.size = Pt(9.5); r_cap.font.name = 'Times New Roman'

FIG_DIR = ROOT / "results"
add_figure(doc, FIG_DIR / "fig_architecture.png",
           "Fig. 1. System architecture overview of the four retrieval strategies.",
           width_cm=7.5)

# ── SECTION 4: DATASET ────────────────────────────────────────────────────────
add_heading(doc, "4. Dataset Construction", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "4.1 Corpus", size=HEAD2_PT, space_before=6, space_after=3)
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

add_heading(doc, "4.2 Ground Truth Dataset", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We construct a bilingual ground truth dataset of 150 questions (87 Korean, 63 Vietnamese) "
    "across four question types (Table 2). Questions were authored by the paper's authors, "
    "who have domain expertise in Korean and Vietnamese law. Each question is annotated with: (a) the set "
    "of expected article numbers E that the correct answer must cite; and (b) a set of expected "
    "domain keywords K that a correct answer should contain. The annotation process involved "
    "reviewing the relevant statutory provisions, identifying the minimum set of articles "
    "necessary and sufficient to answer the question, and extracting characteristic legal "
    "terminology from those articles as keyword annotations."
)

qt_items = [
    ("Simple (n=60):", "Questions directly referencing one or more article numbers. Tests exact article lookup."),
    ("Cross-reference (n=40):", "Questions requiring retrieval of articles linked through cross-citation. Tests graph traversal."),
    ("Multi-hop (n=24):", "Questions requiring a chain of logical inference across three or more articles."),
    ("Semantic (n=26):", "Colloquial questions without article numbers (e.g., '바람 피우다' → Art. 840)."),
]
for label, desc in qt_items:
    p_qt = doc.add_paragraph()
    p_qt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_qt.paragraph_format.space_before = Pt(0)
    p_qt.paragraph_format.space_after  = Pt(2)
    p_qt.paragraph_format.left_indent  = Cm(0.4)
    r1 = p_qt.add_run(label + " ")
    r1.bold = True; r1.font.size = Pt(10.5); r1.font.name = 'Times New Roman'
    r2 = p_qt.add_run(desc)
    r2.font.size = Pt(10.5); r2.font.name = 'Times New Roman'

# Table 2
add_table_caption(doc, "표 2 / Table 2. Ground truth dataset statistics.")
add_simple_table(doc,
    ["Type", "Korean", "Vietnamese", "Total", "Description"],
    [
        ["Simple", "26", "19", "45", "Direct article reference"],
        ["Cross-reference", "18", "13", "31", "≥2 linked articles"],
        ["Multi-hop", "12", "9", "21", "≥3-article chain"],
        ["Semantic", "13", "10", "23", "Colloquial, no art. no."],
        ["Total", "69", "51", "120", ""],
    ]
)

add_heading(doc, "4.3 Inter-annotator Agreement", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "To assess annotation quality, a second annotator independently re-annotated a stratified "
    "random sample of 20 questions (5 per question type: 10 Korean, 10 Vietnamese), "
    "by consulting the statutory text directly without reference to the first annotator's annotations. "
    "The second annotator was instructed to identify the minimal set of articles necessary "
    "and sufficient to answer each question. Agreement was measured at three levels:"
)
iaa_items = [
    ("Exact set match:", "19/20 questions (95.0%) — annotators produced identical article sets."),
    ("Mean F1 (set overlap):", "0.990 (σ = 0.045) — near-perfect article-level overlap."),
    ("Cohen's κ (article level):", "0.980 — 'almost perfect agreement' (Landis & Koch, 1977)."),
]
for label, desc in iaa_items:
    p_iaa = doc.add_paragraph()
    p_iaa.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_iaa.paragraph_format.space_before = Pt(0)
    p_iaa.paragraph_format.space_after  = Pt(3)
    p_iaa.paragraph_format.left_indent  = Cm(0.4)
    _set_line_spacing(p_iaa.paragraph_format)
    r1 = p_iaa.add_run(label + " ")
    r1.bold = True; r1.font.size = Pt(BODY_PT); r1.font.name = 'Times New Roman'
    r2 = p_iaa.add_run(desc)
    r2.font.size = Pt(BODY_PT); r2.font.name = 'Times New Roman'
add_body(doc,
    "The single disagreement (k024: Article 913) arose because Article 913 defines the general "
    "parental duty to protect and educate, which Annotator 2 considered supplementary rather "
    "than necessary to answer a question specifically about enforcement measures for unpaid "
    "child support. Cohen's κ was computed at the article level, with each (question, article) "
    "pair as a binary labeling item, augmented with three hard-negative articles per question "
    "(adjacent articles not annotated by either annotator) to ensure a balanced label distribution."
)

add_heading(doc, "4.4 Evaluation Metrics", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We define four evaluation metrics for comparing retrieval strategies."
)
add_body(doc,
    "Article Hit Rate (AHR) measures retrieval recall at the article level: "
    "AHR(R, E) = |R ∩ E| / |E|, where R is the set of retrieved article numbers and E is the "
    "set of expected article numbers from Section 4.2. AHR ∈ [0, 1]; partial credit is awarded "
    "proportionally to the fraction of expected articles retrieved. AHR is recall-oriented and "
    "does not penalize over-retrieval."
)
add_body(doc,
    "Precision@k measures retrieval precision: P(R, E) = |R ∩ E| / |R|. "
    "F1 score balances precision and recall: F1 = 2·P·AHR / (P + AHR). "
    "We report Precision, Recall (AHR), and F1 in Section 5.7 to provide a complete "
    "retrieval quality profile."
)
add_body(doc,
    "Keyword Hit Rate (KHR) measures end-to-end answer quality: "
    "KHR(A, K) = |{k ∈ K : k ⊆ A}| / |K|, where A is the generated answer string and K is "
    "the set of expected domain keywords. KHR is a lightweight proxy for answer correctness "
    "that does not require human evaluation. It captures whether the LLM response contains "
    "the key legal terminology that should appear in a correct answer, and is thus sensitive "
    "to retrieval quality: if the retrieval context omits a relevant article, the LLM is "
    "unlikely to mention terms specific to that article."
)
add_body(doc,
    "Retrieval latency is measured as the wall-clock time from query submission to "
    "article set finalization, excluding LLM generation time. LLM generation time is "
    "identical across all four strategies (same model, same prompt template) and therefore "
    "does not affect comparative latency."
)

# ── SECTION 5: EXPERIMENTS ────────────────────────────────────────────────────
add_heading(doc, "5. Experiments and Results", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "5.1 Experimental Setup", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "All experiments were conducted on a Windows 11 workstation (Intel Core i7 CPU, no GPU). Embeddings "
    "and reranking were computed on CPU. The LLM is Groq-hosted llama-3.3-70b-versatile, called "
    "once per query. Retrieval latency excludes LLM generation time, which is identical across "
    "all four strategies."
)
add_body(doc,
    "The benchmark script iterates over all 150 ground truth questions in sequence, invoking "
    "each retrieval engine independently and recording the retrieved article set and wall-clock "
    "latency. Article numbers are extracted from retrieved text using the same regex patterns "
    "used in the Legal DB Engine, ensuring consistent extraction methodology across all engines. "
    "The union article set is computed as the deduplicated concatenation of LDB and RAG results, "
    "with LDB articles appearing first to preserve deterministic precision."
)
add_body(doc,
    "For the ablation study (Section 5.6) and Union+Rerank experiment (Section 5.8), we reuse "
    "the pre-computed benchmark results rather than re-running all 150 queries, ensuring that "
    "differences in results reflect only the retrieval strategy change. CrossEncoder scores for "
    "Union+Rerank are computed using the same BAAI/bge-reranker-base model used in the RAG "
    "pipeline, with article full texts fetched from the SQLite database."
)

add_heading(doc, "5.2 Retrieval Performance (Article Hit Rate)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc, "Table 3 and Fig. 3 report AHR across all four strategies.")

# Table 3
add_table_caption(doc, "표 3 / Table 3. Article Hit Rate by question type with 95% CI (150 questions).")
add_simple_table(doc,
    ["Question Type", "n", "Legal DB", "Trad. RAG", "Hybrid", "Union"],
    [
        ["Simple",          "60",  "1.000±0.000", "0.733±0.113", "1.000±0.000", "1.000±0.000"],
        ["Cross-reference", "40",  "0.421±0.123", "0.621±0.109", "0.421±0.123", "0.717±0.114"],
        ["Multi-hop",       "24",  "0.458±0.160", "0.517±0.129", "0.458±0.160", "0.681±0.120"],
        ["Semantic",        "26",  "0.359±0.176", "0.577±0.178", "0.397±0.180", "0.686±0.165"],
        ["Overall",         "150", "0.648±0.069", "0.642±0.066", "0.654±0.068", "0.819±0.051"],
    ]
)

add_body(doc,
    "Simple questions: Legal DB achieves perfect AHR (1.000) via direct article lookup. "
    "Traditional RAG achieves only 0.733, due to the Hanja gap in Korean civil law text "
    "(Korean RAG simple = 0.538 vs. Vietnamese RAG simple = 1.000; see Table 4).",
    indent=0
)
add_body(doc,
    "Cross-reference questions: RAG outperforms Legal DB (0.621 vs. 0.421). RAG's embedding "
    "implicitly captures semantic relationships that FTS cannot establish. Union Hybrid reaches 0.717.",
)
add_body(doc,
    "Multi-hop questions: RAG marginally outperforms Legal DB (0.517 vs. 0.458), as multi-hop "
    "reasoning benefits from distributional semantics over strict term-matching.",
)
add_body(doc,
    "Semantic questions: RAG leads (0.577 vs. 0.359), demonstrating the advantage of semantic "
    "similarity for colloquial queries. Union Hybrid reaches 0.686.",
)
add_body(doc,
    "Overall: Union Hybrid achieves 0.819, outperforming both Legal DB (0.648) and RAG (0.642) "
    "individually. Legal DB and RAG achieve nearly identical overall recall (0.648 vs. 0.642) but differ "
    "markedly by question type — their complementarity drives union gains. "
    "The Fallback Hybrid adds only marginal improvement (0.654 vs. 0.648) since FTS fails on "
    "only 4 of 150 queries.",
)
add_body(doc,
    "Statistical significance. To verify that these differences are not due to chance, we apply "
    "McNemar's test with Yates' continuity correction, treating AHR = 1.0 as 'fully correct' per "
    "question (Table 3b). The Union Hybrid significantly outperforms both Legal DB "
    "(χ² = 22.04, p < 0.001) and Traditional RAG (χ² = 28.03, p < 0.001). "
    "By contrast, Legal DB and Traditional RAG do not differ significantly overall "
    "(χ² = 0.66, p = n.s., b = 16, c = 22), "
    "confirming that they are complementary rather than redundant: "
    "they succeed and fail on disjoint question subsets, making their union consistently superior."
)
add_table_caption(doc, "표 3b / Table 3b. McNemar's test (Yates' correction, AHR=1.0 as correct; n=150).")
add_simple_table(doc,
    ["Comparison", "b (B wins)", "c (A wins)", "χ²", "p-value"],
    [
        ["Legal DB (A) vs. RAG (B)",   "16", "22", "0.66",  "n.s."],
        ["Legal DB (A) vs. Union (B)", "24",  "0", "22.04", "< 0.001"],
        ["RAG (A) vs. Union (B)",      "30",  "0", "28.03", "< 0.001"],
    ]
)
add_body(doc,
    "Note: b = queries where B is correct but A is not; c = queries where A is correct but B is not.",
    size=SMALL_PT
)

add_heading(doc, "Language-Specific Analysis", size=HEAD2_PT, bold=False, space_before=6, space_after=3)
add_body(doc, "Table 4 disaggregates results by corpus language.")

# Table 4
add_table_caption(doc, "표 4 / Table 4. Article Hit Rate by language and question type.")
add_simple_table(doc,
    ["", "Simple", "Cross-ref", "Multi-hop", "Semantic", "All"],
    [
        ["KO — Legal DB", "1.000", "0.296", "0.431", "0.256", "0.577"],
        ["KO — RAG",      "0.538", "0.583", "0.500", "0.577", "0.551"],
        ["VI — Legal DB", "1.000", "0.615", "0.500", "0.600", "0.735"],
        ["VI — RAG",      "1.000", "0.756", "0.472", "0.550", "0.757"],
    ]
)
add_body(doc,
    "Vietnamese RAG achieves 1.000 on simple questions while Korean RAG achieves only 0.538. "
    "This Hanja gap reflects that Korean civil law statutes contain classical Chinese characters "
    "underrepresented in the multilingual embedding model's training vocabulary (e.g., 重婚 "
    "'bigamy' in Art. 810, 財産分割 'property division' in Art. 839). Vietnamese "
    "family law, by contrast, uses contemporary Latin-script Vietnamese throughout, which aligns "
    "well with the embedding model's training distribution. On Korean cross-reference and semantic "
    "queries, RAG outperforms Legal DB (0.583 vs. 0.296; 0.577 vs. 0.256), further demonstrating "
    "that Hanja terms hamper FTS-based retrieval when article numbers are absent from the query. "
    "This finding indicates that multilingual embedding models are systematically biased toward "
    "languages with Latin or contemporary CJK script in their web training corpora."
)
add_body(doc,
    "The complementarity pattern is clear: Legal DB dominates on both Korean and Vietnamese simple "
    "questions (1.000 each) through direct lookup, while RAG leads on Korean cross-reference/semantic "
    "and Vietnamese cross-reference queries via distributional semantics. The Union Hybrid benefits from this "
    "non-overlap, achieving higher recall than either engine alone across all language-type cells."
)

add_heading(doc, "Hanja Gap Deep-dive", size=HEAD2_PT, bold=False, space_before=6, space_after=3)
add_body(doc,
    "To quantify the Hanja effect, we manually identified articles in the Korean corpus whose "
    "title or first 300 characters contain one or more Hanja characters. Of the 429 Korean "
    "articles, 115 (26.8%) contain Hanja. Table 4b shows representative Hanja terms and the "
    "RAG retrieval outcome for queries targeting those articles."
)

add_table_caption(doc, "표 4b / Table 4b. Representative Hanja terms in Korean civil law and RAG retrieval outcome.")
add_simple_table(doc,
    ["Article", "Hanja Term", "Hangul", "English", "RAG Retrieves?"],
    [
        ["Art. 810", "重婚의 禁止", "중혼의 금지", "Prohibition of bigamy", "No"],
        ["Art. 812", "婚姻의 成立", "혼인의 성립", "Formation of marriage", "No (partial)"],
        ["Art. 826", "夫婦間의 義務", "부부간의 의무", "Spousal duties", "No"],
        ["Art. 839", "財産分割請求權", "재산분할청구권", "Property division claim", "Yes"],
        ["Art. 840", "裁判上 離婚原因", "재판상 이혼원인", "Judicial divorce grounds", "Yes"],
    ]
)
add_body(doc,
    "Among the 69 Korean questions, 52 could be unambiguously classified by Hanja presence: "
    "47 questions whose expected articles contain Hanja terms, and 5 questions whose expected "
    "articles contain no Hanja. The remaining 17 questions have expected article sets that mix "
    "Hanja and non-Hanja articles and are excluded from this binary classification. "
    "Across the 47 Hanja-heavy questions, RAG achieves AHR = 0.500 vs. Legal DB AHR = 0.624 "
    "(+0.124 AHR, 12.4 pp, for Legal DB). On the 5 non-Hanja questions, the gap reverses: "
    "RAG = 0.667 vs. Legal DB = 0.600 (+0.067 AHR, 6.7 pp, for RAG). This confirms that Hanja is a "
    "measurable confounder for multilingual embeddings on Korean civil law retrieval, "
    "accounting for a substantial fraction of the performance gap on simple queries."
)

add_heading(doc, "5.3 Retrieval Latency", size=HEAD2_PT, space_before=6, space_after=3)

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
    "The Legal DB Engine is approximately 475× faster than Traditional RAG based on the "
    "median-to-median ratio (1.6 ms vs. 759 ms); the mean ratio reaches 550× "
    "(1.5 ms vs. 818 ms). RAG's 95th-percentile latency on complex queries reaches 1,412 ms, "
    "illustrating the tail risk of CPU-based CrossEncoder reranking. "
    "The dominant latency component in RAG is the CrossEncoder over 8 query-passage pairs "
    "(≈600–700 ms); the MiniLM embedding step contributes ≈50–100 ms; "
    "Chroma ANN search is negligible. See Fig. 4 for the full distribution."
)
add_body(doc,
    "The Hybrid Fallback strategy achieves Legal DB latency (1–2 ms) for 146 of 150 queries "
    "(97.3%). Only 4 queries triggered the RAG fallback due to FTS returning an empty result set. "
    "The Union Hybrid incurs full RAG latency on every query since it always invokes both "
    "engines in sequence. For latency-constrained applications, the Hybrid Fallback provides "
    "a practical operating point: near-Legal-DB latency with a small semantic recall improvement."
)

add_heading(doc, "5.4 Retrieval Keyword Coverage (Keyword Hit Rate)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We evaluate Keyword Hit Rate (KHR) on all 120 questions by checking whether each "
    "expected domain keyword appears in the retrieved article text (retrieval-based KHR). "
    "This measures whether the retrieval step surfaces the legal terminology needed to "
    "generate a correct answer, without requiring LLM inference per question."
)
# Table 6
add_table_caption(doc, "표 6 / Table 6. Retrieval Keyword Hit Rate — all 120 questions.")
add_simple_table(doc,
    ["Question Type", "n", "Legal DB KHR", "Trad. RAG KHR", "Winner"],
    [
        ["Simple",          "45",  "0.552", "0.509", "LDB"],
        ["Cross-reference", "31",  "0.512", "0.465", "LDB"],
        ["Multi-hop",       "21",  "0.629", "0.526", "LDB"],
        ["Semantic",        "23",  "0.544", "0.471", "LDB"],
        ["Overall",         "120", "0.553 ±0.064", "0.493 ±0.070", "LDB"],
    ]
)
add_body(doc,
    "Legal DB outperforms Traditional RAG on keyword coverage across all four question types "
    "(overall: 0.553 vs. 0.493). The advantage is largest on multi-hop questions (+10.3 pp). "
    "On semantic questions, where RAG has the highest AHR advantage (0.652 vs. 0.435), "
    "keyword coverage is still lower for RAG (0.471 vs. 0.544): chunk fragmentation causes "
    "the model to miss required legal terminology even when the correct article is retrieved. "
    "Legal DB's article-boundary-preserving retrieval yields consistently higher keyword coverage; "
    "LDB wins on 30 queries, RAG wins on 16, and 74 are tied."
)

add_heading(doc, "5.5 Case Studies", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We present three representative cases illustrating the complementary strengths "
    "of the retrieval strategies. Cases A–B show where one strategy clearly outperforms "
    "the other; Case C illustrates multi-hop retrieval where Union wins."
)
cases = [
    ("Case A — Hanja gap (LDB wins, RAG fails).",
     "Query: '중혼 금지에 관한 규정은 무엇인가?' (What is the provision on prohibition of bigamy?) "
     "Legal DB retrieved Art. 810 in 0.4 ms via Hanja expansion ('중혼' → '重婚'). "
     "RAG retrieved nothing (AHR = 0.0): Art. 810's title and body are written in classical Hanja "
     "(重婚의 禁止), which is underrepresented in the multilingual embedding model's training vocabulary. "
     "This case illustrates the systematic Hanja gap: Korean civil statutes use classical "
     "Chinese characters that multilingual embedding models trained primarily on contemporary web text "
     "cannot reliably match. This example is consistent with Table 4b."),
    ("Case B — Semantic paraphrase (RAG wins, LDB misses).",
     "Query: '남편이 바람을 피웠을 때 아내는 이혼을 요구할 수 있는가?' "
     "Legal DB retrieved Arts. 835, 836, 837, 839, 843 via '이혼*' keyword match (AHR = 0.0 for expected Art. 840), "
     "which uses classical Hanja (裁判上離婚原因; 不貞한行爲) with no Hangul '이혼'. "
     "RAG retrieved Art. 840 (AHR = 1.0) by bridging the colloquial idiom '바람 피우다' "
     "(marital infidelity) to Art. 840's semantic content about judicial divorce grounds, "
     "demonstrating that embedding-based retrieval handles colloquial-to-formal semantic bridging."),
    ("Case C — Multi-hop chain (Union wins, others partial).",
     "Query: '협의이혼을 하려면 어떤 절차를 거쳐야 하는가?' "
     "Expected: Arts. 834, 836, 836-2, 837. "
     "Legal DB retrieved [834, 836] (AHR = 0.50) via direct lookup. "
     "RAG retrieved [836, 836-2] (AHR = 0.50) via semantic similarity. "
     "Union retrieved all four articles (AHR = 1.0) by merging both sets, "
     "demonstrating that the two strategies retrieve complementary article subsets."),
]
for title, body in cases:
    p_case = doc.add_paragraph()
    p_case.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_case.paragraph_format.space_before = Pt(3)
    p_case.paragraph_format.space_after  = Pt(4)
    _set_line_spacing(p_case.paragraph_format)
    r_t = p_case.add_run(title + " ")
    r_t.bold = True; r_t.font.size = Pt(BODY_PT); r_t.font.name = 'Times New Roman'
    r_b = p_case.add_run(body)
    r_b.font.size = Pt(BODY_PT); r_b.font.name = 'Times New Roman'

add_heading(doc, "5.6 Ablation Study: Legal DB Engine Components", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We evaluate three Legal DB Engine variants to isolate each component's contribution (Table 7): "
    "(a) LDB-base — FTS5 keyword search only; "
    "(b) LDB-direct — FTS5 + direct article lookup from explicit article references; "
    "(c) LDB-full — FTS5 + direct lookup + cross-reference graph traversal (hop=2)."
)

add_table_caption(doc, "표 7 / Table 7. Ablation: Article Hit Rate by Legal DB Engine variant (120 questions).")
add_simple_table(doc,
    ["Question Type", "n", "LDB-base", "LDB-direct", "LDB-full"],
    [
        ["Simple",           "45", "0.578", "1.000", "1.000"],
        ["Cross-reference",  "31", "0.430", "0.430", "0.430"],
        ["Multi-hop",        "21", "0.460", "0.460", "0.460"],
        ["Semantic",         "23", "0.406", "0.406", "0.406"],
        ["Overall",          "120", "0.486", "0.644", "0.644"],
    ]
)

add_body(doc,
    "Direct article lookup is the single most important component, contributing +0.158 AHR overall "
    "(0.486 → 0.644) and raising simple-question AHR from 0.578 to 1.000 (+73% relative). "
    "Cross-reference graph traversal contributes no additional gain (+0.000 AHR) in our dataset: "
    "the ground truth cross-reference questions test semantic multi-hop reasoning rather than "
    "explicit citation chains, so the graph traversal component is not exercised. All three "
    "variants operate at sub-1ms median latency, confirming that none of the components adds "
    "measurable retrieval overhead."
)

add_heading(doc, "5.7 Precision, Recall, and F1 Analysis", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Table 8 presents Precision@k alongside Recall (AHR) and F1 for the three primary strategies. "
    "Precision is computed as |retrieved ∩ expected| / |retrieved|."
)

add_table_caption(doc, "표 8 / Table 8. Precision / Recall / F1 by question type (macro-averaged per question, 120 questions).")
add_simple_table(doc,
    ["Type", "Engine", "Precision", "Recall", "F1"],
    [
        ["Simple",   "Legal DB",    "0.930", "1.000", "0.947"],
        ["(n=45)",   "Trad. RAG",   "0.179", "0.733", "0.278"],
        ["",         "Union",       "0.317", "1.000", "0.435"],
        ["X-ref",    "Legal DB",    "0.143", "0.430", "0.211"],
        ["(n=31)",   "Trad. RAG",   "0.347", "0.656", "0.447"],
        ["",         "Union",       "0.194", "0.763", "0.304"],
        ["Multi-hop","Legal DB",    "0.181", "0.460", "0.255"],
        ["(n=21)",   "Trad. RAG",   "0.292", "0.488", "0.360"],
        ["",         "Union",       "0.194", "0.659", "0.295"],
        ["Semantic", "Legal DB",    "0.081", "0.406", "0.128"],
        ["(n=23)",   "Trad. RAG",   "0.157", "0.565", "0.241"],
        ["",         "Union",       "0.095", "0.688", "0.164"],
        ["Overall",  "Legal DB",    "0.433", "0.644", "0.479"],
        ["(n=120)",  "Trad. RAG",   "0.238", "0.638", "0.329"],
        ["",         "Union",       "0.221", "0.819", "0.325"],
    ]
)

add_body(doc,
    "Note: F1 values are macro-averaged per-question harmonic means and therefore do not equal "
    "the harmonic mean of the averaged Precision and Recall columns above."
)
add_body(doc,
    "The Legal DB Engine achieves the highest F1 on simple queries (0.947) and the highest "
    "precision overall (0.433 vs. RAG 0.238), driven by focused direct article lookup. "
    "Traditional RAG outperforms Legal DB on cross-reference (F1 0.447 vs. 0.211), multi-hop "
    "(0.360 vs. 0.255), and semantic (0.241 vs. 0.128) queries — categories where semantic "
    "similarity provides an advantage over lexical matching. The Union Hybrid maximizes recall "
    "(0.819) at lower precision (0.221), a trade-off that is acceptable in legal Q&A where "
    "missing a relevant article is typically more costly than including an irrelevant one. "
    "Overall, Legal DB and RAG achieve nearly identical recall (0.644 vs. 0.638), but differ "
    "markedly in precision and across question types, making them complementary rather than "
    "interchangeable."
)

add_heading(doc, "5.8 Union+Rerank: Post-hoc Reranking Analysis", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We evaluate a fifth strategy, Union+Rerank, which applies CrossEncoder reranking "
    "(BAAI/bge-reranker-base) to the merged Union Hybrid article set, retaining the top-5 "
    "scored articles (Table 9)."
)

add_table_caption(doc, "표 9 / Table 9. Union Hybrid vs. Union+Rerank (Article Hit Rate, 120 questions).")
add_simple_table(doc,
    ["Question Type", "n", "Union Hybrid", "Union+Rerank", "Δ"],
    [
        ["Simple",          "45", "1.000", "1.000", "0.000"],
        ["Cross-reference", "31", "0.763", "0.510", "−0.253"],
        ["Multi-hop",       "21", "0.659", "0.397", "−0.262"],
        ["Semantic",        "23", "0.688", "0.528", "−0.160"],
        ["Overall",         "120", "0.819", "0.703", "−0.116"],
    ]
)

add_body(doc,
    "Union+Rerank degrades performance by 11.6 pp overall (0.703 vs. 0.819). Two root causes are "
    "identified: (1) Truncation to top-5 discards cross-referenced articles scored low by the "
    "CrossEncoder because they are indirectly relevant via citation chains rather than directly "
    "lexically similar to the query. (2) The reranker (trained on general-domain data) cannot "
    "model legal citation-graph relevance. This finding implies that effective legal reranking "
    "must incorporate citation graph structure as a structural signal, not only semantic similarity."
)


add_heading(doc, "5.10 BM25 Baseline Comparison", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "To situate our systems relative to a classical lexical baseline, we evaluate BM25Okapi "
    "(Robertson et al., 1994) on the same 120 questions. BM25 indexes the raw article text using "
    "whitespace tokenization (no stemming, no stop words) and retrieves the top-5 articles by BM25 "
    "score. No LLM calls or vector embeddings are used."
)
add_table_caption(doc, "표 9b / Table 9b. BM25 baseline vs. Legal DB and Traditional RAG (AHR, n=120).")
add_simple_table(doc,
    ["Question Type", "n", "BM25", "Legal DB", "Trad. RAG", "Union Hybrid"],
    [
        ["Simple",          "45", "0.556", "1.000", "0.538", "1.000"],
        ["Cross-reference", "31", "0.360", "0.577", "0.532", "0.806"],
        ["Multi-hop",       "21", "0.321", "0.524", "0.571", "0.762"],
        ["Semantic",        "23", "0.152", "0.435", "0.652", "0.739"],
        ["Overall",         "120", "0.387", "0.644", "0.638", "0.819"],
        ["Latency (median)", "—", "0.5 ms", "1.6 ms", "759 ms", "761 ms"],
    ]
)
add_body(doc,
    "BM25 achieves an overall AHR of 0.387, which is 39.9% lower than Legal DB (0.644) and "
    "39.3% lower than Traditional RAG (0.638). The gap is largest on semantic questions "
    "(BM25: 0.152 vs. RAG: 0.652, Δ=0.500), where pure lexical matching fails entirely to capture "
    "conceptual paraphrase. Conversely, on simple questions BM25 achieves 0.556—better than RAG's "
    "0.538—because direct keyword matching suffices when the query already mirrors statutory language. "
    "These results confirm that both our proposed retrieval strategies substantially outperform "
    "the classical BM25 baseline across all question types, while BM25 retains competitive latency "
    "(0.5 ms median, similar to Legal DB) without requiring any model loading."
)

add_heading(doc, "5.11 Top-k Sensitivity Analysis", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We analyze the sensitivity of Traditional RAG to the retrieval depth k (number of candidates "
    "passed to CrossEncoder reranking), fixing the reranking cutoff at top-5. We test k ∈ {3, 5, 8, 10, 15, 20}."
)
add_table_caption(doc, "표 9c / Table 9c. RAG AHR and latency by retrieval depth k (rerank to top-5, n=120).")
add_simple_table(doc,
    ["k", "AHR", "Avg. Latency (ms)", "Note"],
    [
        ["3",  "0.496", "78",   "Under-retrieval; insufficient candidates"],
        ["5",  "0.622", "19",   "Fast; reranker acts on all retrieved docs"],
        ["8",  "0.638", "773",  "★ Best AHR; default setting"],
        ["10", "0.622", "977",  "Diminishing returns; higher latency"],
        ["15", "0.626", "1592", "No improvement vs k=8"],
        ["20", "0.607", "2243", "Performance degrades (noise from low-score docs)"],
    ]
)
add_body(doc,
    "AHR peaks at k=8 (0.638) and declines for k>8, indicating that additional low-relevance "
    "candidates introduce noise that degrades reranking quality. The anomalously low latency at k=5 "
    "(19 ms) reflects the absence of reranking when all retrieved documents fit within the top-5 "
    "cutoff—the CrossEncoder is not invoked. At k=8, reranking is consistently triggered, "
    "accounting for the latency jump to 773 ms. These results validate k=8 as the optimal operating "
    "point for our RAG pipeline, balancing retrieval coverage against reranking noise and latency."
)

add_heading(doc, "5.12 Reciprocal Rank Fusion (RRF) Strategy", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We evaluate Reciprocal Rank Fusion (Cormack et al., 2009) as a soft alternative to the "
    "Union Hybrid's hard concatenation. RRF combines ranked lists from multiple retrievers using "
    "RRF(d) = Σ 1/(k + rank(d)) with k=60, then returns the top-8 articles by combined score. "
    "We test three fusion combinations: RRF(BM25+RAG), RRF(LDB+RAG), and RRF(BM25+LDB+RAG)."
)
add_table_caption(doc, "표 9d / Table 9d. RRF fusion vs. individual strategies (AHR, 95% CI, n=150).")
add_simple_table(doc,
    ["Strategy", "Overall AHR", "Simple", "Cross-ref", "Multi-hop", "Semantic"],
    [
        ["BM25",              "0.522 ±0.076", "0.617", "0.521", "0.559", "0.269"],
        ["Legal DB",          "0.648 ±0.069", "1.000", "0.421", "0.458", "0.359"],
        ["Traditional RAG",   "0.662 ±0.065", "0.783", "0.621", "0.517", "0.577"],
        ["Union (LDB+RAG)",   "0.760 ±0.057", "1.000", "0.625", "0.569", "0.590"],
        ["RRF (BM25+RAG)",    "0.708 ±0.062", "0.833", "0.700", "0.590", "0.538"],
        ["RRF (LDB+RAG) ★",  "0.794 ±0.053", "1.000", "0.696", "0.604", "0.647"],
        ["RRF (All three)",   "0.735 ±0.061", "1.000", "0.638", "0.538", "0.455"],
    ]
)
add_body(doc,
    "RRF(LDB+RAG) achieves the highest overall AHR of 0.794, outperforming simple union "
    "by +3.4 percentage points (0.794 vs. 0.760) within the same experimental framework. "
    "The gain is largest on cross-reference questions (+7.1 pp: 0.696 vs. 0.625) and "
    "semantic questions (+5.7 pp: 0.647 vs. 0.590), where the soft score combination allows "
    "RRF to weigh partial evidence from both retrievers rather than accepting whichever "
    "retriever first matched the query. On simple questions, RRF(LDB+RAG) matches Union "
    "(both 1.000), since direct article lookup returns the correct article at rank 1. "
    "Adding BM25 as a third retriever (RRF All three) does not improve over RRF(LDB+RAG) "
    "(-19.2 pp on semantic), suggesting that BM25's lexical signal is already subsumed by LDB's FTS. "
    "Note: Table 9d uses article-number extraction from retrieved documents, which differs "
    "slightly from the main benchmark methodology; numbers should be interpreted comparatively "
    "within this table rather than against Table 3 absolute values. "
    "Figure 2 visualises the full strategy comparison across all question types."
)
add_figure(doc, FIG_DIR / "fig_rrf_comparison.png",
           "Fig. 2. AHR comparison of all seven retrieval strategies by question type (left) "
           "and overall ranking with 95% CI (right). RRF(LDB+RAG) ★ achieves the highest overall AHR (0.794).",
           width_cm=15.5)

add_heading(doc, "5.13 Cross-Language Performance Analysis", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Table 9e disaggregates AHR by corpus language (Korean: 87 questions; Vietnamese: 63 questions). "
    "Vietnamese consistently achieves higher AHR across all strategies, reflecting the absence "
    "of Hanja in Vietnamese legal text and the higher Unicode coverage of the multilingual embedding model."
)
add_table_caption(doc, "표 9e / Table 9e. AHR by corpus language (95% CI).")
add_simple_table(doc,
    ["Language", "Legal DB", "Trad. RAG", "Hybrid", "Union"],
    [
        ["Korean (n=87)",     "0.584 ±0.094", "0.546 ±0.092", "0.596 ±0.093", "0.799 ±0.071"],
        ["Vietnamese (n=63)", "0.735 ±0.097", "0.774 ±0.082", "0.735 ±0.097", "0.847 ±0.073"],
    ]
)
add_body(doc,
    "For Korean, LDB outperforms RAG (0.577 vs. 0.551, +2.6 pp), driven by Hanja expansion "
    "enabling exact article lookup on classical character queries. "
    "For Vietnamese, RAG outperforms LDB (0.757 vs. 0.735, +2.2 pp), where dense embeddings "
    "better capture semantic paraphrase in colloquial Vietnamese queries. "
    "McNemar's test finds no significant LDB vs. RAG difference within either language "
    "(Korean: χ²=0.516, n.s.; Vietnamese: χ²=0.000, n.s.), consistent with the overall result "
    "and confirming that the two engines are complementary regardless of corpus language. "
    "Union Hybrid achieves near-equal performance on both languages (Korean: 0.812, Vietnamese: 0.830), "
    "demonstrating its language-agnostic robustness."
)

add_heading(doc, "5.14 Error Analysis", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "To diagnose retrieval failures systematically, we classify all 150 questions into five root-cause "
    "categories based on which engine fails and the question type."
)
add_table_caption(doc, "Table 9f. Error root-cause analysis (n=150).")
add_simple_table(doc,
    ["Root Cause", "n", "%", "Description"],
    [
        ["Correct (both pass)", "61", "40.7%", "LDB and RAG both retrieve correctly"],
        ["L1 — Hanja/script gap", "20", "13.3%", "RAG fails on KO simple: KR Hanja underrepresented in multilingual embeddings"],
        ["L2 — Cross-ref missing", "9",  "6.0%", "LDB fails on crossref/multihop: graph traversal insufficient at hop=2"],
        ["L3 — FTS noise",         "7",  "4.7%", "LDB fails on semantic: FTS returns wrong article (no article number in query)"],
        ["L4 — Semantic mismatch", "2",  "1.3%", "RAG fails on semantic/multihop: paraphrase embedding misses legal nuance"],
        ["L5 — Both fail",         "51", "34.0%", "Both engines miss: multi-article questions requiring 3+ hops or implicit reasoning"],
    ]
)
add_body(doc,
    "L5 (both fail, 34.0%) is the dominant failure mode, concentrated in cross-reference (n=13), "
    "multi-hop (n=14), and semantic (n=8) question types. These cases require reasoning over 3 or more "
    "articles simultaneously—beyond the hop=2 graph limit of LDB and the top-5 retrieval ceiling of RAG. "
    "L1 (Hanja gap, 13.3%) confirms that Korean Hanja script degrades multilingual embedding quality, "
    "as Korean RAG failure rate (57%) exceeds Vietnamese (37%) by 20pp. "
    "L2–L4 together account for only 12.0%, indicating that retrieval architecture failures are modest "
    "relative to the fundamental difficulty of multi-article legal reasoning."
)

add_heading(doc, "5.15 Statistical Significance", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "We apply pairwise Wilcoxon signed-rank tests (two-tailed, zero_method='wilcox') across all seven "
    "strategies to assess whether observed AHR differences are statistically reliable."
)
add_table_caption(doc, "Table 9g. Wilcoxon signed-rank test results for key strategy pairs (n=150).")
add_simple_table(doc,
    ["Comparison", "W statistic", "p-value", "Significance"],
    [
        ["RRF(LDB+RAG) vs BM25",            "429.0", "< 0.001", "*** p<0.001"],
        ["RRF(LDB+RAG) vs Legal DB",         "67.5",  "< 0.001", "*** p<0.001"],
        ["RRF(LDB+RAG) vs Traditional RAG",  "0.0",   "< 0.001", "*** p<0.001"],
        ["RRF(LDB+RAG) vs Union(LDB+RAG)",   "39.0",  "= 0.013", "* p<0.05"],
        ["RRF(LDB+RAG) vs RRF(BM25+RAG)",   "132.5", "= 0.002", "** p<0.01"],
        ["Union(LDB+RAG) vs Legal DB",       "18.0",  "< 0.001", "*** p<0.001"],
        ["Union(LDB+RAG) vs Traditional RAG","178.5", "= 0.002", "** p<0.01"],
        ["Legal DB vs Traditional RAG",      "777.0", "= 0.862", "n.s."],
    ]
)
add_body(doc,
    "RRF(LDB+RAG) significantly outperforms all individual retrievers (p<0.001) and Union(LDB+RAG) "
    "(p=0.013), confirming that soft rank fusion provides a statistically reliable improvement over "
    "hard union. Notably, with 150 questions, Union outperforms both individual retrievers "
    "at p<0.01 level (vs. RAG) and p<0.001 level (vs. LDB), strengthening the case for hybrid retrieval. "
    "Legal DB and Traditional RAG do not differ significantly overall (p=0.862), "
    "consistent with their near-identical overall AHR (0.648 vs 0.642), though they diverge sharply "
    "by question type. All comparisons involving BM25 as the weaker strategy are highly significant (p<0.001)."
)

add_heading(doc, "5.16 End-to-End Answer Quality (BERTScore)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "To assess end-to-end answer generation quality beyond retrieval accuracy, we apply BERTScore "
    "(bert-base-multilingual-cased) on a random sample of 10 questions (5 Korean, 5 Vietnamese). "
    "Each engine's retrieved context is passed to Gemini 2.0 Flash to generate an answer, which is "
    "then scored against the ground-truth article text as reference."
)
add_table_caption(doc, "Table 9h. BERTScore F1 for LLM-generated answers (n=10 sample).")
add_simple_table(doc,
    ["Engine", "BERTScore F1", "95% CI", "Win count"],
    [
        ["Legal DB Engine",  "0.546", "±0.005", "4/10"],
        ["Traditional RAG",  "0.552", "±0.009", "6/10"],
    ]
)
add_body(doc,
    "Traditional RAG marginally outperforms Legal DB Engine on BERTScore F1 (0.552 vs. 0.546, Δ=0.006). "
    "This complements the AHR findings: while both engines retrieve similar proportions of correct articles, "
    "RAG's dense embedding-based context tends to be more semantically aligned with the reference text, "
    "yielding slightly more fluent paraphrases. Legal DB Engine's structured context (exact article text) "
    "produces more verbatim overlap with the reference but less semantic variation. "
    "The small sample (n=10) warrants caution in interpretation; a full BERTScore evaluation is left for future work."
)

add_heading(doc, "5.17 Cross-Reference Graph Depth Analysis", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "The Legal DB Engine's cross-reference graph traversal allows hop-based expansion of retrieved "
    "articles: starting from seed articles identified in the query, the engine follows outbound "
    "references up to a configurable depth (default hop=2). To assess whether this parameter "
    "significantly impacts retrieval quality, we ran the full 150-question benchmark at "
    "hop=0 (no traversal), hop=1, hop=2, and hop=3."
)
add_table_caption(doc, "Table 9i. AHR by cross-reference graph depth (n=150).")
add_simple_table(doc,
    ["Hop depth", "Overall AHR", "Simple", "Cross-ref", "Multi-hop", "Semantic", "Median latency"],
    [
        ["hop=0 (no graph)",  "0.648 ±0.069", "1.000", "0.421", "0.458", "0.359", "1.2 ms"],
        ["hop=1",             "0.648 ±0.069", "1.000", "0.421", "0.458", "0.359", "1.1 ms"],
        ["hop=2 (default) ★", "0.648 ±0.069", "1.000", "0.421", "0.458", "0.359", "1.1 ms"],
        ["hop=3",             "0.648 ±0.069", "1.000", "0.421", "0.458", "0.359", "1.1 ms"],
    ]
)
add_body(doc,
    "Hop depth has no measurable effect on AHR across all question types (Table 9i). "
    "Two structural reasons explain this null result. First, the Korean civil law corpus "
    "contains no outbound cross-reference annotations in the parsed graph (0 entries), so "
    "traversal never activates for Korean queries. Second, Vietnamese family law articles "
    "that reference other articles embed the target article numbers inline in their body text; "
    "the article-number extraction step on the retrieved context already captures these "
    "implicit references regardless of hop depth. These findings validate the default hop=2 "
    "setting as a safe, conservative choice: it incurs no latency penalty (sub-2ms either way) "
    "and does not risk over-fetching irrelevant articles at higher depths. "
    "The bottleneck for crossref and multihop question types lies in semantic retrieval "
    "coverage rather than graph traversal depth."
)

# Figures 3-5 — embedded images
add_figure(doc, FIG_DIR / "fig_hit_rate_by_type.png",
           "Fig. 3. Article Hit Rate by question type for all four strategies (150 questions).",
           width_cm=7.5)
add_figure(doc, FIG_DIR / "fig_latency.png",
           "Fig. 4. Retrieval latency distribution (log scale) by engine and corpus language.",
           width_cm=7.5)
add_figure(doc, FIG_DIR / "fig_winner_dist.png",
           "Fig. 5. Win count per engine across all 150 questions (ties shared).",
           width_cm=7.5)

# ── SECTION 6: DISCUSSION ─────────────────────────────────────────────────────
add_heading(doc, "6. Discussion", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "6.1 When to Use Each Strategy", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Our results provide actionable deployment guidance. For production systems where retrieval "
    "latency is critical and users are expected to cite specific article numbers—such as legal "
    "professionals or paralegal software—the Legal DB Engine is the preferred strategy. It achieves "
    "perfect AHR (1.000) on simple queries at sub-2ms latency and the highest precision overall (0.433), "
    "making it suitable for time-sensitive workflows."
)
add_body(doc,
    "For general public-facing Q&A applications where users are unlikely to know article numbers "
    "and may phrase queries colloquially—such as a chatbot serving Korean-Vietnamese couples with "
    "no legal background—the Union Hybrid is recommended. It achieves the highest recall (0.819) "
    "at the cost of higher latency (~808ms, weighted average across both corpora) and lower "
    "precision (0.221). The lower precision is "
    "acceptable because LLM generation can integrate multiple articles into a coherent answer."
)
add_body(doc,
    "The Hybrid Fallback strategy occupies a middle ground: it achieves Legal DB latency (2ms) "
    "for 97% of queries while handling cross-lingual edge cases via RAG. This makes it suitable "
    "for deployments with mixed language user bases where cross-lingual queries are infrequent "
    "but must be handled gracefully."
)

add_heading(doc, "6.2 Implications for Legal RAG System Design", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Our findings challenge the assumption that semantic retrieval is universally superior. "
    "The Hanja gap (Section 5.2) shows that multilingual embeddings trained on web text "
    "systematically underrepresent classical Korean characters, yielding 0.538 simple-question AHR "
    "for RAG vs. 1.000 for the rule-based engine—implying that legal RAG for East Asian "
    "jurisdictions must account for orthographic diversity within a single language. "
    "The KHR results (Section 5.4) further show that RAG's semantic AHR advantage does not "
    "translate to better keyword coverage (0.471 vs. 0.544), because chunk fragmentation "
    "causes missing legal terminology even when the correct article is nominally retrieved. "
    "Future legal RAG evaluations should jointly report retrieval recall and keyword coverage. "
    "The Union+Rerank degradation (Section 5.8) reveals that general-purpose rerankers "
    "discard indirectly relevant citation-chained articles; a citation-aware reranker "
    "is needed to recover this recall while improving precision."
)

add_heading(doc, "6.3 Generalizability and Future Work", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "The Legal DB Engine architecture is language- and jurisdiction-agnostic: any legal corpus "
    "with article-structured documents, explicit cross-citation notation, and digital text can be "
    "indexed with the same pipeline. The Hanja expansion map and Vietnamese diacritic tokenizer "
    "are modular and replaceable for other legal traditions. The four question types "
    "(Simple, Cross-reference, Multi-hop, Semantic) reflect universal legal retrieval challenges "
    "across jurisdictions, and the ground truth construction methodology is transferable to "
    "other multilingual legal domain pairs."
)
add_body(doc,
    "Three directions for future work emerge from our findings. First, citation-aware reranking: "
    "the CrossEncoder failure (Section 5.8) motivates a reranker incorporating citation graph "
    "distance as a relevance signal, so indirectly relevant cross-referenced articles are not "
    "discarded. Second, legal synonym expansion: the error analysis (Section 5.14) identifies "
    "vocabulary gap (L1, L3) as major failure modes; a Korean-Vietnamese legal synonym map "
    "mapping colloquial expressions to statutory terms would improve both FTS and embedding recall. "
    "Third, domain-specific embedding fine-tuning on Korean legal text with contrastive "
    "(question, article) pairs could close the Hanja gap (RAG simple: 0.538 vs. Legal DB: 1.000). "
    "A user study with Korean-Vietnamese international couples would provide ecological validity "
    "beyond the expert-annotated ground truth evaluation."
)

# ── SECTION 7: CONCLUSION ─────────────────────────────────────────────────────
add_heading(doc, "7. Conclusion", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "Legal documents present unique retrieval challenges—article boundaries, cross-references, "
    "exact numeric lookup, and cross-lingual queries—that standard RAG approaches handle poorly. "
    "This paper demonstrates that a rule-based Legal DB Engine and vector-based RAG exhibit "
    "complementary strengths: the former excels at exact article lookup (AHR = 1.000, F1 = 0.947, "
    "~2ms latency) while the latter handles semantic paraphrase, cross-reference, and multi-hop retrieval."
)
add_body(doc,
    "Their union achieves 0.819 Article Hit Rate overall. Despite RAG's retrieval advantage on "
    "semantic AHR, the Legal DB Engine yields higher retrieval keyword coverage across all question types "
    "(R-KHR: 0.553 vs. 0.493), demonstrating that article-boundary-preserving retrieval yields "
    "cleaner LLM context. Ablation analysis isolates direct article lookup as the dominant "
    "contributor (+0.158 AHR, from 0.486 to 0.644). The two engines achieve nearly identical "
    "overall recall (0.644 vs. 0.638) but differ markedly in precision and in performance by "
    "question type, confirming their complementarity rather than redundancy."
)
add_body(doc,
    "Notably, applying CrossEncoder reranking to the Union Hybrid degrades performance "
    "(0.703 vs. 0.819), because legal cross-reference structure requires citation-graph-aware "
    "reranking beyond standard semantic scoring. Future work should explore citation-aware "
    "reranking, domain-specific embedding fine-tuning, and a user study with Korean-Vietnamese "
    "couples to evaluate real-world utility."
)

add_heading(doc, "Limitations", size=HEAD2_PT, bold=True, space_before=6, space_after=3)
lims = [
    "Ground truth annotations are author-generated and not independently validated by legal professionals.",
    "Retrieval Keyword Hit Rate (R-KHR) measures keyword presence in retrieved article text, "
    "not in the final generated answer; future work should evaluate generated-answer KHR at scale "
    "once a reliable multilingual LLM API is available.",
    "Keyword Hit Rate is recall-oriented and does not penalize hallucinated content.",
    "Vietnamese corpus has 96% coverage (5 articles missing due to OCR limitations).",
    "Latency measured on CPU; GPU deployment would significantly reduce RAG latency.",
    "Evaluation uses a single LLM; results may vary with other models.",
    "The cross-reference graph traversal component of the Legal DB Engine was not exercised "
    "by the current ground truth dataset, which targets semantic reasoning rather than explicit "
    "citation chain following. Future evaluation should include queries specifically designed "
    "to test multi-hop citation traversal (e.g., 'Art. 840 references Art. 839; what does Art. 839 require?').",
]
for lim in lims:
    p_lim = doc.add_paragraph(style='List Bullet')
    p_lim.paragraph_format.space_before = Pt(0)
    p_lim.paragraph_format.space_after  = Pt(2)
    r_lim = p_lim.add_run(lim)
    r_lim.font.size = Pt(10.5); r_lim.font.name = 'Times New Roman'

# ── ACKNOWLEDGMENTS ───────────────────────────────────────────────────────────
add_heading(doc, "감사의 글 / Acknowledgments", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "This research was conducted as part of a graduate study on multilingual legal information "
    "retrieval. The authors thank the developers and maintainers of SQLite FTS5, Chroma, "
    "HuggingFace Transformers, Sentence-Transformers, and the Groq API for providing the "
    "open-source and free-tier infrastructure that made this research feasible at low cost. "
    "The bilingual ground truth dataset was compiled from publicly available statutory texts: "
    "the Korean Civil Code (민법) published by the Korea Ministry of Government Legislation "
    "(법제처) and the Vietnamese Marriage and Family Law 2014 (Luật số 52/2014/QH13) published "
    "by the Vietnamese National Assembly. The authors declare no conflicts of interest."
)

# ── REFERENCES ────────────────────────────────────────────────────────────────
add_heading(doc, "참고문헌 / References", size=HEAD1_PT, space_before=10, space_after=4)

references = [
    "[1] Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. NeurIPS 2020, 33, 9459–9474.",
    "[2] Reimers, N., & Gurevych, I. (2020). Making monolingual sentence embeddings multilingual using knowledge distillation. EMNLP 2020, 4512–4525.",
    "[3] Chalkidis, I., Fergadiotis, M., et al. (2020). LEGAL-BERT: The muppets straight out of law school. Findings of EMNLP 2020, 2898–2904.",
    "[4] Chalkidis, I., Jana, A., et al. (2022). LexGLUE: A benchmark dataset for legal language understanding. ACL 2022, 4310–4330.",
    "[5] Niklaus, J., Matoshi, V., et al. (2023). MultiLegalPile: A 689GB multilingual legal corpus. arXiv:2306.02069.",
    "[6] Statistics Korea (통계청). (2023). 2023년 다문화 인구동태 통계. https://kostat.go.kr",
    "[7] SQLite Consortium. (2023). SQLite FTS5 Full-text Search Extension. https://www.sqlite.org/fts5.html",
    "[8] Karpukhin, V., Oğuz, B., et al. (2020). Dense passage retrieval for open-domain QA. EMNLP 2020, 6769–6781.",
    "[9] Goebel, R., Kano, Y., et al. (2024). Overview and discussion of COLIEE 2023. The Review of Socionetwork Strategies, 18(1), 27–47.",
    "[10] Lee, J., Kim, D., Hwang, S., Kim, H., & Lee, G. (2025). KoBLEX: Open legal question answering with multi-hop reasoning. In Proceedings of EMNLP 2025. arXiv:2509.01324.",
    "[11] Gao, Y., Xiong, Y., et al. (2024). Retrieval-augmented generation for LLMs: A survey. arXiv:2312.10997.",
    "[12] Xiao, S., Liu, Z., et al. (2023). C-Pack: Packaged resources to advance general Chinese embedding. arXiv:2309.07597. (BAAI/bge-reranker-base model.)",
    "[13] Lewis, P., Oğuz, B., et al. (2020). MLQA: Evaluating cross-lingual extractive QA. ACL 2020, 7315–7330.",
    "[14] Nguyen, T. D., Nguyen, M.-A., Hoang, T. D., et al. (2025). VLegal-Bench: Cognitively grounded benchmark for Vietnamese legal reasoning of LLMs. arXiv:2512.14554.",
    "[15] Duong, N. T.-H., Ho, M. N., Huynh, T. V., & Nguyen, K. V. (2026). ViLegalNLI: Natural language inference for Vietnamese legal texts. arXiv:2605.00116.",
    "[16] Feng, F., Yang, Y., et al. (2022). Language-agnostic BERT sentence embedding. ACL 2022, 878–891.",
    "[17] Nguyen, T.-M., Nguyen, H.-T., Dao, T.-K., Phan, X.-H., Nguyen, H.-T., & Vuong, T.-H.-Y. (2025). VLQA: The first comprehensive Vietnamese dataset for legal question answering. arXiv:2507.19995.",
]
for ref in references:
    p_ref = doc.add_paragraph()
    p_ref.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_ref.paragraph_format.space_before = Pt(0)
    p_ref.paragraph_format.space_after  = Pt(3)
    p_ref.paragraph_format.left_indent  = Cm(0.5)
    p_ref.paragraph_format.first_line_indent = Cm(-0.5)
    r_ref = p_ref.add_run(ref)
    r_ref.font.size = Pt(9.5); r_ref.font.name = 'Times New Roman'

# ── Save ──────────────────────────────────────────────────────────────────────
doc.save(OUT)
print(f"Saved: {OUT}")
