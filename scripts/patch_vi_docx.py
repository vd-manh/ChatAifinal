"""Patch generate_docx_vi.py with updated numbers (120 questions)."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from pathlib import Path
VI_SCRIPT = Path(__file__).parent / "generate_docx_vi.py"
text = VI_SCRIPT.read_text(encoding='utf-8')

replacements = [
    # Dataset count
    ("86 câu hỏi (52 tiếng Hàn, 34 tiếng Việt)", "120 câu hỏi (69 tiếng Hàn, 51 tiếng Việt)"),
    ("Bộ dữ liệu đánh giá song ngữ — 86 câu hỏi (52 tiếng Hàn, 34 tiếng Việt) trên 4 loại câu hỏi.",
     "Bộ dữ liệu đánh giá song ngữ — 120 câu hỏi (69 tiếng Hàn, 51 tiếng Việt) trên 4 loại câu hỏi."),
    # Question type n counts in qt_items
    ('"Đơn giản (n=38):"', '"Đơn giản (n=45):"'),
    ('"Tham chiếu chéo (n=20):"', '"Tham chiếu chéo (n=31):"'),
    ('"Đa bước (n=11):"', '"Đa bước (n=21):"'),
    ('"Ngữ nghĩa (n=17):"', '"Ngữ nghĩa (n=23):"'),
    # Table 2 totals
    ('["Tổng",           "52", "34", "86", ""],', '["Tổng",           "69", "51", "120", ""],'),
    # Also rows
    ('["Đơn giản",       "23", "15", "38",', '["Đơn giản",       "26", "19", "45",'),
    ('["Tham chiếu chéo","13", "7",  "20",', '["Tham chiếu chéo","18", "13", "31",'),
    ('["Da buoc",        "6",  "5",  "11",', '["Da buoc",        "12", "9",  "21",'),
    ('["Ngu nghia",      "10", "7",  "17",', '["Ngu nghia",      "13", "10", "23",'),
    # FTS fallback text
    ("3/86 truy vấn = 3,5%", "3/120 truy vấn = 2,5%"),
    # Benchmark text
    ("lặp qua toàn bộ 86 câu hỏi", "lặp qua toàn bộ 120 câu hỏi"),
    ("chạy lại toàn bộ 86 truy vấn", "chạy lại toàn bộ 120 truy vấn"),
    # Table 3 caption
    ("Bảng 3. Tỷ lệ Trúng Điều khoản theo loại câu hỏi (86 câu).",
     "Bảng 3. Tỷ lệ Trúng Điều khoản theo loại câu hỏi (120 câu)."),
    # Table 3 data rows
    ('["Don gian",   "38", "1,000", "0,711", "1,000", "1,000"],',
     '["Don gian",   "45", "1,000", "0,733", "1,000", "1,000"],'),
    ('["Tham chieu", "20", "0,467", "0,633", "0,467", "0,800"],',
     '["Tham chieu", "31", "0,430", "0,656", "0,430", "0,763"],'),
    ('["Da buoc",    "11", "0,303", "0,341", "0,303", "0,561"],',
     '["Da buoc",    "21", "0,460", "0,488", "0,460", "0,659"],'),
    ('["Ngu nghia",  "17", "0,373", "0,559", "0,431", "0,667"],',
     '["Ngu nghia",  "23", "0,406", "0,565", "0,449", "0,688"],'),
    ('["Tổng thể",       "86", "0,663", "0,615", "0,674", "0,831"],',
     '["Tổng thể",       "120", "0,644", "0,638", "0,653", "0,819"],'),
    # Analysis text after table 3
    ('"RAG chỉ đạt 0,711 do khoảng cách Hán tự trong văn bản luật dân sự Hàn Quốc."',
     '"RAG chỉ đạt 0,733, bị ảnh hưởng bởi khoảng cách Hán tự (Korean RAG simple = 0,538 so với Vietnamese RAG = 1,000)."'),
    ('"RAG vượt trội Legal DB (0,633 so với 0,467)',
     '"RAG vượt trội Legal DB (0,656 so với 0,430)'),
    ('"Ngữ nghĩa: RAG dẫn đầu (0,559 so với 0,373)',
     '"Ngữ nghĩa: RAG dẫn đầu (0,565 so với 0,406)'),
    ('Union Hybrid đạt 0,800."', 'Union Hybrid đạt 0,763."'),
    ('Union Hybrid đạt 0,667."', 'Union Hybrid đạt 0,688."'),
    # Overall summary after table 3
    ('"Tổng thể: Union Hybrid đạt 0,831', '"Tổng thể: Union Hybrid đạt 0,819'),
    ('"0,674 so với 0,663) vì FTS chỉ thất bại trong 3 trong 86 truy vấn."',
     '"0,653 so với 0,644) vì FTS chỉ thất bại trong 3 trong 120 truy vấn."'),
    # Latency section
    ("83 trong 86 truy vấn (97%).", "117 trong 120 truy vấn (97,5%)."),
    # Ablation table
    ('["Don gian",       "38", "0,605", "1,000", "1,000"],',
     '["Don gian",       "45", "0,578", "1,000", "1,000"],'),
    ('["Tham chieu",  "20", "0,467", "0,467", "0,467"],',
     '["Tham chieu",  "31", "0,430", "0,430", "0,430"],'),
    ('["Da buoc",    "11", "0,303", "0,303", "0,303"],',
     '["Da buoc",    "21", "0,460", "0,460", "0,460"],'),
    ('["Ngu nghia",  "17", "0,373", "0,373", "0,373"],',
     '["Ngu nghia",  "23", "0,406", "0,406", "0,406"],'),
    ('["Tổng thể",       "86", "0,488", "0,663", "0,663"],',
     '["Tổng thể",       "120", "0,469", "0,644", "0,644"],'),
    # Ablation analysis text
    ('"đóng góp +0,174 AHR tổng thể"', '"đóng góp +0,175 AHR tổng thể"'),
    # Table 8 (Precision/F1)
    ('["(n=38)",    "RAG T.Thong", "0,176", "0,711", "0,272"],',
     '["(n=45)",    "RAG T.Thong", "0,179", "0,733", "0,278"],'),
    ('["Don gian",  "Legal DB",    "0,936", "1,000", "0,954"],',
     '["Don gian",  "Legal DB",    "0,930", "1,000", "0,947"],'),
    ('["",          "Union",       "0,334", "1,000", "0,449"],',
     '["",          "Union",       "0,317", "1,000", "0,435"],'),
    ('["(n=20)",    "RAG T.Thong", "0,345", "0,633", "0,439"],',
     '["(n=31)",    "RAG T.Thong", "0,347", "0,656", "0,447"],'),
    ('["X-tham",    "Legal DB",    "0,152", "0,467", "0,227"],',
     '["X-tham",    "Legal DB",    "0,143", "0,430", "0,211"],'),
    ('["",          "Union",       "0,195", "0,800", "0,310"],',
     '["",          "Union",       "0,194", "0,763", "0,304"],'),
    ('["(n=11)",    "RAG T.Thong", "0,217", "0,341", "0,261"],',
     '["(n=21)",    "RAG T.Thong", "0,292", "0,488", "0,360"],'),
    ('["Da buoc",   "Legal DB",    "0,135", "0,303", "0,185"],',
     '["Da buoc",   "Legal DB",    "0,181", "0,460", "0,255"],'),
    ('["",          "Union",       "0,163", "0,561", "0,250"],',
     '["",          "Union",       "0,194", "0,659", "0,295"],'),
    ('["(n=17)",    "RAG T.Thong", "0,150", "0,559", "0,233"],',
     '["(n=23)",    "RAG T.Thong", "0,157", "0,565", "0,241"],'),
    ('["Ngu nghia", "Legal DB",    "0,059", "0,373", "0,097"],',
     '["Ngu nghia", "Legal DB",    "0,081", "0,406", "0,128"],'),
    ('["",          "Union",       "0,083", "0,667", "0,145"],',
     '["",          "Union",       "0,095", "0,688", "0,164"],'),
    ('["(n=86)",    "RAG T.Thong", "0,216", "0,615", "0,302"],',
     '["(n=120)",   "RAG T.Thong", "0,238", "0,638", "0,329"],'),
    ('["Tong the",  "Legal DB",    "0,478", "0,663", "0,517"],',
     '["Tong the",  "Legal DB",    "0,433", "0,644", "0,479"],'),
    ('["",          "Union",       "0,230", "0,831", "0,331"],',
     '["",          "Union",       "0,221", "0,819", "0,325"],'),
    # Table 9
    ('["Don gian",       "38", "1,000", "1,000", "0,000"],',
     '["Don gian",       "45", "1,000", "1,000", "0,000"],'),
    ('["Tham chieu",     "20", "0,800", "0,550", "-0,250"],',
     '["Tham chieu",     "31", "0,763", "0,510", "-0,253"],'),
    ('["Da buoc",        "11", "0,561", "0,311", "-0,250"],',
     '["Da buoc",        "21", "0,659", "0,397", "-0,262"],'),
    ('["Ngu nghia",      "17", "0,667", "0,520", "-0,147"],',
     '["Ngu nghia",      "23", "0,688", "0,528", "-0,160"],'),
    ('["Tổng thể",       "86", "0,831", "0,712", "-0,119"],',
     '["Tổng thể",       "120", "0,819", "0,703", "-0,116"],'),
    # Table 9 analysis text
    ('"hiệu suất 11,9 pp tổng thể (0,712 so với 0,831)."',
     '"hiệu suất 11,6 pp tổng thể (0,703 so với 0,819)."'),
    # Figure captions
    ('"Hình 2. Tỷ lệ Trúng Điều khoản theo loại câu hỏi cho cả bốn chiến lược (86 câu)."',
     '"Hình 2. Tỷ lệ Trúng Điều khoản theo loại câu hỏi cho cả bốn chiến lược (120 câu)."'),
    ('"Hình 4. Số lần thắng mỗi engine trên 86 câu hỏi (hòa được chia sẻ)."',
     '"Hình 4. Số lần thắng mỗi engine trên 120 câu hỏi (hòa được chia sẻ)."'),
    # Discussion section
    ('"đạt độ nhớ lại cao nhất (0,831)"', '"đạt độ nhớ lại cao nhất (0,819)"'),
    ('"chi phí độ trễ cao hơn (~860ms) và độ chính xác thấp hơn (0,230)."',
     '"chi phí độ trễ cao hơn (~860ms) và độ chính xác thấp hơn (0,221)."'),
    ('"0,522 AHR câu hỏi đơn giản cho RAG so với 1,000"',
     '"0,538 AHR câu hỏi đơn giản cho RAG so với 1,000"'),
    # Conclusion
    ('"liên kết của họ đạt 0,831 Tỷ lệ Trúng Điều khoản tổng thể."',
     '"liên kết của họ đạt 0,819 Tỷ lệ Trúng Điều khoản tổng thể."'),
    ('"(0,712 so với 0,831), vì cấu trúc tham chiếu chéo pháp lý đòi hỏi"',
     '"(0,703 so với 0,819), vì cấu trúc tham chiếu chéo pháp lý đòi hỏi"'),
    # Korean abstract
    ('전체 최고 성능 0.831을 기록하였으며', '전체 최고 성능 0.819를 기록하였으며'),
]

changed = 0
for old, new in replacements:
    if old in text:
        text = text.replace(old, new)
        changed += 1
    else:
        print(f"NOT FOUND: {old[:60]!r}")

VI_SCRIPT.write_text(text, encoding='utf-8')
print(f"Applied {changed}/{len(replacements)} replacements to generate_docx_vi.py")
