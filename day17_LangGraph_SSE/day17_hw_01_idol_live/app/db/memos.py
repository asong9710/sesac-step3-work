import sqlite3


def list_user_memos(connection: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT id, idol_id, content FROM memos WHERE user_id = ? ORDER BY id", (user_id,)
    ).fetchall()
    return [dict(row) for row in rows]


def get_memo_owner(connection: sqlite3.Connection, memo_id: int) -> int | None:
    row = connection.execute("SELECT user_id FROM memos WHERE id = ?", (memo_id,)).fetchone()
    return row["user_id"] if row is not None else None


def delete_memo(connection: sqlite3.Connection, memo_id: int) -> None:
    connection.execute("DELETE FROM memos WHERE id = ?", (memo_id,))
    connection.commit()


def remember_fan(connection: sqlite3.Connection, user_id: int, idol_id: int, content: str) -> bool:
    cursor = connection.execute(
        """INSERT INTO memos (user_id, idol_id, content)
           SELECT ?, ?, ?
           WHERE NOT EXISTS (
               SELECT 1 FROM memos WHERE user_id = ? AND idol_id = ? AND content = ?
           )""",
        (user_id, idol_id, content, user_id, idol_id, content),
    )
    connection.commit()
    return cursor.rowcount == 1
