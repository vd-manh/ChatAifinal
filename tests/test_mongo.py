"""
MongoDB Connection Test Script - Study Sphere Phase 1
Run: python tests/test_mongo.py

Checks:
  1. pymongo import
  2. Connection (ping)
  3. Read/write round-trip
  4. Index creation
  5. motor (async) import
"""

import os
import sys
import time
from pathlib import Path

# ── allow running from project root ───────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB  = os.getenv("MONGO_DB_NAME", "lightrag_education")

# ASCII-safe symbols for Windows cp1252 terminals
_OK   = "\033[92m[OK]\033[0m"
_FAIL = "\033[91m[FAIL]\033[0m"
_WARN = "\033[93m[WARN]\033[0m"
_SEP  = "-" * 50


# ── Test 1: Import ─────────────────────────────────────────────
print("\n[1/5] Checking pymongo import...")
try:
    import pymongo
    from pymongo import MongoClient
    print(f"  {_OK}  pymongo {pymongo.__version__} imported")
    HAS_PYMONGO = True
except ImportError:
    print(f"  {_FAIL}  pymongo not installed -- run: pip install pymongo>=4.6.0")
    HAS_PYMONGO = False

# ── Test 2: Connection ─────────────────────────────────────────
print("\n[2/5] Testing connection...")
client = None
if HAS_PYMONGO:
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        info = client.server_info()
        print(f"  {_OK}  Connected to MongoDB {info['version']}")
        print(f"       URI: {MONGO_URI}")
    except Exception as exc:
        print(f"  {_FAIL}  Cannot connect: {exc}")
        print(f"       {_WARN}  Is MongoDB running? Try:")
        print("       docker run -d -p 27017:27017 --name mongodb mongo:7.0")
        client = None

# ── Test 3: Read/Write round-trip ─────────────────────────────
print("\n[3/5] Testing read/write...")
if client:
    db   = client[MONGO_DB]
    coll = db["_test_connection"]
    try:
        doc = {"_test": True, "ts": time.time(), "msg": "Study Sphere ping"}
        inserted = coll.insert_one(doc)
        found    = coll.find_one({"_id": inserted.inserted_id})
        coll.delete_one({"_id": inserted.inserted_id})
        assert found is not None, "Document not found after insert"
        print(f"  {_OK}  Insert / Find / Delete OK  (id={inserted.inserted_id})")
    except Exception as exc:
        print(f"  {_FAIL}  Read/write failed: {exc}")
else:
    print(f"  {_WARN}  Skipped (no connection)")

# ── Test 4: Index creation (for LightRAG collections) ─────────
print("\n[4/5] Testing index creation...")
if client:
    db = client[MONGO_DB]
    try:
        db["chunks"].create_index([("source_id", 1)])
        db["chunks"].create_index([("filename", 1)])
        db["entities"].create_index([("name", 1), ("type", 1)])
        db["conversations"].create_index([("updated_at", -1)])
        print(f"  {_OK}  Indexes created on: chunks, entities, conversations")
        cols = db.list_collection_names()
        print(f"  {_OK}  Collections in '{MONGO_DB}': {cols or '(empty)'}")
    except Exception as exc:
        print(f"  {_FAIL}  Index creation failed: {exc}")
else:
    print(f"  {_WARN}  Skipped (no connection)")

# ── Test 5: motor (async driver) ──────────────────────────────
print("\n[5/5] Checking motor (async) import...")
try:
    import motor
    import motor.motor_asyncio
    print(f"  {_OK}  motor {motor.version} imported")
    import asyncio

    async def _async_ping():
        aclient = motor.motor_asyncio.AsyncIOMotorClient(
            MONGO_URI, serverSelectionTimeoutMS=3000
        )
        await aclient.admin.command("ping")
        aclient.close()

    asyncio.run(_async_ping())
    print(f"  {_OK}  Async ping succeeded")
except ImportError:
    print(f"  {_FAIL}  motor not installed -- run: pip install motor>=3.3.0")
except Exception as exc:
    print(f"  {_WARN}  motor imported but async ping failed: {exc}")

# ── Summary ────────────────────────────────────────────────────
print("\n" + _SEP)
if client:
    print(f"MongoDB URI  : {MONGO_URI}")
    print(f"Database     : {MONGO_DB}")
    print("Status       : \033[92mREADY\033[0m for LightRAG migration")
    client.close()
else:
    print("Status       : \033[91mNOT READY\033[0m -- fix connection issues above")
print(_SEP + "\n")
