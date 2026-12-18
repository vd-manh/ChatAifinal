import sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

new_ko = [
    # CROSSREF (6)
    {"id":"k053","question":"혼인 취소의 사유는 무엇이며, 취소된 혼인의 효력은 어떻게 처리되는가?",
     "expected_articles":["816","824"],"expected_keywords":["취소","사유","소급","효력"],"type":"crossref"},
    {"id":"k054","question":"사기 또는 강박으로 인하여 혼인한 경우 취소를 청구할 수 있는 기간과 그 취소 후 재산 처리 방법은?",
     "expected_articles":["823","824"],"expected_keywords":["사기","강박","취소","청구","3개월"],"type":"crossref"},
    {"id":"k055","question":"부부는 어떠한 동거 의무를 지며, 일상 가사에 관한 법률행위에서 대리권의 범위는 어떻게 정해지는가?",
     "expected_articles":["826","827"],"expected_keywords":["동거","의무","가사","대리권","연대"],"type":"crossref"},
    {"id":"k056","question":"부부 재산 약정은 언제 할 수 있으며, 혼인 중 그 내용을 변경할 수 있는가?",
     "expected_articles":["829","830"],"expected_keywords":["재산","약정","특유재산","변경","혼인"],"type":"crossref"},
    {"id":"k057","question":"혼인 외 출생자가 인지를 받으면 그 효력은 언제부터 발생하며, 인지는 어떠한 방식으로 행해지는가?",
     "expected_articles":["855","860"],"expected_keywords":["인지","출생","소급","효력","신고"],"type":"crossref"},
    {"id":"k058","question":"인지를 취소하거나 인지에 이의를 제기할 수 있는 기간과 요건은 무엇인가?",
     "expected_articles":["861","862"],"expected_keywords":["인지","취소","이의","2년","기간"],"type":"crossref"},
    # MULTIHOP (5)
    {"id":"k059","question":"미성년자를 입양하기 위해서는 어떠한 요건이 필요하며, 동의를 받아야 하는 자는 누구이고, 입양이 금지되는 경우는?",
     "expected_articles":["869","870","877"],"expected_keywords":["입양","미성년","동의","허가","금지"],"type":"multihop"},
    {"id":"k060","question":"부부간의 일상 가사 대리권 및 재산 약정과 특유재산의 관리·수익에 관한 권리는 어떻게 연결되는가?",
     "expected_articles":["826","827","829"],"expected_keywords":["가사","대리권","재산","약정","특유재산"],"type":"multihop"},
    {"id":"k061","question":"혼인 외 출생자가 혼인 중 출생자와 동일한 지위를 얻으려면 어떤 절차를 거쳐야 하며, 피성년후견인은 인지할 수 있는가?",
     "expected_articles":["855","856","860"],"expected_keywords":["인지","혼인외출생자","피성년후견인","소급"],"type":"multihop"},
    {"id":"k062","question":"이혼 후 재산분할을 청구할 수 있는 기한은 얼마이며, 이혼으로 인한 손해배상과의 관계는 어떠한가?",
     "expected_articles":["839","843"],"expected_keywords":["재산분할","2년","손해배상","위자료"],"type":"multihop"},
    {"id":"k063","question":"친권자가 자녀의 복리를 위협할 경우 법원이 친권을 제한하거나 상실시킬 수 있는 절차는 무엇인가?",
     "expected_articles":["909","924"],"expected_keywords":["친권","상실","제한","법원","청구"],"type":"multihop"},
    # SIMPLE (3)
    {"id":"k064","question":"민법 제826조에서 규정하는 부부간의 의무는 무엇인가?",
     "expected_articles":["826"],"expected_keywords":["동거","부양","협조","정조"],"type":"simple"},
    {"id":"k065","question":"혼인 외의 출생자가 법률상의 자녀 지위를 얻는 방법인 인지에 대해 제855조는 어떻게 규정하는가?",
     "expected_articles":["855"],"expected_keywords":["인지","출생","자","혼인외"],"type":"simple"},
    {"id":"k066","question":"제870조에 따르면 미성년자 입양 시 동의를 받아야 하는 자는 누구인가?",
     "expected_articles":["870"],"expected_keywords":["입양","동의","부모","미성년"],"type":"simple"},
    # SEMANTIC (3)
    {"id":"k067","question":"결혼하기 전에 상대방의 건강 상태나 재산 상태를 속이고 결혼했다면 나중에 혼인을 취소할 수 있나요?",
     "expected_articles":["816","823"],"expected_keywords":["사기","취소","사유","3개월"],"type":"semantic"},
    {"id":"k068","question":"아이 아버지가 자기 아이라는 것을 인정하지 않을 때 법원에 인지를 청구하는 소송을 제기할 수 있나요?",
     "expected_articles":["863"],"expected_keywords":["인지청구","소","자녀","법원"],"type":"semantic"},
    {"id":"k069","question":"이혼한 후 전 배우자의 잘못으로 인한 정신적 피해를 손해배상으로 청구하면 재산분할 청구도 별도로 할 수 있나요?",
     "expected_articles":["839","843"],"expected_keywords":["재산분할","손해배상","위자료","이혼"],"type":"semantic"},
]

new_vi = [
    # CROSSREF (5)
    {"id":"v035","question":"Sau khi ly hôn, cha mẹ không trực tiếp nuôi con có những quyền và nghĩa vụ gì đối với con?",
     "expected_articles":["81","82"],"expected_keywords":["nuôi con","cấp dưỡng","thăm nom","quyền"],"type":"crossref"},
    {"id":"v036","question":"Nam nữ chung sống như vợ chồng nhưng không đăng ký kết hôn thì quan hệ tài sản và con cái được giải quyết như thế nào khi họ chia tay?",
     "expected_articles":["14","15","16"],"expected_keywords":["chung sống","không đăng ký","tài sản","con"],"type":"crossref"},
    {"id":"v037","question":"Vợ hoặc chồng có quyền đơn phương yêu cầu ly hôn trong trường hợp nào và căn cứ nào được chấp nhận?",
     "expected_articles":["56","58"],"expected_keywords":["đơn phương","ly hôn","bạo lực","vi phạm nghiêm trọng"],"type":"crossref"},
    {"id":"v038","question":"Thỏa thuận mang thai hộ vì mục đích nhân đạo phải có nội dung gì, và quyền nghĩa vụ của bên mang thai hộ được quy định ra sao?",
     "expected_articles":["96","97","98"],"expected_keywords":["mang thai hộ","thỏa thuận","nhân đạo","quyền","nghĩa vụ"],"type":"crossref"},
    {"id":"v039","question":"Quyền yêu cầu xác định cha, mẹ, con thuộc về những ai và thẩm quyền giải quyết tranh chấp là tòa án nào?",
     "expected_articles":["101","102"],"expected_keywords":["xác định cha","mẹ","con","yêu cầu","tòa án"],"type":"crossref"},
    # MULTIHOP (5)
    {"id":"v040","question":"Chế độ tài sản vợ chồng theo luật định bao gồm những nguyên tắc nào, và khi nào vợ chồng được chia tài sản chung trong thời kỳ hôn nhân?",
     "expected_articles":["28","29","33"],"expected_keywords":["tài sản chung","chế độ","nguyên tắc","chia tài sản"],"type":"multihop"},
    {"id":"v041","question":"Khi vợ chồng ly hôn mà có nhà ở là tài sản chung, việc phân chia nhà ở và quyền lợi người ở lại được thực hiện như thế nào?",
     "expected_articles":["31","59","63"],"expected_keywords":["nhà ở","tài sản chung","chia","ly hôn"],"type":"multihop"},
    {"id":"v042","question":"Xác định cha mẹ cho con sinh ra bằng kỹ thuật hỗ trợ sinh sản tuân theo nguyên tắc nào và khi có tranh chấp thì giải quyết ra sao?",
     "expected_articles":["93","94","101"],"expected_keywords":["sinh sản","kỹ thuật","xác định cha","tranh chấp"],"type":"multihop"},
    {"id":"v043","question":"Sau khi ly hôn, nếu người trực tiếp nuôi con có điều kiện thay đổi, quyền thăm nom con và nghĩa vụ cấp dưỡng của người kia có thay đổi không?",
     "expected_articles":["81","82","84"],"expected_keywords":["nuôi con","thăm nom","cấp dưỡng","thay đổi"],"type":"multihop"},
    {"id":"v044","question":"Trường hợp ly hôn có yếu tố nước ngoài giữa người Hàn Quốc và người Việt Nam, pháp luật nước nào được áp dụng và tòa án Việt Nam có thẩm quyền không?",
     "expected_articles":["122","127"],"expected_keywords":["nước ngoài","pháp luật áp dụng","thẩm quyền","ly hôn"],"type":"multihop"},
    # SIMPLE (4)
    {"id":"v045","question":"Điều 19 Luật Hôn nhân và Gia đình quy định về tình nghĩa vợ chồng như thế nào?",
     "expected_articles":["19"],"expected_keywords":["tình cảm","vợ chồng","chung thủy","yêu thương"],"type":"simple"},
    {"id":"v046","question":"Điều 17 quy định như thế nào về quyền bình đẳng giữa vợ và chồng trong hôn nhân?",
     "expected_articles":["17"],"expected_keywords":["bình đẳng","quyền","nghĩa vụ","vợ chồng"],"type":"simple"},
    {"id":"v047","question":"Vợ chồng có quyền chọn nơi cư trú như thế nào theo quy định tại Điều 20?",
     "expected_articles":["20"],"expected_keywords":["cư trú","nơi ở","vợ chồng","thỏa thuận"],"type":"simple"},
    {"id":"v048","question":"Điều 96 quy định những điều kiện nào để được mang thai hộ vì mục đích nhân đạo?",
     "expected_articles":["96"],"expected_keywords":["mang thai hộ","điều kiện","vô sinh","nhân đạo"],"type":"simple"},
    # SEMANTIC (3)
    {"id":"v049","question":"Vợ chồng sống ở hai nơi khác nhau thì khi bán tài sản chung có cần có chữ ký của cả hai người không?",
     "expected_articles":["30","31"],"expected_keywords":["tài sản chung","định đoạt","đồng thuận","vợ chồng"],"type":"semantic"},
    {"id":"v050","question":"Hai người yêu nhau và sống chung nhưng chưa đăng ký kết hôn, nếu chia tay thì tiền bạc và đồ dùng họ mua chung thuộc về ai?",
     "expected_articles":["14","16"],"expected_keywords":["chung sống","không đăng ký","tài sản","chia"],"type":"semantic"},
    {"id":"v051","question":"Khi không xác định được cha của đứa trẻ, mẹ hoặc con có thể yêu cầu tòa xác định cha theo trình tự nào?",
     "expected_articles":["102"],"expected_keywords":["xác định cha","yêu cầu","tòa án","tranh chấp"],"type":"semantic"},
]

# Load existing files and append
import os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ko_path = os.path.join(BASE, "data", "ground_truth_korean_family.json")
vi_path = os.path.join(BASE, "data", "ground_truth_viet_family.json")

import re

def load_json_with_comments(path):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    # Strip single-line // comments (not inside strings)
    text = re.sub(r'(?m)^\s*//.*$', '', text)
    text = re.sub(r'\s*//[^\n]*', '', text)
    return json.loads(text)

ko_data = load_json_with_comments(ko_path)
vi_data = load_json_with_comments(vi_path)

# Prevent duplicates
existing_ko_ids = {q["id"] for q in ko_data}
existing_vi_ids = {q["id"] for q in vi_data}

added_ko = 0
for q in new_ko:
    if q["id"] not in existing_ko_ids:
        ko_data.append(q)
        added_ko += 1

added_vi = 0
for q in new_vi:
    if q["id"] not in existing_vi_ids:
        vi_data.append(q)
        added_vi += 1

with open(ko_path, "w", encoding="utf-8") as f:
    json.dump(ko_data, f, ensure_ascii=False, indent=2)
with open(vi_path, "w", encoding="utf-8") as f:
    json.dump(vi_data, f, ensure_ascii=False, indent=2)

print(f"Korean: {len(ko_data)} total ({added_ko} new)")
print(f"Vietnamese: {len(vi_data)} total ({added_vi} new)")
print(f"Grand total: {len(ko_data)+len(vi_data)}")

# Type breakdown
from collections import Counter
ko_types = Counter(q["type"] for q in ko_data)
vi_types = Counter(q["type"] for q in vi_data)
print(f"KO types: {dict(ko_types)}")
print(f"VI types: {dict(vi_types)}")
