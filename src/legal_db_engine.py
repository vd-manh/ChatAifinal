"""
Legal DB Engine - Korean & Vietnamese Law Document Parser
Hybrid retrieval: summary cho câu đơn giản, full text cho câu phức tạp.
Ingest: 0 LLM calls (parse regex). Summarize: 1 LLM call/15 điều (chạy 1 lần).
Query: 1 LLM call với context đã tối ưu token.
"""

import os
import re
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ── DB Schema ─────────────────────────────────────────────────

_SCHEMA_TABLES = """
CREATE TABLE IF NOT EXISTS articles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    source_file TEXT    NOT NULL,
    lang        TEXT    NOT NULL DEFAULT 'korean',
    article_num TEXT    NOT NULL,
    title       TEXT,
    content     TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS article_refs (
    from_article TEXT NOT NULL,
    to_article   TEXT NOT NULL,
    source_file  TEXT NOT NULL
);
"""


def _get_conn(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA_TABLES)

    # Migrations: thêm cột mới vào DB cũ nếu chưa có
    for table, col, definition in [
        ("articles",     "summary",  "TEXT"),
        ("articles",     "topic_id", "TEXT NOT NULL DEFAULT 'default'"),
        ("article_refs", "topic_id", "TEXT NOT NULL DEFAULT 'default'"),
    ]:
        try:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
            conn.commit()
        except sqlite3.OperationalError:
            pass

    # Indexes
    for sql in [
        "CREATE INDEX IF NOT EXISTS idx_topic_article ON articles(topic_id, article_num)",
        "CREATE INDEX IF NOT EXISTS idx_refs_topic    ON article_refs(topic_id, from_article)",
    ]:
        try:
            conn.execute(sql)
            conn.commit()
        except sqlite3.OperationalError:
            pass

    # FTS5 virtual table — topic_id UNINDEXED để filter, searchtext để tìm
    try:
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5(
                topic_id    UNINDEXED,
                article_num UNINDEXED,
                searchtext,
                tokenize='unicode61'
            )
        """)
        conn.commit()
    except sqlite3.OperationalError:
        pass

    return conn


# ── Language Detection ────────────────────────────────────────

def _detect_lang(text: str) -> str:
    if re.search(r'[가-힣]', text):
        return "korean"
    if re.search(
        r'[àáảãạăắặằẳẵâấậầẩẫèéẻẽẹêếệềểễìíỉĩịòóỏõọôốộồổỗơớợờởỡùúủũụưứựừửữỳýỷỹỵđ]',
        text,
    ):
        return "vietnamese"
    return "english"


# ── Korean Law Parser ─────────────────────────────────────────

def _parse_korean(text: str, source_file: str) -> list[dict]:
    """
    Parse Korean law documents.
    Supports modern (제N조) and classical Chinese (第N條) article formats,
    and sub-articles like 제14조의2.
    """
    # Matches: 제644조, 第1條, 제14조의2 — with or without (title)
    pattern = re.compile(
        r'(?:第|제)\s*(\d+)\s*(?:條|조)(?:의\s*\d+)?\s*(?:\(([^)]*)\))?\s*'
        r'(.*?)(?=(?:第|제)\s*\d+\s*(?:條|조)|$)',
        re.DOTALL,
    )

    articles = []
    for m in pattern.finditer(text):
        num     = m.group(1).strip()
        title   = (m.group(2) or "").strip()
        content = m.group(3).strip()

        if not content:
            continue

        # Cross-refs: both modern and classical forms
        refs = list(set(
            re.findall(r'(?:第|제)\s*(\d+)\s*(?:條|조)', content)
        ))
        refs = [r for r in refs if r != num]

        articles.append({
            "source_file": source_file,
            "lang":        "korean",
            "article_num": num,
            "title":       title,
            "content":     f"제{num}조({title})\n{content}" if title else f"제{num}조\n{content}",
            "refs":        refs,
        })

    return articles


# ── Vietnamese Law Parser ─────────────────────────────────────

def _parse_vietnamese(text: str, source_file: str) -> list[dict]:
    """
    Parse Vietnamese law: Điều N. content or Điều N: content
    Cross-refs: Điều N, khoản N Điều N
    """
    pattern = re.compile(
        r'Điều\s+(\d+)[.:]\s*(.*?)(?=Điều\s+\d+[.:]|$)',
        re.DOTALL,
    )

    articles = []
    for m in pattern.finditer(text):
        num     = m.group(1).strip()
        content = m.group(2).strip()

        if not content:
            continue

        # First line may be the title
        lines = content.split('\n', 1)
        title   = lines[0].strip() if len(lines) > 1 else ""
        body    = lines[1].strip() if len(lines) > 1 else content

        refs = list(set(re.findall(r'Điều\s+(\d+)', body)))
        refs = [r for r in refs if r != num]

        articles.append({
            "source_file": source_file,
            "lang":        "vietnamese",
            "article_num": num,
            "title":       title,
            "content":     f"Điều {num}. {title}\n{body}" if title else f"Điều {num}.\n{body}",
            "refs":        refs,
        })

    return articles


# ── HWP Extractor ────────────────────────────────────────────

def _extract_hwp(file_path: str) -> str:
    """
    Extract text from HWP file.
    Tries hwp5txt CLI first, falls back to olefile raw extraction.
    Install: pip install pyhwp olefile
    """
    # Method 1: hwp5txt CLI executable (pyhwp package)
    import subprocess, sys, shutil
    hwp5txt_cmd = shutil.which("hwp5txt") or shutil.which("hwp5txt.exe")
    if hwp5txt_cmd:
        try:
            result = subprocess.run(
                [hwp5txt_cmd, file_path],
                capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout
        except Exception:
            pass

    # Method 1b: hwp5txt via same Python's Scripts dir
    try:
        scripts_dir = Path(sys.executable).parent / "Scripts"
        for name in ("hwp5txt.exe", "hwp5txt"):
            candidate = scripts_dir / name
            if candidate.exists():
                result = subprocess.run(
                    [str(candidate), file_path],
                    capture_output=True, text=True, encoding="utf-8", timeout=60,
                )
                if result.returncode == 0 and result.stdout.strip():
                    return result.stdout
    except Exception:
        pass

    # Method 2: olefile raw binary extraction (fallback)
    try:
        import olefile
        with olefile.OleFileIO(file_path) as ole:
            if ole.exists("BodyText/Section0"):
                raw = ole.openstream("BodyText/Section0").read()
                # HWP stores text in UTF-16LE after control bytes
                text = raw.decode("utf-16-le", errors="ignore")
                # Strip non-printable characters
                text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', ' ', text)
                return text
    except Exception:
        pass

    raise ValueError(
        "Không thể đọc file HWP. Hãy cài: pip install pyhwp olefile\n"
        "Hoặc mở file bằng LibreOffice và lưu lại dưới dạng .txt"
    )


# ── Ingest ────────────────────────────────────────────────────

def ingest_legal_file(file_path: str, db_path: str, topic_id: str = "default") -> int:
    """
    Parse legal document và lưu vào SQLite gắn với topic_id.
    0 LLM calls. Returns số điều khoản đã lập chỉ mục.
    """
    path = Path(file_path)
    ext  = path.suffix.lower()

    if ext == ".pdf":
        from langchain_community.document_loaders import PyPDFLoader
        docs = PyPDFLoader(str(path)).load()
        text = "\n\n".join(d.page_content for d in docs)
    elif ext == ".txt":
        text = path.read_text(encoding="utf-8", errors="ignore")
    elif ext == ".docx":
        from langchain_community.document_loaders import Docx2txtLoader
        docs = Docx2txtLoader(str(path)).load()
        text = "\n\n".join(d.page_content for d in docs)
    elif ext == ".hwp":
        text = _extract_hwp(str(path))
    else:
        raise ValueError(f"Unsupported format: {ext}")

    lang     = _detect_lang(text)
    filename = path.name

    if lang == "korean":
        articles = _parse_korean(text, filename)
    else:
        articles = _parse_vietnamese(text, filename)

    if not articles:
        return 0

    conn = _get_conn(db_path)
    try:
        conn.execute(
            "DELETE FROM articles WHERE topic_id = ? AND source_file = ?",
            (topic_id, filename),
        )
        conn.execute(
            "DELETE FROM article_refs WHERE topic_id = ? AND source_file = ?",
            (topic_id, filename),
        )
        for a in articles:
            conn.execute(
                "INSERT INTO articles (topic_id, source_file, lang, article_num, title, content) "
                "VALUES (?,?,?,?,?,?)",
                (topic_id, a["source_file"], a["lang"], a["article_num"], a["title"], a["content"]),
            )
            for ref in a["refs"]:
                conn.execute(
                    "INSERT INTO article_refs (topic_id, from_article, to_article, source_file) "
                    "VALUES (?,?,?,?)",
                    (topic_id, a["article_num"], ref, filename),
                )
        conn.commit()

        # Build FTS index cho topic này
        conn.execute("DELETE FROM articles_fts WHERE topic_id = ?", (topic_id,))
        rows = conn.execute(
            "SELECT rowid AS rid, article_num, title, content FROM articles WHERE topic_id = ?",
            (topic_id,),
        ).fetchall()
        for r in rows:
            conn.execute(
                "INSERT INTO articles_fts(rowid, topic_id, article_num, searchtext) VALUES (?,?,?,?)",
                (r["rid"], topic_id, r["article_num"], f"{r['title'] or ''} {r['content']}"),
            )
        conn.commit()
    finally:
        conn.close()

    return len(articles)


# ── FTS Helpers ───────────────────────────────────────────────

# Stop words tiếng Việt — lọc ra trước khi tìm kiếm FTS để giảm nhiễu
_VIET_STOP_WORDS: set[str] = {
    "là", "và", "có", "của", "cho", "với", "từ", "khi", "nếu", "thì",
    "những", "các", "được", "không", "đã", "sẽ", "để", "này", "đó",
    "một", "hay", "hoặc", "cũng", "đều", "về", "theo", "tại", "trong",
    "ngoài", "như", "vì", "do", "mà", "bởi", "hơn", "nhưng", "dù",
    "vậy", "thế", "đây", "kia", "ai", "gì", "nào", "đâu", "tôi",
    "bạn", "ông", "bà", "họ", "ta", "mình", "người", "việc",
    # Từ xuất hiện trong mọi điều luật — không có giá trị phân biệt
    "dieu", "luat", "khoan", "diem", "tat", "lien", "chuyen", "den",
    "điều", "luật", "khoản", "điểm", "tất", "liên", "chuyện", "đến",
}

# Thuật ngữ pháp luật tiếng Việt — ưu tiên tìm trước stop words
_VIET_LEGAL_TERMS: list[str] = [
    # Thừa kế
    "thừa kế theo pháp luật", "thừa kế theo di chúc",
    "người quản lý di sản", "người lập di chúc", "người thừa kế",
    "hàng thừa kế", "thừa kế", "di sản", "di chúc", "di tặng",
    "từ chối nhận di sản", "từ chối thừa kế", "mở thừa kế",
    "chia thừa kế", "hủy di chúc", "thời hiệu",
    "quyền thừa kế", "phần di sản", "nghĩa vụ tài sản",
    # Chung
    "vay mượn tài sản", "vay mượn", "mượn tài sản", "cho vay",
    "hợp đồng vay", "hợp đồng mượn", "trả nợ",
    "bồi thường thiệt hại", "bồi thường", "hợp đồng",
    "vi phạm", "trách nhiệm liên đới", "trách nhiệm",
    "quyền sở hữu", "tài sản", "thừa nhận", "từ chối",
]

# Bảng ánh xạ Hangul ↔ Hanja cho các thuật ngữ pháp luật phổ biến
# Nhiều tài liệu pháp luật dùng Hanja cổ, FTS cần tìm cả hai dạng
_HANJA_MAP: dict[str, str] = {
    # 상속
    "유류분":   "遺留分",
    "소멸시효": "消滅時效",
    "상속":     "相續",
    "법정상속": "法定相續",
    "피상속인": "被相續人",
    "직계비속": "直系卑屬",
    "유언":     "遺言",
    "유증":     "遺贈",
    # 혼인·가족
    "혼인":     "婚姻",
    "이혼":     "離婚",
    "재산분할": "財産分割",
    "부양":     "扶養",
    "친권":     "親權",
    "후견":     "後見",
    "양육":     "養育",
    "인지":     "認知",
    "친생자":   "親生子",
    "근친혼":   "近親婚",
    "중혼":     "重婚",
    "위자료":   "慰藉料",
    "배우자":   "配偶者",
    "친족":     "親族",
    "혈족":     "血族",
    # 계약·채권
    "불법행위": "不法行爲",
    "손해배상": "損害賠償",
    "계약":     "契約",
    "채무":     "債務",
    "채권":     "債權",
    "물권":     "物權",
    "소유권":   "所有權",
    "취소":     "取消",
    "해제":     "解除",
    "이행":     "履行",
    "대리":     "代理",
    "보증":     "保證",
    "담보":     "擔保",
    "저당":     "抵當",
    "증여":     "贈與",
    "매매":     "賣買",
    "시효":     "時效",
    "청구권":   "請求權",
    "반환":     "返還",
    "손해":     "損害",
    "배상":     "賠償",
}


def _extract_keywords(question: str) -> str:
    """
    Trích từ khoá pháp luật từ câu hỏi theo thứ tự ưu tiên:
    1. Korean: thuật ngữ Hangul có trong _HANJA_MAP → expand cả Hangul + Hanja
    2. Vietnamese: cụm thuật ngữ pháp luật trong _VIET_LEGAL_TERMS
    3. Fallback: từ Unicode (loại stop words), lấy tối đa 8 từ
    """
    # Ưu tiên 1 (Korean): thuật ngữ Hangul/Hanja
    # Hangul dùng prefix (term*) để match compound words (손해배상 → 손해배상책임)
    # Hanja dùng exact phrase vì mỗi ký tự là 1 token riêng trong FTS unicode61
    legal_hits = [w for w in _HANJA_MAP if w in question]
    if legal_hits:
        # Ưu tiên thuật ngữ dài hơn (specificity cao hơn)
        legal_hits.sort(key=len, reverse=True)
        expanded: list[str] = []
        for w in legal_hits[:5]:
            expanded.append(f'{w}*')              # Hangul prefix matching
            expanded.append(f'"{_HANJA_MAP[w]}"') # Hanja exact
        return " OR ".join(expanded)

    # Ưu tiên 2 (Vietnamese): cụm thuật ngữ pháp luật nhiều từ
    viet_hits = [t for t in _VIET_LEGAL_TERMS if t in question.lower()]
    if viet_hits:
        # Ưu tiên cụm dài hơn trước, tối đa 4 cụm
        viet_hits.sort(key=len, reverse=True)
        return " OR ".join(f'"{t}"' for t in viet_hits[:4])

    # Ưu tiên 3 (fallback): từ Unicode, lọc stop words + số
    words = re.findall(r'\w+', question)
    words = [
        w for w in words
        if len(w) >= 3
        and not w.isdigit()
        and w.lower() not in _VIET_STOP_WORDS
    ]
    unique = list(dict.fromkeys(words))[:8]
    return " OR ".join(f'"{w}"' for w in unique)


def rebuild_fts(db_path: str, topic_id: str) -> int:
    """Xây lại FTS index cho một topic từ bảng articles. Returns số rows."""
    conn = _get_conn(db_path)
    # Xoá FTS rows cũ của topic này
    conn.execute(
        "DELETE FROM articles_fts WHERE topic_id = ?", (topic_id,)
    )
    rows = conn.execute(
        "SELECT rowid AS rid, topic_id, article_num, title, content "
        "FROM articles WHERE topic_id = ?",
        (topic_id,),
    ).fetchall()
    for r in rows:
        searchtext = f"{r['title'] or ''} {r['content']}"
        conn.execute(
            "INSERT INTO articles_fts(rowid, topic_id, article_num, searchtext) VALUES (?,?,?,?)",
            (r["rid"], r["topic_id"], r["article_num"], searchtext),
        )
    conn.commit()
    conn.close()
    return len(rows)


def _fts_search(
    conn, question: str, topic_id: str, limit: int
) -> list:
    """FTS5 keyword search trong topic. Returns sqlite3.Row list."""
    kw = _extract_keywords(question)
    if not kw:
        return []
    try:
        nums = conn.execute(
            "SELECT article_num FROM articles_fts "
            "WHERE articles_fts MATCH ? AND topic_id = ? "
            "ORDER BY rank LIMIT ?",
            (kw, topic_id, limit),
        ).fetchall()
        if not nums:
            return []
        found = [r["article_num"] for r in nums]
        placeholders = ",".join("?" * len(found))
        return conn.execute(
            f"SELECT article_num, content, summary FROM articles "
            f"WHERE topic_id = ? AND article_num IN ({placeholders}) "
            f"ORDER BY CAST(article_num AS INTEGER)",
            [topic_id, *found],
        ).fetchall()
    except sqlite3.OperationalError:
        return []


# ── Retrieval ─────────────────────────────────────────────────

def _extract_article_nums(text: str) -> list[str]:
    """Extract all article numbers mentioned in question."""
    korean = re.findall(r'제\s*(\d+)\s*조', text)
    viet   = re.findall(r'Điều\s+(\d+)', text)
    return list(set(korean + viet))


# ── Question Classifier ───────────────────────────────────────

# Các từ khóa chỉ câu hỏi phức tạp (cần suy luận, so sánh, áp dụng)
_COMPLEX_SIGNALS: dict[str, list[str]] = {
    "korean": [
        "관계", "차이", "비교", "만약", "경우", "결과", "어떻게", "적용",
        "해석", "왜", "근거", "이유", "분석", "효과", "책임", "의무",
        "권리", "손해", "배상", "계약", "위반", "해지", "취소",
    ],
    "vietnamese": [
        "quan hệ", "khác nhau", "so sánh", "nếu", "trường hợp", "kết quả",
        "áp dụng", "giải thích", "tại sao", "phân tích", "trách nhiệm",
        "nghĩa vụ", "quyền", "bồi thường", "hợp đồng", "vi phạm", "hủy",
    ],
    "english": [
        "relationship", "difference", "compare", "if", "case", "result",
        "apply", "interpret", "why", "analyze", "liability", "obligation",
        "right", "damage", "contract", "breach", "terminate", "cancel",
    ],
}

# Token budget
_SIMPLE_MAX_CHARS  = 3000   # ~750 tokens — dùng summary
_COMPLEX_MAX_CHARS = 9000   # ~2250 tokens — full text, nhiều điều hơn để suy luận đa bước
_SIMPLE_MAX_ARTS   = 8      # tối đa điều khoản khi dùng summary
_COMPLEX_MAX_ARTS  = 6      # tối đa điều khoản khi dùng full text (tăng từ 3)


def _classify_question(question: str, lang: str) -> str:
    """Phân loại câu hỏi: 'simple' (tra cứu) hoặc 'complex' (suy luận)."""
    signals = _COMPLEX_SIGNALS.get(lang, _COMPLEX_SIGNALS["english"])
    q = question.lower()
    if any(s in q for s in signals):
        return "complex"
    return "simple"


def _build_context(rows, use_summary: bool, max_chars: int) -> str:
    """Ghép context từ rows, ưu tiên summary nếu có. Thêm header rõ ràng cho mỗi điều."""
    parts, total = [], 0
    for r in rows:
        if use_summary and r["summary"]:
            chunk = f"[Điều/조 {r['article_num']} — tóm tắt]\n{r['summary']}"
        else:
            chunk = r["content"]
        if total + len(chunk) > max_chars:
            remaining = max_chars - total
            if remaining > 100:
                parts.append(chunk[:remaining] + "…")
            break
        parts.append(chunk)
        total += len(chunk)
    return "\n\n---\n\n".join(parts)


def retrieve_context(
    question: str, db_path: str, topic_id: str = "default", hop: int = 2
) -> tuple[str, str]:
    """
    Hybrid retrieval trong phạm vi topic_id.
    Returns (context_str, question_type).
    """
    lang  = _detect_lang(question)
    qtype = _classify_question(question, lang)

    conn     = _get_conn(db_path)
    seed     = _extract_article_nums(question)
    visited  = set(seed)
    to_visit = set(seed)

    for _ in range(hop):
        if not to_visit:
            break
        placeholders = ",".join("?" * len(to_visit))
        rows = conn.execute(
            f"SELECT to_article FROM article_refs "
            f"WHERE topic_id = ? AND from_article IN ({placeholders})",
            [topic_id, *to_visit],
        ).fetchall()
        next_hop = {r["to_article"] for r in rows} - visited
        visited.update(next_hop)
        to_visit = next_hop

    limit = _COMPLEX_MAX_ARTS if qtype == "complex" else _SIMPLE_MAX_ARTS

    if not visited:
        # Fallback: FTS keyword search thay vì lấy 5 điều đầu tiên
        rows = _fts_search(conn, question, topic_id, limit)
        if not rows:
            # FTS cũng trống (chưa build index) → báo không tìm thấy
            conn.close()
            return "", qtype
    else:
        placeholders = ",".join("?" * len(visited))
        rows = conn.execute(
            f"SELECT article_num, content, summary FROM articles "
            f"WHERE topic_id = ? AND article_num IN ({placeholders}) "
            f"ORDER BY CAST(article_num AS INTEGER) LIMIT {limit}",
            [topic_id, *visited],
        ).fetchall()

    conn.close()

    has_summaries = any(r["summary"] for r in rows)
    use_summary   = (qtype == "simple") and has_summaries
    max_chars     = _SIMPLE_MAX_CHARS if use_summary else _COMPLEX_MAX_CHARS

    context = _build_context(rows, use_summary, max_chars)
    return context, qtype


# ── Query (1 LLM call) ────────────────────────────────────────

_ANSWER_PROMPTS = {
    "korean": """당신은 한국 법률 문서 분석 전문가입니다. 아래 조문만을 근거로 답변하세요.

**답변 구조 (반드시 준수):**
1. **관련 조문 식별** — 질문과 직접 관련된 조문 번호를 먼저 나열
2. **조문별 분석** — 각 조문의 핵심 내용을 인용하며 설명 (예: "제620조 제1항에 따르면…")
3. **조문 간 연관성** — 여러 조문이 어떻게 연결되는지 설명
4. **결론** — 질문에 대한 명확한 답변

**규칙:**
- 제공된 조문 외 외부 지식 사용 금지
- 조문 번호와 항 번호를 반드시 명시
- 정보 부족 시: "제공된 조문에 해당 내용이 없습니다"

[참고 조문]
{context}

[질문]
{question}""",

    "vietnamese": """Bạn là chuyên gia phân tích văn bản pháp luật Việt Nam. Chỉ dùng các điều khoản được cung cấp bên dưới để trả lời.

**Cấu trúc trả lời (bắt buộc):**
1. **Điều khoản liên quan** — liệt kê số điều trực tiếp liên quan đến câu hỏi
2. **Phân tích từng điều** — trích dẫn và giải thích nội dung từng điều (VD: "Theo Điều 620 khoản 1…")
3. **Mối liên hệ giữa các điều** — giải thích các điều khoản bổ sung/giới hạn/liên quan nhau như thế nào
4. **Kết luận** — trả lời trực tiếp câu hỏi dựa trên phân tích trên

**Quy tắc:**
- Chỉ dùng thông tin trong điều khoản được cung cấp, không dùng kiến thức ngoài
- Luôn ghi rõ số điều và khoản (VD: Điều 620 khoản 2, Điều 644 khoản 1 điểm a)
- Nếu thiếu thông tin: "Điều khoản được cung cấp không đề cập vấn đề này"

[Điều khoản tham chiếu]
{context}

[Câu hỏi]
{question}""",

    "english": """You are a legal document analysis expert. Answer based ONLY on the articles provided below.

**Required answer structure:**
1. **Relevant articles** — list article numbers directly related to the question
2. **Article-by-article analysis** — cite and explain each relevant article (e.g., "Under Article 620(1)…")
3. **Logical connection between articles** — explain how the articles complement, limit, or relate to each other
4. **Conclusion** — direct answer to the question based on the above analysis

**Rules:**
- Use ONLY the provided articles. No outside knowledge.
- Always cite article and paragraph numbers (e.g., Article 620(2), Article 644(1)(a))
- If information is missing: "The provided articles do not contain this information."

[Reference Articles]
{context}

[Question]
{question}""",
}


def _rag_fallback(question: str, db_path: str, topic_id: str) -> str:
    """Multilingual embedding fallback when FTS returns nothing (cross-lingual queries)."""
    try:
        import rag_engine
        from pathlib import Path
        vector_dir = str(Path(db_path).parent.parent / "vector_db" / topic_id)
        vs = rag_engine.load_vectorstore(vector_dir)
        if vs is None:
            return ""
        docs = vs.similarity_search(question, k=5)
        if not docs:
            return ""
        parts = []
        for d in docs:
            art_num = d.metadata.get("article_num", "")
            header  = f"[Article {art_num}]" if art_num else ""
            parts.append(f"{header}\n{d.page_content}")
        return "\n\n".join(parts)
    except Exception:
        return ""


def _detect_context_lang(context: str) -> str:
    """Detect dominant language of retrieved context."""
    if re.search(r'[가-힣]', context):
        return "korean"
    if re.search(
        r'[àáảãạăắặằẳẵâấậầẩẫèéẻẽẹêếệềểễìíỉĩịòóỏõọôốộồổỗơớợờởỡùúủũụưứựừửữỳýỷỹỵđ]',
        context,
    ):
        return "vietnamese"
    return "english"


_LANG_MISMATCH_MSG: dict[str, dict[str, str]] = {
    # question_lang → context_lang → message
    "vietnamese": {
        "korean": (
            "⚠️ **Sai chủ đề!** Bạn đang hỏi bằng tiếng Việt nhưng topic hiện tại là **Luật Hàn Quốc** (한국 민법).\n\n"
            "Vui lòng chuyển sang topic **Luật Thừa Kế (Việt Nam)** ở thanh bên trái, rồi đặt câu hỏi lại."
        ),
    },
    "korean": {
        "vietnamese": (
            "⚠️ **잘못된 주제!** 한국어로 질문하셨지만 현재 주제는 **베트남 상속법**입니다.\n\n"
            "왼쪽 사이드바에서 **민법 (대한민국)** 주제로 전환한 후 다시 질문해 주세요."
        ),
    },
}


def answer_query(
    question: str, db_path: str, topic_id: str = "default"
) -> tuple[str, list[dict]]:
    """
    Hybrid RAG: simple → summary context, complex → full-text context.
    Returns (answer, citations).
    """
    import time
    from openai import OpenAI, RateLimitError

    lang             = _detect_lang(question)

    # Detect article-format mismatch only:
    # "Điều X" format in Korean topic, or "제X조" format in Vietnamese topic.
    # Cross-lingual semantic queries (e.g. Vietnamese asking about Korean law) are valid.
    viet_art_ref  = bool(re.search(r'\bĐiều\s+\d+', question, re.IGNORECASE))
    korean_art_ref = bool(re.search(r'제\s*\d+\s*조', question))
    topic_is_korean = "korean" in topic_id
    topic_is_viet   = "viet" in topic_id

    if viet_art_ref and topic_is_korean:
        return _LANG_MISMATCH_MSG["vietnamese"]["korean"], []
    if korean_art_ref and topic_is_viet:
        return _LANG_MISMATCH_MSG["korean"]["vietnamese"], []

    context, qtype   = retrieve_context(question, db_path, topic_id)
    crosslingual     = False

    if not context.strip():
        # FTS failed — try multilingual embedding fallback for cross-lingual queries
        context = _rag_fallback(question, db_path, topic_id)
        if context.strip():
            crosslingual = True
        else:
            fallback = {
                "korean":     "관련 법률 조문을 찾을 수 없습니다. 해당 주제의 문서에서 관련 내용을 찾지 못했습니다.",
                "vietnamese": "Không tìm thấy điều khoản liên quan trong tài liệu của chủ đề này.",
                "english":    "No relevant legal articles found in this topic.",
            }
            return fallback.get(lang, fallback["english"]), []

    # Choose prompt: cross-lingual gets special instruction to answer in question's language
    if crosslingual:
        ctx_lang    = _detect_context_lang(context)
        lang_names  = {"korean": "Korean (한국어)", "vietnamese": "Vietnamese (tiếng Việt)", "english": "English"}
        answer_in   = lang_names.get(lang, lang)
        source_lang = lang_names.get(ctx_lang, ctx_lang)
        prompt_template = (
            f"You are a legal expert. The documents below are in {source_lang}. "
            f"Answer the question in {answer_in} based ONLY on the provided articles. "
            f"Cite article numbers. If information is missing say so.\n\n"
            f"[Legal Articles]\n{{context}}\n\n[Question]\n{{question}}"
        )
    else:
        prompt_template = _ANSWER_PROMPTS.get(lang, _ANSWER_PROMPTS["english"])
    prompt = prompt_template.format(context=context, question=question)

    # Determine provider
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "groq":
        client = OpenAI(
            api_key=os.getenv("GROQ_API_KEY", ""),
            base_url="https://api.groq.com/openai/v1",
        )
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    elif provider == "gemini":
        client = OpenAI(
            api_key=os.getenv("GEMINI_API_KEY", ""),
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        )
        model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    else:
        raise ValueError(f"Unsupported provider for legal_db_engine: {provider}")

    # Retry với exponential backoff khi gặp rate limit theo phút
    rate_limit_msgs = {
        "korean":     "⚠️ API đang bận (giới hạn token/ngày đã hết). Vui lòng thử lại vào ngày mai hoặc đổi API key.",
        "vietnamese": "⚠️ API đang bận (giới hạn token/ngày đã hết). Vui lòng thử lại vào ngày mai hoặc đổi API key.",
        "english":    "⚠️ API rate limit reached (daily token quota exhausted). Please try again tomorrow or switch API key.",
    }

    for attempt in range(4):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=1024,  # giảm từ 2048 để tiết kiệm token
            )
            answer = resp.choices[0].message.content.strip()
            break
        except RateLimitError as e:
            err_str = str(e)
            # Nếu hết quota ngày (TPD) → không retry được
            if "tokens per day" in err_str or "TPD" in err_str:
                return rate_limit_msgs.get(lang, rate_limit_msgs["english"]), []
            # Nếu hết quota phút (TPM/RPM) → chờ rồi retry
            if attempt < 3:
                wait = 20 * (2 ** attempt)
                time.sleep(wait)
            else:
                return rate_limit_msgs.get(lang, rate_limit_msgs["english"]), []

    # Find which articles were used
    used_nums = _extract_article_nums(context)
    citations = [{"engine": "legal_db", "articles": used_nums, "lang": lang, "qtype": qtype}]

    return answer, citations


# ── Batch Summarization (chạy 1 lần offline) ─────────────────

_SUMMARIZE_PROMPT = {
    "korean": (
        "아래 법률 조문 목록에서 각 조문을 1문장으로 요약하세요.\n"
        "형식: 제N조: <요약>\n"
        "조문 내용만 사용하고, 외부 지식 사용 금지.\n\n{batch}"
    ),
    "vietnamese": (
        "Tóm tắt mỗi điều khoản pháp luật dưới đây thành 1 câu.\n"
        "Định dạng: Điều N: <tóm tắt>\n"
        "Chỉ dùng nội dung điều khoản, không dùng kiến thức bên ngoài.\n\n{batch}"
    ),
    "english": (
        "Summarize each legal article below in 1 sentence.\n"
        "Format: Article N: <summary>\n"
        "Use only the article content, no outside knowledge.\n\n{batch}"
    ),
}


def count_unsummarized(db_path: str, topic_id: str = "default") -> int:
    """Số điều khoản trong topic chưa có summary."""
    if not Path(db_path).exists():
        return 0
    conn  = _get_conn(db_path)
    count = conn.execute(
        "SELECT COUNT(*) FROM articles WHERE topic_id = ? AND (summary IS NULL OR summary = '')",
        (topic_id,),
    ).fetchone()[0]
    conn.close()
    return count


def summarize_articles_batch(
    db_path: str,
    topic_id: str = "default",
    batch_size: int = 15,
    progress_callback=None,
) -> tuple[int, int]:
    """
    Pre-compute 1-sentence summary cho mỗi điều khoản chưa có summary.
    Gom thành batch (mặc định 15 điều/lần gọi LLM) để tiết kiệm API calls.

    progress_callback(done, total): optional callback để update progress bar.
    Returns (số điều đã summarize, tổng LLM calls dùng).
    """
    import time
    from openai import OpenAI, RateLimitError

    conn = _get_conn(db_path)
    rows = conn.execute(
        "SELECT id, article_num, lang, content FROM articles "
        "WHERE topic_id = ? AND (summary IS NULL OR summary = '') "
        "ORDER BY CAST(article_num AS INTEGER)",
        (topic_id,),
    ).fetchall()

    if not rows:
        conn.close()
        return 0, 0

    # Setup LLM client
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    if provider == "groq":
        client = OpenAI(
            api_key=os.getenv("GROQ_API_KEY", ""),
            base_url="https://api.groq.com/openai/v1",
        )
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    elif provider == "gemini":
        client = OpenAI(
            api_key=os.getenv("GEMINI_API_KEY", ""),
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
        )
        model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
    else:
        conn.close()
        raise ValueError(f"Unsupported provider: {provider}")

    total      = len(rows)
    done       = 0
    llm_calls  = 0

    for i in range(0, total, batch_size):
        batch = rows[i : i + batch_size]
        lang  = batch[0]["lang"]

        # Xây batch text
        batch_text = "\n\n".join(
            f"제{r['article_num']}조:\n{r['content'][:600]}" for r in batch
        )
        prompt = _SUMMARIZE_PROMPT.get(lang, _SUMMARIZE_PROMPT["english"]).format(
            batch=batch_text
        )

        # Gọi LLM với retry
        for attempt in range(4):
            try:
                resp = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0,
                    max_tokens=512,
                )
                raw = resp.choices[0].message.content.strip()
                llm_calls += 1
                break
            except RateLimitError as e:
                if "tokens per day" in str(e) or "TPD" in str(e):
                    conn.close()
                    raise
                if attempt < 3:
                    time.sleep(20 * (2 ** attempt))
                else:
                    conn.close()
                    raise

        # Parse kết quả: "제N조: <summary>" hoặc "Article N: <summary>"
        summary_map: dict[str, str] = {}
        for line in raw.splitlines():
            m = re.match(r'(?:제\s*(\d+)\s*조|Article\s+(\d+)|Điều\s+(\d+))\s*:\s*(.+)', line.strip())
            if m:
                num     = m.group(1) or m.group(2) or m.group(3)
                summary = m.group(4).strip()
                summary_map[num] = summary

        # Lưu vào DB
        for r in batch:
            summary = summary_map.get(str(r["article_num"]), "")
            if summary:
                conn.execute(
                    "UPDATE articles SET summary = ? WHERE id = ?",
                    (summary, r["id"]),
                )
        conn.commit()

        done += len(batch)
        if progress_callback:
            progress_callback(done, total)

        # Tránh rate limit giữa các batch (Groq: 30 req/min)
        if i + batch_size < total:
            time.sleep(2)

    conn.close()
    return done, llm_calls


# ── Utilities ─────────────────────────────────────────────────

def has_documents(db_path: str, topic_id: str = "default") -> bool:
    if not Path(db_path).exists():
        return False
    conn  = _get_conn(db_path)
    count = conn.execute(
        "SELECT COUNT(*) FROM articles WHERE topic_id = ?", (topic_id,)
    ).fetchone()[0]
    conn.close()
    return count > 0


def list_articles(db_path: str, topic_id: str = "default") -> list[dict]:
    if not Path(db_path).exists():
        return []
    conn = _get_conn(db_path)
    rows = conn.execute(
        "SELECT article_num, title, source_file FROM articles "
        "WHERE topic_id = ? ORDER BY CAST(article_num AS INTEGER)",
        (topic_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_file(filename: str, db_path: str, topic_id: str = "default") -> None:
    conn = _get_conn(db_path)
    # Lấy rowids trước khi xoá để sync FTS
    rowids = [
        r["id"] for r in conn.execute(
            "SELECT id FROM articles WHERE topic_id = ? AND source_file = ?",
            (topic_id, filename),
        ).fetchall()
    ]
    conn.execute(
        "DELETE FROM articles WHERE topic_id = ? AND source_file = ?", (topic_id, filename)
    )
    conn.execute(
        "DELETE FROM article_refs WHERE topic_id = ? AND source_file = ?", (topic_id, filename)
    )
    if rowids:
        placeholders = ",".join("?" * len(rowids))
        conn.execute(f"DELETE FROM articles_fts WHERE rowid IN ({placeholders})", rowids)
    conn.commit()
    conn.close()
