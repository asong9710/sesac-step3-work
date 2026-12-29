import sqlite3
from datetime import datetime


def recent_messages(
    connection: sqlite3.Connection, user_id: int, idol_id: int, limit: int = 10
) -> list[dict]:
    rows = connection.execute(
        """SELECT role, content, image_url FROM messages
           WHERE user_id = ? AND idol_id = ? ORDER BY id DESC LIMIT ?""",
        (user_id, idol_id, limit),
    ).fetchall()
    return [dict(row) for row in reversed(rows)]


def all_messages(connection: sqlite3.Connection, user_id: int, idol_id: int) -> list[dict]:
    rows = connection.execute(
        """SELECT role, content, image_url FROM messages
           WHERE user_id = ? AND idol_id = ? ORDER BY id""",
        (user_id, idol_id),
    ).fetchall()
    return [dict(row) for row in rows]


def save_turn(
    connection: sqlite3.Connection,
    user_id: int,
    idol_id: int,
    user_content: str,
    reply: str,
    image_url: str | None,
    created_at: datetime,
) -> None:
    timestamp = created_at.isoformat(timespec="seconds")
    connection.execute(
        """INSERT INTO messages (user_id, idol_id, role, content, image_url, created_at)
           VALUES (?, ?, 'user', ?, NULL, ?)""",
        (user_id, idol_id, user_content, timestamp),
    )
    connection.execute(
        """INSERT INTO messages (user_id, idol_id, role, content, image_url, created_at)
           VALUES (?, ?, 'assistant', ?, ?, ?)""",
        (user_id, idol_id, reply, image_url, timestamp),
    )
    connection.commit()
