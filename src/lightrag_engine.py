"""
LightRAG Engine - Study Sphere
Knowledge-graph RAG với multi-provider LLM support.
Provider được chọn qua LLM_PROVIDER trong .env:
  gemini  — Google Gemini (free 1M tokens/ngày)
  groq    — Groq API
  ollama  — Local Ollama
"""

import asyncio
import concurrent.futures
import os
import re
import shutil
from pathlib import Path

import numpy as np
import streamlit as st
from dotenv import load_dotenv

import database

load_dotenv()

# ── Config ────────────────────────────────────────────────────
EMBED_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
EMBED_DIM   = 384

QUERY_MODES = {
    "hybrid": "Hybrid (khuyến nghị)",
    "mix":    "Mix (chính xác nhất, chậm hơn)",
    "naive":  "Naive (nhanh, đơn giản)",
}

# ── Provider config ───────────────────────────────────────────
_PROVIDER_CONFIGS = {
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "api_key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
        "model_default": "gemini-2.0-flash",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "model_env": "GROQ_MODEL",
        "model_default": "llama-3.3-70b-versatile",
    },
    "ollama": {
        "base_url": None,  # đọc từ OLLAMA_BASE_URL
        "api_key_env": None,
        "model_env": "OLLAMA_MODEL",
        "model_default": "qwen2.5:7b",
    },
}


def _get_provider() -> str:
    return os.getenv("LLM_PROVIDER", "gemini").lower()


def _get_llm_client_and_model():
    from openai import AsyncOpenAI

    provider = _get_provider()
    cfg      = _PROVIDER_CONFIGS.get(provider, _PROVIDER_CONFIGS["gemini"])

    model = os.getenv(cfg["model_env"], cfg["model_default"]) if cfg["model_env"] else cfg["model_default"]

    if provider == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434") + "/v1"
        client   = AsyncOpenAI(api_key="ollama", base_url=base_url)
    else:
        api_key = os.getenv(cfg["api_key_env"], "")
        client  = AsyncOpenAI(api_key=api_key, base_url=cfg["base_url"])

    return client, model


# ── Async runner ──────────────────────────────────────────────

def _run(coro):
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


# ── Cached embedding model ────────────────────────────────────

@st.cache_resource(show_spinner=False)
def _load_embed_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBED_MODEL)


# ── LightRAG instance ─────────────────────────────────────────

@st.cache_resource(show_spinner=False)
def _create_rag(working_dir: str, _version: int):
    """
    _version được tăng khi xóa file để Streamlit tạo instance mới.
    """
    from lightrag import LightRAG
    from lightrag.utils import EmbeddingFunc

    client, model = _get_llm_client_and_model()

    async def llm_func(
        prompt, system_prompt=None, history_messages=None, **kwargs
    ) -> str:
        msgs = []
        if system_prompt:
            msgs.append({"role": "system", "content": system_prompt})
        if history_messages:
            msgs.extend(history_messages)
        msgs.append({"role": "user", "content": prompt})

        resp = await client.chat.completions.create(
            model=model,
            messages=msgs,
            temperature=kwargs.get("temperature", 0),
            max_tokens=kwargs.get("max_tokens", 2048),
        )
        return resp.choices[0].message.content

    async def embed_func(texts: list[str]) -> np.ndarray:
        return _load_embed_model().encode(texts, normalize_embeddings=True)

    Path(working_dir).mkdir(parents=True, exist_ok=True)

    rag = LightRAG(
        working_dir=working_dir,
        llm_model_func=llm_func,
        embedding_func=EmbeddingFunc(
            embedding_dim=EMBED_DIM,
            max_token_size=512,
            func=embed_func,
        ),
    )

    async def _init():
        await rag.initialize_storages()

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(asyncio.run, _init()).result()

    return rag


def get_rag(working_dir: str):
    version = st.session_state.get("rag_version", 0)
    return _create_rag(working_dir, version)


def has_documents(working_dir: str) -> bool:
    """Check if the LightRAG working dir contains any ingested data."""
    p = Path(working_dir)
    return p.exists() and any(p.iterdir())


# ── Text extraction ───────────────────────────────────────────

def _extract_text(file_path: str) -> str:
    path = Path(file_path)
    ext  = path.suffix.lower()

    if ext == ".pdf":
        from langchain_community.document_loaders import PyPDFLoader
        docs = PyPDFLoader(str(path)).load()
        return "\n\n".join(d.page_content for d in docs)
    if ext == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".docx":
        from langchain_community.document_loaders import Docx2txtLoader
        docs = Docx2txtLoader(str(path)).load()
        return "\n\n".join(d.page_content for d in docs)
    raise ValueError(f"Unsupported format: {ext}")


# ── Ingest ────────────────────────────────────────────────────

def ingest_file(file_path: str, working_dir: str) -> None:
    """
    Extract text from file and insert into LightRAG knowledge graph.
    LightRAG handles chunking, entity extraction, and graph building internally.
    """
    text = _extract_text(file_path)
    if not text.strip():
        raise ValueError("No extractable text found in file.")
    _run(get_rag(working_dir).ainsert(text))


# ── Delete ────────────────────────────────────────────────────

def delete_file_complete(
    file_id: str,
    db_path: str,
    working_dir: str,
) -> tuple[bool, str]:
    """
    Delete file in 3 steps:
      1. Physical file
      2. SQLite record
      3. Clear LightRAG graph → rebuild from remaining files

    Step 3 is necessary because LightRAG merges all documents into
    one knowledge graph; there is no per-file removal.
    """
    record = database.get_file(db_path, file_id)
    if not record:
        return False, "File not found in database."

    errors: list[str] = []

    try:
        Path(record["file_path"]).unlink(missing_ok=True)
    except Exception as e:
        errors.append(f"Physical: {e}")

    try:
        database.remove_file(db_path, file_id)
    except Exception as e:
        errors.append(f"SQLite: {e}")

    # Clear graph and rebuild
    try:
        shutil.rmtree(working_dir, ignore_errors=True)
        Path(working_dir).mkdir(parents=True, exist_ok=True)

        # Bump version → next call to get_rag() creates a fresh instance
        st.session_state.rag_version = st.session_state.get("rag_version", 0) + 1

        remaining = database.list_files(db_path)
        if remaining:
            rag = get_rag(working_dir)
            for f in remaining:
                try:
                    text = _extract_text(f["file_path"])
                    _run(rag.ainsert(text))
                except Exception as e:
                    errors.append(f"Re-ingest {f['filename']}: {e}")
    except Exception as e:
        errors.append(f"Graph rebuild: {e}")

    if errors:
        return False, " | ".join(errors)
    return True, record["filename"]


# ── Language detection ────────────────────────────────────────

_LANG_LABEL = {
    "korean":     "Korean (한국어)",
    "vietnamese": "Vietnamese (Tiếng Việt)",
    "english":    "English",
}


def _detect_language(text: str) -> str:
    if re.search(r'[가-힣]', text):
        return "korean"
    if re.search(
        r'[àáảãạăắặằẳẵâấậầẩẫèéẻẽẹêếệềểễìíỉĩịòóỏõọôốộồổỗơớợờởỡùúủũụưứựừửữỳýỷỹỵđ]',
        text,
    ):
        return "vietnamese"
    return "english"


# ── Query ─────────────────────────────────────────────────────

def answer_query(
    user_input: str,
    working_dir: str,
    mode: str = "hybrid",
) -> tuple[str, list[dict]]:
    """
    Query LightRAG knowledge graph and return (answer, citations).

    Modes:
      hybrid — local entity search + global graph traversal (best balance)
      mix    — naive vector + hybrid (maximum accuracy, slower)
      naive  — pure vector similarity (fastest)
    """
    from lightrag import QueryParam

    lang       = _detect_language(user_input)
    lang_label = _LANG_LABEL.get(lang, "English")

    rag = get_rag(working_dir)

    try:
        answer = _run(rag.aquery(
            user_input,
            param=QueryParam(mode=mode),
        ))
    except Exception as e:
        return f"Lỗi khi truy vấn: {e}", []

    if not answer or not answer.strip():
        fallback = {
            "korean":     "관련 정보를 문서에서 찾을 수 없습니다.",
            "vietnamese": "Không tìm thấy thông tin liên quan trong tài liệu.",
            "english":    "No relevant information found in the uploaded documents.",
        }
        return fallback.get(lang, fallback["english"]), []

    # LightRAG embeds source context in the answer text itself.
    # Return empty citations list; the Sources tab shows the mode used.
    return answer.strip(), [{"mode": mode, "lang": lang_label}]
