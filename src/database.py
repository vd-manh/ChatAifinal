import json
import sqlite3
import uuid
from datetime import datetime
from typing import Optional


def _conn(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    with _conn(db_path) as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id            TEXT PRIMARY KEY,
                filename      TEXT NOT NULL,
                file_path     TEXT NOT NULL,
                upload_time   TEXT NOT NULL,
                chroma_source_id TEXT NOT NULL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id         TEXT PRIMARY KEY,
                title      TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id              TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role            TEXT NOT NULL,
                content         TEXT NOT NULL,
                citations       TEXT DEFAULT '[]',
                videos          TEXT DEFAULT '[]',
                created_at      TEXT NOT NULL
            )
        """)


# ── Files ──────────────────────────────────────────────────────

def add_file(db_path: str, filename: str, file_path: str) -> str:
    file_id = str(uuid.uuid4())
    source_id = f"src_{file_id[:8]}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with _conn(db_path) as c:
        c.execute(
            "INSERT INTO files VALUES (?,?,?,?,?)",
            (file_id, filename, file_path, now, source_id),
        )
    return source_id


def list_files(db_path: str) -> list[dict]:
    with _conn(db_path) as c:
        rows = c.execute(
            "SELECT * FROM files ORDER BY upload_time DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_file(db_path: str, file_id: str) -> Optional[dict]:
    with _conn(db_path) as c:
        row = c.execute(
            "SELECT * FROM files WHERE id = ?", (file_id,)
        ).fetchone()
    return dict(row) if row else None


def remove_file(db_path: str, file_id: str) -> bool:
    with _conn(db_path) as c:
        cur = c.execute("DELETE FROM files WHERE id = ?", (file_id,))
    return cur.rowcount > 0


# ── Conversations ──────────────────────────────────────────────

def create_conversation(db_path: str, title: str = "Cuộc hội thoại mới") -> str:
    conv_id = str(uuid.uuid4())
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _conn(db_path) as c:
        c.execute(
            "INSERT INTO conversations VALUES (?,?,?,?)",
            (conv_id, title, now, now),
        )
    return conv_id


def list_conversations(db_path: str) -> list[dict]:
    with _conn(db_path) as c:
        rows = c.execute(
            "SELECT * FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def update_conversation_title(db_path: str, conversation_id: str, title: str) -> None:
    with _conn(db_path) as c:
        c.execute(
            "UPDATE conversations SET title = ? WHERE id = ?",
            (title, conversation_id),
        )


def delete_conversation(db_path: str, conversation_id: str) -> bool:
    with _conn(db_path) as c:
        c.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        cur = c.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    return cur.rowcount > 0


# ── Messages ───────────────────────────────────────────────────

def add_message(
    db_path: str,
    conversation_id: str,
    role: str,
    content: str,
    citations: list = None,
    videos: list = None,
) -> str:
    msg_id = str(uuid.uuid4())
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _conn(db_path) as c:
        c.execute(
            "INSERT INTO messages VALUES (?,?,?,?,?,?,?)",
            (
                msg_id, conversation_id, role, content,
                json.dumps(citations or []),
                json.dumps(videos or []),
                now,
            ),
        )
        c.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
    return msg_id


def get_conversation_messages(db_path: str, conversation_id: str) -> list[dict]:
    with _conn(db_path) as c:
        rows = c.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,),
        ).fetchall()
    result = []
    for r in rows:
        m = dict(r)
        m["citations"] = json.loads(m.get("citations") or "[]")
        m["videos"] = json.loads(m.get("videos") or "[]")
        result.append(m)
    return result
