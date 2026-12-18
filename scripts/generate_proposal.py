# -*- coding: utf-8 -*-
"""
Generate 연구 제안서 (Research Proposal) .docx
Topic: Cross-lingual Legal Q&A — Legal DB vs RAG comparison
Timeline: finish by November 2026
"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parent.parent
OUT  = ROOT / "results" / "research_proposal_new.docx"

doc = Document()

# ── Page margins ──────────────────────────────────────────────────────────────
for sec in doc.sections:
    sec.top_margin    = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin   = Cm(3.0)
    sec.right_margin  = Cm(2.5)

# ── Style helpers ──────────────────────────────────────────────────────────────
def set_font(run, size, bold=False, color=None):
    run.font.name = "맑은 고딕"
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    r = run._r
    rPr = r.get_or_add_rPr()
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:eastAsia"), "맑은 고딕")
    rPr.insert(0, rFonts)

def add_title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(16)
    r = p.add_run(text)
    set_font(r, 20, bold=True)

def add_h1(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after  = Pt(4)
    r = p.add_run(text)
    set_font(r, 14, bold=True, color=(0x1F, 0x49, 0x7D))

def add_h2(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after  = Pt(2)
    r = p.add_run(text)
    set_font(r, 11, bold=True)

def add_body(doc, text, indent=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(4)
    if indent:
        p.paragraph_format.left_indent = Cm(0.5)
    r = p.add_run(text)
    set_font(r, 10)

def add_bullet(doc, text, indent_cm=0.5):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(2)
    p.paragraph_format.left_indent  = Cm(indent_cm)
    r = p.add_run(text)
    set_font(r, 10)

def add_table(doc, headers, rows, col_widths=None):
    tbl = doc.add_table(rows=1+len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    # Header row
    hdr = tbl.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.paragraphs[0].clear()
        r = cell.paragraphs[0].add_run(h)
        set_font(r, 9, bold=True)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "1F497D")
        tcPr.append(shd)
        for para in cell.paragraphs:
            for run in para.runs:
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    # Data rows
    for ri, row_data in enumerate(rows):
        row = tbl.rows[ri+1]
        for ci, val in enumerate(row_data):
            cell = row.cells[ci]
            cell.paragraphs[0].clear()
            r = cell.paragraphs[0].add_run(val)
            set_font(r, 9)
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
    # Column widths
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in tbl.rows:
                row.cells[i].width = Cm(w)
    return tbl

# ═══════════════════════════════════════════════════════════════════════════════
# TITLE
# ═══════════════════════════════════════════════════════════════════════════════
add_title(doc, "연구 제안서")

# ═══════════════════════════════════════════════════════════════════════════════
# 1. 연구 제목
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "1. 연구 제목")

p_title = doc.add_paragraph()
p_title.paragraph_format.space_before = Pt(2)
p_title.paragraph_format.space_after  = Pt(4)
r1 = p_title.add_run(
    "한-베 국제결혼 가족법 Q&A를 위한 이중언어 법률 문서 검색 시스템 비교 연구:\n"
    "규칙 기반 검색 엔진과 전통적 RAG의 성능 분석"
)
set_font(r1, 12, bold=True)

p_en = doc.add_paragraph()
p_en.paragraph_format.space_before = Pt(0)
p_en.paragraph_format.space_after  = Pt(6)
r_en = p_en.add_run(
    "(Cross-lingual Legal Q&A for Korean-Vietnamese International Couples: "
    "Comparing Rule-based Retrieval and Traditional RAG on Family Law Documents)"
)
set_font(r_en, 10)
p_en.runs[0].italic = True

# ═══════════════════════════════════════════════════════════════════════════════
# 2. 연구 필요성
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "2. 연구 필요성")
add_body(doc,
    "통계청(2023)에 따르면 한국 내 한-베트남 국제결혼 가족은 약 18만 쌍으로, "
    "외국인 배우자 구성 중 가장 큰 비율을 차지한다. 그러나 이들은 혼인·이혼·친권 등 "
    "가족법 사안에서 언어 장벽과 법률 전문 용어로 인해 정보 접근에 심각한 어려움을 겪고 있다."
)
add_body(doc,
    "최근 LLM 기반 RAG(Retrieval-Augmented Generation) 기술이 법률 Q&A에 적용되고 있으나, "
    "청크 분할로 인한 조문 경계 훼손, 조문 번호 직접 검색 불가, 한자(漢字) 포함 한국 법령 "
    "임베딩 열화 등 법률 문서 특유의 한계가 존재한다. 본 연구는 이러한 문제를 해결하기 위해 "
    "규칙 기반 Legal DB 엔진과 전통적 RAG를 동일 평가 프레임워크에서 비교 분석하고, "
    "다음과 같은 실질적 기여를 제공하고자 한다."
)
add_bullet(doc, "한-베 이중언어 법률 검색 시스템의 최초 정량적 비교 연구")
add_bullet(doc, "법률 문서에 최적화된 규칙 기반 검색 엔진(Legal DB Engine) 설계 및 구현")
add_bullet(doc, "120개 이중언어 정답 데이터셋 구축 및 공개를 통한 후속 연구 기반 마련")
add_bullet(doc, "한자(Hanja) 표기가 다국어 임베딩 모델에 미치는 영향 실증 분석")

# ═══════════════════════════════════════════════════════════════════════════════
# 3. 기존 유사 연구
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "3. 기존 유사 연구")
add_body(doc,
    "법률 NLP 및 RAG 검색 분야의 선행 연구를 분석한 결과, "
    "기존 연구들은 다음과 같은 공통적인 한계를 가지고 있음을 확인하였다."
)

add_table(doc,
    ["연구자 (연도)", "연구 내용", "한계점"],
    [
        ["Chalkidis et al. (2020)\nFindings of EMNLP",
         "LEGAL-BERT: 법률 문서 특화 사전학습 언어 모델 제안",
         "단일 언어(영어) 한정;\n조문 단위 검색 미적용"],
        ["Goebel et al. (2024)\nSocionetwork Strategies",
         "COLIEE: 일본 민법 기반 법률 정보 검색 및 추론 경진대회",
         "단일 언어;\n이중언어 교차 검색 미지원"],
        ["Lee et al. (2025)\nEMNLP",
         "KoBLEX: 한국 법령 기반 시나리오형 다중 추론 Q&A 시스템(ParSeR)",
         "한국어 단일 언어;\n베트남어 법령 미포함"],
        ["Nguyen et al. (2025)\narXiv:2512.14554",
         "LLM의 베트남 법률 지식 벤치마크 평가",
         "RAG 미적용;\n한국 법령과 교차 비교 없음"],
        ["Duong et al. (2026)\narXiv:2605.00116",
         "ViLegalNLI: 베트남 법령 자연어 추론 데이터셋",
         "NLI 과제 한정;\n검색 시스템 비교 없음"],
    ],
    col_widths=[3.5, 6.5, 5.0]
)

add_body(doc,
    "\n결론: 기존 연구들은 단일 언어 법률 시스템에 집중되어 있으며, 한국어·베트남어 "
    "이중언어 환경에서 규칙 기반 검색과 벡터 유사도 검색을 동일한 평가 체계로 비교한 연구는 "
    "현재까지 보고된 바 없다."
)

# ═══════════════════════════════════════════════════════════════════════════════
# 4. 연구 내용 및 차별성
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "4. 연구 내용 및 차별성")

add_h2(doc, "4.1 연구 내용")
add_bullet(doc,
    "한국 민법 제4편 친족(조문 807–979조, 429개 조문)과 베트남 혼인가족법 2014 "
    "(128개 조문)를 대상 코퍼스로 구성"
)
add_bullet(doc,
    "규칙 기반 Legal DB 엔진 구현: SQLite FTS5, 조문 번호 직접 검색, "
    "참조 그래프 순회(hop=2), 언어 불일치 감지"
)
add_bullet(doc,
    "전통적 RAG 파이프라인 구현: 다국어 임베딩(MiniLM-L12), Chroma 벡터 DB, "
    "CrossEncoder 재랭킹(BAAI/bge-reranker-base)"
)
add_bullet(doc,
    "120개 이중언어 정답 데이터셋 구축: 4가지 질문 유형(단순/교차참조/다중추론/의미론)"
)
add_bullet(doc,
    "4가지 검색 전략 비교 벤치마크: Legal DB / Traditional RAG / Hybrid Fallback / Union Hybrid"
)
add_bullet(doc,
    "평가 지표: 조문 적중률(AHR), 키워드 적중률(KHR), Precision/Recall/F1, 검색 지연 시간"
)

add_h2(doc, "4.2 기존 연구와의 차별성")
add_table(doc,
    ["구분", "기존 연구", "본 연구"],
    [
        ["대상 언어",   "단일 언어 (영어/한국어/베트남어)",       "한국어 + 베트남어 이중언어"],
        ["검색 방식",   "벡터 유사도(RAG) 또는 키워드 검색 단독",  "규칙 기반 + RAG 4방향 비교"],
        ["평가 단위",   "청크(chunk) 또는 문서 수준",              "조문(article) 단위 정밀 평가"],
        ["한자 분석",   "미다룸",                                  "한자 표기가 임베딩에 미치는 영향 정량화"],
        ["데이터셋",    "단일 언어 벤치마크",                      "120개 이중언어 정답 데이터셋 구축"],
        ["시스템 공개", "미공개 또는 상업용",                      "오픈소스 (SQLite FTS5 + Chroma)"],
    ],
    col_widths=[3.0, 5.5, 6.5]
)

# ═══════════════════════════════════════════════════════════════════════════════
# 5. 연구 방법
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "5. 연구 방법")

add_h2(doc, "Phase 1 — 시스템 개발 및 데이터 구축 (2026년 5월) ✅ 완료")
add_bullet(doc,
    "기술 스택: Python, SQLite FTS5, Chroma 벡터 DB, "
    "HuggingFace Transformers, Groq LLM API (llama-3.3-70b)"
)
add_bullet(doc,
    "규칙 기반 파싱 (0 LLM 호출) → 조문 DB 구축 → "
    "FTS5 인덱스 + 참조 그래프 → Streamlit UI"
)
add_bullet(doc,
    "120개 이중언어 정답 데이터셋 수동 구축 "
    "(69개 한국어, 51개 베트남어; 4가지 질문 유형)"
)
add_bullet(doc,
    "주석자 간 일치도 검증: Cohen's κ = 0.980 (20개 표본, almost perfect)"
)

add_h2(doc, "Phase 2 — 벤치마크 평가 및 분석 (2026년 5–6월) ✅ 완료")
add_bullet(doc,
    "4개 엔진 동시 벤치마크 실행 → 조문 적중률(AHR), Precision/Recall/F1 산출"
)
add_bullet(doc,
    "언어별·질문 유형별 세분화 분석 (한국어 vs 베트남어, 단순/교차참조/다중추론/의미론)"
)
add_bullet(doc,
    "Ablation study: LDB-base / LDB-direct / LDB-full 성분 기여도 분석"
)
add_bullet(doc,
    "한자 갭 분석: 한자 포함 조문(115개) 대상 RAG 성능 저하 정량화"
)
add_bullet(doc,
    "검색 지연 시간: Legal DB ~2ms vs Traditional RAG ~750ms (~450배 차이)"
)

add_h2(doc, "Phase 3 — 논문 작성 및 투고 (2026년 6월–12월) 🔄 진행 중")
add_bullet(doc,
    "KCI 2열 형식 Word 논문 초안 작성 중 "
    "(영문판 + 한국어 초록, 7개 섹션, 10개 표, 4개 그림)"
)
add_bullet(doc, "Vietnamese 번역본 별도 작성 중")
add_bullet(doc, "영문 교정(proofread) 및 참고문헌 최종 확인 진행 중")
add_bullet(doc, "투고 저널: 정보과학회논문지(Journal of KIISE) 1순위 검토 중")

# ═══════════════════════════════════════════════════════════════════════════════
# 6. 연구 결과 (주요 수치)
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "6. 주요 연구 결과 (벤치마크 요약)")

add_table(doc,
    ["질문 유형", "n", "Legal DB (AHR)", "Traditional RAG (AHR)", "Union Hybrid (AHR)"],
    [
        ["단순 (Simple)",     "45",  "**1.000**", "0.733", "1.000"],
        ["교차참조 (X-ref)",  "31",  "0.430",     "**0.656**", "0.763"],
        ["다중추론 (Multi)",  "21",  "0.460",     "**0.488**", "0.659"],
        ["의미론 (Semantic)", "23",  "0.406",     "**0.565**", "0.688"],
        ["전체 (Overall)",    "120", "0.644",     "0.638",     "**0.819**"],
    ],
    col_widths=[3.5, 1.0, 3.0, 3.5, 3.5]
)

add_body(doc,
    "\n핵심 발견: Legal DB와 RAG는 전체 조문 적중률이 거의 동등(0.644 vs 0.638)하지만 "
    "질문 유형별로 뚜렷한 보완 관계를 보인다. Legal DB는 단순 질문에서 완벽한 성능(1.000)을, "
    "RAG는 교차참조·의미론 질문에서 우위를 보이며, Union Hybrid가 최고 recall(0.819)을 달성한다."
)

# ═══════════════════════════════════════════════════════════════════════════════
# 7. 연구 진행 일정표
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "7. 연구 진행 일정표")

add_table(doc,
    ["기간", "연구 단계", "세부 내용", "상태"],
    [
        ["2026년 5월",     "시스템 개발 및\n데이터 구축",  "Legal DB 엔진 구현, RAG 파이프라인 구축,\nStreamlit UI 개발, 120개 이중언어 정답 데이터셋 구축",      "✅ 완료"],
        ["2026년 5–6월",   "평가 및 분석",                 "4방향 벤치마크 실행, AHR/P/R/F1 산출,\nAblation study, 한자 갭 분석, 주석자 간 일치도 κ=0.980",      "✅ 완료"],
        ["2026년 6–7월",   "논문 초안 작성",               "KCI 2열 형식 Word 논문 작성\n(영문판 + 한국어 초록, 7섹션, 10개 표, 4개 그림)",                       "🔄 진행 중"],
        ["2026년 7–8월",   "논문 최종화",                  "영문 교정(proofread), 저자·소속·이메일 입력,\n저널 선정 (정보과학회논문지 1순위), 최종 검토",           "🔄 진행 중"],
        ["2026년 8–9월",   "논문 투고",                    "KCI 저널 온라인 제출, 커버레터 작성,\n제출 확인 및 접수증 수령",                                        "⏳ 예정"],
        ["2026년 9–10월",  "심사 대응",                    "Reviewer 의견 수렴, 수정본 작성,\n추가 실험 또는 분석 (필요 시)",                                       "⏳ 예정"],
        ["2026년 11–12월", "최종 게재 확정",               "수정본 최종 제출, 게재 승인,\nCamera-ready 제출 → 출판",                                               "🎯 목표"],
    ],
    col_widths=[2.8, 2.8, 6.4, 2.0]
)

# ═══════════════════════════════════════════════════════════════════════════════
# 참고문헌
# ═══════════════════════════════════════════════════════════════════════════════
add_h1(doc, "참고문헌 (References)")

refs = [
    "[1] Lewis, P., Perez, E., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. NeurIPS 2020, 33, 9459–9474.",
    "[2] Chalkidis, I., Fergadiotis, M., et al. (2020). LEGAL-BERT: The muppets straight out of law school. Findings of EMNLP 2020, 2898–2904.",
    "[3] Goebel, R., Kano, Y., et al. (2024). Overview and discussion of COLIEE 2023. The Review of Socionetwork Strategies, 18(1), 111–133.",
    "[4] Lee, J., Kim, D., Hwang, S., Kim, H., & Lee, G. (2025). KoBLEX: Open legal question answering with multi-hop reasoning. In Proceedings of EMNLP 2025. arXiv:2509.01324.",
    "[5] Nguyen, T. D., et al. (2025). Benchmarking Vietnamese legal knowledge of LLMs. arXiv:2512.14554.",
    "[6] Duong, N. T.-H., et al. (2026). ViLegalNLI: Natural language inference for Vietnamese legal texts. arXiv:2605.00116.",
    "[7] Reimers, N., & Gurevych, I. (2020). Making monolingual sentence embeddings multilingual using knowledge distillation. EMNLP 2020, 4512–4525.",
    "[8] Statistics Korea (통계청). (2023). 2023년 다문화 인구동태 통계. https://kostat.go.kr",
    "[9] SQLite Consortium. (2023). SQLite FTS5 Full-text Search Extension. https://www.sqlite.org/fts5.html",
    "[10] Gao, Y., Xiong, Y., et al. (2024). Retrieval-augmented generation for LLMs: A survey. arXiv:2312.10997.",
]
for ref in refs:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(3)
    p.paragraph_format.left_indent  = Cm(0.5)
    p.paragraph_format.first_line_indent = Cm(-0.5)
    r = p.add_run(ref)
    set_font(r, 9)

doc.save(str(OUT))
print(f"Saved: {OUT}")
