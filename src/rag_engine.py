import sys
try:
    __import__('pysqlite3')
    sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
except ImportError:
    pass

import math
import os
import re
from pathlib import Path
from typing import Optional

import streamlit as st
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sentence_transformers import CrossEncoder

import database

# ── Config ────────────────────────────────────────────────────
CHUNK_SIZE          = 600
CHUNK_OVERLAP       = 150
EMBED_MODEL         = "paraphrase-multilingual-MiniLM-L12-v2"
RERANKER_MODEL      = "BAAI/bge-reranker-base"
LLM_MODEL           = "llama-3.3-70b-versatile"
RETRIEVAL_K         = 14
RERANK_TOP_N        = 5
CONFIDENCE_THRESHOLD = 0.25


# ── Cached resources ─────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=EMBED_MODEL)


@st.cache_resource(show_spinner=False)
def get_llm() -> ChatGroq:
    return ChatGroq(model=LLM_MODEL, temperature=0)


@st.cache_resource(show_spinner=False)
def get_reranker() -> Optional[CrossEncoder]:
    try:
        return CrossEncoder(RERANKER_MODEL)
    except Exception:
        return None


# ── Vectorstore ───────────────────────────────────────────────

def load_vectorstore(db_path: str) -> Optional[Chroma]:
    """Load Chroma from disk. Returns None if no data yet."""
    if not os.path.exists(db_path) or not os.listdir(db_path):
        return None
    try:
        return Chroma(persist_directory=db_path, embedding_function=get_embeddings())
    except Exception:
        return None


# ── Ingest ────────────────────────────────────────────────────

def ingest_file(file_path: str, source_id: str, db_path: str) -> int:
    """
    Parse, chunk, and embed a file into Chroma.
    Tags each chunk with chroma_source_id for later deletion.
    Returns number of chunks created.
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        docs = PyPDFLoader(str(path)).load()
    elif ext == ".txt":
        docs = TextLoader(str(path), encoding="utf-8").load()
    elif ext == ".docx":
        from langchain_community.document_loaders import Docx2txtLoader
        docs = Docx2txtLoader(str(path)).load()
    elif ext == ".hwp":
        text = _extract_hwp(str(path))
        from langchain.schema import Document
        docs = [Document(page_content=text, metadata={"source": file_path})]
    else:
        raise ValueError(f"Định dạng không được hỗ trợ: {ext}")


def _extract_hwp(file_path: str) -> str:
    import sys, subprocess, re as _re, shutil
    from pathlib import Path as _Path
    # Method 1: hwp5txt CLI (pyhwp package)
    hwp5txt_cmd = shutil.which("hwp5txt") or shutil.which("hwp5txt.exe")
    if not hwp5txt_cmd:
        scripts_dir = _Path(sys.executable).parent / "Scripts"
        for name in ("hwp5txt.exe", "hwp5txt"):
            if (scripts_dir / name).exists():
                hwp5txt_cmd = str(scripts_dir / name)
                break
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
    try:
        import olefile
        with olefile.OleFileIO(file_path) as ole:
            if ole.exists("BodyText/Section0"):
                raw  = ole.openstream("BodyText/Section0").read()
                text = raw.decode("utf-16-le", errors="ignore")
                return _re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', ' ', text)
    except Exception:
        pass
    raise ValueError(
        "Không đọc được file HWP. Cài: pip install pyhwp olefile\n"
        "Hoặc lưu lại dạng .txt từ 한컴오피스/LibreOffice"
    )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", "! ", "? ", "、", " ", ""],
    )
    chunks = splitter.split_documents(docs)

    for chunk in chunks:
        meta = chunk.metadata
        meta["chroma_source_id"] = source_id
        meta["filename"] = path.name
        if isinstance(meta.get("page"), int):
            meta["page"] = meta["page"] + 1

    Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        persist_directory=db_path,
    )
    return len(chunks)


# ── Delete embeddings ─────────────────────────────────────────

def delete_embeddings(vectorstore: Chroma, source_id: str) -> int:
    """Delete all chunks with chroma_source_id == source_id."""
    try:
        collection = vectorstore._collection
        results = collection.get(where={"chroma_source_id": source_id})
        ids = results.get("ids", [])
        if ids:
            collection.delete(ids=ids)
        return len(ids)
    except Exception as e:
        raise RuntimeError(f"Lỗi xóa embeddings (source={source_id}): {e}") from e


def delete_file_complete(
    file_id: str,
    db_path: str,
    vectorstore: Optional[Chroma],
) -> tuple[bool, str]:
    """
    Delete file in 3 steps: physical → SQLite → Chroma.
    Returns (success, message).
    """
    record = database.get_file(db_path, file_id)
    if not record:
        return False, "Không tìm thấy file trong database."

    errors: list[str] = []

    try:
        Path(record["file_path"]).unlink(missing_ok=True)
    except Exception as e:
        errors.append(f"File vật lý: {e}")

    try:
        database.remove_file(db_path, file_id)
    except Exception as e:
        errors.append(f"SQLite: {e}")

    if vectorstore is not None:
        try:
            delete_embeddings(vectorstore, record["chroma_source_id"])
        except Exception as e:
            errors.append(f"Chroma: {e}")

    if errors:
        return False, "Lỗi khi xóa: " + " | ".join(errors)
    return True, record["filename"]


# ── Language detection ────────────────────────────────────────

_LANG_LABEL: dict[str, str] = {
    "korean":     "Korean (한국어)",
    "arabic":     "Arabic (العربية)",
    "japanese":   "Japanese (日本語)",
    "chinese":    "Chinese (中文)",
    "russian":    "Russian (Русский)",
    "vietnamese": "Vietnamese (Tiếng Việt)",
    "english":    "English",
}


def _detect_language(text: str) -> str:
    if not text:
        return "english"
    total = max(len(text.strip()), 1)

    def ratio(pattern: str) -> float:
        return len(re.findall(pattern, text)) / total

    if ratio(r'[가-힣ᄀ-ᇿ]') > 0.08:
        return "korean"
    if ratio(r'[؀-ۿ]') > 0.08:
        return "arabic"
    if ratio(r'[぀-ゟ゠-ヿ]') > 0.05:
        return "japanese"
    if ratio(r'[一-鿿]') > 0.08:
        return "chinese"
    if ratio(r'[Ѐ-ӿ]') > 0.08:
        return "russian"
    if ratio(r'[àáảãạăắặằẳẵâấậầẩẫèéẻẽẹêếệềểễìíỉĩịòóỏõọôốộồổỗơớợờởỡùúủũụưứựừửữỳýỷỹỵđ]') > 0.04:
        return "vietnamese"
    return "english"


# ── Retrieval ─────────────────────────────────────────────────

def _retrieve(
    vectorstore: Chroma,
    query: str,
    reranker: Optional[CrossEncoder],
) -> tuple[list[tuple], float]:
    docs = vectorstore.similarity_search(query, k=RETRIEVAL_K)
    if not docs:
        return [], 0.0

    if reranker is not None:
        pairs  = [(query, doc.page_content[:1200]) for doc in docs]
        scores = reranker.predict(pairs)
        scored = sorted(zip(docs, map(float, scores)), key=lambda x: x[1], reverse=True)
        scored = scored[:RERANK_TOP_N]
        # sigmoid of cross-encoder score → probability-like confidence
        confidence = 1.0 / (1.0 + math.exp(-scored[0][1]))
    else:
        # No reranker: pass all top docs with neutral confidence
        scored     = [(doc, 0.6) for doc in docs[:RERANK_TOP_N]]
        confidence = 0.6

    return scored, confidence


# ── Format context ────────────────────────────────────────────

def _format_context(scored_docs: list[tuple]) -> str:
    parts = []
    for idx, (doc, _) in enumerate(scored_docs, start=1):
        meta = doc.metadata or {}
        filename = os.path.basename(meta.get("filename") or meta.get("source") or "Document")
        page = meta.get("page", "N/A")
        parts.append(
            f"[Nguồn {idx}] File: {filename} | Trang: {page}\n{doc.page_content.strip()}"
        )
    return "\n\n---\n\n".join(parts)


def build_citations(scored_docs: list[tuple]) -> list[dict]:
    citations = []
    for doc, score in scored_docs:
        meta = doc.metadata or {}
        filename = os.path.basename(meta.get("filename") or meta.get("source") or "Doc")
        citations.append({
            "filename": filename,
            "page":     meta.get("page", "N/A"),
            "score":    round(float(score), 4),
            "snippet":  doc.page_content[:220].strip(),
        })
    return citations


# ── Main RAG pipeline ─────────────────────────────────────────

def answer_query(
    user_input: str,
    vectorstore: Chroma,
    llm: ChatGroq,
    reranker: Optional[CrossEncoder],
    conversation_history: Optional[list[dict]] = None,
) -> tuple[str, list[dict]]:
    """
    Full RAG pipeline: retrieve → rerank → prompt → LLM.
    conversation_history: list of previous {role, content} dicts.
    Returns (answer_text, citations).
    """
    scored_docs, confidence = _retrieve(vectorstore, user_input, reranker)

    if not scored_docs or confidence < CONFIDENCE_THRESHOLD:
        return "Tôi không tìm thấy thông tin liên quan trong tài liệu hiện tại.", []

    context   = _format_context(scored_docs)
    citations = build_citations(scored_docs)
    lang      = _detect_language(user_input)
    lang_label = _LANG_LABEL.get(lang, "English")

    # Build conversation history block (last 3 exchanges = 6 messages)
    history_block = ""
    if conversation_history:
        recent = conversation_history[-6:]
        lines  = []
        for m in recent:
            role    = "Người dùng" if m["role"] == "user" else "Trợ lý"
            snippet = m["content"][:350].strip().replace("\n", " ")
            lines.append(f"{role}: {snippet}")
        history_block = (
            "LỊCH SỬ HỘI THOẠI (chỉ để hiểu ngữ cảnh, không dùng làm nguồn trả lời):\n"
            + "\n".join(lines)
            + "\n\n"
        )

    prompt = f"""Bạn là trợ lý học thuật. Dùng [Ngữ cảnh] bên dưới để trả lời câu hỏi.

{history_block}QUY TẮC:
1. Dựa vào thông tin trong [Ngữ cảnh]. Được phép áp dụng và suy luận từ nội dung đó vào tình huống cụ thể trong câu hỏi (ví dụ: áp dụng điều luật vào một tình huống, tính toán từ quy định đã nêu).
2. Chỉ trả lời "Tôi không tìm thấy thông tin này trong tài liệu hiện tại." khi [Ngữ cảnh] hoàn toàn không liên quan đến câu hỏi. Khi đó bỏ qua quy tắc 3 và 4.
3. Trích dẫn nguồn khi cần thiết: [Nguồn N]. Không cần trích dẫn mỗi câu.
4. Kết thúc bằng **Nguồn:** liệt kê tên file và trang đã dùng.
5. Ngôn ngữ: {lang_label}. Không trộn ngôn ngữ.
6. Trả lời súc tích, đúng trọng tâm. Tránh lặp lại và dài dòng.

[Ngữ cảnh]:
{context}

[Câu hỏi]: {user_input}

Câu trả lời ({lang_label}):"""

    response = llm.invoke(prompt)
    return response.content.strip(), citations
