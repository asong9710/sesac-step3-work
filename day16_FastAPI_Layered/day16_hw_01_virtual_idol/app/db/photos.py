import sqlite3
from datetime import datetime


def reserve_photo_attempt(
    connection: sqlite3.Connection,
    user_id: int,
    idol_id: int,
    day_start: datetime,
    next_day_start: datetime,
    daily_limit: int = 3,
) -> int | None:
    connection.execute("BEGIN IMMEDIATE")
    count = connection.execute(
        """SELECT count(*) FROM photo_requests
           WHERE user_id = ? AND created_at >= ? AND created_at < ?""",
        (user_id, day_start.isoformat(timespec="seconds"), next_day_start.isoformat(timespec="seconds")),
    ).fetchone()[0]
    if count >= daily_limit:
        connection.rollback()
        return None
    cursor = connection.execute(
        """INSERT INTO photo_requests (user_id, idol_id, created_at, status)
           VALUES (?, ?, ?, 'pending')""",
        (user_id, idol_id, datetime.now(day_start.tzinfo).isoformat(timespec="seconds")),
    )
    connection.commit()
    return cursor.lastrowid


def finish_photo_attempt(
    connection: sqlite3.Connection,
    attempt_id: int,
    status: str,
    image_url: str | None = None,
) -> None:
    connection.execute(
        "UPDATE photo_requests SET status = ?, image_url = ? WHERE id = ?",
        (status, image_url, attempt_id),
    )
    connection.commit()
