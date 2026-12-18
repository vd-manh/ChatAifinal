"""
한국어 전문 KCI 논문 생성 스크립트
Output: results/paper_kci_draft_ko.docx
"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BODY_PT      = 10
BODY_LS      = 1.3
SMALL_PT     = 9
TABLE_PT     = 9
HEAD1_PT     = 12
HEAD2_PT     = 10.5
SPACE_AFTER  = 5

ROOT = Path(__file__).resolve().parent.parent
OUT  = ROOT / "results" / "paper_kci_draft_ko.docx"

# ── Helpers ───────────────────────────────────────────────────────────────────

def set_two_columns(section):
    sectPr = section._sectPr
    for existing in sectPr.findall(qn('w:cols')):
        sectPr.remove(existing)
    cols = OxmlElement('w:cols')
    cols.set(qn('w:num'), '2')
    cols.set(qn('w:space'), '425')
    sectPr.append(cols)

def insert_continuous_2col_break(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(0)
    pPr = p._p.get_or_add_pPr()
    sectPr = OxmlElement('w:sectPr')
    secType = OxmlElement('w:type')
    secType.set(qn('w:val'), 'continuous')
    sectPr.append(secType)
    cols1 = OxmlElement('w:cols')
    cols1.set(qn('w:num'), '1')
    sectPr.append(cols1)
    pgSz = OxmlElement('w:pgSz')
    pgSz.set(qn('w:w'), '11906')
    pgSz.set(qn('w:h'), '16838')
    sectPr.append(pgSz)
    pgMar = OxmlElement('w:pgMar')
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
    section.top_margin    = Cm(top)
    section.bottom_margin = Cm(bottom)
    section.left_margin   = Cm(left)
    section.right_margin  = Cm(right)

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
    fmt.keep_with_next = True   # caption stays with table
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(SMALL_PT)
    run.font.name = 'Times New Roman'

def _keep_table_together(table):
    """Keep entire table on one page: cantSplit each row + keepNext on all but last row."""
    n_rows = len(table.rows)
    for i, row in enumerate(table.rows):
        # cantSplit: prevent single row from being cut in half
        trPr = row._tr.get_or_add_trPr()
        cantSplit = OxmlElement('w:cantSplit')
        cantSplit.set(qn('w:val'), '1')
        trPr.append(cantSplit)
        # keepNext on every row except the last: glues consecutive rows together
        if i < n_rows - 1:
            for cell in row.cells:
                for para in cell.paragraphs:
                    pPr = para._p.get_or_add_pPr()
                    keepNext = OxmlElement('w:keepNext')
                    keepNext.set(qn('w:val'), '1')
                    pPr.append(keepNext)

def add_simple_table(doc, headers, rows, font_size=TABLE_PT):
    n_cols = len(headers)
    table = doc.add_table(rows=1 + len(rows), cols=n_cols)
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for para in hdr_cells[i].paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                run.bold = True
                run.font.size = Pt(font_size)
                run.font.name = 'Times New Roman'
    for r_idx, row_data in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        for c_idx, cell_text in enumerate(row_data):
            row_cells[c_idx].text = cell_text
            for para in row_cells[c_idx].paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    run.font.size = Pt(font_size)
                    run.font.name = 'Times New Roman'
    _keep_table_together(table)
    return table

def add_figure(doc, img_path, caption, width_cm=15.0):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after  = Pt(2)
    try:
        run_img = p_img.add_run()
        run_img.add_picture(str(img_path), width=Cm(width_cm))
    except Exception:
        run_img = p_img.add_run(f"[이미지 없음: {img_path.name}]")
        run_img.italic = True; run_img.font.size = Pt(9)
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after  = Pt(10)
    r_cap = p_cap.add_run(caption)
    r_cap.font.size = Pt(9.5); r_cap.font.name = 'Times New Roman'

# ── Document Setup ─────────────────────────────────────────────────────────────
doc = Document()
section = doc.sections[0]
set_margins(section)

# ── TITLE BLOCK (single column) ────────────────────────────────────────────────
p1 = doc.add_paragraph()
p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
p1.paragraph_format.space_before = Pt(0)
p1.paragraph_format.space_after  = Pt(6)
run1 = p1.add_run("한-베 국제결혼 법률 Q&A를 위한\n이중언어 법률 문서 검색 시스템 비교 연구")
run1.bold = True; run1.font.size = Pt(14); run1.font.name = 'Times New Roman'

p3 = doc.add_paragraph()
p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
p3.paragraph_format.space_before = Pt(4)
p3.paragraph_format.space_after  = Pt(8)
run3 = p3.add_run("Cross-lingual Legal Q&A for Korean-Vietnamese International Couples:\nComparing Rule-based Retrieval and Traditional RAG on Family Law Documents")
run3.italic = True; run3.font.size = Pt(11); run3.font.name = 'Times New Roman'

p4 = doc.add_paragraph()
p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
p4.paragraph_format.space_before = Pt(4)
p4.paragraph_format.space_after  = Pt(4)
run4 = p4.add_run("[저자명]¹,  [공저자명]²")
run4.font.size = Pt(11); run4.font.name = 'Times New Roman'; run4.bold = True

p5 = doc.add_paragraph()
p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
p5.paragraph_format.space_before = Pt(0)
p5.paragraph_format.space_after  = Pt(2)
run5 = p5.add_run("¹[대학교 / 학과],  ²[대학교 / 학과]")
run5.font.size = Pt(9); run5.font.name = 'Times New Roman'

p6 = doc.add_paragraph()
p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
p6.paragraph_format.space_before = Pt(0)
p6.paragraph_format.space_after  = Pt(16)
run6 = p6.add_run("[이메일@도메인]")
run6.font.size = Pt(9); run6.font.name = 'Times New Roman'

p_hr = doc.add_paragraph('─' * 80)
p_hr.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_hr.paragraph_format.space_before = Pt(0)
p_hr.paragraph_format.space_after  = Pt(8)
for run in p_hr.runs:
    run.font.size = Pt(8)

# ── 초록 ──────────────────────────────────────────────────────────────────────
add_heading(doc, "초록", level=1, size=11, center=True, space_before=4, space_after=4)

korean_abstract = (
    "베트남 국적자는 한국 다문화 혼인에서 외국인 배우자 국적 1위(2023년 전체의 27.9%, 통계청 [6])를 "
    "차지하며, 양국의 가족법 체계를 아우르는 법률 정보 접근 수요가 증가하고 있다. 그러나 언어 장벽과 법적 복잡성으로 "
    "인해 이들이 한국 및 베트남 법률 하에서 자신의 권리와 의무를 이해하기 어려운 실정이다. "
    "본 논문은 한-베 가족법을 대상으로 이중언어 법률 질의응답(Q&A) 시스템을 구축하고 네 가지 검색 전략을 "
    "비교 평가한다. 비교 대상 전략은 다음과 같다: (1) SQLite FTS5, 직접 조문 조회, 교차참조 그래프 탐색을 활용한 규칙 기반 "
    "Legal DB 엔진; (2) 다국어 밀집 검색과 교차 인코더 재순위화를 이용한 전통적 RAG; "
    "(3) 언어 불일치 질의를 처리하기 위한 다국어 임베딩 폴백(fallback)이 포함된 하이브리드 FTS 우선 방식; "
    "(4) 두 엔진의 검색 조문 집합을 통합하는 합집합 하이브리드. "
    "한국 민법 제4편 친족(제807–979조, 429개 조문)과 베트남 혼인가족법 2014(128개 조문)를 대상으로, "
    "150문항(한국어 87개, 베트남어 63개)의 이중언어 정답 데이터셋을 구축하였다. "
    "조문 적중률(AHR) 평가 결과, Legal DB 엔진은 단순 질문에서 완벽한 정확도(1.000)와 약 2ms의 "
    "검색 지연 시간(RAG 대비 약 497배 빠른 성능)을 달성하였다. 반면 전통적 RAG는 의미론적 "
    "질문(0.577 대 0.359)과 교차참조 질문(0.621 대 0.421)에서 규칙 기반 엔진을 능가하였다. "
    "합집합 하이브리드는 전체 최고 성능 0.819를 기록하였으며, 두 엔진의 검색 조문 집합이 상호 보완적임을 실증하였다."
)
add_body(doc, korean_abstract)

p_kw = doc.add_paragraph()
p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_kw.paragraph_format.space_before = Pt(4)
p_kw.paragraph_format.space_after  = Pt(16)
run_kw = p_kw.add_run("핵심어: ")
run_kw.bold = True; run_kw.font.size = Pt(10); run_kw.font.name = 'Times New Roman'
run_kw2 = p_kw.add_run("법률 질의응답, 다국어 검색, 검색 증강 생성, FTS5, 한-베 법률, 이중언어 법률 정보 시스템")
run_kw2.font.size = Pt(10); run_kw2.font.name = 'Times New Roman'

# ── 영문 초록 (KCI 필수) ──────────────────────────────────────────────────────
p_en_head = doc.add_paragraph()
p_en_head.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_en_head.paragraph_format.space_before = Pt(10)
p_en_head.paragraph_format.space_after  = Pt(4)
run_en_head = p_en_head.add_run("Abstract")
run_en_head.bold = True; run_en_head.font.size = Pt(11); run_en_head.font.name = 'Times New Roman'

english_abstract = (
    "Vietnamese nationals are the most common foreign spouse nationality in Korean multicultural marriages "
    "(27.9% in 2023), creating a growing need for legal information access spanning both family law systems. "
    "This paper presents a bilingual legal question-answering (Q&A) system targeting Korean-Vietnamese "
    "family law and conducts a systematic comparison of four retrieval strategies: "
    "(1) a rule-based Legal DB engine combining SQLite FTS5, direct article lookup, and cross-reference "
    "graph traversal; (2) traditional RAG with multilingual dense retrieval and cross-encoder reranking; "
    "(3) a hybrid fallback that invokes RAG only when FTS yields no results; and "
    "(4) a union hybrid merging the retrieved article sets of both engines. "
    "We evaluate all strategies on a bilingual ground-truth dataset of 150 questions "
    "(87 Korean, 63 Vietnamese) spanning four question types: simple, cross-reference, multi-hop, and semantic. "
    "The Legal DB engine achieves perfect article hit rate (AHR=1.000) on simple questions with "
    "approximately 2ms retrieval latency — about 497 times faster than RAG. "
    "The union hybrid attains the highest overall AHR of 0.819, "
    "demonstrating strong complementarity between the two engines (McNemar χ²=22.04, p<0.001 vs. Legal DB; "
    "χ²=28.03, p<0.001 vs. RAG). "
    "Ablation experiments show that direct article lookup contributes the largest single gain (+0.180 AHR). "
    "We further identify a systematic Hanja gap: Korean RAG achieves only 0.543 AHR on simple questions "
    "compared to 1.000 for Vietnamese, attributable to underrepresentation of Sino-Korean characters "
    "in multilingual embedding models. "
    "These findings provide practical guidelines for deploying legal Q&A systems in multilingual, "
    "multi-jurisdiction settings."
)
p_en = doc.add_paragraph()
p_en.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_en.paragraph_format.space_before = Pt(0)
p_en.paragraph_format.space_after  = Pt(4)
run_en = p_en.add_run(english_abstract)
run_en.font.size = Pt(10); run_en.font.name = 'Times New Roman'

p_enkw = doc.add_paragraph()
p_enkw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_enkw.paragraph_format.space_before = Pt(2)
p_enkw.paragraph_format.space_after  = Pt(4)
run_enkw1 = p_enkw.add_run("Keywords: ")
run_enkw1.bold = True; run_enkw1.font.size = Pt(10); run_enkw1.font.name = 'Times New Roman'
run_enkw2 = p_enkw.add_run(
    "legal question answering, multilingual retrieval, retrieval-augmented generation, "
    "FTS5, Korean-Vietnamese law, bilingual legal information system"
)
run_enkw2.font.size = Pt(10); run_enkw2.font.name = 'Times New Roman'

p_div = doc.add_paragraph('─' * 60)
p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_div.paragraph_format.space_before = Pt(4)
p_div.paragraph_format.space_after  = Pt(4)
for run in p_div.runs:
    run.font.size = Pt(7)

# ── 2단 시작 ──────────────────────────────────────────────────────────────────
insert_continuous_2col_break(doc)
set_two_columns(doc.sections[-1])

# ── 1. 서론 ───────────────────────────────────────────────────────────────────
add_heading(doc, "1. 서론", size=HEAD1_PT, space_before=10, space_after=4)

add_body(doc,
    "한-베 국제결혼은 꾸준히 증가하여, 2023년 기준 베트남 국적 배우자가 한국 다문화 혼인 전체에서 "
    "외국인 배우자 국적 1위(27.9%, 통계청 [6])를 기록하고 있다. 이들 부부는 한국 민법과 베트남 혼인가족법이라는 "
    "두 관할권의 법적 복잡성에 빈번히 노출된다. 혼인 적령, 이혼 절차, 재산 분할, 자녀 양육권 등의 "
    "문제는 양국 법체계를 동시에 파악해야 하며, 두 언어로 정확한 정보가 제공되어야 한다."
)
add_body(doc,
    "자동화 법률 질의응답(Q&A) 시스템은 이러한 정보 불균형을 해소하는 유망한 수단이다. "
    "검색 증강 생성(RAG) [1]의 발전으로 밀집 벡터 검색과 대규모 언어 모델(LLM) 생성을 결합한 "
    "범용 Q&A가 가능해졌다. 그러나 법률 문서에는 표준 RAG가 처리하기 어려운 고유한 특성이 존재한다."
)

challenges = [
    "조문 경계 보존. 법률 문서는 각각 법적 효력을 지닌 개별 조문(條文/điều)으로 구성된다. "
    "RAG의 청크 분할은 조문을 중간에 절단하거나 인접 조문을 병합하여 의미적 완결성을 훼손할 수 있다.",
    "교차참조 탐색. 법률 조문은 다른 조문을 빈번히 인용한다(예: '제809조에 따라' / 'theo Điều 33'). "
    "표준 RAG는 의미적 유사도를 기반으로 검색할 뿐, 이러한 명시적 참조를 추적하지 않는다.",
    "정확한 조문 조회. 사용자가 특정 조문 번호를 직접 질의하는 경우('제840조의 규정은?'), "
    "벡터 유사도 검색은 의미적으로 근접하지만 번호가 다른 조문을 반환할 수 있다.",
    "언어 간 어휘 불일치. 한국어 FTS 기반 검색은 베트남어 질의를 한국어 문서에 어휘적으로 매칭할 수 없다(예: 'tuổi kết hôn' ≠ '혼인적령').",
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
    "이러한 한계를 해결하기 위해, 본 논문은 SQLite FTS5 전문 텍스트 검색, 직접 조문 조회, "
    "교차참조 그래프 탐색(탐색 깊이 2)을 결합한 규칙 기반 Legal DB 엔진을 설계하였다. "
    "이 엔진은 색인 단계에서 LLM 호출이 전혀 없으며, 조문 번호가 명시된 질의에 대해 약 2ms의 "
    "결정론적 검색을 달성한다. 이를 paraphrase-multilingual-MiniLM-L12-v2 [2]와 "
    "BAAI/bge-reranker-base 교차 인코더 재순위화 [12]를 활용한 전통적 RAG와 비교하며, "
    "두 가지 하이브리드 전략도 추가로 제안한다: FTS 결과가 없을 때만 RAG를 호출하는 "
    "폴백 하이브리드(Fallback Hybrid)와 두 엔진의 조문 집합을 통합하는 합집합 하이브리드(Union Hybrid)."
)

add_heading(doc, "본 논문의 주요 기여:", size=HEAD2_PT, bold=True, space_before=6, space_after=2)
contribs = [
    "Legal DB 엔진 — FTS5, 직접 조문 조회, 교차참조 그래프 탐색(hop=2)을 결합한 규칙 기반 검색 엔진. "
    "그래프 탐색 구성 요소는 명시적 인용 연쇄 질의에서 성능 향상을 목적으로 설계되었으며, "
    "현 벤치마크에서는 단순형 직접 조회가 그 효과를 흡수하여 추가 이득이 측정되지 않았다.",
    "다국어 하이브리드 폴백 — FTS 실패 시 자동으로 다국어 밀집 검색으로 전환.",
    "합집합 하이브리드 — 학습 없이 두 엔진을 통합하여 조문 적중률 0.819 달성.",
    "이중언어 정답 데이터셋 — 4가지 질문 유형을 아우르는 150문항(한국어 87개, 베트남어 63개).",
    "실증 분석 — 4가지 전략의 비교를 통한 상호 보완성 확인 및 실패 원인 분석.",
]
for c in contribs:
    p_c = doc.add_paragraph(style='List Bullet')
    p_c.paragraph_format.space_before = Pt(0)
    p_c.paragraph_format.space_after  = Pt(2)
    run_c = p_c.add_run(c)
    run_c.font.size = Pt(10.5); run_c.font.name = 'Times New Roman'

# ── 2. 관련 연구 ──────────────────────────────────────────────────────────────
add_heading(doc, "2. 관련 연구", size=HEAD1_PT, space_before=10, space_after=4)

add_body(doc,
    "법률 정보 검색 분야에서 COLIEE [9]는 일본 민법을 대상으로 조문 수준 수반(entailment) 판단 "
    "벤치마크를 확립하였으며, LEGAL-BERT [3]와 LexGLUE [4]는 도메인 특화 언어 모델이 "
    "법률 텍스트 분류·수반·질의응답에서 범용 모델을 일관되게 능가함을 보였다. "
    "MultiLegalPile [5]은 24개 언어, 689GB 규모의 법률 코퍼스를 제공하나, "
    "한자 혼용 표기의 임베딩 처리 문제는 다루지 않는다."
)
add_body(doc,
    "한국어 법률 NLP에서는 KoBLEX [10]가 한국 법령 특화 언어 모델을, "
    "베트남어 법률 NLP에서는 VLQA [17]가 법률 질의응답 데이터셋을, "
    "ViLegalNLI [15]가 법률 자연어 추론 프레임워크를, VLegal-Bench [14]가 "
    "다국어 법률 벤치마크를 각각 제안하였다. "
    "그러나 한국-베트남 양국 법체계를 동시에 아우르는 이중언어 검색 비교 연구는 "
    "본 논문이 최초이다."
)
add_body(doc,
    "RAG [1]는 밀집 패시지 검색 [8]과 LLM 생성을 결합한 범용 패러다임이지만, "
    "법률 문서 적용 시 두 가지 구조적 한계가 있다 [11]: "
    "(1) 균일 청킹이 법적 효력의 단위인 조문 경계를 무시하고, "
    "(2) 명시적 교차참조(예: '제809조에 따라')를 추적하지 못한다. "
    "다국어 임베딩 모델(paraphrase-multilingual-MiniLM-L12-v2 [2], LaBSE [16])은 "
    "한-베 언어 쌍에 적합한 의미 표현을 제공하나, "
    "본 연구는 한국 법령 한자 표기에서 이들 모델의 체계적 성능 저하(§5.2.2)를 처음으로 보고한다. "
    "BGE-reranker-base [12]의 교차 인코더 재순위화는 법률 교차참조 검색에서 "
    "오히려 성능 저하를 일으킴(§5.8)을 본 연구가 실험으로 확인한다."
)

# ── 3. 시스템 구조 ────────────────────────────────────────────────────────────
add_heading(doc, "3. 시스템 구조", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "본 시스템은 동일한 이중언어 법률 코퍼스에 대해 네 가지 검색 전략을 비교한다. "
    "그림 1은 전체 구조를 도식화한 것이다. 모든 전략은 답변 생성에 동일한 LLM "
    "(Groq API를 통한 llama-3.3-70b-versatile)을 공유하며, 검색 구성 요소만 다르다."
)

add_heading(doc, "3.1 규칙 기반 Legal DB 엔진", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Legal DB 엔진은 각 조문을 SQLite FTS5 [7] 데이터베이스에 원자 단위로 색인하며, "
    "색인 단계에서 LLM 호출이 없다(557개 조문을 2초 이내 재색인). "
    "질의 처리 시 세 패턴이 우선순위 순서로 적용된다: "
    "(1) 직접 조문 조회 — 질의에 조문 번호가 포함된 경우 기본 키 O(1) 조회로 100% 정밀도; "
    "(2) FTS5 키워드 검색 — 조문 번호 없는 질의에 한자 확장(예: '재산분할'→'財産分割')·접두 매칭으로 재현율 향상; "
    "(3) 교차참조 그래프 탐색 — 검색된 조문에서 깊이 2까지 참조 조문 추가 수집. "
    "unicode61 토크나이저가 한글·한자·베트남어 발음 부호를 단일 색인 전략으로 처리한다."
)

add_heading(doc, "3.2 전통적 RAG (기준 시스템)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "표준 2단계 파이프라인: 청크 크기 600자·중첩 100자로 조문을 분할(한국어 432청크, 베트남어 207청크), "
    "paraphrase-multilingual-MiniLM-L12-v2(384차원)로 임베딩하여 Chroma에 저장. "
    "검색 시 ANN top-8 조회 후 BAAI/bge-reranker-base 교차 인코더로 top-5 반환. "
    "핵심 한계: 청크 경계가 조문 경계를 존중하지 않아 법적 해석의 일관성이 훼손될 수 있다."
)

add_heading(doc, "3.3 다국어 하이브리드 폴백", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "FTS5는 어휘 기반이므로 언어 간 가교가 불가능하다. 베트남어 질의 'tuổi kết hôn'은 "
    "한국어 문서의 '혼인적령'과 어휘적으로 매칭되지 않는다. "
    "폴백 전략: (1) FTS 검색을 시도하고, (2) 결과가 없으면 다국어 임베딩 RAG를 호출하며, "
    "(3) LLM에 질의 언어로 답변하도록 지시한다. "
    "이 방식은 FTS 실패 시에만 RAG 지연이 발생하며, 평가 데이터셋 150문항 중 4문항(2.7%)에서만 폴백이 작동하였다."
)

add_heading(doc, "3.4 합집합 하이브리드", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "합집합 하이브리드는 두 엔진의 검색 조문 집합을 통합한다: "
    "retrieved_UNI = deduplicate(retrieved_LDB + retrieved_RAG). "
    "LDB 조문이 앞에 배치되어 결정론적 정밀도를 유지하면서 의미론적 재현율이 추가된다. "
    "재순위화 없이 적용 가능한 합집합 전략의 이론적 재현율 상한을 제공한다."
)

FIG_DIR = ROOT / "results"
add_figure(doc, FIG_DIR / "fig_architecture.png",
           "그림 1. 네 가지 검색 전략의 시스템 구조 개요.",
           width_cm=7.5)

# ── 4. 데이터셋 구축 ──────────────────────────────────────────────────────────
add_heading(doc, "4. 데이터셋 구축", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "4.1 코퍼스", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "한-베 국제결혼과 관련된 핵심 가족법 조문을 망라하는 이중언어 법률 코퍼스를 구축하였다(표 1). "
    "한국어 코퍼스는 한국 민법 제4편 친족편 전체를 포함한다. 베트남어 코퍼스는 133개 조문 중 128개를 "
    "포함하며, 나머지 5개 조문은 OCR 과정에서의 표지 병합으로 인해 복원이 불가능하였다."
)

add_table_caption(doc, "표 1. 법률 코퍼스 통계.")
add_simple_table(doc,
    ["코퍼스", "출처", "조문 수", "언어", "문자 체계"],
    [
        ["한국 가족법", "민법 제4편 (제807–979조)", "429", "한국어", "한글 + 한자"],
        ["베트남 가족법", "혼인가족법 2014 (법률 제52/2014/QH13호)", "128", "베트남어", "라틴 + 발음 부호"],
    ]
)

add_heading(doc, "4.2 정답 데이터셋", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "네 가지 질문 유형을 아우르는 이중언어 정답 데이터셋 150문항(한국어 87개, 베트남어 63개)을 "
    "구축하였다(표 2). 문항은 한국어와 베트남어 가족법에 대한 도메인 지식을 갖춘 논문 저자들이 작성하였다. "
    "각 문항에는 (가) 정답이 반드시 인용해야 하는 예상 조문 번호 집합 E와 "
    "(나) 정답에 포함되어야 하는 도메인 핵심 키워드 집합 K가 주석으로 제공된다."
)

qt_items = [
    ("단순형 (n=60):", "하나 이상의 조문 번호를 직접 참조하는 질문. 직접 조문 조회 능력 평가."),
    ("교차참조형 (n=40):", "교차 인용으로 연결된 조문의 검색이 필요한 질문. 그래프 탐색 깊이 평가."),
    ("다단계형 (n=24):", "세 개 이상의 조문에 걸친 논리적 추론 연쇄가 필요한 질문."),
    ("의미론형 (n=26):", "조문 번호 없이 일상어로 표현된 질문(예: '바람 피우다' → 제840조)."),
]
for label, desc in qt_items:
    p_qt = doc.add_paragraph()
    p_qt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_qt.paragraph_format.space_before = Pt(0)
    p_qt.paragraph_format.space_after  = Pt(2)
    p_qt.paragraph_format.left_indent  = Cm(0.4)
    r1 = p_qt.add_run(label + " ")
    r1.bold = True; r1.font.size = Pt(10); r1.font.name = 'Times New Roman'
    r2 = p_qt.add_run(desc)
    r2.font.size = Pt(10); r2.font.name = 'Times New Roman'

add_table_caption(doc, "표 2. 정답 데이터셋 통계.")
add_simple_table(doc,
    ["유형", "한국어", "베트남어", "합계", "설명"],
    [
        ["단순형", "35", "25", "60", "직접 조문 참조"],
        ["교차참조형", "23", "17", "40", "≥2개 연결 조문"],
        ["다단계형", "14", "10", "24", "≥3개 조문 추론 연쇄"],
        ["의미론형", "15", "11", "26", "일상어, 조문 번호 없음"],
        ["합계", "87", "63", "150", ""],
    ]
)

add_body(doc,
    "각 유형의 대표 예시 문항은 다음과 같다: "
    "(1) 단순형 — '제810조는 무엇을 금지하는가?' (예상 조문: 제810조); "
    "(2) 교차참조형 — '부부 재산 약정의 대항력 요건은?' (예상 조문: 제829조, 제831조); "
    "(3) 다단계형 — '부양 의무자가 여러 명인 경우 의무 이행 방법과 순위는?' "
    "(예상 조문: 제974조, 제975조, 제976조); "
    "(4) 의미론형 — '남편이 바람을 피웠을 때 아내는 이혼을 요구할 수 있는가?' "
    "(예상 조문: 제840조). "
    "베트남어 예시: '튜오이 켓 혼 (tuổi kết hôn) 에 관한 조문은?' → Điều 8."
)
add_body(doc,
    "주석 품질 검증을 위해 제2 주석자가 층화 추출된 20문항을 독립적으로 재주석하였다. "
    "코언 κ = 0.980('거의 완벽한 일치', Landis & Koch, 1977), 평균 F1 = 0.990, "
    "완전 집합 일치율 95.0%(20문항 중 19문항)로 주석 신뢰도를 확인하였다."
)

add_heading(doc, "4.3 평가 지표", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "조문 적중률(AHR) = |R∩E|/|E|는 검색 재현율, 정밀도 P = |R∩E|/|R|, F1 = 2·P·AHR/(P+AHR)은 "
    "검색 품질 프로파일을 제공한다. 핵심어 적중률(KHR) = |{k∈K : k⊆A}|/|K|는 "
    "생성 답변의 도메인 키워드 포함 여부를 측정하는 경량 대리 지표이다. "
    "지연 시간은 검색 단계만 측정하며(LLM 생성 제외), 모든 전략에 동일 모델을 사용하므로 공정 비교가 보장된다."
)

# ── 5. 실험 및 결과 ──────────────────────────────────────────────────────────
add_heading(doc, "5. 실험 및 결과", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "5.1 실험 환경", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Windows 11 워크스테이션(Intel Core i7, GPU 없음). 임베딩·재순위화는 CPU 연산, "
    "LLM은 Groq 호스팅 llama-3.3-70b-versatile (질의당 1회 호출). "
    "벤치마크 스크립트는 150문항을 순차 처리하여 조문 집합과 지연 시간을 기록한다. "
    "제거 실험(제5.6절)과 합집합+재순위화 실험(제5.8절)은 사전 계산된 결과를 재활용하여 "
    "전략 변경 효과만 격리한다."
)

add_heading(doc, "5.2 검색 성능 (조문 적중률)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc, "표 3과 그림 2는 네 가지 전략의 AHR을 보고한다.")

add_table_caption(doc, "표 3. 질문 유형별 조문 적중률 (95% CI 포함, 150문항).")
add_simple_table(doc,
    ["질문 유형", "n", "Legal DB", "전통적 RAG", "하이브리드", "합집합"],
    [
        ["단순형",    "60",  "1.000±0.000", "0.733±0.113", "1.000±0.000", "1.000±0.000"],
        ["교차참조형","40",  "0.421±0.123", "0.621±0.109", "0.421±0.123", "0.717±0.114"],
        ["다단계형",  "24",  "0.458±0.160", "0.517±0.129", "0.458±0.160", "0.681±0.120"],
        ["의미론형",  "26",  "0.359±0.176", "0.577±0.178", "0.397±0.180", "0.686±0.165"],
        ["전체",      "150", "0.648±0.069", "0.642±0.066", "0.654±0.068", "0.819±0.051"],
    ]
)

add_body(doc,
    "단순형 질문: Legal DB 엔진은 직접 조문 조회를 통해 완벽한 AHR(1.000)을 달성한다. "
    "전통적 RAG는 한국 민법 텍스트의 한자 표기가 다국어 임베딩 모델에서 잘 표현되지 않아 "
    "0.733에 그쳤다(한국어 RAG 단순형 = 0.543 대 베트남어 RAG 단순형 = 1.000; 표 4 참조)."
)
add_body(doc,
    "교차참조형 질문: RAG가 Legal DB를 능가한다(0.621 대 0.421). "
    "RAG의 임베딩 모델은 FTS가 확립할 수 없는 개념적 연결 조문 간의 의미론적 관계를 "
    "암묵적으로 포착한다. 합집합 하이브리드는 0.717까지 향상된다."
)
add_body(doc,
    "다단계형 질문: RAG가 Legal DB를 소폭 능가한다(0.517 대 0.458). "
    "다단계 추론은 엄격한 용어 매칭보다 분산 의미론에서 이점을 얻는다."
)
add_body(doc,
    "의미론형 질문: RAG가 앞선다(0.577 대 0.359). "
    "일상어 질의에 대한 의미론적 유사도의 우위가 입증된다. 합집합 하이브리드는 0.686에 도달한다."
)
add_body(doc,
    "전체: 합집합 하이브리드가 0.819를 달성하여 Legal DB(0.648)와 RAG(0.642)를 모두 능가한다. "
    "두 엔진의 전체 재현율은 거의 동일하나(0.648 대 0.642), 질문 유형별로는 현저히 다른 양상을 보인다. "
    "이러한 상호 보완성이 합집합의 성능 향상을 이끈다. "
    "폴백 하이브리드는 FTS가 150문항 중 4문항에서만 실패하므로 미미한 향상(0.654 대 0.648)에 그친다."
)
add_body(doc,
    "McNemar 검정(Yates 수정, AHR=1.0 기준)에서 합집합 하이브리드는 Legal DB(χ²=22.04, p<0.001)와 "
    "전통적 RAG(χ²=28.03, p<0.001) 모두를 통계적으로 유의하게 능가한다. "
    "반면 Legal DB와 전통적 RAG 간에는 유의한 차이가 없어(χ²=0.66, p=n.s.), "
    "두 엔진이 상호 대체 불가능한 보완 관계임을 확인한다(150문항 Wilcoxon 검정은 표 9g 참조)."
)

add_heading(doc, "언어별 분석", size=HEAD2_PT, bold=False, space_before=6, space_after=3)
add_body(doc, "표 4는 코퍼스 언어별 결과를 분해하여 보여준다.")

add_table_caption(doc, "표 4. 언어 및 질문 유형별 조문 적중률.")
add_simple_table(doc,
    ["", "단순형", "교차참조형", "다단계형", "의미론형", "전체"],
    [
        ["KO — Legal DB", "1.000", "0.275", "0.441", "0.222", "0.584"],
        ["KO — RAG",      "0.543", "0.500", "0.536", "0.633", "0.546"],
        ["VI — Legal DB", "1.000", "0.618", "0.483", "0.545", "0.735"],
        ["VI — RAG",      "1.000", "0.784", "0.492", "0.500", "0.774"],
    ]
)
add_body(doc,
    "베트남어 RAG는 단순형 질문에서 1.000을 달성하는 반면, 한국어 RAG는 0.543에 그친다. "
    "이 '한자 격차'는 한국 민법 법령의 한자(예: 제810조의 重婚, 제839조의 財産分割)가 "
    "다국어 임베딩 모델의 학습 어휘에서 충분히 표현되지 않기 때문이다. "
    "베트남 가족법은 현대 라틴 문자 베트남어만을 사용하므로 임베딩 모델의 학습 분포와 잘 일치한다. "
    "한국어 교차참조 및 의미론형 질문에서도 RAG가 Legal DB를 능가하여(0.500 대 0.275; 0.633 대 0.222), "
    "한자 용어가 조문 번호 없는 질의에서 FTS 기반 검색을 더욱 저해함을 보여준다."
)

add_heading(doc, "한자 격차 분석", size=HEAD2_PT, bold=False, space_before=6, space_after=3)
add_body(doc,
    "429개 한국어 조문 중 115개(26.8%)가 한자를 포함한다. "
    "87개 한국어 문항을 한자 포함 여부로 분류하면: 한자 조문 포함 72문항에서 LDB=0.542, RAG=0.521 "
    "(LDB +2.1 pp); 한자 없는 15문항에서는 LDB=0.789, RAG=0.667(LDB +12.2 pp). "
    "단순형에서의 극단적 격차(LDB 1.000 대 RAG 0.543)는 한자 표기가 직접 조문 조회 없이는 "
    "다국어 임베딩의 의미 검색을 저해함을 보여준다(예: 제810조 重婚의 禁止, 제826조 夫婦間의 義務)."
)

add_heading(doc, "5.3 검색 지연 시간", size=HEAD2_PT, space_before=6, space_after=3)
add_table_caption(doc, "표 5. 중위 검색 지연 시간 (ms).")
add_simple_table(doc,
    ["엔진", "한국어", "베트남어"],
    [
        ["Legal DB", "2 ms", "2 ms"],
        ["전통적 RAG", "869 ms", "825 ms"],
        ["하이브리드 (FTS 우선)", "2 ms", "2 ms"],
        ["합집합 하이브리드", "874 ms", "827 ms"],
    ]
)
add_body(doc,
    "Legal DB 엔진은 중위값 기준 약 497배 빠르다(1.7 ms 대 845 ms). "
    "평균 비율로는 384배에 달하며(2.4 ms 대 918 ms), RAG의 95번째 백분위 지연은 "
    "복잡한 질의에서 1,552 ms에 달해 CPU 기반 교차 인코더 재순위화의 꼬리 위험을 보여준다. "
    "RAG의 주된 지연 원인은 8개 질의-청크 쌍에 대한 CrossEncoder 재순위화(약 600–700ms)이며, "
    "MiniLM 임베딩 단계는 약 50–100ms를 기여하고, Chroma ANN 검색은 무시할 수 있는 수준이다. "
    "(그림 3 참조) "
    "본 지연 측정은 검색 단계만을 대상으로 하며, LLM 생성 단계(통상 2–4초)는 두 엔진에서 동일하게 발생한다. "
    "따라서 실제 사용자 체감 응답 시간 차이는 순수 검색 지연 비교보다 작으며, "
    "Legal DB의 속도 이점은 서버 측 캐싱, 배치 평가, 인터랙티브 환경에서 가장 두드러진다."
)
add_body(doc,
    "하이브리드 폴백 전략은 150문항 중 146문항(97.3%)에서 Legal DB 지연 수준(1–2ms)을 유지한다. "
    "단 4문항에서만 FTS 결과가 없어 RAG 폴백이 작동하였다. "
    "합집합 하이브리드는 매 질의마다 두 엔진을 순차적으로 실행하므로 전체 RAG 지연이 발생한다. "
    "지연 시간이 중요한 애플리케이션에서는 하이브리드 폴백이 실용적인 운영 지점을 제공한다."
)

add_heading(doc, "5.4 검색 핵심어 포함률 (핵심어 적중률)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "전체 150문항에 대해 검색된 조문 텍스트에 예상 법률 핵심어가 포함되는지를 기준으로 "
    "핵심어 적중률(R-KHR)을 평가하였다. 이는 LLM 추론 없이 검색 단계에서 "
    "필요한 법률 용어가 확보되는지를 측정한다."
)
add_table_caption(doc, "표 6. 검색 핵심어 적중률 (R-KHR) — 전체 150문항.")
add_simple_table(doc,
    ["질문 유형", "n", "Legal DB KHR", "전통적 RAG KHR", "우위"],
    [
        ["단순형",      "60",  "0.583", "0.524", "LDB"],
        ["교차참조형",  "40",  "0.547", "0.527", "LDB"],
        ["다단계형",    "24",  "0.640", "0.527", "LDB"],
        ["의미론형",    "26",  "0.500", "0.455", "LDB"],
        ["전체",        "150", "0.568 ±0.059", "0.513 ±0.065", "LDB"],
    ]
)
add_body(doc,
    "Legal DB는 모든 질문 유형에서 전통적 RAG보다 높은 핵심어 포함률을 기록하였다(전체: 0.568 대 0.513). "
    "격차는 다단계형에서 가장 크다(+11.3%p). 의미론형에서 RAG의 AHR 우위(0.577 대 0.359; 표 3)가 "
    "핵심어 포함률로는 이어지지 않으며(0.455 대 0.500), 청크 단편화로 법률 용어가 누락되기 때문이다. "
    "Legal DB의 조문 경계 보존 검색이 일관되게 높은 핵심어 포함률을 달성한다(LDB 우위 35건, RAG 21건, 동점 94건)."
)

add_heading(doc, "5.5 사례 분석", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "세 대표 사례가 상호 보완적 강점을 보여준다. "
    "(A) 한자 격차: '중혼 금지' 질의에서 Legal DB는 한자 확장(重婚)으로 제810조를 0.4ms 내 검색(AHR=1.0), "
    "RAG는 한자 미인식으로 실패(AHR=0.0). "
    "(B) 의미론적 환언: '바람 피우다' 질의에서 RAG는 일상어-법률 의미 가교로 제840조 검색 성공(AHR=1.0), "
    "Legal DB는 裁判上離婚原因 한자 FTS 매칭 불가로 실패. "
    "(C) 다단계: '협의이혼 절차' 질의에서 LDB=[834,836], RAG=[836,836-2] 각각 AHR=0.50이나 "
    "합집합은 4개 조문 전체 검색(AHR=1.0), 두 전략의 보완적 부분집합을 실증."
)

add_heading(doc, "5.6 구성 요소 제거 실험", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "각 구성 요소의 기여도를 분리하기 위해 세 가지 Legal DB 엔진 변형을 150문항 전체에 걸쳐 평가하였다(표 7): "
    "(가) LDB-base — FTS5 키워드 검색만 수행, 직접 조문 조회 및 그래프 탐색 없음; "
    "(나) LDB-direct — FTS5 + 질의의 명시적 조문 번호로부터 직접 조회; "
    "(다) LDB-full — FTS5 + 직접 조회 + 교차참조 그래프 탐색 (탐색 깊이=2). (본 논문의 주 평가 시스템)"
)

add_table_caption(doc, "표 7. 구성 요소 제거 실험: Legal DB 엔진 변형별 조문 적중률 (150문항).")
add_simple_table(doc,
    ["질문 유형", "n", "LDB-base", "LDB-direct", "LDB-full"],
    [
        ["단순형",     "60",  "0.567", "1.000", "1.000"],
        ["교차참조형", "40",  "0.396", "0.421", "0.421"],
        ["다단계형",   "24",  "0.458", "0.458", "0.458"],
        ["의미론형",   "26",  "0.359", "0.359", "0.359"],
        ["전체",       "150", "0.468", "0.648", "0.648"],
    ]
)
add_body(doc,
    "직접 조문 조회는 가장 중요한 단일 구성 요소로, 전체 AHR에 +0.180을 기여하며(0.468 → 0.648), "
    "단순형 AHR을 0.567에서 1.000으로 향상시킨다(+76% 상대적 향상). "
    "교차참조 그래프 탐색은 데이터셋에서 추가적인 AHR 향상이 없다(+0.000). "
    "정답 교차참조 및 다단계형 문항이 명시적 인용 연쇄보다 의미론적 다단계 추론을 평가하도록 "
    "설계되었기 때문이다. 세 변형 모두 중위 지연 시간은 1ms 미만으로, 어떤 구성 요소도 "
    "측정 가능한 검색 오버헤드를 추가하지 않는다."
)

add_heading(doc, "5.7 정밀도·재현율·F1 분석", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "표 8은 세 가지 주요 전략의 정밀도@k와 재현율(AHR), F1을 보고한다. "
    "정밀도는 P = |검색 ∩ 예상| / |검색|으로 산출한다."
)
add_table_caption(doc, "표 8. 질문 유형별 정밀도·재현율·F1 (150문항, 질문당 거시 평균).")
add_simple_table(doc,
    ["질문 유형", "엔진", "정밀도", "재현율", "F1"],
    [
        ["단순형",   "Legal DB",    "0.928", "1.000", "0.947"],
        ["(n=60)",   "전통적 RAG",  "0.173", "0.733", "0.273"],
        ["",         "합집합",      "0.300", "1.000", "0.419"],
        ["교차참조형","Legal DB",   "0.164", "0.421", "0.220"],
        ["(n=40)",   "전통적 RAG",  "0.301", "0.621", "0.396"],
        ["",         "합집합",      "0.176", "0.717", "0.277"],
        ["다단계형", "Legal DB",    "0.170", "0.458", "0.242"],
        ["(n=24)",   "전통적 RAG",  "0.300", "0.517", "0.369"],
        ["",         "합집합",      "0.188", "0.681", "0.289"],
        ["의미론형", "Legal DB",    "0.071", "0.359", "0.113"],
        ["(n=26)",   "전통적 RAG",  "0.156", "0.577", "0.242"],
        ["",         "합집합",      "0.091", "0.686", "0.158"],
        ["전체",     "Legal DB",    "0.454", "0.648", "0.496"],
        ["(n=150)",  "전통적 RAG",  "0.225", "0.642", "0.316"],
        ["",         "합집합",      "0.213", "0.819", "0.315"],
    ]
)
add_body(doc,
    "참고: F1 값은 질문별 조화 평균의 거시 평균으로, 위 열의 평균 정밀도와 재현율의 조화 평균과 같지 않다."
)
add_body(doc,
    "Legal DB 엔진은 단순형 질문에서 가장 높은 F1(0.947)과 전체 최고 정밀도(0.454)를 달성한다. "
    "전통적 RAG는 교차참조형(F1 0.396 대 0.220), 다단계형(0.369 대 0.242), "
    "의미론형(0.242 대 0.113)에서 Legal DB를 능가한다. "
    "합집합 하이브리드는 재현율을 최대화하지만(0.819) 정밀도가 낮다(0.213). "
    "이는 평균적으로 질의당 약 4.7개 조문이 검색되며 그 중 1개만 정답임을 의미한다. "
    "이 정밀도-재현율 트레이드오프는 관련 조문 누락(위음성)이 무관련 조문 포함(위양성)보다 "
    "더 큰 비용을 초래하는 법률 Q&A 맥락에서는 수용 가능하다. LLM 생성 단계에서 무관련 맥락을 "
    "걸러낼 수 있기 때문이다. "
    "다만 대량의 무관련 조문이 LLM 프롬프트에 포함될 경우 사실성 저하 가능성이 있으며, "
    "이에 대한 생성 답변 품질 평가는 향후 연구 과제로 남는다."
)

add_heading(doc, "5.8 합집합+재순위화 분석", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "다섯 번째 전략으로 합집합+재순위화를 평가한다. 이 전략은 합집합 하이브리드의 "
    "병합된 조문 집합에 교차 인코더 재순위화(BAAI/bge-reranker-base)를 적용하여 "
    "상위 5개 조문만을 유지한다(표 9)."
)
add_table_caption(doc, "표 9. 합집합 하이브리드 대 합집합+재순위화 (조문 적중률, 150문항).")
add_simple_table(doc,
    ["질문 유형", "n", "합집합 하이브리드", "합집합+재순위화", "Δ"],
    [
        ["단순형",     "60",  "1.000", "1.000", "0.000"],
        ["교차참조형", "40",  "0.717", "0.542", "−0.175"],
        ["다단계형",   "24",  "0.681", "0.441", "−0.240"],
        ["의미론형",   "26",  "0.686", "0.551", "−0.135"],
        ["전체",       "150", "0.819", "0.711", "−0.108"],
    ]
)
add_body(doc,
    "합집합+재순위화는 전체적으로 10.8 pp 낮은 성능을 보인다(0.711 대 0.819). "
    "두 가지 근본 원인이 확인된다. "
    "(1) 상위 5개 절단으로 인한 교차참조 조문 제거: 교차참조 및 다단계형 질문에서 "
    "합집합 하이브리드는 복수의 상호 연결 조문을 올바르게 검색하지만, "
    "교차 인코더가 각 조문을 질의와 독립적으로 채점하여 "
    "인용 연쇄를 통해 간접적으로 관련된 조문에 낮은 점수를 부여한다. "
    "상위 5개로 절단하면 이 간접 관련 조문들이 제거된다. "
    "(2) 재순위화 모델의 학습 도메인 불일치: BAAI/bge-reranker-base는 "
    "일반 웹 데이터로 학습되어 법률 인용 그래프 추론 능력이 없다. "
    "이 결과는 법률 검색에서 완전 집합 검색이 재순위화보다 우수하며, "
    "효과적인 법률 재순위화는 인용 그래프 구조를 관련성 신호로 활용해야 함을 시사한다."
)


add_heading(doc, "5.9 BM25 기반선 비교", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "BM25Okapi(공백 분리, top-5)를 어휘 기반선으로 평가하였다(LLM·임베딩 없음)."
)
add_table_caption(doc, "표 9b. BM25 기반선과 Legal DB, 전통적 RAG 비교 (AHR, n=150; BM25/RAG top-5, 교차 인코더 재순위화 포함).")
add_simple_table(doc,
    ["질문 유형", "n", "BM25", "Legal DB", "전통적 RAG", "합집합 하이브리드"],
    [
        ["단순형",      "60",  "0.567", "1.000", "0.733", "1.000"],
        ["교차참조형",  "40",  "0.392", "0.421", "0.621", "0.717"],
        ["다단계형",    "24",  "0.351", "0.458", "0.517", "0.681"],
        ["의미론형",    "26",  "0.135", "0.359", "0.577", "0.686"],
        ["전체",        "150", "0.411", "0.648", "0.642", "0.819"],
        ["지연 시간(중위)", "—", "0.6 ms", "1.7 ms", "845 ms", "849 ms"],
    ]
)
add_body(doc,
    "BM25 전체 AHR=0.411로 Legal DB(0.648) 대비 −36.6%, RAG(0.642) 대비 −36.0%. "
    "격차는 의미론형에서 가장 크다(BM25=0.135 대 RAG=0.577, Δ=0.442). 지연 0.6ms이나 "
    "두 제안 전략이 모든 유형에서 크게 능가한다."
)

add_heading(doc, "5.10 검색 깊이(Top-k) 민감도 분석", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "재순위화 상한 top-5 고정 시 k ∈ {3, 5, 8, 10, 15, 20}에 대한 RAG 민감도를 분석하였다."
)
add_table_caption(doc, "표 9c. 검색 깊이 k에 따른 RAG AHR 및 지연 시간 (재순위화 top-5, n=150).")
add_simple_table(doc,
    ["k", "AHR", "중위 지연(ms)", "비고"],
    [
        ["3",  "0.507", "42",   "과소 검색; 후보 부족"],
        ["5",  "0.617", "31",   "빠름; 재순위화 작동 없음"],
        ["8",  "0.642", "1562", "★ 최고 AHR; 기본 설정"],
        ["10", "0.622", "1963", "수확 체감; 지연 증가"],
        ["15", "0.626", "3455", "k=8 대비 개선 없음"],
        ["20", "0.603", "4856", "저관련성 문서로 성능 저하"],
    ]
)
add_body(doc,
    "AHR은 k=8(0.642)에서 최고치; k>8에서 저관련성 후보가 재순위화 품질을 저해하여 감소. "
    "k=5의 낮은 지연(31ms)은 교차 인코더 미호출 때문이며, k=8은 재순위화 실행으로 1,562ms. "
    "k=8이 검색 범위와 잡음·지연 간 최적 균형임을 확인한다."
)

add_heading(doc, "5.11 역순위 융합(RRF) 전략", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "RRF(d) = Σ 1/(k+rank(d)) (k=60)로 순위 목록을 결합하여 top-8 반환. "
    "이 실험에서 RAG는 교차 인코더 없이 원시 유사도 top-8을 사용하므로 "
    "표 9d 값(RAG=0.662, 합집합=0.760)은 표 3(RAG=0.642, 합집합=0.819)과 다르다."
)
add_table_caption(doc, "표 9d. RRF 융합 대 개별 전략 비교 (AHR, 95% CI, n=150; RAG·BM25 top-8, 교차 인코더 재순위화 미적용).")
add_simple_table(doc,
    ["전략", "전체 AHR", "단순형", "교차참조형", "다단계형", "의미론형"],
    [
        ["BM25",              "0.522 ±0.076", "0.617", "0.521", "0.559", "0.269"],
        ["Legal DB",          "0.648 ±0.069", "1.000", "0.421", "0.458", "0.359"],
        ["전통적 RAG",        "0.662 ±0.065", "0.783", "0.621", "0.517", "0.577"],
        ["합집합 (LDB+RAG)",  "0.760 ±0.057", "1.000", "0.625", "0.569", "0.590"],
        ["RRF (BM25+RAG)",    "0.708 ±0.062", "0.833", "0.700", "0.590", "0.538"],
        ["RRF (LDB+RAG) ★",  "0.794 ±0.053", "1.000", "0.696", "0.604", "0.647"],
        ["RRF (전체 3종)",    "0.735 ±0.061", "1.000", "0.638", "0.538", "0.455"],
    ]
)
add_body(doc,
    "RRF(LDB+RAG)가 전체 AHR 0.794로 단순 합집합(0.760) 대비 +3.4%p 우수하며, "
    "교차참조형(+7.1%p)·의미론형(+5.7%p)에서 격차가 크다. "
    "BM25 추가는 개선이 없고 의미론형에서 −19.2%p 저하로, BM25 어휘 신호가 LDB FTS에 이미 포함됨을 시사한다."
)

add_heading(doc, "5.12 언어별 성능 분석", size=HEAD2_PT, space_before=6, space_after=3)
add_table_caption(doc, "표 9e. 코퍼스 언어별 AHR (95% CI).")
add_simple_table(doc,
    ["언어", "Legal DB", "전통적 RAG", "폴백 하이브리드", "합집합 하이브리드"],
    [
        ["한국어 (n=87)",    "0.584 ±0.094", "0.546 ±0.092", "0.596 ±0.093", "0.799 ±0.071"],
        ["베트남어 (n=63)", "0.735 ±0.097", "0.774 ±0.082", "0.735 ±0.097", "0.847 ±0.073"],
    ]
)
add_body(doc,
    "한국어에서 LDB>RAG(+3.8%p), 베트남어에서 RAG>LDB(+3.9%p). "
    "McNemar 검정은 두 언어 모두 유의하지 않아(한국어 χ²=0.516, 베트남어 χ²=0.000, n.s.) "
    "두 엔진이 언어에 관계없이 상호 보완적임을 확인한다. "
    "합집합은 한국어 0.799, 베트남어 0.847로 언어 중립적 견고성을 보인다."
)

add_heading(doc, "5.13 오류 분석", size=HEAD2_PT, space_before=6, space_after=3)
add_table_caption(doc, "표 9f. 오류 근본 원인 분석 (n=150).")
add_simple_table(doc,
    ["근본 원인", "n", "%", "설명"],
    [
        ["정확 (양쪽 모두 통과)", "61", "40.7%", "LDB와 RAG 모두 정확히 검색"],
        ["L1 — 한자/문자 차이",    "20", "13.3%", "한국어 단순형에서 RAG 실패: 한자가 다국어 임베딩에서 과소표현"],
        ["L2 — 교차참조 누락",     "9",  "6.0%",  "교차참조/다단계형에서 LDB 실패: hop=2 그래프 순회 불충분"],
        ["L3 — FTS 잡음",          "7",  "4.7%",  "의미론형에서 LDB 실패: 조문 번호 없는 질의에서 FTS가 오답 반환"],
        ["L4 — 의미론적 불일치",   "2",  "1.3%",  "의미론/다단계형에서 RAG 실패: 법률 임베딩이 의미 포착 실패"],
        ["L5 — 양쪽 모두 실패",    "51", "34.0%", "두 엔진 모두 실패: 3개 이상 조문 또는 암묵적 추론 필요"],
    ]
)
add_body(doc,
    "주요 실패: L5(양쪽 모두 실패, 34.0%) — 3개 이상 조문 추론이 필요한 교차참조형·다단계형·의미론형에 집중. "
    "L1(한자 차이, 13.3%) — 한자가 다국어 임베딩에서 과소표현(한국어 RAG 실패율 57% 대 베트남어 37%). "
    "L2–L4는 합산 12.0%에 불과해 아키텍처 실패보다 다조문 추론 난이도가 근본 원인임을 보여준다."
)

add_heading(doc, "5.14 통계적 유의성 검증", size=HEAD2_PT, space_before=6, space_after=3)
add_table_caption(doc, "표 9g. 주요 전략 쌍에 대한 Wilcoxon 부호순위 검정 결과 (n=150).")
add_simple_table(doc,
    ["비교", "W 통계량", "p-값", "유의성"],
    [
        ["RRF(LDB+RAG) vs BM25",           "429.0", "< 0.001", "*** p<0.001"],
        ["RRF(LDB+RAG) vs Legal DB",        "67.5",  "< 0.001", "*** p<0.001"],
        ["RRF(LDB+RAG) vs 전통적 RAG",     "0.0",   "< 0.001", "*** p<0.001"],
        ["RRF(LDB+RAG) vs 합집합(LDB+RAG)","39.0",  "= 0.013", "* p<0.05"],
        ["RRF(LDB+RAG) vs RRF(BM25+RAG)",  "132.5", "= 0.002", "** p<0.01"],
        ["합집합(LDB+RAG) vs Legal DB",    "18.0",  "< 0.001", "*** p<0.001"],
        ["합집합(LDB+RAG) vs 전통적 RAG",  "178.5", "= 0.002", "** p<0.01"],
        ["Legal DB vs 전통적 RAG",         "777.0", "= 0.862", "n.s."],
    ]
)
add_body(doc,
    "RRF(LDB+RAG)는 모든 개별 검색기(p<0.001)와 합집합(LDB+RAG)(p=0.013)보다 통계적으로 "
    "유의하게 우수하여 소프트 순위 융합이 하드 합집합 대비 신뢰할 수 있는 개선임을 확인한다. "
    "150문항으로 확장 시 합집합이 RAG 대비 p<0.01, LDB 대비 p<0.001 수준으로 유의해져 "
    "하이브리드 검색의 이점이 더욱 명확히 입증된다. "
    "Legal DB와 전통적 RAG는 전체적으로 유의한 차이가 없으나(p=0.862) 질문 유형별로는 "
    "명확히 상이한 양상을 보이며, BM25가 약한 전략인 모든 비교에서 p<0.001이다."
)


FIG_DIR = ROOT / "results"
add_figure(doc, FIG_DIR / "fig_hit_rate_by_type.png",
           "그림 2. 네 가지 전략의 질문 유형별 조문 적중률 (150문항).",
           width_cm=7.5)
add_figure(doc, FIG_DIR / "fig_latency.png",
           "그림 3. 엔진 및 코퍼스 언어별 검색 지연 시간 분포 (로그 스케일).",
           width_cm=7.5)
add_figure(doc, FIG_DIR / "fig_winner_dist.png",
           "그림 4. 150문항에 걸친 엔진별 승리 건수 (동점 공유).",
           width_cm=7.5)

# ── 5.13 케이스 분석 ─────────────────────────────────────────────────────────
add_heading(doc, "5.15 질의 유형별 사례 분석", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "네 가지 대표적 케이스를 통해 엔진별 성패 원인을 분석한다."
)

add_heading(doc, "케이스 A — 한자 조문 직접 조회 (Legal DB 우위)", size=HEAD2_PT, bold=False, space_before=4, space_after=2)
add_body(doc,
    '질의: "제810조는 무엇을 금지하는가?" (단순형, 한국어)'
    "\n예상 조문: 제810조(重婚의 禁止). "
    "Legal DB는 조문 번호 패턴을 추출하여 직접 제810조를 반환(AHR=1.000). "
    "전통적 RAG는 조문 번호 없이 의미 유사도 검색 결과 제924·927·878조를 반환(AHR=0.000). "
    "제810조 제목의 한자 '重婚'이 paraphrase-multilingual-MiniLM-L12-v2의 임베딩 공간에서 "
    "'중혼'(한글) 표현과 분리되어, RAG가 번호가 명시된 단순 질의에서도 정답 조문을 "
    "상위 k=8에 포함하지 못하는 한자 격차(§5.2.2)의 전형적 사례이다."
)

add_heading(doc, "케이스 B — 의미론적 환언 (전통적 RAG 우위)", size=HEAD2_PT, bold=False, space_before=4, space_after=2)
add_body(doc,
    '질의: "남편이 바람을 피웠을 때 아내는 이혼을 요구할 수 있는가?" (의미론형, 한국어)'
    "\n예상 조문: 제840조(재판상 이혼 원인). "
    "Legal DB의 FTS는 '바람', '이혼 요구' 등 일상어를 법률 어휘인 '부정행위'(제840조 1호)로 "
    "연결하지 못해 AHR=0.000. "
    "전통적 RAG는 의미 임베딩을 통해 질의 맥락과 제840조를 올바르게 대응시켜 AHR=1.000. "
    "이 패턴은 의미론형 150문항 중 전통적 RAG의 AHR(0.577) > Legal DB AHR(0.359)를 "
    "설명하는 주요 요인으로, 조문 번호가 없는 개념적 질의에는 의미론적 검색이 필수적임을 보여준다."
)

add_heading(doc, "케이스 C — 3개 이상 다단계 조문 (두 엔진 모두 실패)", size=HEAD2_PT, bold=False, space_before=4, space_after=2)
add_body(doc,
    '질의: "부양 의무자가 여러 명인 경우 부양 의무 이행 방법과 순위는?" (교차참조형, 한국어)'
    "\n예상 조문: 제974·975·976조(3개 조문 모두 필요). "
    "Legal DB는 부양 관련 FTS로 일부 조문을 검색하나 세 조문 전체 AHR=0.000. "
    "전통적 RAG 역시 AHR=0.000으로 k=8 내에 세 조문 중 2개 이상을 포함하지 못함. "
    "합집합 하이브리드도 AHR=0.000. "
    "이 케이스는 L5 실패 범주(두 엔진 모두 실패, 전체 13/150=8.7%)의 전형으로, "
    "3개 이상 조문을 동시에 필요로 하는 다단계 질의는 현행 단일 검색 패스로 해결이 어렵고 "
    "반복적 검색(iterative retrieval) 또는 chain-of-thought 프롬프팅이 필요함을 시사한다."
)

# ── 5.16 답변 품질 평가 ───────────────────────────────────────────────────────
add_heading(doc, "5.16 답변 품질 평가 (LLM-as-Judge)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "검색 정확도(AHR)에 더하여, 최종 생성 답변의 품질을 LLM-as-Judge 방식으로 평가하였다. "
    "한국어 10문항·베트남어 10문항(총 20문항, 단순·교차참조·의미론·다단계형 혼합)을 대상으로 "
    "Legal DB 엔진과 전통적 RAG 각각에서 답변을 생성한 후, "
    "동일 모델(Qwen 3.8-27B)을 판사(judge)로 사용하여 4가지 차원을 1–5점 척도로 평가하였다. "
    "평가 차원은 관련성(relevance), 조문 정확성(article accuracy), 완성도(completeness), "
    "충실성(faithfulness: 조문 외 내용 추가 없음)이다."
)

# Table 10 — 답변 품질 (LLM-as-Judge)
add_table_caption(doc, "표 10. 차원별·언어별 답변 품질 점수 (1–5점, n=20, LLM-as-Judge).")
add_simple_table(doc,
    headers=["구분", "평가 항목", "Legal DB", "전통적 RAG"],
    rows=[
        ["차원별",  "관련성 (Relevance)",          "4.20", "4.15"],
        ["",        "조문 정확성 (Article Acc.)",   "3.90", "4.00"],
        ["",        "완성도 (Completeness)",         "3.65", "3.35"],
        ["",        "충실성 (Faithfulness)",          "3.95", "4.10"],
        ["",        "전체 평균",                      "3.93", "3.90"],
        ["언어별",  "한국어 (n=10)",                 "3.85", "3.43"],
        ["",        "베트남어 (n=10)",               "4.00", "4.38"],
        ["유형별",  "단순형 (n=10)",                 "4.83", "4.38"],
        ["",        "교차참조·의미론형 (n=10)",      "3.03", "3.43"],
    ],
)

add_body(doc,
    "표 10에서 전체 평균은 Legal DB 3.93점 대 RAG 3.90점으로 통계적으로 유의미한 차이가 없다. "
    "그러나 언어별 분해 결과는 검색 성능(AHR)과 일관된 패턴을 보인다: "
    "한국어에서는 Legal DB가 RAG보다 0.42점 높은데(3.85 대 3.43), "
    "이는 직접 조문 조회가 Hanja 격차로 취약한 RAG 대비 정확한 조문을 제공하기 때문이다. "
    "베트남어에서는 반대로 RAG가 0.38점 높아(4.38 대 4.00), "
    "의미론적 검색이 교차참조형·의미론형 질의에서 더 적절한 조문을 제공함을 확인한다. "
    "단순형 질의에서 Legal DB는 4.83점으로 최고 성능을 보이며, "
    "완성도 차원에서 LDB가 RAG 대비 +0.30점 높아 구조화된 조문 단위 맥락이 "
    "더 완전한 답변 생성에 기여함을 시사한다. "
    "한편 충실성 차원에서는 RAG가 미세하게 높아(4.10 대 3.95), "
    "LDB가 더 광범위한 조문 맥락을 제공할 때 LLM이 간혹 조문 범위를 벗어나는 답변을 "
    "생성할 가능성이 있음을 시사한다. "
    "본 평가의 한계로, (1) 판사 모델이 답변 생성 모델과 동일하여 자기평가 편향 가능성이 있고, "
    "(2) n=20의 소규모 표본으로 통계적 검정력이 제한된다는 점을 유의해야 한다."
)

# ── 6. 논의 ──────────────────────────────────────────────────────────────────
add_heading(doc, "6. 논의", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "6.1 전략별 적용 가이드", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "실험 결과는 세 가지 배포 시나리오별로 명확한 지침을 제공한다."
)
add_body(doc,
    "시나리오 1 — 법조인·법률 보조 소프트웨어(정밀도 우선): Legal DB 엔진이 권장된다. "
    "단순형 AHR=1.000, 지연 약 2ms, 전체 최고 정밀도(0.454)를 제공하며, "
    "조문 번호를 직접 인용하는 시간 민감 업무에서 결정론적 정확성을 보장한다. "
    "모든 답변이 특정 조문으로 추적 가능하므로 법적 감사 추적이 필요한 환경에도 적합하다."
)
add_body(doc,
    "시나리오 2 — 법률 배경 없는 한-베 부부 대상 공개 Q&A(재현율 우선): 합집합 하이브리드가 권장된다. "
    "최고 재현율(AHR=0.819)로 필요한 조문을 누락할 위험을 최소화하며, "
    "지연 약 849ms는 LLM 생성 단계(통상 2–4초) 대비 무시할 수 있는 수준이다. "
    "낮은 정밀도(0.213)는 LLM이 생성 단계에서 무관련 조문을 걸러낼 수 있으므로 수용 가능하다."
)
add_body(doc,
    "시나리오 3 — 단일 언어 도메인 또는 비용 제약 환경(균형): 폴백 하이브리드가 적합하다. "
    "질의의 97.3%에서 Legal DB의 2ms 지연을 유지하며, FTS 실패(4문항, 2.7%)에서만 RAG를 호출한다. "
    "합집합 대비 RAG 호출 비용을 최소화하면서 엣지 케이스를 처리하는 운영 효율적인 선택지이다."
)

add_heading(doc, "6.2 법률 RAG 시스템 설계에의 시사점", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "본 연구 결과는 '의미론적 검색이 법률 Q&A에서 보편적으로 우월하다'는 가정에 세 가지 측면에서 "
    "의문을 제기한다."
)
add_body(doc,
    "첫째, 한자 격차(§5.2.2): 다국어 임베딩 모델이 한국 법령의 한자 표기를 체계적으로 과소표현하여 "
    "단순형 AHR이 RAG 0.543 대 LDB 1.000에 그친다. "
    "이는 동아시아 법률 RAG 시스템이 표기 다양성(한글·한자·로마자)을 반드시 "
    "명시적으로 처리해야 함을 시사한다. 한자 확장 사전(제810조 重婚의 禁止 → '중혼' 매핑)이나 "
    "한국 법령 특화 파인튜닝이 실질적인 개선책이 될 수 있다."
)
add_body(doc,
    "둘째, 평가 지표의 다층성: R-KHR 결과(§5.4)는 의미론형에서 RAG의 AHR 이점(0.577 대 0.359)이 "
    "핵심어 포함률로는 이어지지 않음을 보인다(R-KHR: RAG 0.455 대 LDB 0.500). "
    "조문을 찾았더라도 답변에 필요한 법률 용어가 포함되지 않는 경우가 존재하며, "
    "향후 법률 Q&A 시스템 평가는 AHR과 KHR을 함께 보고해야 한다."
)
add_body(doc,
    "셋째, 범용 재순위화의 한계(§5.8): BGE-reranker-base 교차 인코더는 합집합 조문 집합에 적용 시 "
    "AHR을 0.819에서 0.711로 오히려 저하시킨다. "
    "재순위화가 의미론적 유사도를 기준으로 상위 5개를 선별하는 과정에서 "
    "인용 연쇄로만 연결된 간접 관련 조문(법률적으로는 필수이나 질의와 의미적으로 거리가 있는 조문)을 "
    "제거하기 때문이다. 법률 도메인에서는 인용 그래프 구조를 반영한 도메인 특화 재순위화가 필요하다."
)

add_heading(doc, "6.3 일반화 가능성 및 향후 연구 과제", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Legal DB 엔진의 파이프라인(정규식 조문 경계 파싱 → FTS5 색인 → 그래프 탐색)은 "
    "언어·관할권에 독립적이며, 조문 단위로 구조화된 디지털 법령 텍스트가 존재하면 "
    "동일 방식을 적용할 수 있다. "
    "한-일, 한-중 국제결혼 법률 Q&A, 형사소송법·계약법 등 다른 법률 도메인, "
    "유럽 단일 사법 체계 같은 복수 관할권 비교에도 확장 가능하다. "
    "본 연구에서 제안한 네 가지 질문 유형(단순·교차참조·다단계·의미론형) 분류 체계는 "
    "관할권에 걸쳐 범용적이며, 법률 Q&A 평가 프레임워크로 재활용될 수 있다."
)
add_body(doc,
    "단기 과제: "
    "(1) 인용 그래프 인식 재순위화(citation-aware reranking)를 설계하여 "
    "합집합 하이브리드의 정밀도(현 0.213)를 개선한다. "
    "(2) 한-베 법률 유의어 사전을 구축하여 L1(한자 격차)과 L3(FTS 어휘 불일치) 오류를 줄인다. "
    "장기 과제: "
    "(3) 한국 법령 텍스트로 대조 파인튜닝된 임베딩 모델로 한자 격차(RAG 0.543 대 LDB 1.000)를 해소한다. "
    "(4) 한-베 부부 실사용자 대상 사용자 연구를 통해 검색 성능이 실제 법률 이해도 향상으로 이어지는지 검증한다."
)

# ── 7. 결론 ──────────────────────────────────────────────────────────────────
add_heading(doc, "7. 결론", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "본 논문은 규칙 기반 Legal DB 엔진과 벡터 기반 RAG가 한-베 가족법 검색에서 "
    "상호 보완적 강점을 지님을 150문항 벤치마크로 실증하였다. "
    "Legal DB 엔진은 정확한 조문 조회(단순형 AHR=1.000, F1=0.947, 지연 약 2ms)에서, "
    "RAG는 의미론적 환언·교차참조·다단계 검색(AHR=0.577, 0.621, 0.517)에서 각각 이점을 보인다. "
    "두 엔진의 전체 AHR은 거의 동일하나(0.648 대 0.642), 질문 유형별로 명확히 다른 양상을 보여 "
    "어느 단일 엔진도 모든 질문 유형에서 최선이 아님을 확인하였다."
)
add_body(doc,
    "두 엔진의 합집합은 전체 AHR 0.819를 달성하며(단독 엔진 대비 +0.171∼+0.177), "
    "직접 조문 조회가 가장 중요한 단일 구성 요소임을 구성 요소 제거 실험이 확인한다(+0.180 AHR). "
    "한자 격차 분석은 현행 다국어 임베딩 모델이 한국 법령 한자 표기를 체계적으로 "
    "과소표현함을 처음으로 정량화하였으며(단순형 RAG: 한국어 0.543 대 베트남어 1.000), "
    "이는 동아시아 법률 NLP 연구에 중요한 함의를 갖는다. "
    "합집합+재순위화 실험은 범용 교차 인코더가 법률 인용 연쇄 구조를 처리하는 데 "
    "근본적 한계가 있음을 보이며(0.819→0.711), 법률 도메인 특화 재순위화의 필요성을 제기한다. "
    "본 연구의 시스템·데이터셋·평가 프레임워크는 다른 언어 쌍 및 법률 도메인으로 "
    "확장 가능한 기반을 제공한다."
)

add_heading(doc, "연구의 한계", size=HEAD2_PT, bold=True, space_before=6, space_after=3)
lims = [
    "코퍼스는 한국 민법 제4편 제807–979조(1개 편, 429개 조문)와 베트남 혼인가족법 2014(128개 조문)로 "
    "한정되어 있으며, 계약법·형법 등 다른 법률 도메인이나 타 관할권으로의 일반화 가능성은 "
    "별도 연구를 통해 검증되어야 한다.",
    "정답 주석은 저자들이 작성하였으며, 법률 전문가의 독립적 검증을 거치지 않았다.",
    "검색 핵심어 적중률(R-KHR)은 검색된 조문 텍스트에서의 핵심어 포함 여부를 측정하며, "
    "최종 생성 답변에서의 적중률은 측정하지 않는다. 향후 신뢰할 수 있는 다국어 LLM API를 통해 "
    "생성 답변 기반 KHR 평가를 수행해야 한다.",
    "핵심어 적중률(KHR)은 재현율 중심 지표로, 환각된 내용을 처벌하지 않는다.",
    "베트남어 코퍼스의 커버리지는 96%로, OCR 한계로 인해 5개 조문이 누락되었다.",
    "지연 시간은 CPU에서 측정하였으며, GPU 배포 시 RAG 지연이 크게 감소할 수 있다.",
    "단일 LLM으로 평가하였으며, 다른 생성 모델에서는 결과가 달라질 수 있다.",
    "정답 데이터셋의 교차참조형·다단계형 문항이 명시적 인용 연쇄보다 의미론적 추론을 평가하도록 "
    "설계되어, Legal DB 엔진의 그래프 탐색 구성 요소가 충분히 평가되지 않았다. "
    "향후 평가에는 명시적 다단계 인용 탐색을 위한 문항(예: '제840조가 인용하는 제839조의 요건은?')이 포함되어야 한다.",
]
for lim in lims:
    p_lim = doc.add_paragraph(style='List Bullet')
    p_lim.paragraph_format.space_before = Pt(0)
    p_lim.paragraph_format.space_after  = Pt(2)
    r_lim = p_lim.add_run(lim)
    r_lim.font.size = Pt(10.5); r_lim.font.name = 'Times New Roman'

# ── 감사의 글 ─────────────────────────────────────────────────────────────────
add_heading(doc, "감사의 글", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "본 연구는 다국어 법률 정보 검색에 관한 대학원 연구의 일환으로 수행되었다. "
    "SQLite FTS5, Chroma, HuggingFace Transformers, Sentence-Transformers, Groq API의 "
    "개발자 및 유지관리자에게 저비용으로 본 연구를 가능하게 한 오픈소스 및 무료 인프라를 "
    "제공해 준 것에 감사를 표한다. "
    "이중언어 정답 데이터셋은 공개적으로 이용 가능한 법령 텍스트를 바탕으로 구축되었다. "
    "한국 민법(민법)은 법제처(국가법령정보센터)에서, "
    "베트남 혼인가족법 2014(Luật số 52/2014/QH13)는 베트남 국회에서 공표한 원문을 사용하였다. "
    "저자들은 이해충돌이 없음을 선언한다."
)

# ── 참고문헌 ──────────────────────────────────────────────────────────────────
add_heading(doc, "참고문헌", size=HEAD1_PT, space_before=10, space_after=4)

references = [
    "[1] Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. NeurIPS 2020, 33, 9459–9474.",
    "[2] Reimers, N., & Gurevych, I. (2020). Making monolingual sentence embeddings multilingual using knowledge distillation. EMNLP 2020, 4512–4525.",
    "[3] Chalkidis, I., Fergadiotis, M., et al. (2020). LEGAL-BERT: The muppets straight out of law school. Findings of EMNLP 2020, 2898–2904.",
    "[4] Chalkidis, I., Jana, A., et al. (2022). LexGLUE: A benchmark dataset for legal language understanding. ACL 2022, 4310–4330.",
    "[5] Niklaus, J., Matoshi, V., et al. (2023). MultiLegalPile: A 689GB multilingual legal corpus. arXiv:2306.02069.",
    "[6] 통계청. (2023). 2023년 다문화 인구동태 통계. https://kostat.go.kr",
    "[7] SQLite Consortium. (2023). SQLite FTS5 Full-text Search Extension. https://www.sqlite.org/fts5.html",
    "[8] Karpukhin, V., Oğuz, B., et al. (2020). Dense passage retrieval for open-domain QA. EMNLP 2020, 6769–6781.",
    "[9] Goebel, R., Kano, Y., et al. (2024). Overview and discussion of COLIEE 2023. The Review of Socionetwork Strategies, 18(1), 27–47.",
    "[10] Lee, J., Kim, D., Hwang, S., Kim, H., & Lee, G. (2025). KoBLEX: Open legal question answering with multi-hop reasoning. arXiv preprint arXiv:2509.01324.",
    "[11] Gao, Y., Xiong, Y., et al. (2024). Retrieval-augmented generation for LLMs: A survey. arXiv:2312.10997.",
    "[12] Xiao, S., Liu, Z., et al. (2023). C-Pack: Packaged resources to advance general Chinese embedding. arXiv:2309.07597. (BAAI/bge-reranker-base 모델.)",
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
    r_ref.font.size = Pt(SMALL_PT); r_ref.font.name = 'Times New Roman'

# ── Save ──────────────────────────────────────────────────────────────────────
doc.save(str(OUT))
print(f"저장 완료: {OUT}")
