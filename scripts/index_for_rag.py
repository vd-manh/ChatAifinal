"""
Index legal articles from legal.db into topic-specific Chroma vector stores.
Dùng cho benchmark: RAG sẽ search trên cùng data với Legal DB Engine.

Chạy: python scripts/index_for_rag.py
Output: vector_db/korean_family_law/, vector_db/viet_family_law/
"""

import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
import rag_engine

DB_PATH = str(ROOT / "data" / "legal.db")

TOPICS = [
    {
        "topic_id":  "korean_family_law",
        "vector_dir": str(ROOT / "vector_db" / "korean_family_law"),
        "chunk_size": 600,   # Điều luật Hàn ngắn hơn, chunk nhỏ để không cắt đứt
        "chunk_overlap": 100,
    },
    {
        "topic_id":  "viet_family_law",
        "vector_dir": str(ROOT / "vector_db" / "viet_family_law"),
        "chunk_size": 600,
        "chunk_overlap": 100,
    },
]


def export_articles(topic_id: str) -> list[Document]:
    """Đọc articles từ DB, mỗi article = 1 Document (không chunk nhỏ hơn điều khoản)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT article_num, title, content FROM articles WHERE topic_id = ? "
        "ORDER BY CAST(article_num AS INTEGER)",
        (topic_id,),
    ).fetchall()
    conn.close()

    docs = []
    for r in rows:
        docs.append(Document(
            page_content=r["content"],
            metadata={
                "topic_id":    topic_id,
                "article_num": r["article_num"],
                "title":       r["title"] or "",
                "source":      f"{topic_id}:article_{r['article_num']}",
            },
        ))
    return docs


def index_topic(cfg: dict):
    topic_id   = cfg["topic_id"]
    vector_dir = cfg["vector_dir"]

    print(f"\n{'='*55}")
    print(f"Topic: {topic_id}")
    print(f"Vector dir: {vector_dir}")

    docs = export_articles(topic_id)
    print(f"Articles loaded: {len(docs)}")

    # Chunk — nhưng giữ article boundary bằng cách chỉ split khi quá dài
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=cfg["chunk_size"],
        chunk_overlap=cfg["chunk_overlap"],
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)

    # Preserve article metadata sau khi split
    for chunk in chunks:
        chunk.metadata["chroma_source_id"] = f"topic_{topic_id}"

    print(f"Chunks created: {len(chunks)} (avg {len(chunks)/len(docs):.1f} per article)")

    # Build Chroma
    embeddings = rag_engine.get_embeddings()
    vs = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=vector_dir,
    )
    print(f"Indexed {vs._collection.count()} vectors into {vector_dir}")
    return vs._collection.count()


if __name__ == "__main__":
    print("Indexing legal articles into Chroma for RAG benchmark...")
    total = 0
    for cfg in TOPICS:
        n = index_topic(cfg)
        total += n
    print(f"\nDone. Total vectors: {total}")
    print("Vector stores saved in vector_db/")
