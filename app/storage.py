import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(os.getenv("DATABASE_PATH", "./sophia.db"))


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def now():
    return datetime.now(timezone.utc).isoformat()


def add_message(role, content):
    with connect() as conn:
        conn.execute(
            "INSERT INTO messages(role, content, created_at) VALUES(?,?,?)",
            (role, content, now())
        )


def get_history(limit=100):
    with connect() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at FROM messages ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def clear_messages():
    with connect() as conn:
        conn.execute("DELETE FROM messages")


def add_memory(content):
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO memories(content, created_at) VALUES(?,?)",
            (content, now())
        )
        return {"id": cur.lastrowid, "content": content}


def get_memories(limit=100):
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, content, created_at FROM memories ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def remove_memory(memory_id):
    with connect() as conn:
        cur = conn.execute("DELETE FROM memories WHERE id=?", (memory_id,))
        return cur.rowcount > 0
