"""
Ban dich tieng Viet cua paper KCI.
Output: results/paper_kci_draft_vi.docx
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ── KCI standard sizes ────────────────────────────────────────────────────────
BODY_PT     = 10
BODY_LS     = 1.3
SMALL_PT    = 9
TABLE_PT    = 9
HEAD1_PT    = 12
HEAD2_PT    = 10.5
SPACE_AFTER = 5

ROOT = Path(__file__).resolve().parent.parent
OUT  = ROOT / "results" / "paper_kci_draft_vi.docx"
FIG_DIR = ROOT / "results"

# ── Helpers ───────────────────────────────────────────────────────────────────

def set_two_columns(section):
    sectPr = section._sectPr
    for existing in sectPr.findall(qn('w:cols')):
        sectPr.remove(existing)
    cols = OxmlElement('w:cols')
    cols.set(qn('w:num'), '2')
    cols.set(qn('w:space'), '425')
    sectPr.append(cols)

def set_margins(section, top=2.54, bottom=2.54, left=1.91, right=1.91):
    section.top_margin    = Cm(top)
    section.bottom_margin = Cm(bottom)
    section.left_margin   = Cm(left)
    section.right_margin  = Cm(right)

def _set_line_spacing(fmt, multiplier=BODY_LS):
    fmt.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    fmt.line_spacing      = multiplier

def add_heading(doc, text, level=1, size=HEAD1_PT, bold=True, center=False,
                space_before=14, space_after=5):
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
    run.font.size  = Pt(size)
    run.font.name  = 'Times New Roman'
    run.italic     = italic
    run.bold       = bold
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
    n_cols = len(headers)
    table  = doc.add_table(rows=1 + len(rows), cols=n_cols)
    table.style = 'Table Grid'
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.size = Pt(font_size)
            run.font.name = 'Times New Roman'
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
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
    doc.add_paragraph().paragraph_format.space_after = Pt(10)
    return table

def add_figure(doc, img_path, caption, width_cm=7.5):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after  = Pt(2)
    try:
        run_img = p_img.add_run()
        run_img.add_picture(str(img_path), width=Cm(width_cm))
    except Exception:
        run_img = p_img.add_run(f"[Hình không tìm thấy: {img_path.name}]")
        run_img.italic = True; run_img.font.size = Pt(9)
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after  = Pt(10)
    r_cap = p_cap.add_run(caption)
    r_cap.font.size = Pt(9.5)
    r_cap.font.name = 'Times New Roman'

# ── Xây dựng tài liệu ─────────────────────────────────────────────────────────

doc = Document()
section = doc.sections[0]
set_margins(section, top=2.54, bottom=2.54, left=1.91, right=1.91)
set_two_columns(section)

# ── TIÊU ĐỀ ──────────────────────────────────────────────────────────────────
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

p3 = doc.add_paragraph()
p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
p3.paragraph_format.space_before = Pt(4)
p3.paragraph_format.space_after  = Pt(8)
run3 = p3.add_run(
    "Nghiên cứu So sánh Hệ thống Truy xuất Văn bản Pháp luật Song ngữ\n"
    "phục vụ Hỏi-Đáp Pháp lý cho Cặp đôi Quốc tế Hàn-Việt"
)
run3.italic = True; run3.font.size = Pt(11); run3.font.name = 'Times New Roman'

p4 = doc.add_paragraph()
p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
p4.paragraph_format.space_before = Pt(4)
p4.paragraph_format.space_after  = Pt(4)
run4 = p4.add_run("[Tên tác giả]¹,  [Tên đồng tác giả]²")
run4.font.size = Pt(11); run4.font.name = 'Times New Roman'; run4.bold = True

p5 = doc.add_paragraph()
p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
p5.paragraph_format.space_before = Pt(0)
p5.paragraph_format.space_after  = Pt(2)
run5 = p5.add_run("¹[Trường Đại học / Khoa],  ²[Trường Đại học / Khoa]")
run5.font.size = Pt(9); run5.font.name = 'Times New Roman'

p6 = doc.add_paragraph()
p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
p6.paragraph_format.space_before = Pt(0)
p6.paragraph_format.space_after  = Pt(16)
run6 = p6.add_run("[email@domain]")
run6.font.size = Pt(9); run6.font.name = 'Times New Roman'

p_hr = doc.add_paragraph('─' * 80)
p_hr.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_hr.paragraph_format.space_before = Pt(0)
p_hr.paragraph_format.space_after  = Pt(8)
for run in p_hr.runs:
    run.font.size = Pt(8)

# ── TÓM TẮT ──────────────────────────────────────────────────────────────────
add_heading(doc, "초록 (Tóm tắt tiếng Hàn)", level=1, size=11, center=True,
            space_before=4, space_after=4)
add_body(doc,
    "한국과 베트남 국제결혼 부부 수는 약 18만 쌍(통계청, 2023)에 달하며, 양국의 가족법 체계를 "
    "아우르는 법률 정보 접근에 대한 수요가 증가하고 있다. 본 논문은 한-베 가족법을 대상으로 "
    "이중언어 법률 Q&A 시스템을 구축하고 4가지 검색 전략을 비교 평가한다. 합집합 하이브리드는 "
    "전체 최고 성능 0.819를 기록하였으며, Legal DB 엔진은 단순 질문에서 완벽한 정확도(1.000)와 "
    "약 2ms의 검색 지연 시간을 달성하였다."
)

p_kw = doc.add_paragraph()
p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_kw.paragraph_format.space_before = Pt(4)
p_kw.paragraph_format.space_after  = Pt(12)
r1 = p_kw.add_run("핵심어: ")
r1.bold = True; r1.font.size = Pt(10); r1.font.name = 'Times New Roman'
r2 = p_kw.add_run("법률 질의응답, 이중언어 검색, RAG, FTS5, 한-베 법률")
r2.font.size = Pt(10); r2.font.name = 'Times New Roman'

add_heading(doc, "Tóm tắt", level=1, size=11, center=True, space_before=4, space_after=4)
add_body(doc,
    "Số lượng cặp đôi quốc tế Hàn-Việt đã tăng lên khoảng 180.000 cặp (Cục Thống kê Hàn Quốc, "
    "2023), tạo ra nhu cầu cấp bách về thông tin pháp lý bao gồm hệ thống pháp luật gia đình của "
    "cả hai quốc gia. Bài báo này trình bày và đánh giá một hệ thống hỏi-đáp pháp lý (Q&A) song "
    "ngữ cho luật gia đình Hàn-Việt, so sánh bốn chiến lược truy xuất: (1) Legal DB Engine dựa "
    "trên quy tắc sử dụng SQLite FTS5, tra cứu điều khoản trực tiếp và duyệt đồ thị tham chiếu "
    "chéo; (2) RAG Truyền thống sử dụng truy xuất dày đặc đa ngôn ngữ với tái xếp hạng cross-encoder; "
    "(3) Hybrid FTS-ưu tiên với cơ chế dự phòng nhúng đa ngôn ngữ; và (4) Hợp nhất kết hợp "
    "gộp tập hợp điều khoản từ cả hai engine. Chúng tôi xây dựng bộ dữ liệu đánh giá song ngữ "
    "gồm 120 câu hỏi (69 tiếng Hàn, 51 tiếng Việt) trên bốn loại câu hỏi, bao phủ 429 điều từ "
    "Bộ luật Dân sự Hàn Quốc và 128 điều từ Luật Hôn nhân và Gia đình Việt Nam 2014. Legal DB "
    "Engine đạt độ chính xác hoàn hảo (1,000) trên câu hỏi đơn giản với độ trễ ~2ms, nhanh hơn "
    "RAG khoảng 450 lần. RAG Truyền thống vượt trội trên câu hỏi ngữ nghĩa (0,565 so với 0,406) "
    "và tham chiếu chéo (0,656 so với 0,430). Hợp nhất kết hợp đạt hiệu suất tổng thể cao nhất "
    "là 0,819, thể hiện tính bổ sung rõ rệt giữa Legal DB và RAG."
)

p_kwe = doc.add_paragraph()
p_kwe.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p_kwe.paragraph_format.space_before = Pt(4)
p_kwe.paragraph_format.space_after  = Pt(16)
r3 = p_kwe.add_run("Từ khóa: ")
r3.bold = True; r3.font.size = Pt(10); r3.font.name = 'Times New Roman'
r4 = p_kwe.add_run("hỏi-đáp pháp lý, truy xuất song ngữ, RAG, FTS5, luật Hàn-Việt, truy xuất đa ngôn ngữ")
r4.font.size = Pt(10); r4.font.name = 'Times New Roman'

p_div = doc.add_paragraph('─' * 60)
p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_div.paragraph_format.space_before = Pt(4)
p_div.paragraph_format.space_after  = Pt(4)
for run in p_div.runs:
    run.font.size = Pt(7)

# ── PHẦN 1: GIỚI THIỆU ────────────────────────────────────────────────────────
add_heading(doc, "1. Giới thiệu", size=HEAD1_PT, space_before=10, space_after=4)

add_body(doc,
    "Dân số cặp đôi quốc tế Hàn-Việt—ước tính khoảng 180.000 cặp tính đến năm 2023 (Cục Thống kê "
    "Hàn Quốc, 2023)—là một trong những nhóm hôn nhân xuyên quốc gia lớn nhất tại Hàn Quốc. Các "
    "cặp đôi này thường xuyên gặp phải sự phức tạp pháp lý liên quan đến hai hệ thống pháp luật "
    "khác biệt: Bộ luật Dân sự Hàn Quốc và Luật Hôn nhân và Gia đình Việt Nam. Các câu hỏi về "
    "điều kiện kết hôn, thủ tục ly hôn, phân chia tài sản và quyền nuôi con đòi hỏi thông tin "
    "chính xác từ cả hai hệ thống pháp luật, thường bằng cả hai ngôn ngữ."
)
add_body(doc,
    "Các hệ thống hỏi-đáp pháp lý tự động cung cấp một hướng đi đầy hứa hẹn để giảm thiểu "
    "bất đối xứng thông tin này. Các tiến bộ gần đây trong Retrieval-Augmented Generation (RAG) [1] "
    "đã cho phép hỏi-đáp đa mục đích bằng cách kết hợp truy xuất vector dày đặc với sinh văn bản "
    "từ mô hình ngôn ngữ lớn (LLM). Tuy nhiên, văn bản pháp luật đặt ra những thách thức cụ thể "
    "mà phương pháp RAG tiêu chuẩn không được thiết kế để xử lý:"
)

challenges = [
    "Bảo toàn ranh giới điều khoản. Văn bản pháp luật được cấu trúc xung quanh các điều khoản "
    "(조문/điều) riêng lẻ, mỗi điều có hiệu lực pháp lý. Phân đoạn theo chunk có thể cắt đứt "
    "giữa một điều khoản, phá hủy tính toàn vẹn ngữ nghĩa.",
    "Duyệt tham chiếu chéo. Các điều luật thường trích dẫn điều khác. RAG tiêu chuẩn không "
    "theo dõi những tham chiếu rõ ràng này.",
    "Tra cứu điều khoản chính xác. Người dùng thường hỏi về một điều cụ thể theo số. "
    "Tìm kiếm tương đồng vector được thiết kế cho khớp ngữ nghĩa, không phải tra cứu số chính xác.",
    "Không khớp đa ngôn ngữ. Truy xuất FTS tiếng Hàn không thể khớp truy vấn tiếng Việt với "
    "văn bản tiếng Hàn theo từ vựng.",
]
for i, ch in enumerate(challenges, 1):
    p_ch = doc.add_paragraph()
    p_ch.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_ch.paragraph_format.space_before = Pt(0)
    p_ch.paragraph_format.space_after  = Pt(3)
    p_ch.paragraph_format.left_indent  = Cm(0.5)
    rn = p_ch.add_run(f"({i}) ")
    rn.bold = True; rn.font.size = Pt(10); rn.font.name = 'Times New Roman'
    rc = p_ch.add_run(ch)
    rc.font.size = Pt(10); rc.font.name = 'Times New Roman'

add_body(doc,
    "Để giải quyết những hạn chế này, chúng tôi thiết kế một Legal DB Engine kết hợp tìm kiếm "
    "toàn văn SQLite FTS5, tra cứu điều khoản trực tiếp và duyệt đồ thị tham chiếu chéo với độ "
    "sâu bước nhảy 2. Chúng tôi so sánh engine này với RAG Truyền thống sử dụng "
    "paraphrase-multilingual-MiniLM-L12-v2 [2] với tái xếp hạng cross-encoder BAAI/bge-reranker-base [12]. "
    "Chúng tôi đề xuất thêm hai chiến lược kết hợp: Hybrid Dự phòng và Hợp nhất Kết hợp."
)

add_heading(doc, "Đóng góp:", size=HEAD2_PT, bold=True, space_before=6, space_after=2)
contribs = [
    "Legal DB Engine — truy xuất dựa trên quy tắc với FTS5, tra cứu điều khoản trực tiếp và duyệt đồ thị tham chiếu chéo.",
    "Hybrid dự phòng đa ngôn ngữ — tự động chuyển sang RAG cho phép truy vấn tiếng Việt vào luật tiếng Hàn.",
    "Hợp nhất Kết hợp — kết hợp không cần huấn luyện (LDB ∪ RAG) đạt 0,819 Tỷ lệ Trúng Điều khoản, thể hiện tính bổ sung LDB+RAG.",
    "Bộ dữ liệu đánh giá song ngữ — 120 câu hỏi (69 tiếng Hàn, 51 tiếng Việt) trên 4 loại câu hỏi.",
    "Phân tích thực nghiệm — so sánh 4 chiều với phân tích thất bại.",
]
for c in contribs:
    p_c = doc.add_paragraph(style='List Bullet')
    p_c.paragraph_format.space_before = Pt(0)
    p_c.paragraph_format.space_after  = Pt(2)
    rc = p_c.add_run(c)
    rc.font.size = Pt(10.5); rc.font.name = 'Times New Roman'

# ── PHẦN 2: NGHIÊN CỨU LIÊN QUAN ─────────────────────────────────────────────
add_heading(doc, "2. Nghiên cứu liên quan", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "2.1 Truy xuất thông tin pháp lý", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Truy xuất thông tin pháp lý đã được nghiên cứu rộng rãi thông qua các bài kiểm tra đánh giá "
    "chung. COLIEE [9] cung cấp một bộ chuẩn định kỳ cho truy xuất luật thành văn và luật án lệ "
    "tại các hệ thống pháp luật dân sự, thu hút hàng chục hệ thống tham gia mỗi năm và thiết lập "
    "kéo dài hàm ý ở cấp độ điều khoản như mô hình đánh giá chuẩn cho truy xuất luật thành văn."
)
add_body(doc,
    "LEGAL-BERT [3] chứng minh rằng tiền huấn luyện thích ứng miền trên corpus pháp lý cải thiện "
    "đáng kể hiệu suất trên các tác vụ NLP pháp lý hạ lưu so với BERT đa mục đích. LexGLUE [4] "
    "mở rộng hướng nghiên cứu này với bộ chuẩn đa tác vụ toàn diện. Đối với NLP pháp lý tiếng Hàn, "
    "Lee và cộng sự [10] đề xuất KoBLEX cho hỏi-đáp pháp lý miền mở với suy luận đa bước trên "
    "luật thành văn Hàn Quốc. Đối với tiếng Việt, Nguyen và cộng sự [17] giới thiệu VLQA, bộ dữ "
    "liệu hỏi-đáp pháp lý tiếng Việt quy mô lớn. Nghiên cứu của chúng tôi khác biệt ở chỗ nhắm "
    "đến truy xuất đa ngôn ngữ kết hợp hai hệ thống pháp luật quốc gia đồng thời."
)

add_heading(doc, "2.2 Retrieval-Augmented Generation", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "RAG, được giới thiệu bởi Lewis và cộng sự [1], gắn kết sinh văn bản thần kinh với các đoạn "
    "văn bản được truy xuất, cho phép hỏi-đáp thực tế mà không cần kiến thức tham số đầy đủ. "
    "Dense Passage Retrieval (DPR) [8] thiết lập mô hình học bộ mã hóa truy vấn và đoạn văn riêng "
    "biệt thông qua huấn luyện đối nghịch. Các khảo sát gần đây [11] ghi nhận sự đa dạng nhanh chóng "
    "của kiến trúc RAG thành các biến thể lặp, tự sửa và thích ứng."
)
add_body(doc,
    "Hạn chế dai dẳng của RAG tiêu chuẩn là sự phụ thuộc vào phân đoạn văn bản đồng đều. Đối với "
    "văn bản pháp luật, ranh giới chunk không tôn trọng ranh giới điều khoản. Hơn nữa, RAG tiêu "
    "chuẩn truy xuất theo tương đồng ngữ nghĩa và không thể theo dõi các tham chiếu trích dẫn "
    "rõ ràng như 'theo Điều 809' (제809조에 따라). Legal DB Engine của chúng tôi giải quyết cả "
    "hai hạn chế bằng cách lập chỉ mục ở cấp độ điều khoản và triển khai duyệt đồ thị tham chiếu "
    "chéo rõ ràng."
)

add_heading(doc, "2.3 Truy xuất đa ngôn ngữ và đa nguồn", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Mô hình nhúng câu đa ngôn ngữ cho phép tìm kiếm ngữ nghĩa đa ngôn ngữ mà không cần corpus "
    "song song. Reimers và Gurevych [2] đề xuất chưng cất kiến thức từ mô hình đơn ngữ để tạo ra "
    "bộ mã hóa đa ngôn ngữ, tạo ra mô hình paraphrase-multilingual-MiniLM-L12-v2 được sử dụng "
    "trong nghiên cứu này. Mô hình hỗ trợ hơn 50 ngôn ngữ bao gồm cả tiếng Hàn và tiếng Việt."
)
add_body(doc,
    "Đối với tài nguyên pháp lý đa ngôn ngữ, MultiLegalPile [5] cung cấp corpus 689GB trải dài "
    "24 ngôn ngữ và 17 hệ thống pháp luật, mặc dù không đề cập cụ thể đến truy xuất đa ngôn ngữ "
    "Hàn-Việt. Các thực nghiệm của chúng tôi chỉ ra rằng trong khi tái xếp hạng cross-encoder "
    "có lợi cho truy xuất miền tổng quát, nó có thể phản tác dụng đối với truy xuất tham chiếu "
    "chéo pháp lý—một phát hiện chúng tôi phân tích trong Phần 5.8."
)

add_heading(doc, "2.4 NLP pháp lý Hàn-Việt", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Theo hiểu biết của chúng tôi, không có nghiên cứu nào trước đây đề cập đến hỏi-đáp pháp lý "
    "song ngữ bao gồm đồng thời cả luật Hàn Quốc và Việt Nam. Hai ngôn ngữ này đặt ra những thách "
    "thức NLP riêng biệt: luật dân sự Hàn Quốc kết hợp chữ Hangul hiện đại với chữ Hán Hanja cổ "
    "điển trong tiêu đề và thuật ngữ pháp lý, trong khi văn bản pháp luật Việt Nam sử dụng hệ "
    "thống Latin hoàn toàn với dấu thanh. Các đặc điểm chữ viết này ảnh hưởng đến cả tokenization "
    "và phạm vi bao phủ nhúng."
)
add_body(doc,
    "Nghiên cứu gần đây bắt đầu đề cập đến NLP pháp lý tiếng Việt: Nguyen và cộng sự [14] "
    "đánh giá các mô hình ngôn ngữ lớn trên kiến thức pháp lý Việt Nam, cho thấy khoảng cách "
    "hiệu suất đáng kể so với tiếng Anh. Nghiên cứu hiện tại lần đầu tiên thiết kế một hệ thống "
    "truy xuất thông tin cụ thể để phục vụ cộng đồng người Hàn-Việt."
)

# ── PHẦN 3: KIẾN TRÚC HỆ THỐNG ───────────────────────────────────────────────
add_heading(doc, "3. Kiến trúc hệ thống", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "Hệ thống của chúng tôi so sánh bốn chiến lược truy xuất trên cùng một corpus pháp lý song ngữ. "
    "Hình 1 minh họa kiến trúc. Tất cả các chiến lược dùng chung LLM để sinh câu trả lời "
    "(llama-3.3-70b-versatile qua Groq API); chỉ thành phần truy xuất là khác nhau."
)

add_heading(doc, "3.1 Legal DB Engine (Dựa trên quy tắc)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Legal DB Engine lập chỉ mục từng điều khoản như một đơn vị nguyên tử trong SQLite với FTS5. "
    "Lược đồ cơ sở dữ liệu gồm ba bảng: (1) articles (topic_id, article_num, title, content, "
    "summary), (2) articles_fts (bảng ảo FTS5), và (3) article_refs (đồ thị tham chiếu chéo "
    "có hướng). Với mỗi truy vấn, ba mẫu truy xuất được áp dụng theo thứ tự ưu tiên."
)
add_body(doc,
    "Mẫu 1 — Tra cứu điều khoản trực tiếp. Nếu truy vấn chứa tham chiếu điều khoản rõ ràng "
    "(tiếng Hàn: 제\\d+조, tiếng Việt: Điều \\d+), engine truy xuất bản ghi chính xác qua khóa "
    "chính. Đây là O(1) và đạt độ chính xác 100% cho truy vấn theo điều cụ thể.",
    indent=0.3
)
add_body(doc,
    "Mẫu 2 — Tìm kiếm từ khóa FTS5. Với truy vấn không có số điều, engine trích xuất từ khóa "
    "pháp lý và thực hiện truy vấn FTS5. Mở rộng Hanja bao phủ 47 thuật ngữ pháp lý "
    "(ví dụ: '재산분할' → cũng tìm '財産分割'). Dấu thanh tiếng Việt được xử lý bởi tokenizer "
    "unicode61 với diacritics=true.",
    indent=0.3
)
add_body(doc,
    "Mẫu 3 — Duyệt đồ thị tham chiếu chéo. Sau truy xuất ban đầu, engine phân tích văn bản "
    "điều khoản để tìm tham chiếu liên điều và tải các điều được liên kết đến độ sâu bước nhảy 2. "
    "Đồ thị tham chiếu được xây dựng trước trong quá trình nạp dữ liệu, không cần tính toán "
    "đồ thị trực tuyến trong thời gian truy vấn.",
    indent=0.3
)
add_body(doc,
    "Việc lập chỉ mục không cần gọi LLM. Toàn bộ 557 điều được lưu dưới dạng văn bản thuần, "
    "cho phép tái lập chỉ mục toàn bộ corpus trong dưới 2 giây. Stop words tùy chỉnh "
    "('điều', 'luật', 'khoản', '조', '법') bị loại để tránh các thuật ngữ pháp lý có tần suất "
    "cao chiếm ưu thế trong xếp hạng FTS."
)
add_body(doc,
    "Phát hiện ngôn ngữ được thực hiện bằng heuristic dải ký tự Unicode: truy vấn chứa ký tự "
    "CJK (U+4E00–U+9FFF) hoặc âm tiết Hangul (U+AC00–U+D7A3) được phân loại là tiếng Hàn; "
    "truy vấn có ký tự Latin với dấu thanh tiếng Việt (ắ, ề, ộ) được phân loại là tiếng Việt. "
    "Sự không khớp giữa ngôn ngữ phát hiện và topic được chọn sẽ kích hoạt cảnh báo cho người dùng."
)

add_heading(doc, "3.2 RAG Truyền thống (Baseline)", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Nạp dữ liệu: Mỗi điều khoản được chia với kích thước chunk 600 ký tự và chồng lấp 100 ký tự, "
    "tạo ra 432 chunk từ 429 điều tiếng Hàn và 207 chunk từ 128 điều tiếng Việt. Các chunk được "
    "nhúng với paraphrase-multilingual-MiniLM-L12-v2 (vector 384 chiều, 50+ ngôn ngữ) và lưu "
    "trong cơ sở dữ liệu vector Chroma."
)
add_body(doc,
    "Truy xuất: ANN search truy xuất top-8 chunk ứng viên theo tương đồng cosine. "
    "Cross-encoder reranker (BAAI/bge-reranker-base) chấm điểm từng cặp truy vấn-chunk và "
    "trả về top-5 chunk. Hạn chế cấu trúc cơ bản là ranh giới chunk không tôn trọng ranh giới "
    "điều khoản: một chunk có thể kéo dài qua cuối Điều N và đầu Điều N+1, tạo ra đơn vị truy "
    "xuất không nhất quán về mặt pháp lý."
)

add_heading(doc, "3.3 Hybrid Dự phòng Đa ngôn ngữ", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "FTS5 có tính từ vựng và không thể kết nối ngôn ngữ: truy vấn tiếng Việt 'tuổi kết hôn' "
    "không tạo ra kết quả nào trên văn bản tiếng Hàn chứa '혼인적령'. Chiến lược dự phòng: "
    "(1) thử FTS; (2) nếu rỗng, gọi RAG đa ngôn ngữ; (3) hướng dẫn LLM trả lời bằng ngôn ngữ "
    "truy vấn. Điều này chỉ phát sinh độ trễ RAG trên các lần FTS thất bại (3/120 truy vấn = 2,5%)."
)

add_heading(doc, "3.4 Hợp nhất Kết hợp", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Hợp nhất Kết hợp gộp tập hợp điều khoản truy xuất từ cả hai engine: "
    "retrieved_UNI = loại_trùng(retrieved_LDB + retrieved_RAG). "
    "Các điều LDB xuất hiện trước, duy trì độ chính xác tất định trong khi bổ sung khả năng "
    "thu hồi ngữ nghĩa. Đây là ngưỡng thu hồi lý thuyết cho các chiến lược kết hợp không tái xếp hạng."
)

add_figure(doc, FIG_DIR / "fig_architecture.png",
           "Hình 1. Tổng quan kiến trúc hệ thống của bốn chiến lược truy xuất.",
           width_cm=7.5)

# ── PHẦN 4: DỮ LIỆU ──────────────────────────────────────────────────────────
add_heading(doc, "4. Xây dựng bộ dữ liệu", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "4.1 Corpus", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Chúng tôi xây dựng corpus pháp lý song ngữ bao phủ các quy định luật gia đình cốt lõi "
    "liên quan đến cặp đôi quốc tế Hàn-Việt (Bảng 1). Corpus tiếng Hàn bao phủ toàn bộ Phần IV "
    "quan hệ gia đình của Bộ luật Dân sự Hàn Quốc. Corpus tiếng Việt bao phủ 128 trong số 133 "
    "điều; 5 điều không khôi phục được do lỗi OCR hợp nhất trang tiêu đề."
)

add_table_caption(doc, "Bảng 1. Thống kê corpus pháp lý.")
add_simple_table(doc,
    ["Corpus", "Nguồn", "Số điều", "Ngôn ngữ", "Chữ viết"],
    [
        ["Luật gia đình Hàn Quốc", "Bộ luật Dân sự Phần IV (Điều 807–979)", "429", "Tiếng Hàn", "Hangul + Hanja"],
        ["Luật gia đình Việt Nam", "Luật Hôn nhân và Gia đình 2014 (Luật 52/2014)", "128", "Tiếng Việt", "Latin + dấu thanh"],
    ]
)

add_heading(doc, "4.2 Bộ dữ liệu đánh giá", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Chúng tôi xây dựng bộ dữ liệu đánh giá song ngữ gồm 120 câu hỏi (69 tiếng Hàn, 51 tiếng Việt) "
    "trên bốn loại câu hỏi (Bảng 2). Các câu hỏi được soạn bởi tác giả với chuyên môn về luật Hàn "
    "Quốc và Việt Nam. Mỗi câu hỏi được chú thích với: (a) tập hợp số điều kỳ vọng E mà câu trả "
    "lời đúng cần trích dẫn; và (b) tập hợp từ khóa miền kỳ vọng K mà câu trả lời đúng nên chứa."
)

qt_items = [
    ("Đơn giản (n=45):", "Câu hỏi trực tiếp tham chiếu một hoặc nhiều số điều. Kiểm tra tra cứu điều khoản chính xác."),
    ("Tham chiếu chéo (n=31):", "Câu hỏi đòi hỏi truy xuất các điều được liên kết qua trích dẫn chéo. Kiểm tra duyệt đồ thị."),
    ("Đa bước (n=21):", "Câu hỏi đòi hỏi chuỗi suy luận logic qua ba hoặc nhiều điều."),
    ("Ngữ nghĩa (n=23):", "Câu hỏi thông thường không có số điều (ví dụ: 'ngoại tình' → Điều 840)."),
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

add_table_caption(doc, "Bảng 2. Thống kê bộ dữ liệu đánh giá.")
add_simple_table(doc,
    ["Loại", "Tiếng Hàn", "Tiếng Việt", "Tổng", "Mô tả"],
    [
        ["Đơn giản",       "26", "19", "45", "Tham chiếu điều trực tiếp"],
        ["Tham chiếu chéo","18", "13", "31", "≥2 điều được liên kết"],
        ["Đa bước",        "12", "9",  "21", "Chuỗi ≥3 điều"],
        ["Ngữ nghĩa",      "13", "10", "23", "Thông thường, không có số điều"],
        ["Tổng",           "69", "51", "120", ""],
    ]
)

add_heading(doc, "4.3 Muc do dong thuan gian chu thich", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "De danh gia chat luong chu thich, nguoi chu thich thu hai doc lap chu thich lai mau "
    "ngau nhien phan tang gom 20 cau hoi (5 cau moi loai: 10 tieng Han, 10 tieng Viet), "
    "bang cach tham khao truc tiep van ban luat phap ma khong tham chieu den chu thich "
    "cua Tac gia 1. Nguoi chu thich thu hai duoc huong dan xac dinh bo dieu khoan toi thieu "
    "can va du de tra loi moi cau hoi. Su dong thuan duoc do luong o ba cap do:"
)
iaa_items = [
    ("Khop chinh xac bo dieu:", "19/20 cau hoi (95,0%) — hai nguoi chu thich tao ra cac bo dieu giong he."),
    ("F1 trung binh (chong lap bo dieu):", "0,990 (sigma=0,045) — chong lap cap do dieu gan hoan hao."),
    ("He so Kappa Cohen (cap do dieu):", "0,980 — 'dong thuan gan hoan hao' (Landis & Koch, 1977)."),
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
    "Bat dong duy nhat (k024: Dieu 913) xay ra vi Dieu 913 xac dinh nghia vu phu huynh "
    "tong quat de bao ve va giao duc, ma nguoi chu thich thu hai coi la bo sung hon la "
    "can thiet de tra loi cau hoi cu the ve bien phap thuc thi khi khong thanh toan phi "
    "nuoi duong. He so kappa Cohen duoc tinh o cap do dieu voi moi cap (cau hoi, dieu) "
    "la mot hang muc phan nhan nhi phan, bo sung ba dieu am tinh cung per cau hoi "
    "de dam bao phan phoi nhan can bang."
)

add_heading(doc, "4.4 Chi so danh gia", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Tỷ lệ Trúng Điều khoản (AHR) đo lường độ thu hồi truy xuất ở cấp độ điều khoản: "
    "AHR(R, E) = |R ∩ E| / |E|, trong đó R là tập hợp số điều được truy xuất và E là tập hợp "
    "số điều kỳ vọng. AHR ∈ [0, 1]; điểm một phần được trao theo tỷ lệ điều kỳ vọng được truy xuất."
)
add_body(doc,
    "Độ chính xác@k đo độ chính xác truy xuất: P(R, E) = |R ∩ E| / |R|. "
    "Điểm F1 cân bằng độ chính xác và thu hồi: F1 = 2·P·AHR / (P + AHR)."
)
add_body(doc,
    "Tỷ lệ Trúng Từ khóa (KHR) đo chất lượng câu trả lời đầu cuối: "
    "KHR(A, K) = |{k ∈ K : k ⊆ A}| / |K|, trong đó A là chuỗi câu trả lời và K là tập hợp "
    "từ khóa miền kỳ vọng. KHR là thước đo nhẹ về độ chính xác câu trả lời, nhạy cảm với "
    "chất lượng truy xuất: nếu truy xuất bỏ sót điều liên quan, LLM khó đề cập đến thuật ngữ "
    "đặc trưng của điều đó."
)
add_body(doc,
    "Độ trễ truy xuất được đo bằng thời gian thực từ lúc gửi truy vấn đến khi hoàn thành tập "
    "hợp điều khoản, loại trừ thời gian sinh của LLM vốn giống nhau ở tất cả bốn chiến lược."
)

# ── PHẦN 5: THỰC NGHIỆM ──────────────────────────────────────────────────────
add_heading(doc, "5. Thực nghiệm và Kết quả", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "5.1 Cài đặt thực nghiệm", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Tất cả thực nghiệm chạy trên máy tính Windows 11 (CPU Intel Core i7, không có GPU). "
    "Nhúng và tái xếp hạng được tính toán trên CPU. LLM là llama-3.3-70b-versatile qua "
    "Groq API, được gọi một lần mỗi truy vấn. Độ trễ truy xuất không bao gồm thời gian sinh "
    "LLM, vốn giống nhau ở tất cả bốn chiến lược."
)
add_body(doc,
    "Script benchmark lặp qua toàn bộ 120 câu hỏi đánh giá theo thứ tự, gọi từng engine "
    "truy xuất độc lập và ghi lại tập hợp điều khoản được truy xuất cùng độ trễ thực. "
    "Số điều khoản được trích xuất từ văn bản truy xuất bằng các mẫu regex giống như trong "
    "Legal DB Engine, đảm bảo phương pháp trích xuất nhất quán giữa tất cả các engine."
)
add_body(doc,
    "Đối với nghiên cứu ablation (Phần 5.6) và thực nghiệm Union+Rerank (Phần 5.8), chúng tôi "
    "tái sử dụng kết quả benchmark được tính toán trước thay vì chạy lại toàn bộ 120 truy vấn, "
    "đảm bảo rằng sự khác biệt trong kết quả chỉ phản ánh thay đổi chiến lược truy xuất."
)

add_heading(doc, "5.2 Hiệu suất truy xuất (Tỷ lệ Trúng Điều khoản)", size=HEAD2_PT,
            space_before=6, space_after=3)
add_body(doc, "Bảng 3 và Hình 2 báo cáo AHR trên tất cả bốn chiến lược.")

add_table_caption(doc, "Bảng 3. Tỷ lệ Trúng Điều khoản theo loại câu hỏi (120 câu).")
add_simple_table(doc,
    ["Loại câu hỏi", "n", "Legal DB", "RAG T.Thống", "Hybrid", "Hợp nhất"],
    [
        ["Đơn giản",       "45", "1,000", "0,733", "1,000", "1,000"],
        ["Tham chiếu chéo","31", "0,430", "0,656", "0,430", "0,763"],
        ["Đa bước",        "21", "0,460", "0,488", "0,460", "0,659"],
        ["Ngữ nghĩa",      "23", "0,406", "0,565", "0,449", "0,688"],
        ["Tổng thể",       "120", "0,644", "0,638", "0,653", "0,819"],
    ]
)

add_body(doc,
    "Câu hỏi đơn giản: Legal DB đạt AHR hoàn hảo (1,000) qua tra cứu điều khoản trực tiếp. "
    "RAG Truyền thống chỉ đạt 0,733, bị ảnh hưởng bởi khoảng cách Hán tự (Korean RAG simple = 0,538 so với Vietnamese = 1,000)."
)
add_body(doc,
    "Câu hỏi tham chiếu chéo: RAG vượt trội so với Legal DB (0,656 so với 0,430). "
    "Nhúng của RAG ngầm nắm bắt các mối quan hệ ngữ nghĩa mà FTS không thể thiết lập. "
    "Hợp nhất Kết hợp đạt 0,763."
)
add_body(doc,
    "Câu hỏi ngữ nghĩa: RAG dẫn đầu (0,565 so với 0,406), cho thấy ưu thế của tương đồng "
    "ngữ nghĩa cho truy vấn thông thường. Hợp nhất Kết hợp đạt 0,688."
)
add_body(doc,
    "Tổng thể: Hợp nhất Kết hợp đạt 0,819, với recall cao nhất trong cả bốn chiến lược. "
    "Hybrid Dự phòng chỉ cải thiện nhỏ (0,653 so với 0,644) vì FTS chỉ thất bại trên "
    "3 trong 120 truy vấn."
)

add_heading(doc, "Phân tích theo ngôn ngữ", size=HEAD2_PT, bold=False, space_before=6, space_after=3)
add_body(doc, "Bảng 4 phân tách kết quả theo ngôn ngữ corpus.")

add_table_caption(doc, "Bảng 4. Tỷ lệ Trúng Điều khoản theo ngôn ngữ và loại câu hỏi.")
add_simple_table(doc,
    ["", "Đơn giản", "Tham chiếu chéo", "Đa bước", "Ngữ nghĩa"],
    [
        ["Hàn — Legal DB", "1,000", "0,296", "0,431", "0,256"],
        ["Hàn — RAG",      "0,538", "0,583", "0,500", "0,577"],
        ["Hàn — Hợp nhất", "1,000", "0,700", "0,667", "0,700"],
        ["Việt — Legal DB","1,000", "0,615", "0,500", "0,600"],
        ["Việt — RAG",     "1,000", "0,756", "0,472", "0,550"],
        ["Việt — Hợp nhất","1,000", "0,846", "0,611", "0,700"],
    ]
)
add_body(doc,
    "RAG tiếng Việt đạt 1,000 trên câu hỏi đơn giản trong khi RAG tiếng Hàn chỉ đạt 0,538. "
    "Khoảng cách Hanja này phản ánh việc luật dân sự Hàn Quốc chứa chữ Hán cổ điển được biểu "
    "diễn thiếu trong tập huấn luyện của mô hình nhúng đa ngôn ngữ. Văn bản pháp luật Việt Nam "
    "dùng tiếng Việt Latin hiện đại hoàn toàn, phù hợp tốt với phân phối huấn luyện của mô hình."
)
add_body(doc,
    "Kết quả Hợp nhất trong Bảng 4 xác nhận giả thuyết bổ sung: với mọi ô ngôn ngữ-loại câu, "
    "AHR Hợp nhất ≥ max(AHR LDB, AHR RAG). Mức tăng hợp nhất lớn nhất xuất hiện ở đa bước "
    "tiếng Hàn crossref (0,700 so với LDB 0,296, RAG 0,583), cho thấy hai engine truy xuất tập hợp "
    "điều khoản phần lớn không chồng lấp—đặc điểm của kết hợp ensemble có lợi."
)

add_heading(doc, "5.3 Độ trễ truy xuất", size=HEAD2_PT, space_before=6, space_after=3)

add_table_caption(doc, "Bảng 5. Độ trễ truy xuất trung vị (ms).")
add_simple_table(doc,
    ["Engine", "Tiếng Hàn", "Tiếng Việt"],
    [
        ["Legal DB",          "1 ms",   "2 ms"],
        ["RAG Truyền thống",  "754 ms", "877 ms"],
        ["Hybrid (FTS-trước)","2 ms",   "2 ms"],
        ["Hợp nhất Kết hợp",  "756 ms", "878 ms"],
    ]
)
add_body(doc,
    "Legal DB Engine nhanh hơn RAG Truyền thống khoảng 450 lần (1–2 ms so với 754–877 ms). "
    "Thành phần độ trễ chính trong RAG là tái xếp hạng CrossEncoder trên CPU, đòi hỏi chạy "
    "mô hình lớp BERT trên 8 cặp truy vấn-đoạn văn ứng viên (~600–700 ms). Bước nhúng (MiniLM) "
    "đóng góp khoảng 50–100 ms. Xem Hình 3 để biết phân phối đầy đủ."
)
add_body(doc,
    "Chiến lược Hybrid Dự phòng đạt độ trễ Legal DB (1–2 ms) cho 117 trong 120 truy vấn (97,5%). "
    "Chỉ 3 truy vấn kích hoạt dự phòng RAG do FTS trả về kết quả rỗng. Hợp nhất Kết hợp phát "
    "sinh toàn bộ độ trễ RAG trên mọi truy vấn vì nó luôn gọi cả hai engine theo thứ tự."
)

add_heading(doc, "5.4 Chất lượng câu trả lời đầu cuối (Tỷ lệ Trúng Từ khóa)",
            size=HEAD2_PT, space_before=6, space_after=3)

add_table_caption(doc, "Bảng 6. Tỷ lệ Trúng Từ khóa (20 câu hỏi mẫu).")
add_simple_table(doc,
    ["Loại câu hỏi", "n", "Legal DB", "RAG T.Thống"],
    [
        ["Đơn giản",       "5", "0,833", "0,500"],
        ["Tham chiếu chéo","5", "0,700", "0,567"],
        ["Đa bước",        "5", "0,450", "0,333"],
        ["Ngữ nghĩa",      "5", "0,633", "0,333"],
        ["Tổng thể",       "20","0,654", "0,433"],
    ]
)
add_body(doc,
    "Một sự khác biệt đáng chú ý xuất hiện: RAG Truyền thống vượt trội về AHR ngữ nghĩa "
    "(0,565 so với 0,406) nhưng tạo ra KHR thấp hơn đáng kể (0,333 so với 0,633). "
    "Truy xuất ở cấp chunk, mặc dù liên quan về mặt ngữ nghĩa, cung cấp ngữ cảnh phân mảnh "
    "cản trở việc sinh câu trả lời tập trung. Legal DB Engine truy xuất văn bản toàn vẹn ranh "
    "giới điều khoản, cho phép LLM nhất quán đề cập đến các thuật ngữ pháp lý cần thiết."
)

add_heading(doc, "5.5 Phân tích ca nghiên cứu", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Chúng tôi trình bày năm ca đại diện minh họa điểm mạnh và hạn chế bổ sung của bốn chiến "
    "lược truy xuất. Các ca A–C nêu bật nơi một chiến lược rõ ràng vượt trội; Ca D–E minh họa "
    "hạn chế áp dụng cho tất cả các chiến lược."
)
cases = [
    ("Ca A — Khoảng cách Hanja (LDB thắng, RAG thất bại).",
     "Truy vấn: '이혼 후 배우자에게 위자료를 받을 수 있는가?' "
     "Legal DB truy xuất Điều 843 trong 0,3 ms qua mở rộng Hanja ('위자료' → '慰藉料'). "
     "RAG không truy xuất được gì (AHR = 0,0): thuật ngữ này hiếm gặp ở dạng Hanja trong corpus huấn luyện. "
     "Ca này minh họa khoảng cách Hanja hệ thống: luật dân sự Hàn Quốc dùng ký tự Hán cổ điển "
     "được biểu diễn thiếu trong mô hình nhúng đa ngôn ngữ."),
    ("Ca B — Diễn giải ngữ nghĩa (RAG thắng, LDB thất bại).",
     "Truy vấn: '남편이 바람을 피웠을 때 아내는 이혼을 요구할 수 있는가?' "
     "Legal DB: kết quả rỗng. RAG truy xuất Điều 840 (AHR = 1,0) bằng cách kết nối thành ngữ "
     "thông thường '바람 피우다' (ngoại tình) với thuật ngữ pháp lý '부정행위' trong Điều 840. "
     "Mô hình nhúng đã học ngầm ánh xạ diễn giải này từ văn bản web."),
    ("Ca C — Truy vấn đa ngôn ngữ (Hybrid dự phòng).",
     "Truy vấn: 'tuổi kết hôn tối thiểu ở Hàn Quốc là bao nhiêu?' (tiếng Việt → corpus tiếng Hàn). "
     "FTS: không có kết quả. Dự phòng Hybrid gọi RAG, ánh xạ 'tuổi kết hôn' ≈ '혼인적령', "
     "truy xuất Điều 807. LLM được hướng dẫn trả lời bằng tiếng Việt."),
    ("Ca D — Chuỗi đa bước (Hợp nhất thắng, các chiến lược khác một phần).",
     "Truy vấn: '협의이혼을 하려면 어떤 절차를 거쳐야 하는가?' "
     "Kỳ vọng: Điều 834, 836, 836-2, 837. "
     "Legal DB truy xuất [834, 836] (AHR = 0,50). RAG truy xuất [836, 836-2] (AHR = 0,50). "
     "Hợp nhất truy xuất cả bốn điều (AHR = 1,0) bằng cách gộp cả hai tập hợp, "
     "chứng minh hai chiến lược truy xuất các tập hợp điều khoản bổ sung cho nhau."),
    ("Ca E — Tất cả thất bại: khoảng cách ngữ nghĩa-pháp lý.",
     "Truy vấn: '혼인 외 출생자의 상속권은 어떻게 되는가?' "
     "Kỳ vọng: Điều 855, 857. Tất cả bốn chiến lược trả về AHR = 0,0. "
     "Truy vấn đề cập quyền thừa kế của con ngoài giá thú. Các điều liên quan dùng thuật ngữ "
     "'인지' (xác nhận cha đẻ) không xuất hiện trong truy vấn và không gần nghĩa về mặt ngữ nghĩa. "
     "Ca này đòi hỏi ánh xạ ontology pháp lý làm bước tiền xử lý."),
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

add_heading(doc, "5.6 Nghiên cứu Ablation: Các thành phần Legal DB Engine",
            size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Chúng tôi đánh giá ba biến thể Legal DB Engine để cô lập đóng góp của từng thành phần (Bảng 7): "
    "(a) LDB-base — chỉ tìm kiếm từ khóa FTS5; "
    "(b) LDB-direct — FTS5 + tra cứu điều khoản trực tiếp từ tham chiếu điều rõ ràng; "
    "(c) LDB-full — FTS5 + tra cứu trực tiếp + duyệt đồ thị tham chiếu chéo (bước nhảy=2)."
)

add_table_caption(doc, "Bảng 7. Ablation: Tỷ lệ Trúng Điều khoản theo biến thể Legal DB Engine.")
add_simple_table(doc,
    ["Loại câu hỏi", "n", "LDB-base", "LDB-direct", "LDB-full"],
    [
        ["Đơn giản",       "45", "0,578", "1,000", "1,000"],
        ["Tham chiếu chéo","31", "0,430", "0,430", "0,430"],
        ["Đa bước",        "21", "0,460", "0,460", "0,460"],
        ["Ngữ nghĩa",      "23", "0,406", "0,406", "0,406"],
        ["Tổng thể",       "120", "0,469", "0,644", "0,644"],
    ]
)
add_body(doc,
    "Tra cứu điều khoản trực tiếp là thành phần quan trọng nhất, đóng góp +0,174 AHR tổng thể "
    "và nâng AHR câu hỏi đơn giản từ 0,578 lên 1,000 (+73% tương đối). Duyệt đồ thị tham chiếu "
    "chéo thêm +0,000 AHR trong bộ dữ liệu của chúng tôi: các câu hỏi tham chiếu chéo trong "
    "ground truth được thiết kế để kiểm tra suy luận đa bước ngữ nghĩa hơn là chuỗi trích dẫn "
    "rõ ràng. Cả ba biến thể hoạt động ở độ trễ trung vị dưới 1ms."
)

add_heading(doc, "5.7 Phân tích Độ chính xác, Thu hồi và F1",
            size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Bảng 8 trình bày Độ chính xác@k cùng với Thu hồi (AHR) và F1 cho ba chiến lược chính. "
    "Độ chính xác được tính là |truy xuất ∩ kỳ vọng| / |truy xuất|."
)

add_table_caption(doc, "Bảng 8. Do chinh xac / Thu hoi / F1 theo loai cau hoi (trung binh macro tung cau).")
add_simple_table(doc,
    ["Loai", "Engine", "Chinh xac", "Thu hoi", "F1"],
    [
        ["Don gian",  "Legal DB",    "0,930", "1,000", "0,947"],
        ["(n=45)",    "RAG T.Thong", "0,179", "0,733", "0,278"],
        ["",          "Hop nhat",    "0,317", "1,000", "0,435"],
        ["T.C.Cheo",  "Legal DB",    "0,143", "0,430", "0,211"],
        ["(n=31)",    "RAG T.Thong", "0,347", "0,656", "0,447"],
        ["",          "Hop nhat",    "0,194", "0,763", "0,304"],
        ["Da buoc",   "Legal DB",    "0,181", "0,460", "0,255"],
        ["(n=21)",    "RAG T.Thong", "0,292", "0,488", "0,360"],
        ["",          "Hop nhat",    "0,194", "0,659", "0,295"],
        ["Ngu nghia", "Legal DB",    "0,081", "0,406", "0,128"],
        ["(n=23)",    "RAG T.Thong", "0,157", "0,565", "0,241"],
        ["",          "Hop nhat",    "0,095", "0,688", "0,164"],
        ["Tong the",  "Legal DB",    "0,433", "0,644", "0,479"],
        ["(n=120)",   "RAG T.Thong", "0,238", "0,638", "0,329"],
        ["",          "Hop nhat",    "0,221", "0,819", "0,325"],
    ]
)
add_body(doc,
    "Luu y: gia tri F1 la trung binh macro cua F1 tung cau hoi, do do khong bang trung binh "
    "dieu hoa cua cot Do chinh xac va Thu hoi ben tren."
)
add_body(doc,
    "Legal DB Engine dat do chinh xac tong the cao nhat (0,433) nho uu the tra cuu dieu khoan "
    "truc tiep tren cau hoi don gian (0,947). RAG vuot troi Legal DB tren tham chieu cheo "
    "(F1 0,447 so voi 0,211), da buoc (0,360 so voi 0,255) va ngu nghia (0,241 so voi 0,128). "
    "Hop nhat Ket hop toi da hoa thu hoi (0,819) o do chinh xac thap hon (0,221). "
    "Tong the, Legal DB va RAG dat recall gan nhu bang nhau (0,644 so voi 0,638) nhung khac "
    "biet ro rang theo loai cau hoi, xac nhan tinh bo sung cua chung."
)

add_heading(doc, "5.8 Union+Rerank: Phân tích tái xếp hạng sau hợp nhất",
            size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Chúng tôi đánh giá chiến lược thứ năm, Union+Rerank, áp dụng tái xếp hạng CrossEncoder "
    "(BAAI/bge-reranker-base) cho tập hợp điều khoản Hợp nhất đã gộp, giữ lại top-5 "
    "điều được chấm điểm cao nhất (Bảng 9)."
)

add_table_caption(doc, "Bảng 9. Hợp nhất Kết hợp so với Union+Rerank (Tỷ lệ Trúng Điều khoản).")
add_simple_table(doc,
    ["Loại câu hỏi", "n", "Hợp nhất", "Union+Rerank", "Δ"],
    [
        ["Đơn giản",       "45", "1,000", "1,000", "0,000"],
        ["Tham chiếu chéo","31", "0,763", "0,510", "−0,253"],
        ["Đa bước",        "21", "0,659", "0,397", "−0,262"],
        ["Ngữ nghĩa",      "23", "0,688", "0,528", "−0,160"],
        ["Tổng thể",       "120", "0,819", "0,703", "−0,116"],
    ]
)
add_body(doc,
    "Union+Rerank làm giảm hiệu suất 11,6 điểm phần trăm tổng thể (0,703 so với 0,819). "
    "Hai nguyên nhân gốc rễ được xác định: (1) Cắt bớt xuống top-5 loại bỏ các điều được tham "
    "chiếu chéo có điểm thấp từ CrossEncoder vì chúng liên quan gián tiếp qua chuỗi trích dẫn "
    "hơn là trực tiếp giống từ vựng với truy vấn. (2) Bộ tái xếp hạng (huấn luyện trên dữ liệu "
    "miền tổng quát) không thể mô hình hóa mức độ liên quan của đồ thị trích dẫn pháp lý. "
    "Phát hiện này ngụ ý rằng tái xếp hạng pháp lý hiệu quả phải kết hợp cấu trúc đồ thị trích "
    "dẫn như một tín hiệu cấu trúc, không chỉ tương đồng ngữ nghĩa."
)

add_heading(doc, "5.9 Phân tích thất bại", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Sáu câu hỏi tạo ra AHR = 0,0 cho tất cả bốn chiến lược. Chúng tôi truy tìm thất bại về "
    "bốn nguyên nhân gốc rễ riêng biệt:"
)
fail_items = [
    ("L1 — Khoảng cách từ vựng (k029, k050):",
     "Người dùng dùng ngôn ngữ thông thường không xuất hiện trong văn bản pháp lý. "
     "Ví dụ, động từ thông thường tiếng Hàn '결혼하다' (kết hôn) không xuất hiện trong Bộ luật "
     "Dân sự, vốn dùng thuật ngữ trang trọng '혼인' (婚姻). FTS lẫn mô hình nhúng đều không "
     "kết nối khoảng cách từ vựng này mà không có bản đồ từ đồng nghĩa rõ ràng."),
    ("L2 — Tràn ngập từ khóa (k019):",
     "Các thuật ngữ pháp lý tần suất cao như '권리' (quyền) và '의무' (nghĩa vụ) xuất hiện "
     "trong hầu hết mọi điều. Khi các thuật ngữ này chi phối xếp hạng FTS, điều đích—có thể "
     "dùng chúng trong ngữ cảnh pháp lý cụ thể—bị đẩy xuống dưới ngưỡng cắt bởi các điều "
     "thường xuyên hơn nhưng ít liên quan hơn."),
    ("L3 — Khoảng cách ngữ nghĩa-pháp lý (v021):",
     "Khái niệm truy vấn đòi hỏi kiến thức pháp lý miền cụ thể để ánh xạ đến điều thành văn "
     "đúng. Ví dụ, câu hỏi về quyền thừa kế của con ngoài giá thú đòi hỏi biết rằng luật Việt "
     "Nam dùng thuật ngữ 'con ngoài giá thú' (Điều 68) không xuất hiện trong truy vấn và không "
     "gần nghĩa ngữ nghĩa với các từ trong truy vấn mà không có kiến thức miền."),
    ("L4 — Bỏ lỡ xếp hạng (k028):",
     "Điều đích xếp hạng dưới ngưỡng cắt trong cả điểm FTS lẫn tương đồng nhúng. Điều này xảy "
     "ra khi văn bản điều chia sẻ vốn từ và nội dung ngữ nghĩa hạn chế với truy vấn, mặc dù là "
     "điều pháp lý đúng. Tăng giới hạn truy xuất (top-k) sẽ cải thiện thu hồi với chi phí "
     "giảm độ chính xác."),
]
for label, desc in fail_items:
    p_f = doc.add_paragraph()
    p_f.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_f.paragraph_format.space_before = Pt(2)
    p_f.paragraph_format.space_after  = Pt(4)
    p_f.paragraph_format.left_indent  = Cm(0.4)
    _set_line_spacing(p_f.paragraph_format)
    r1 = p_f.add_run(label + " ")
    r1.bold = True; r1.font.size = Pt(BODY_PT); r1.font.name = 'Times New Roman'
    r2 = p_f.add_run(desc)
    r2.font.size = Pt(BODY_PT); r2.font.name = 'Times New Roman'

add_body(doc,
    "Những thất bại này gợi ý ba chiến lược khắc phục bổ sung: (a) mở rộng bản đồ Hanja và từ "
    "đồng nghĩa với ánh xạ thông thường-sang-pháp lý theo miền cụ thể; (b) triển khai mở rộng "
    "truy vấn bằng ontology pháp lý để kết nối khoảng cách ngữ nghĩa-pháp lý; và (c) áp dụng "
    "trọng số trường BM25 để hạ trọng số các thuật ngữ pháp lý phổ biến và tăng trọng số thuật "
    "ngữ đặc trưng điều khoản."
)

add_figure(doc, FIG_DIR / "fig_hit_rate_by_type.png",
           "Hình 2. Tỷ lệ Trúng Điều khoản theo loại câu hỏi cho cả bốn chiến lược (120 câu).",
           width_cm=7.5)
add_figure(doc, FIG_DIR / "fig_latency.png",
           "Hình 3. Phân phối độ trễ truy xuất (thang log) theo engine và ngôn ngữ corpus.",
           width_cm=7.5)
add_figure(doc, FIG_DIR / "fig_winner_dist.png",
           "Hình 4. Số lần thắng mỗi engine trên 120 câu hỏi (hòa được chia sẻ).",
           width_cm=7.5)

# ── PHẦN 6: THẢO LUẬN ────────────────────────────────────────────────────────
add_heading(doc, "6. Thảo luận", size=HEAD1_PT, space_before=10, space_after=4)

add_heading(doc, "6.1 Khi nào nên dùng chiến lược nào", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Kết quả của chúng tôi cung cấp hướng dẫn triển khai thực tế. Với các hệ thống sản xuất "
    "mà độ trễ truy xuất quan trọng và người dùng dự kiến trích dẫn số điều cụ thể—như công "
    "cụ pháp lý chuyên nghiệp hoặc trợ lý pháp lý—Legal DB Engine là chiến lược ưu tiên. "
    "Nó đạt AHR hoàn hảo (1,000) trên câu hỏi đơn giản ở độ trễ dưới 2ms và độ chính xác cao nhất "
    "tổng thể (0,433), phù hợp cho quy trình làm việc nhạy cảm về thời gian."
)
add_body(doc,
    "Với ứng dụng hỏi-đáp công khai mà người dùng khó biết số điều và có thể đặt câu hỏi "
    "thông thường—như chatbot phục vụ cặp đôi Hàn-Việt không có nền tảng pháp lý—Hợp nhất "
    "Kết hợp được khuyến nghị. Nó đạt thu hồi cao nhất (0,819) với chi phí độ trễ cao hơn "
    "(~860ms) và độ chính xác thấp hơn (0,221). Độ chính xác thấp hơn có thể chấp nhận vì "
    "bước sinh LLM có thể lọc ngữ cảnh không liên quan."
)
add_body(doc,
    "Chiến lược Hybrid Dự phòng chiếm vị trí trung gian: đạt độ trễ Legal DB (2ms) cho 97% "
    "truy vấn trong khi xử lý các trường hợp đặc biệt đa ngôn ngữ qua RAG. Điều này phù hợp "
    "cho các triển khai với cơ sở người dùng ngôn ngữ hỗn hợp mà truy vấn đa ngôn ngữ không "
    "thường xuyên nhưng phải được xử lý nhẹ nhàng."
)

add_heading(doc, "6.2 Hàm ý cho thiết kế hệ thống RAG pháp lý",
            size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Kết quả của chúng tôi thách thức giả định rằng truy xuất ngữ nghĩa vốn vượt trội trong "
    "hỏi-đáp pháp lý. Phân tích khoảng cách Hanja (Phần 5.2) cho thấy các mô hình nhúng đa "
    "ngôn ngữ được huấn luyện trên văn bản web đương đại thiếu hệ thống các dạng ký tự cổ "
    "điển trong ngôn ngữ luật thành văn Hàn Quốc, tạo ra 0,538 AHR câu hỏi đơn giản cho RAG "
    "so với 1,000 cho engine dựa trên quy tắc."
)
add_body(doc,
    "Sự khác biệt chất lượng truy xuất-sinh (Phần 5.4) có hàm ý quan trọng cho phương pháp "
    "đánh giá RAG. Các hệ thống chỉ đánh giá thu hồi truy xuất có thể đánh giá quá cao chất "
    "lượng câu trả lời đầu cuối: kết quả của chúng tôi cho thấy lợi thế truy xuất ngữ nghĩa "
    "của RAG trên câu hỏi đa bước và ngữ nghĩa không chuyển thành câu trả lời tốt hơn "
    "(KHR 0,333 so với 0,633 cho Legal DB). Phân mảnh chunk—nơi chunk liên quan ngữ nghĩa "
    "chỉ chứa một phần điều pháp lý liên quan—khiến LLM bỏ lỡ thuật ngữ pháp lý cần thiết."
)
add_body(doc,
    "Kết quả Union+Rerank (Phần 5.8) tiết lộ hạn chế cơ bản của bộ tái xếp hạng đa mục đích "
    "trong truy xuất tài liệu có cấu trúc: chúng tối ưu hóa mức độ liên quan ngữ nghĩa giữa "
    "truy vấn và đoạn văn riêng lẻ, nhưng truy xuất pháp lý thường đòi hỏi giữ lại các đoạn "
    "liên quan gián tiếp qua chuỗi trích dẫn. Bộ tái xếp hạng nhận thức trích dẫn có thể "
    "phục hồi thu hồi của Hợp nhất Kết hợp trong khi cải thiện độ chính xác."
)

add_heading(doc, "6.3 Tính tổng quát", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Mặc dù nghiên cứu này được thực hiện trên luật gia đình Hàn Quốc và Việt Nam, kiến trúc "
    "Legal DB Engine không phụ thuộc ngôn ngữ và hệ thống pháp luật: bất kỳ corpus pháp lý "
    "nào với tài liệu có cấu trúc điều khoản, ký hiệu trích dẫn chéo rõ ràng và văn bản số "
    "hóa có sẵn đều có thể được lập chỉ mục bằng cùng pipeline. Bản đồ mở rộng Hanja và "
    "tokenizer dấu thanh tiếng Việt là các mô-đun đặc thù ngôn ngữ có thể được thay thế."
)
add_body(doc,
    "Phương pháp xây dựng bộ dữ liệu đánh giá song ngữ—phân tầng theo loại câu hỏi với điều "
    "khoản kỳ vọng và từ khóa miền được chú thích—cũng có thể chuyển sang các cặp miền pháp "
    "lý khác. Bốn loại câu hỏi (Đơn giản, Tham chiếu chéo, Đa bước, Ngữ nghĩa) phản ánh các "
    "thách thức phổ quát trong truy xuất pháp lý xuất hiện ở mọi hệ thống pháp luật. Đối với "
    "người thực hành xây dựng hệ thống Q&A pháp lý trong các ngữ cảnh đa ngôn ngữ khác, "
    "bài học chính là truy xuất dựa trên quy tắc và ngữ nghĩa là bổ sung cho nhau, không cạnh "
    "tranh: hợp nhất của chúng luôn vượt trội cả hai riêng lẻ."
)

add_heading(doc, "6.4 Hướng nghiên cứu tương lai", size=HEAD2_PT, space_before=6, space_after=3)
add_body(doc,
    "Một số hướng mở rộng nghiên cứu này được xác định. Thứ nhất, tái xếp hạng nhận thức trích "
    "dẫn: sự thất bại của tái xếp hạng CrossEncoder (Phần 5.8) thúc đẩy xây dựng bộ tái xếp "
    "hạng xử lý khoảng cách đồ thị trích dẫn như một tín hiệu mức độ liên quan bên cạnh tương "
    "đồng ngữ nghĩa. Một phương pháp là thêm đặc trưng khoảng cách đồ thị vào đầu vào bộ tái "
    "xếp hạng: điều ở khoảng cách bước nhảy 1 từ điều hạt giống nhận phần thưởng gần trích dẫn."
)
add_body(doc,
    "Thứ hai, mở rộng từ đồng nghĩa và ontology pháp lý: phân tích thất bại (Phần 5.9) xác định "
    "khoảng cách từ vựng là nguyên nhân thất bại phổ biến nhất (L1, L3). Xây dựng bản đồ từ "
    "đồng nghĩa pháp lý Hàn-Việt—ánh xạ biểu đạt thông thường sang thuật ngữ thành văn và ánh "
    "xạ truy vấn cấp khái niệm sang thuật ngữ điều khoản liên quan—sẽ cải thiện cả thu hồi FTS "
    "lẫn nhúng mà không cần tái huấn luyện mô hình."
)
add_body(doc,
    "Thứ ba, tinh chỉnh nhúng đặc thù miền: phân tích khoảng cách Hanja cho thấy "
    "paraphrase-multilingual-MiniLM-L12-v2 thiếu hệ thống trên câu hỏi đơn giản tiếng Hàn "
    "(0,538 so với 1,000 cho Legal DB). Tinh chỉnh mô hình nhúng trên văn bản pháp lý tiếng "
    "Hàn với mục tiêu đối nghịch sử dụng các cặp trong miền (câu hỏi, điều khoản) từ COLIEE "
    "hoặc bộ dữ liệu đánh giá xây dựng trong nghiên cứu này có thể thu hẹp khoảng cách này."
)
add_body(doc,
    "Thứ tư, nghiên cứu người dùng với cặp đôi quốc tế Hàn-Việt: đánh giá hiện tại sử dụng "
    "bộ dữ liệu đánh giá được chuyên gia chú thích và không bao gồm phản hồi từ đối tượng "
    "người dùng dự định. Nghiên cứu người dùng đánh giá sự hài lòng câu trả lời, tin tưởng "
    "và hoàn thành nhiệm vụ sẽ cung cấp tính hợp lệ sinh thái."
)

# ── PHẦN 7: KẾT LUẬN ─────────────────────────────────────────────────────────
add_heading(doc, "7. Kết luận", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "Văn bản pháp luật đặt ra những thách thức truy xuất độc đáo—ranh giới điều khoản, tham "
    "chiếu chéo, tra cứu số chính xác và truy vấn đa ngôn ngữ—mà các phương pháp RAG tiêu "
    "chuẩn xử lý kém. Bài báo này chứng minh rằng Legal DB Engine dựa trên quy tắc và RAG "
    "dựa trên vector có điểm mạnh bổ sung cho nhau: cái trước vượt trội ở tra cứu điều chính "
    "xác (AHR = 1,000, F1 = 0,954, ~2ms độ trễ) trong khi cái sau xử lý diễn giải ngữ nghĩa "
    "và truy xuất khái niệm chéo."
)
add_body(doc,
    "Hợp nhất của chúng đạt 0,819 Tỷ lệ Trúng Điều khoản tổng thể. Hai engine hội tụ về recall (0,644 so với 0,638) nhưng khác biệt rõ theo loại câu hỏi. Mặc dù RAG có lợi thế "
    "truy xuất trên câu hỏi ngữ nghĩa, Legal DB Engine tạo ra chất lượng câu trả lời cao hơn "
    "(KHR: 0,654 so với 0,433), chứng minh rằng truy xuất bảo toàn ranh giới điều khoản cho "
    "ngữ cảnh LLM sạch hơn. Nghiên cứu ablation cô lập tra cứu điều trực tiếp là đóng góp "
    "lớn nhất (+0,175 AHR), trong khi phân tích P-R-F1 xác nhận hai engine hội tụ recall "
    "(0,644 so với 0,638) nhưng bổ sung nhau theo loại câu hỏi."
)
add_body(doc,
    "Đáng chú ý, áp dụng tái xếp hạng CrossEncoder cho Hợp nhất Kết hợp làm giảm hiệu suất "
    "(0,703 so với 0,819), vì cấu trúc tham chiếu chéo pháp lý đòi hỏi tái xếp hạng nhận "
    "thức đồ thị trích dẫn vượt ra ngoài chấm điểm ngữ nghĩa tiêu chuẩn. Nghiên cứu tương "
    "lai nên khám phá tái xếp hạng nhận thức trích dẫn, tinh chỉnh nhúng đặc thù miền và "
    "nghiên cứu người dùng với cặp đôi Hàn-Việt để đánh giá tiện ích thực tế."
)

add_heading(doc, "Hạn chế", size=HEAD2_PT, bold=True, space_before=6, space_after=3)
lims = [
    "Chú thích ground truth do tác giả tạo ra và chưa được các chuyên gia pháp lý xác nhận độc lập.",
    "Tỷ lệ Trúng Từ khóa thiên về thu hồi và không phạt nội dung bịa đặt.",
    "Corpus tiếng Việt có độ bao phủ 96% (5 điều thiếu do hạn chế OCR).",
    "Độ trễ được đo trên CPU; triển khai GPU sẽ giảm đáng kể độ trễ RAG.",
    "Đánh giá sử dụng một LLM duy nhất; kết quả có thể thay đổi với các mô hình khác.",
]
for lim in lims:
    p_lim = doc.add_paragraph(style='List Bullet')
    p_lim.paragraph_format.space_before = Pt(0)
    p_lim.paragraph_format.space_after  = Pt(2)
    r_lim = p_lim.add_run(lim)
    r_lim.font.size = Pt(10.5); r_lim.font.name = 'Times New Roman'

# ── LỜI CẢM ƠN ───────────────────────────────────────────────────────────────
add_heading(doc, "Lời cảm ơn", size=HEAD1_PT, space_before=10, space_after=4)
add_body(doc,
    "Nghiên cứu này được thực hiện như một phần của chương trình học sau đại học về truy xuất "
    "thông tin pháp lý đa ngôn ngữ. Nhóm tác giả cảm ơn các nhà phát triển và duy trì SQLite "
    "FTS5, Chroma, HuggingFace Transformers, Sentence-Transformers và Groq API vì đã cung cấp "
    "cơ sở hạ tầng mã nguồn mở và miễn phí giúp nghiên cứu này khả thi với chi phí thấp. "
    "Bộ dữ liệu đánh giá song ngữ được tổng hợp từ các văn bản luật có sẵn công khai: "
    "Bộ luật Dân sự Hàn Quốc (민법) do Bộ Lập pháp Hành chính Hàn Quốc công bố và Luật Hôn "
    "nhân và Gia đình 2014 (Luật số 52/2014/QH13) do Quốc hội Việt Nam ban hành. "
    "Nhóm tác giả tuyên bố không có xung đột lợi ích."
)

# ── TÀI LIỆU THAM KHẢO ───────────────────────────────────────────────────────
add_heading(doc, "Tài liệu tham khảo", size=HEAD1_PT, space_before=10, space_after=4)

references = [
    "[1] Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. NeurIPS 2020, 33, 9459–9474.",
    "[2] Reimers, N., & Gurevych, I. (2020). Making monolingual sentence embeddings multilingual using knowledge distillation. EMNLP 2020, 4512–4525.",
    "[3] Chalkidis, I., Fergadiotis, M., et al. (2020). LEGAL-BERT: The muppets straight out of law school. Findings of EMNLP 2020, 2898–2904.",
    "[4] Chalkidis, I., Jana, A., et al. (2022). LexGLUE: A benchmark dataset for legal language understanding. ACL 2022, 4310–4330.",
    "[5] Niklaus, J., Matoshi, V., et al. (2023). MultiLegalPile: A 689GB multilingual legal corpus. arXiv:2306.02069.",
    "[6] Cục Thống kê Hàn Quốc (통계청). (2023). 2023년 다문화 인구동태 통계. https://kostat.go.kr",
    "[7] SQLite Consortium. (2023). SQLite FTS5 Full-text Search Extension. https://www.sqlite.org/fts5.html",
    "[8] Karpukhin, V., Oğuz, B., et al. (2020). Dense passage retrieval for open-domain QA. EMNLP 2020, 6769–6781.",
    "[9] Goebel, R., Kano, Y., et al. (2024). Overview and discussion of COLIEE 2023. The Review of Socionetwork Strategies, 18(1), 111–133.",
    "[10] Lee, J., Kim, D., Hwang, S., Kim, H., & Lee, G. (2025). KoBLEX: Open legal question answering with multi-hop reasoning. In Proceedings of EMNLP 2025. arXiv:2509.01324.",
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
    p_ref.paragraph_format.left_indent       = Cm(0.5)
    p_ref.paragraph_format.first_line_indent = Cm(-0.5)
    r_ref = p_ref.add_run(ref)
    r_ref.font.size = Pt(9.5)
    r_ref.font.name = 'Times New Roman'

# ── Lưu file ──────────────────────────────────────────────────────────────────
doc.save(OUT)
print(f"Da luu: {OUT}")
