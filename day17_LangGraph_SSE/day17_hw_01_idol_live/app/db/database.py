import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "idol.db"


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    connection = connect()
    try:
        connection.execute("""CREATE TABLE IF NOT EXISTS idols (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, image_urls TEXT NOT NULL,
            age INTEGER NOT NULL, personality TEXT NOT NULL, speaking_style TEXT NOT NULL,
            world TEXT NOT NULL, look TEXT NOT NULL, likes TEXT NOT NULL, catchphrase TEXT NOT NULL
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS schedules (
            id INTEGER PRIMARY KEY, idol_id INTEGER NOT NULL REFERENCES idols(id),
            title TEXT NOT NULL, kind TEXT NOT NULL, starts_at TEXT NOT NULL
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            nickname TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('fan', 'manager'))
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS access_tokens (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            revoked_at TEXT
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS memos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            idol_id INTEGER NOT NULL REFERENCES idols(id),
            content TEXT NOT NULL
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            idol_id INTEGER NOT NULL REFERENCES idols(id),
            role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            image_url TEXT,
            created_at TEXT NOT NULL
        )""")
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_messages_owner_idol ON messages(user_id, idol_id, id)"
        )
        connection.execute("""CREATE TABLE IF NOT EXISTS photo_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            idol_id INTEGER NOT NULL REFERENCES idols(id),
            created_at TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('pending', 'sent', 'failed', 'blocked')),
            image_url TEXT
        )""")
        if connection.execute("SELECT 1 FROM idols LIMIT 1").fetchone() is None:
            with (BASE_DIR / "data" / "idols.json").open(encoding="utf-8") as file:
                idols = json.load(file)
            with (BASE_DIR / "data" / "schedules.json").open(encoding="utf-8") as file:
                schedules = json.load(file)
            for idol in idols:
                images = idol["image"] if isinstance(idol["image"], list) else [idol["image"]]
                connection.execute(
                    "INSERT INTO idols VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (idol["idol_number"], idol["name"], json.dumps(images, ensure_ascii=False),
                     idol["age"], idol["personality"], idol["speaking_style"], idol["world"],
                     idol["look"], json.dumps(idol["likes"], ensure_ascii=False), idol["catchphrase"]),
                )
            for schedule in schedules:
                starts_at = schedule["starts_at"]
                if len(starts_at) == 16:
                    starts_at += ":00+09:00"
                connection.execute(
                    "INSERT INTO schedules VALUES (?, ?, ?, ?, ?)",
                    (schedule["schedule_number"], schedule["idol_number"], schedule["title"],
                     schedule["kind"], starts_at),
                )
        if connection.execute("SELECT 1 FROM users WHERE username = ?", ("manager",)).fetchone() is None:
            from app.core.security import hash_password

            connection.execute(
                "INSERT INTO users (username, password_hash, nickname, role) VALUES (?, ?, ?, ?)",
                ("manager", hash_password("manager1234"), "매니저", "manager"),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
