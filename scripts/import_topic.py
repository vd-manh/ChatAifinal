"""
Admin script: import tài liệu pháp luật vào topic đã định nghĩa trong topics.json.

Cách dùng:
  python scripts/import_topic.py --topic korean_civil_law --file data/storage/minbeop.hwp
  python scripts/import_topic.py --list
  python scripts/import_topic.py --migrate   # gán topic_id cho dữ liệu cũ
"""

import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))

import legal_db_engine

TOPICS_FILE = BASE_DIR / "data" / "topics.json"


def load_topics() -> list[dict]:
    return json.loads(TOPICS_FILE.read_text(encoding="utf-8"))


def resolve_db(topic: dict) -> str:
    """Đường dẫn tuyệt đối tới db_path của topic."""
    return str(BASE_DIR / topic["db_path"])


def cmd_list(_):
    topics = load_topics()
    print(f"{'ID':<25} {'Tên':<35} {'Engine':<10} {'Nguồn'}")
    print("-" * 90)
    for t in topics:
        sources = ", ".join(t.get("source_files", [])) or "(chưa có)"
        db_path = resolve_db(t)
        count   = 0
        if Path(db_path).exists():
            count = len(legal_db_engine.list_articles(db_path, t["id"]))
        print(f"{t['id']:<25} {t['name']:<35} {t['engine']:<10} {count} điều | {sources}")


def cmd_import(args):
    topics  = load_topics()
    topic   = next((t for t in topics if t["id"] == args.topic), None)
    if not topic:
        print(f"[LỖI] Không tìm thấy topic '{args.topic}'. Dùng --list để xem danh sách.")
        sys.exit(1)

    file_path = Path(args.file)
    if not file_path.exists():
        print(f"[LỖI] File không tồn tại: {file_path}")
        sys.exit(1)

    db_path = resolve_db(topic)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    print(f"Đang import '{file_path.name}' -> topic '{topic['id']}' ({topic['name']})...")
    count = legal_db_engine.ingest_legal_file(str(file_path), db_path, topic["id"])

    if count == 0:
        print("[LỖI] Không tìm thấy điều khoản nào. Kiểm tra định dạng file.")
        sys.exit(1)

    print(f"[OK] Đã lập chỉ mục {count} điều khoản.")

    # Cập nhật source_files trong topics.json
    fname = file_path.name
    if fname not in topic.get("source_files", []):
        topic.setdefault("source_files", []).append(fname)
        TOPICS_FILE.write_text(
            json.dumps(topics, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[OK] Đã cập nhật topics.json.")


def cmd_migrate(_):
    """Gán topic_id='korean_civil_law' cho dữ liệu cũ có topic_id='default'."""
    topics  = load_topics()
    for t in topics:
        db_path = resolve_db(t)
        if not Path(db_path).exists():
            continue
        conn = legal_db_engine._get_conn(db_path)
        for src in t.get("source_files", []):
            updated = conn.execute(
                "UPDATE articles SET topic_id = ? WHERE topic_id = 'default' AND source_file = ?",
                (t["id"], src),
            ).rowcount
            conn.execute(
                "UPDATE article_refs SET topic_id = ? WHERE topic_id = 'default' AND source_file = ?",
                (t["id"], src),
            )
            if updated:
                print(f"[OK] Migrated {updated} rows -> topic '{t['id']}' (file: {src})")
        conn.commit()
        conn.close()
    print("Migration xong.")


def main():
    parser = argparse.ArgumentParser(description="Legal Topic Import Tool")
    sub    = parser.add_subparsers(dest="cmd")

    sub.add_parser("list", help="Liệt kê tất cả topics")

    p_import = sub.add_parser("import", help="Import file vào topic")
    p_import.add_argument("--topic", required=True, help="Topic ID")
    p_import.add_argument("--file",  required=True, help="Đường dẫn file HWP/PDF/TXT")

    sub.add_parser("migrate", help="Migrate dữ liệu cũ (topic_id='default') sang topic đúng")

    # Shortcut flags
    parser.add_argument("--list",    action="store_true")
    parser.add_argument("--migrate", action="store_true")
    parser.add_argument("--topic",   help="Topic ID (dùng với --file)")
    parser.add_argument("--file",    help="Đường dẫn file")

    args = parser.parse_args()

    if args.cmd == "list" or getattr(args, "list", False):
        cmd_list(args)
    elif args.cmd == "migrate" or getattr(args, "migrate", False):
        cmd_migrate(args)
    elif args.cmd == "import" or (getattr(args, "topic", None) and getattr(args, "file", None)):
        cmd_import(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
