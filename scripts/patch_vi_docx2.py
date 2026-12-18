"""Patch generate_docx_vi.py with exact strings found in file."""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from pathlib import Path
VI_SCRIPT = Path(__file__).parent / "generate_docx_vi.py"
text = VI_SCRIPT.read_text(encoding='utf-8')

replacements = [
    # Abstract: 86->120
    ('"gồm 86 câu hỏi (52 tiếng Hàn, 34 tiếng Việt) trên bốn loại câu hỏi, bao phủ 429 điều từ "',
     '"gồm 120 câu hỏi (69 tiếng Hàn, 51 tiếng Việt) trên bốn loại câu hỏi, bao phủ 429 điều từ "'),
    ('"RAG khoảng 450 lần. RAG Truyền thống vượt trội trên câu hỏi ngữ nghĩa (0,559 so với 0,373) "',
     '"RAG khoảng 450 lần. RAG Truyền thống vượt trội trên câu hỏi ngữ nghĩa (0,565 so với 0,406) "'),
    ('"và tham chiếu chéo (0,633 so với 0,467). Hợp nhất kết hợp đạt hiệu suất tổng thể cao nhất "',
     '"và tham chiếu chéo (0,656 so với 0,430). Hợp nhất kết hợp đạt hiệu suất tổng thể cao nhất "'),
    ('"là 0,831, vượt Legal DB Engine 25,3% và RAG Truyền thống 35,1%."',
     '"là 0,819, thể hiện tính bổ sung rõ rệt giữa Legal DB và RAG."'),
    # Contributions
    ('"Hợp nhất Kết hợp — kết hợp không cần huấn luyện (LDB ∪ RAG) đạt 0,831 Tỷ lệ Trúng Điều khoản, +25,3% so với LDB.",',
     '"Hợp nhất Kết hợp — kết hợp không cần huấn luyện (LDB ∪ RAG) đạt 0,819 Tỷ lệ Trúng Điều khoản, thể hiện tính bổ sung LDB+RAG.",'),
    # Section 4.2 dataset description
    ('"Chúng tôi xây dựng bộ dữ liệu đánh giá song ngữ gồm 86 câu hỏi (52 tiếng Hàn, 34 tiếng Việt) "',
     '"Chúng tôi xây dựng bộ dữ liệu đánh giá song ngữ gồm 120 câu hỏi (69 tiếng Hàn, 51 tiếng Việt) "'),
    # qt_items
    ('("Đơn giản (n=38):"', '("Đơn giản (n=45):"'),
    ('("Tham chiếu chéo (n=20):"', '("Tham chiếu chéo (n=31):"'),
    ('("Đa bước (n=11):"', '("Đa bước (n=21):"'),
    ('("Ngữ nghĩa (n=17):"', '("Ngữ nghĩa (n=23):"'),
    # Table 2 rows
    ('["Đơn giản",       "23", "15", "38",', '["Đơn giản",       "26", "19", "45",'),
    ('["Tham chiếu chéo","13", "7",  "20",', '["Tham chiếu chéo","18", "13", "31",'),
    ('["Đa bước",        "6",  "5",  "11",', '["Đa bước",        "12", "9",  "21",'),
    ('["Ngữ nghĩa",      "10", "7",  "17",', '["Ngữ nghĩa",      "13", "10", "23",'),
    ('["Tổng",           "52", "34", "86", ""],', '["Tổng",           "69", "51", "120", ""],'),
    # FTS fallback text
    ("(3/86 truy vấn = 3,5%).", "(3/120 truy vấn = 2,5%)."),
    # Benchmark iteration
    ("lặp qua toàn bộ 86 câu hỏi", "lặp qua toàn bộ 120 câu hỏi"),
    ("chạy lại toàn bộ 86 truy vấn", "chạy lại toàn bộ 120 truy vấn"),
    # Table 3
    ('["Đơn giản",       "38", "1,000", "0,711", "1,000", "1,000"],',
     '["Đơn giản",       "45", "1,000", "0,733", "1,000", "1,000"],'),
    ('["Tham chiếu chéo","20", "0,467", "0,633", "0,467", "0,800"],',
     '["Tham chiếu chéo","31", "0,430", "0,656", "0,430", "0,763"],'),
    ('["Đa bước",        "11", "0,303", "0,341", "0,303", "0,561"],',
     '["Đa bước",        "21", "0,460", "0,488", "0,460", "0,659"],'),
    ('["Ngữ nghĩa",      "17", "0,373", "0,559", "0,431", "0,667"],',
     '["Ngữ nghĩa",      "23", "0,406", "0,565", "0,449", "0,688"],'),
    ('["Tổng thể",       "86", "0,663", "0,615", "0,674", "0,831"],',
     '["Tổng thể",       "120", "0,644", "0,638", "0,653", "0,819"],'),
    # Analysis text after table 3
    ('"RAG Truyền thống chỉ đạt 0,711 do khoảng cách Hanja trong văn bản luật dân sự tiếng Hàn."',
     '"RAG Truyền thống chỉ đạt 0,733, bị ảnh hưởng bởi khoảng cách Hán tự (Korean RAG simple = 0,538 so với Vietnamese = 1,000)."'),
    ('"Câu hỏi tham chiếu chéo: RAG vượt trội so với Legal DB (0,633 so với 0,467). "',
     '"Câu hỏi tham chiếu chéo: RAG vượt trội so với Legal DB (0,656 so với 0,430). "'),
    ('"Hợp nhất Kết hợp đạt 0,800."',
     '"Hợp nhất Kết hợp đạt 0,763."'),
    ('"Câu hỏi ngữ nghĩa: RAG dẫn đầu (0,559 so với 0,373), cho thấy ưu thế của tương đồng "',
     '"Câu hỏi ngữ nghĩa: RAG dẫn đầu (0,565 so với 0,406), cho thấy ưu thế của tương đồng "'),
    ('"ngữ nghĩa cho truy vấn thông thường. Hợp nhất Kết hợp đạt 0,667."',
     '"ngữ nghĩa cho truy vấn thông thường. Hợp nhất Kết hợp đạt 0,688."'),
    ('"Tổng thể: Hợp nhất Kết hợp đạt 0,831, vượt Legal DB 25,3% và RAG 35,1%. "',
     '"Tổng thể: Hợp nhất Kết hợp đạt 0,819, với recall cao nhất trong cả bốn chiến lược. "'),
    ('"Hybrid Dự phòng chỉ cải thiện nhỏ (0,674 so với 0,663) vì FTS chỉ thất bại trên "',
     '"Hybrid Dự phòng chỉ cải thiện nhỏ (0,653 so với 0,644) vì FTS chỉ thất bại trên "'),
    # 3 of 86 -> 3 of 120
    ('"3 trong 86 truy vấn."', '"3 trong 120 truy vấn."'),
    # Table 4 (Language-level)
    ('["Hàn — Legal DB", "1,000", "0,403", "0,310", "0,233"],',
     '["Hàn — Legal DB", "1,000", "0,296", "0,431", "0,256"],'),
    ('["Hàn — RAG",      "0,522", "0,583", "0,405", "0,500"],',
     '["Hàn — RAG",      "0,538", "0,583", "0,500", "0,577"],'),
    ('["Hàn — Hợp nhất", "1,000", "0,778", "0,667", "0,633"],',
     '["Hàn — Hợp nhất", "1,000", "0,700", "0,667", "0,700"],'),
    ('["Việt — Legal DB","1,000", "0,562", "0,292", "0,571"],',
     '["Việt — Legal DB","1,000", "0,615", "0,500", "0,600"],'),
    ('["Việt — RAG",     "1,000", "0,708", "0,229", "0,643"],',
     '["Việt — RAG",     "1,000", "0,756", "0,472", "0,550"],'),
    ('["Việt — Hợp nhất","1,000", "0,833", "0,375", "0,714"],',
     '["Việt — Hợp nhất","1,000", "0,846", "0,611", "0,700"],'),
    # Language analysis text
    ('"RAG tiếng Việt đạt 1,000 trên câu hỏi đơn giản trong khi RAG tiếng Hàn chỉ đạt 0,522. "',
     '"RAG tiếng Việt đạt 1,000 trên câu hỏi đơn giản trong khi RAG tiếng Hàn chỉ đạt 0,538. "'),
    ('"tiếng Hàn (0,667 so với LDB 0,310, RAG 0,405), cho thấy hai engine truy xuất tập hợp "',
     '"tiếng Hàn crossref (0,700 so với LDB 0,296, RAG 0,583), cho thấy hai engine truy xuất tập hợp "'),
    # Hybrid latency
    ("83 trong 86 truy vấn (97%)", "117 trong 120 truy vấn (97,5%)"),
    # Ablation table
    ('["Đơn giản",       "38", "0,605", "1,000", "1,000"],',
     '["Đơn giản",       "45", "0,578", "1,000", "1,000"],'),
    ('["Tham chiếu chéo","20", "0,467", "0,467", "0,467"],',
     '["Tham chiếu chéo","31", "0,430", "0,430", "0,430"],'),
    ('["Đa bước",        "11", "0,303", "0,303", "0,303"],',
     '["Đa bước",        "21", "0,460", "0,460", "0,460"],'),
    ('["Ngữ nghĩa",      "17", "0,373", "0,373", "0,373"],',
     '["Ngữ nghĩa",      "23", "0,406", "0,406", "0,406"],'),
    ('["Tổng thể",       "86", "0,488", "0,663", "0,663"],',
     '["Tổng thể",       "120", "0,469", "0,644", "0,644"],'),
    ('"và nâng AHR câu hỏi đơn giản từ 0,605 lên 1,000 (+65% tương đối).',
     '"và nâng AHR câu hỏi đơn giản từ 0,578 lên 1,000 (+73% tương đối).'),
    # Table 8 (P/R/F1)
    ('["Đơn giản",  "Legal DB",    "0,936", "1,000", "0,954"],',
     '["Đơn giản",  "Legal DB",    "0,930", "1,000", "0,947"],'),
    ('["(n=38)",    "RAG T.Thong", "0,176", "0,711", "0,272"],',
     '["(n=45)",    "RAG T.Thong", "0,179", "0,733", "0,278"],'),
    ('["(n=20)",    "RAG T.Thong", "0,345", "0,633", "0,439"],',
     '["(n=31)",    "RAG T.Thong", "0,347", "0,656", "0,447"],'),
    ('["T.C.Cheo",  "Legal DB",    "0,152", "0,467", "0,227"],',
     '["T.C.Cheo",  "Legal DB",    "0,143", "0,430", "0,211"],'),
    ('["(n=11)",    "RAG T.Thong", "0,292", "0,488", "0,360"],',
     '["(n=21)",    "RAG T.Thong", "0,292", "0,488", "0,360"],'),
    ('["Da buoc",   "Legal DB",    "0,135", "0,303", "0,185"],',
     '["Da buoc",   "Legal DB",    "0,181", "0,460", "0,255"],'),
    ('["(n=17)",    "RAG T.Thong", "0,150", "0,559", "0,233"],',
     '["(n=23)",    "RAG T.Thong", "0,157", "0,565", "0,241"],'),
    ('["Ngu nghia", "Legal DB",    "0,059", "0,373", "0,097"],',
     '["Ngu nghia", "Legal DB",    "0,081", "0,406", "0,128"],'),
    ('["(n=86)",    "RAG T.Thong", "0,216", "0,615", "0,302"],',
     '["(n=120)",   "RAG T.Thong", "0,238", "0,638", "0,329"],'),
    ('["Tong the",  "Legal DB",    "0,478", "0,663", "0,517"],',
     '["Tong the",  "Legal DB",    "0,433", "0,644", "0,479"],'),
    ('["",          "Hop nhat",    "0,230", "0,831", "0,331"],',
     '["",          "Hop nhat",    "0,221", "0,819", "0,325"],'),
    # Union rows in Table 8 (other rows)
    ('["",          "Hop nhat",    "0,195", "0,800", "0,310"],',
     '["",          "Hop nhat",    "0,194", "0,763", "0,304"],'),
    ('["",          "Hop nhat",    "0,163", "0,561", "0,250"],',
     '["",          "Hop nhat",    "0,194", "0,659", "0,295"],'),
    ('["",          "Hop nhat",    "0,083", "0,667", "0,145"],',
     '["",          "Hop nhat",    "0,095", "0,688", "0,164"],'),
    ('["",          "Hop nhat",    "0,334", "1,000", "0,449"],',
     '["",          "Hop nhat",    "0,317", "1,000", "0,435"],'),
    # F1 analysis text
    ('"don gian (0,936). Hop nhat Ket hop toi da hoa thu hoi (0,831) o do chinh xac thap hon "',
     '"don gian (0,947). Hop nhat Ket hop toi da hoa thu hoi (0,819) o do chinh xac thap hon "'),
    # Table 9
    ('["Đơn giản",       "38", "1,000", "1,000", "0,000"],',
     '["Đơn giản",       "45", "1,000", "1,000", "0,000"],'),
    ('["Tham chiếu chéo","20", "0,800", "0,550", "−0,250"],',
     '["Tham chiếu chéo","31", "0,763", "0,510", "−0,253"],'),
    ('["Đa bước",        "11", "0,561", "0,311", "−0,250"],',
     '["Đa bước",        "21", "0,659", "0,397", "−0,262"],'),
    ('["Ngữ nghĩa",      "17", "0,667", "0,520", "−0,147"],',
     '["Ngữ nghĩa",      "23", "0,688", "0,528", "−0,160"],'),
    ('["Tổng thể",       "86", "0,831", "0,712", "−0,119"],',
     '["Tổng thể",       "120", "0,819", "0,703", "−0,116"],'),
    ('"Union+Rerank làm giảm hiệu suất 11,9 điểm phần trăm tổng thể (0,712 so với 0,831). "',
     '"Union+Rerank làm giảm hiệu suất 11,6 điểm phần trăm tổng thể (0,703 so với 0,819). "'),
    # Figures
    ('"Hình 2. Tỷ lệ Trúng Điều khoản theo loại câu hỏi cho cả bốn chiến lược (86 câu)."',
     '"Hình 2. Tỷ lệ Trúng Điều khoản theo loại câu hỏi cho cả bốn chiến lược (120 câu)."'),
    ('"Hình 4. Số lần thắng mỗi engine trên 86 câu hỏi (hòa được chia sẻ)."',
     '"Hình 4. Số lần thắng mỗi engine trên 120 câu hỏi (hòa được chia sẻ)."'),
    # Discussion
    ('"Kết hợp được khuyến nghị. Nó đạt thu hồi cao nhất (0,831) với chi phí độ trễ cao hơn "',
     '"Kết hợp được khuyến nghị. Nó đạt thu hồi cao nhất (0,819) với chi phí độ trễ cao hơn "'),
    ('"điển trong ngôn ngữ luật thành văn Hàn Quốc, tạo ra 0,522 AHR câu hỏi đơn giản cho RAG "',
     '"điển trong ngôn ngữ luật thành văn Hàn Quốc, tạo ra 0,538 AHR câu hỏi đơn giản cho RAG "'),
    ('"(0,522 so với 1,000 cho Legal DB). Tinh chỉnh mô hình nhúng trên văn bản pháp lý tiếng "',
     '"(0,538 so với 1,000 cho Legal DB). Tinh chỉnh mô hình nhúng trên văn bản pháp lý tiếng "'),
    # Conclusion
    ('"Hợp nhất của chúng đạt 0,831 Tỷ lệ Trúng Điều khoản tổng thể. Mặc dù RAG có lợi thế "',
     '"Hợp nhất của chúng đạt 0,819 Tỷ lệ Trúng Điều khoản tổng thể. Hai engine hội tụ về '
     'recall (0,644 so với 0,638) nhưng khác biệt rõ theo loại câu hỏi. Mặc dù RAG có lợi thế "'),
    ('"(0,712 so với 0,831), vì cấu trúc tham chiếu chéo pháp lý đòi hỏi tái xếp hạng nhận "',
     '"(0,703 so với 0,819), vì cấu trúc tham chiếu chéo pháp lý đòi hỏi tái xếp hạng nhận "'),
    # Korean abstract
    ('전체 최고 성능 0.831을 기록하였으며', '전체 최고 성능 0.819를 기록하였으며'),
]

changed = 0
not_found = 0
for old, new in replacements:
    if old in text:
        text = text.replace(old, new)
        changed += 1
    else:
        print(f"NOT FOUND: {old[:70]!r}")
        not_found += 1

VI_SCRIPT.write_text(text, encoding='utf-8')
print(f"\nApplied {changed}/{len(replacements)} replacements ({not_found} not found)")
