import sys
try:
    __import__('pysqlite3')
    sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
except ImportError:
    pass

from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# ── Paths ─────────────────────────────────────────────────────
BASE_DIR         = Path(__file__).resolve().parent.parent
STORAGE_PATH     = BASE_DIR / "data" / "storage"
VECTOR_DB_PATH   = str(BASE_DIR / "vector_db" / "studysphere_db")
SQLITE_DB_PATH   = str(BASE_DIR / "studysphere.db")
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR / "src" / ".env", override=False)

st.set_page_config(
    page_title="Study Sphere",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

import json

import database
import legal_db_engine
import rag_engine
from get_yt_video import get_yt_video_link

STORAGE_PATH.mkdir(parents=True, exist_ok=True)
database.init_db(SQLITE_DB_PATH)

# ── Topics config ─────────────────────────────────────────────
_TOPICS_FILE = BASE_DIR / "data" / "topics.json"
TOPICS: list[dict] = json.loads(_TOPICS_FILE.read_text(encoding="utf-8")) if _TOPICS_FILE.exists() else []
LEGAL_DB_PATH = str(BASE_DIR / "data" / "legal.db")

# ══════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════
st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

*, html, body, [class*="css"] { font-family: 'Inter', sans-serif; box-sizing: border-box; }

/* ── Background ── */
.stApp { background: #F9F8F6 !important; }

/* ══ SIDEBAR ══ */
section[data-testid="stSidebar"] {
    background: #C9B59C !important;
    border-right: none !important;
}
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    font-size: 0.6rem !important; font-weight: 700 !important;
    color: #5C4030 !important; text-transform: uppercase;
    letter-spacing: 0.1em; margin-bottom: 4px !important;
}
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] .stCaption { font-size: 0.73rem !important; color: #7A6654 !important; }
section[data-testid="stSidebar"] hr { border-color: #B8A48C !important; margin: 0.6rem 0 !important; }

/* ── Primary buttons ── */
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: #3D2610 !important;
    color: #F9F5EE !important; border: none !important;
    border-radius: 8px !important; font-size: 0.82rem !important;
    font-weight: 600 !important; width: 100% !important;
    padding: 0.45rem 1rem !important;
    display: inline-flex !important; align-items: center !important;
    justify-content: center !important; gap: 6px !important;
    box-shadow: 0 2px 6px rgba(61,38,16,0.3) !important;
    transition: opacity 0.15s !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover { opacity: 0.85 !important; }

/* ── Secondary buttons ── */
section[data-testid="stSidebar"] .stButton > button:not([kind="primary"]) {
    background: rgba(253,249,245,0.55) !important;
    border: 1px solid #B8A48C !important;
    border-radius: 7px !important; color: #3D2610 !important;
    font-size: 0.74rem !important; font-weight: 400 !important;
    text-align: left !important; padding: 0.32rem 0.55rem !important;
    display: inline-flex !important; align-items: center !important;
    gap: 5px !important; transition: all 0.13s !important; width: auto !important;
}
section[data-testid="stSidebar"] .stButton > button:not([kind="primary"]):hover {
    background: #EDE8E0 !important; border-color: #8B6244 !important;
    color: #2C1A0A !important;
}

/* ── File uploader ── */
section[data-testid="stSidebar"] .stFileUploader {
    background: rgba(253,249,245,0.5) !important; border: 1px dashed #B8A48C !important;
    border-radius: 8px !important;
}
section[data-testid="stSidebar"] .stFileUploader:hover { border-color: #8B5A2B !important; }

/* ── Align columns ── */
section[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > [data-testid="column"] {
    display: flex !important; align-items: center !important;
}

/* ── File item card ── */
.file-item {
    display: flex; align-items: center; gap: 7px;
    background: rgba(253,249,245,0.7); border: 1px solid #D4C9BC;
    border-radius: 8px; padding: 6px 9px; margin-bottom: 4px;
    transition: border-color 0.13s;
}
.file-item:hover { border-color: #8B6244; }
.file-item .fi-icon { font-size: 0.78rem; flex-shrink: 0; line-height: 1; }
.file-item .fi-name {
    flex: 1; font-size: 0.72rem; color: #3D2610;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.file-item .fi-time { font-size: 0.6rem; color: #9B8573; flex-shrink: 0; }

/* ══ MAIN CONTAINER ══ */
.main .block-container {
    padding-top: 1.5rem !important; padding-bottom: 7rem !important;
    max-width: 840px !important; background: #ffffff !important;
    border-radius: 16px !important; border: 1px solid #E8E0D5 !important;
    box-shadow: 0 4px 24px rgba(139,90,43,0.07) !important;
    padding-left: 2.5rem !important; padding-right: 2.5rem !important;
}

/* ── App header ── */
.ss-header {
    display: flex; align-items: center; gap: 12px;
    padding-bottom: 1rem; margin-bottom: 1.2rem;
    border-bottom: 1px solid #EDE8E0;
}
.ss-logo {
    width: 34px; height: 34px;
    background: linear-gradient(135deg, #8B5A2B, #3D2610);
    border-radius: 10px; display: inline-flex;
    align-items: center; justify-content: center;
    font-size: 0.7rem; font-weight: 700; color: #F9F5EE;
    flex-shrink: 0; box-shadow: 0 2px 8px rgba(61,38,16,0.2);
}
.ss-header h1 { font-size: 0.95rem; font-weight: 700; color: #2C1A0A; margin: 0; }
.ss-header .ss-meta { margin-left: auto; font-size: 0.7rem; color: #9B8573; }

/* ══ CHAT BUBBLES ══ */
.stChatMessage {
    border: none !important; margin-bottom: 10px !important;
    background: transparent !important; padding: 0 !important;
}
.stChatMessage:has([data-testid="stChatMessageAvatarAssistant"]) {
    background: #FDFAF7 !important; border: 1px solid #E8E0D5 !important;
    padding: 0.75rem 1rem !important;
    border-radius: 4px 14px 14px 14px !important; max-width: 90% !important;
}
.stChatMessage:has([data-testid="stChatMessageAvatarUser"]) {
    background: #3D2610 !important;
    border: none !important; padding: 0.75rem 1rem !important;
    border-radius: 14px 4px 14px 14px !important; max-width: 80% !important;
    margin-left: auto !important; box-shadow: 0 2px 10px rgba(61,38,16,0.2) !important;
}
.stChatMessage:has([data-testid="stChatMessageAvatarUser"]) p,
.stChatMessage:has([data-testid="stChatMessageAvatarUser"]) span { color: #F9F5EE !important; }

/* ── Fix emoji+text alignment ── */
.stButton button {
    display: inline-flex !important; align-items: center !important;
    justify-content: center !important; gap: 5px !important;
}
.stTabs [data-baseweb="tab"] {
    display: inline-flex !important; align-items: center !important; gap: 4px !important;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    gap: 2px !important; border-bottom: 2px solid #EDE8E0 !important;
    background: #FAF8F5 !important; border-radius: 8px 8px 0 0 !important;
    padding: 4px 6px 0 !important;
}
.stTabs [data-baseweb="tab"] {
    font-size: 0.73rem !important; font-weight: 500 !important;
    color: #9B8573 !important; padding: 5px 12px !important;
    border-radius: 6px 6px 0 0 !important; background: transparent !important;
}
.stTabs [aria-selected="true"] {
    color: #3D2610 !important; background: #fff !important;
    border-bottom: 2px solid #8B5A2B !important; font-weight: 600 !important;
}

/* ── Citation card ── */
.citation-card {
    border-left: 3px solid #B87333; background: #FDF4E8;
    border-radius: 0 8px 8px 0; padding: 8px 12px; margin: 6px 0;
    font-size: 0.76rem; color: #4A3020; line-height: 1.55;
}
.citation-card strong { color: #8B5A2B; font-weight: 600; }
.citation-score {
    display: inline-block; background: #E8D5B7; color: #6B4226;
    font-size: 0.65rem; font-weight: 600; padding: 1px 7px;
    border-radius: 99px; margin-left: 6px; vertical-align: middle;
}

/* ── Welcome card ── */
.welcome-card {
    border: 1px solid #D4C9BC; border-radius: 16px;
    padding: 2.5rem 2rem; text-align: center;
    margin: 2.5rem auto; max-width: 440px;
    background: #FAF8F5; box-shadow: 0 2px 12px rgba(139,90,43,0.06);
}
.welcome-card .wc-logo {
    width: 46px; height: 46px;
    background: linear-gradient(135deg, #8B5A2B, #3D2610);
    border-radius: 14px; display: inline-flex;
    align-items: center; justify-content: center;
    font-size: 0.85rem; font-weight: 700; color: #F9F5EE;
    margin-bottom: 1rem; box-shadow: 0 4px 12px rgba(139,90,43,0.18);
}
.welcome-card h3 { font-size: 1rem; font-weight: 700; color: #2C1A0A; margin-bottom: 0.4rem; }
.welcome-card p  { color: #7A6654; font-size: 0.82rem; line-height: 1.75; margin: 0; }
.welcome-card .wc-tag {
    display: inline-block; margin-top: 1rem;
    background: #FDF0E0; color: #8B5A2B;
    font-size: 0.68rem; font-weight: 500;
    padding: 3px 12px; border-radius: 99px; border: 1px solid #D4B896;
}

/* ── New-chat hint ── */
.new-chat-hint {
    text-align: center; padding: 3rem 0;
}
.new-chat-hint .nch-icon { font-size: 2rem; margin-bottom: 0.75rem; }
.new-chat-hint p { font-size: 0.95rem; font-weight: 600; color: #5C4030; margin: 0 0 0.3rem; }
.new-chat-hint small { font-size: 0.78rem; color: #9B8573; }

/* ── Chat input ── */
.stChatInputContainer {
    border-top: 1px solid #EDE8E0 !important;
    padding-top: 0.75rem !important; background: #fff !important;
}
.stChatInput textarea {
    font-size: 0.84rem !important; border-radius: 10px !important;
    border: 1px solid #D4C9BC !important; background: #FAF8F5 !important;
}
.stChatInput textarea:focus {
    border-color: #8B5A2B !important; background: #fff !important;
    box-shadow: 0 0 0 3px rgba(139,90,43,0.12) !important; outline: none !important;
}

/* ── Alert ── */
.stAlert { border-radius: 10px !important; font-size: 0.8rem !important; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════
if "current_conv_id" not in st.session_state:
    _convs = database.list_conversations(SQLITE_DB_PATH)
    st.session_state.current_conv_id = _convs[0]["id"] if _convs else None

if "vectorstore" not in st.session_state:
    st.session_state.vectorstore = rag_engine.load_vectorstore(VECTOR_DB_PATH)

if "engine_mode" not in st.session_state:
    st.session_state.engine_mode = "Traditional RAG"

if "selected_topic_id" not in st.session_state:
    st.session_state.selected_topic_id = TOPICS[0]["id"] if TOPICS else "default"


# ══════════════════════════════════════════════════════════════
# PRE-LOAD DATA
# ══════════════════════════════════════════════════════════════
file_records = database.list_files(SQLITE_DB_PATH)
convs        = database.list_conversations(SQLITE_DB_PATH)

conv_ids_set = {c["id"] for c in convs}
if st.session_state.current_conv_id is not None and st.session_state.current_conv_id not in conv_ids_set:
    st.session_state.current_conv_id = convs[0]["id"] if convs else None

conv_id          = st.session_state.current_conv_id
vectorstore      = st.session_state.vectorstore
engine_mode      = st.session_state.engine_mode
selected_topic   = next((t for t in TOPICS if t["id"] == st.session_state.selected_topic_id), TOPICS[0] if TOPICS else {})
selected_topic_id = selected_topic.get("id", "default")

if engine_mode == "Legal DB":
    has_docs = legal_db_engine.has_documents(LEGAL_DB_PATH, selected_topic_id)
else:
    has_docs = bool(file_records) and vectorstore is not None


# ══════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style="display:flex;align-items:center;gap:10px;padding:4px 0 14px">
      <div style="width:30px;height:30px;
        background:linear-gradient(135deg,#8B5A2B,#3D2610);
        border-radius:8px;display:flex;align-items:center;justify-content:center;
        font-size:0.68rem;font-weight:700;color:#F9F5EE;flex-shrink:0">SS</div>
      <div>
        <div style="font-size:0.88rem;font-weight:700;color:#2C1A0A;line-height:1.1">Study Sphere</div>
        <div style="font-size:0.62rem;color:#7A6654">Smart RAG · Reranker · Groq</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("✨ Cuộc hội thoại mới", type="primary", use_container_width=True):
        st.session_state.current_conv_id = None
        st.rerun()

    # ── Engine toggle ─────────────────────────────────────────
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    _modes = ["Traditional RAG", "Legal DB"]
    _cur   = st.session_state.engine_mode if st.session_state.engine_mode in _modes else "Traditional RAG"
    selected_engine = st.radio(
        "Chế độ RAG",
        _modes,
        index=_modes.index(_cur),
        help=(
            "Traditional RAG: nhanh, tài liệu tổng quát (PDF/TXT/DOCX).\n"
            "Legal DB: tra cứu điều khoản pháp luật HWP/PDF (0 LLM khi ingest)."
        ),
    )
    if selected_engine != st.session_state.engine_mode:
        st.session_state.engine_mode = selected_engine
        st.rerun()

    # ── Conversation list ─────────────────────────────────────
    if convs:
        st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
        st.subheader("Lịch sử hội thoại")
        st.markdown("<div style='height:2px'></div>", unsafe_allow_html=True)

        for conv in convs:
            is_active = conv["id"] == conv_id
            col_c, col_d = st.columns([9, 1])
            with col_c:
                t = conv["title"]
                label = ("▶ " if is_active else "") + (t[:26] + "…" if len(t) > 26 else t)
                if st.button(label, key=f"conv_{conv['id']}", use_container_width=True):
                    if not is_active:
                        st.session_state.current_conv_id = conv["id"]
                        st.rerun()
            with col_d:
                if st.button("✕", key=f"dc_{conv['id']}", help="Xóa hội thoại"):
                    database.delete_conversation(SQLITE_DB_PATH, conv["id"])
                    if is_active:
                        remaining = [c for c in convs if c["id"] != conv["id"]]
                        st.session_state.current_conv_id = remaining[0]["id"] if remaining else None
                    st.rerun()

    st.divider()

    # ── Legal DB: Topic picker ────────────────────────────────
    if engine_mode == "Legal DB" and TOPICS:
        st.subheader("📚 Chủ đề pháp luật")
        available = [t for t in TOPICS if t.get("source_files")]
        unavailable = [t for t in TOPICS if not t.get("source_files")]

        topic_options = {t["id"]: t["name"] for t in available}
        if unavailable:
            topic_options["__divider__"] = "─── Chưa cấu hình ───"
            for t in unavailable:
                topic_options[t["id"]] = f"  {t['name']}"

        def _topic_label(tid):
            return topic_options.get(tid, tid)

        valid_ids = [t["id"] for t in TOPICS]
        cur_idx   = valid_ids.index(selected_topic_id) if selected_topic_id in valid_ids else 0

        chosen_id = st.radio(
            "Chọn chủ đề",
            options=valid_ids,
            format_func=_topic_label,
            index=cur_idx,
            label_visibility="collapsed",
        )
        if chosen_id != st.session_state.selected_topic_id:
            st.session_state.selected_topic_id = chosen_id
            st.rerun()

        chosen_topic = next((t for t in TOPICS if t["id"] == chosen_id), {})
        if chosen_topic.get("description"):
            st.caption(chosen_topic["description"])

        n_arts = len(legal_db_engine.list_articles(LEGAL_DB_PATH, chosen_id))
        if n_arts:
            st.caption(f"📋 {n_arts:,} điều khoản đã lập chỉ mục")
        else:
            st.warning("Chủ đề này chưa có dữ liệu.\nChạy: `python scripts/import_topic.py --topic " + chosen_id + " --file <file>`")

        st.divider()

    # ── Upload (chỉ hiện với Traditional RAG và LightRAG) ────
    if engine_mode != "Legal DB":
        st.subheader("📁 Thêm tài liệu")
        uploaded_files = st.file_uploader(
            "Chọn file PDF / TXT / DOCX / HWP",
            type=["pdf", "txt", "docx", "hwp"],
            accept_multiple_files=True,
            label_visibility="collapsed",
        )
        if st.button("🚀 Upload & Embed", type="primary", use_container_width=True):
            if not uploaded_files:
                st.warning("Hãy chọn ít nhất 1 file.")
            else:
                progress = st.progress(0, text="Đang xử lý tài liệu...")
                total  = len(uploaded_files)
                errors: list[str] = []

                for idx, uf in enumerate(uploaded_files, start=1):
                    save_path = STORAGE_PATH / uf.name
                    try:
                        with open(save_path, "wb") as f:
                            f.write(uf.getbuffer())
                        progress.progress(
                            int(idx / total * 40),
                            text=f"Đã lưu {uf.name}, đang embed...",
                        )
                        source_id   = database.add_file(SQLITE_DB_PATH, uf.name, str(save_path))
                        chunk_count = rag_engine.ingest_file(str(save_path), source_id, VECTOR_DB_PATH)
                        progress.progress(
                            int(idx / total * 100),
                            text=f"✅ {uf.name} — {chunk_count} chunks",
                        )
                    except Exception as e:
                        errors.append(f"{uf.name}: {e}")

                progress.empty()
                st.session_state.vectorstore = rag_engine.load_vectorstore(VECTOR_DB_PATH)
                if errors:
                    st.error("Lỗi:\n" + "\n".join(errors))
                else:
                    st.success(f"Đã embed {total} file thành công!")
                    st.rerun()

    st.divider()

    # ── File list ─────────────────────────────────────────────
    st.subheader("📂 Tài liệu")
    if not file_records:
        st.caption("Chưa có tài liệu nào.")
    else:
        for rec in file_records:
            col_f, col_d = st.columns([7, 1])
            with col_f:
                st.markdown(
                    f"<div class='file-item'>"
                    f"<span class='fi-icon'>📄</span>"
                    f"<span class='fi-name' title='{rec['filename']}'>{rec['filename']}</span>"
                    f"<span class='fi-time'>{rec['upload_time'][5:]}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
            with col_d:
                if st.button("🗑", key=f"del_{rec['id']}", help=f"Xóa {rec['filename']}"):
                    with st.spinner("Đang xóa tài liệu..."):
                        if engine_mode == "Legal DB":
                            legal_db_engine.delete_file(rec["filename"], LEGAL_DB_PATH)
                            database.remove_file(SQLITE_DB_PATH, rec["id"])
                            ok, msg = True, rec["filename"]
                        else:
                            ok, msg = rag_engine.delete_file_complete(
                                rec["id"], SQLITE_DB_PATH, vectorstore
                            )
                    if ok:
                        if engine_mode == "Traditional RAG":
                            st.session_state.vectorstore = rag_engine.load_vectorstore(VECTOR_DB_PATH)
                        st.success(f"Đã xóa: {msg}")
                        st.rerun()
                    else:
                        st.error(msg)

    # ── Legal DB: Tạo tóm tắt (Hybrid) ───────────────────────
    if engine_mode == "Legal DB" and legal_db_engine.has_documents(LEGAL_DB_PATH, selected_topic_id):
        unsummarized = legal_db_engine.count_unsummarized(LEGAL_DB_PATH, selected_topic_id)
        if unsummarized > 0:
            st.markdown("---")
            st.caption(f"📝 **{unsummarized}** điều khoản chưa có tóm tắt")
            if st.button("⚡ Tạo tóm tắt (Hybrid)", use_container_width=True,
                         help="Pre-compute 1-câu summary cho mỗi điều khoản. Chạy 1 lần, tiết kiệm token khi query."):
                prog  = st.progress(0, text="Đang tạo tóm tắt...")
                status = st.empty()

                def _cb(done, total):
                    pct = int(done / total * 100)
                    prog.progress(pct, text=f"Đang tóm tắt {done}/{total} điều khoản...")

                try:
                    done, calls = legal_db_engine.summarize_articles_batch(
                        LEGAL_DB_PATH, topic_id=selected_topic_id,
                        batch_size=15, progress_callback=_cb,
                    )
                    prog.empty()
                    status.success(f"✅ Tóm tắt xong {done} điều khoản ({calls} lần gọi LLM)")
                except Exception as e:
                    prog.empty()
                    status.error(f"Lỗi: {e}")
        else:
            st.caption("✅ Tất cả điều khoản đã có tóm tắt (Hybrid sẵn sàng)")


# ══════════════════════════════════════════════════════════════
# MAIN AREA
# ══════════════════════════════════════════════════════════════
conv_title = "Cuộc hội thoại mới"
for c in convs:
    if c["id"] == conv_id:
        conv_title = c["title"]
        break

st.markdown(
    f"""
    <div class="ss-header">
        <div class="ss-logo">SS</div>
        <h1>{conv_title}</h1>
        <span class="ss-meta">{len(file_records)} tài liệu · Smart RAG · Groq</span>
    </div>
    """,
    unsafe_allow_html=True,
)

messages = database.get_conversation_messages(SQLITE_DB_PATH, conv_id) if conv_id else []

if not messages:
    if not has_docs:
        st.markdown(
            """
            <div class="welcome-card">
                <div class="wc-logo">SS</div>
                <h3>Chào mừng đến Study Sphere 👋</h3>
                <p>Upload file PDF / TXT ở sidebar trái,<br>
                   nhấn <strong>Upload &amp; Embed</strong>,<br>
                   rồi bắt đầu đặt câu hỏi bên dưới.</p>
                <span class="wc-tag">Smart RAG · Reranker · Groq · Đa ngôn ngữ</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="new-chat-hint">
                <div class="nch-icon">✨</div>
                <p>Cuộc hội thoại mới đã sẵn sàng</p>
                <small>Hãy đặt câu hỏi về tài liệu của bạn bên dưới</small>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ── Render one response (tabs) ────────────────────────────────
def render_response(ans: str, cits: list, vids: list) -> None:
    t1, t2, t3 = st.tabs(["💡 Trả lời", "📄 Nguồn", "🎥 Video"])
    with t1:
        st.markdown(ans)
    with t2:
        if cits:
            for i, c in enumerate(cits, start=1):
                score_pct = f"{c['score'] * 100:.0f}%" if isinstance(c.get("score"), float) else ""
                score_html = f"<span class='citation-score'>{score_pct}</span>" if score_pct else ""
                st.markdown(
                    f"<div class='citation-card'>"
                    f"<strong>[Nguồn {i}]</strong>{score_html} "
                    f"<strong>{c.get('filename','')}</strong> · Trang {c.get('page','N/A')}<br>"
                    f"<span style='color:#6B4A2E'>{c.get('snippet','')}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("Không có nguồn trích dẫn.")
    with t3:
        if vids:
            for title, link in vids:
                c1, c2 = st.columns([1, 2])
                c1.video(link)
                c2.markdown(f"**{title}**")
        else:
            st.info("Không tìm thấy video liên quan.")


# ── Render all messages ───────────────────────────────────────
for msg in messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "assistant":
            render_response(msg["content"], msg["citations"], msg["videos"])
        else:
            st.markdown(msg["content"])


# ── Chat input ────────────────────────────────────────────────
user_input = st.chat_input("Hỏi về tài liệu của bạn... (Việt / English / 한국어)")

if user_input:
    if not has_docs:
        st.warning("⚠️ Hãy upload ít nhất 1 tài liệu trước khi đặt câu hỏi.")
    else:
        if not conv_id:
            title  = (user_input[:40] + "…") if len(user_input) > 40 else user_input
            new_id = database.create_conversation(SQLITE_DB_PATH, title)
            st.session_state.current_conv_id = new_id
            conv_id = new_id
        elif not messages:
            title = (user_input[:40] + "…") if len(user_input) > 40 else user_input
            database.update_conversation_title(SQLITE_DB_PATH, conv_id, title)

        database.add_message(SQLITE_DB_PATH, conv_id, "user", user_input)

        # Show user message immediately (before generation)
        with st.chat_message("user"):
            st.markdown(user_input)

        # Generate and render assistant response inline
        with st.chat_message("assistant"):
            _spinner_map = {
                "Legal DB":        "Đang tra cứu điều khoản...",
                "Traditional RAG": "Đang tìm kiếm và phân tích tài liệu...",
            }
            with st.spinner(_spinner_map.get(engine_mode, "Đang xử lý...")):
                if engine_mode == "Legal DB":
                    ans, cits = legal_db_engine.answer_query(
                        question=user_input,
                        db_path=LEGAL_DB_PATH,
                        topic_id=selected_topic_id,
                    )
                else:
                    ans, cits = rag_engine.answer_query(
                        user_input=user_input,
                        vectorstore=vectorstore,
                        llm=rag_engine.get_llm(),
                        reranker=rag_engine.get_reranker(),
                        conversation_history=messages,
                    )

                vids: list = []
                try:
                    titles, links = get_yt_video_link(user_input)
                    if titles and links:
                        vids = [(titles[i], links[i]) for i in range(min(3, len(titles)))]
                except Exception:
                    pass

            render_response(ans, cits, vids)

        database.add_message(SQLITE_DB_PATH, conv_id, "assistant", ans, cits, vids)
        st.rerun()
