import sqlite3


def list_schedules(connection: sqlite3.Connection, idol_id: int | None, start: str | None, end: str | None) -> list[dict]:
    query = "SELECT id, idol_id, title, kind, starts_at FROM schedules WHERE 1 = 1"
    parameters: list[object] = []
    if idol_id is not None:
        query += " AND idol_id = ?"
        parameters.append(idol_id)
    if start is not None and end is not None:
        query += " AND starts_at >= ? AND starts_at < ?"
        parameters.extend([start, end])
    query += " ORDER BY starts_at, id"
    return [dict(row) for row in connection.execute(query, parameters).fetchall()]


def schedules_for_idol(connection: sqlite3.Connection, idol_id: int) -> list[dict]:
    rows = connection.execute(
        "SELECT starts_at FROM schedules WHERE idol_id = ?", (idol_id,)
    ).fetchall()
    return [dict(row) for row in rows]


def add_schedule(
    connection: sqlite3.Connection, idol_id: int, title: str, kind: str, starts_at: str
) -> dict:
    cursor = connection.execute(
        "INSERT INTO schedules (idol_id, title, kind, starts_at) VALUES (?, ?, ?, ?)",
        (idol_id, title, kind, starts_at),
    )
    row = connection.execute(
        "SELECT id, idol_id, title, kind, starts_at FROM schedules WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return dict(row)
