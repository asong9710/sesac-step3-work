import sqlite3
from datetime import datetime, timezone

from fastapi import HTTPException

from app.db.idols import get_idol
from app.db.schedules import add_schedule, schedules_for_idol


def register_schedule(
    connection: sqlite3.Connection,
    idol_id: int,
    title: str,
    kind: str,
    starts_at: datetime,
) -> dict:
    connection.execute("BEGIN IMMEDIATE")
    try:
        if get_idol(connection, idol_id) is None:
            raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다")
        target = starts_at.astimezone(timezone.utc)
        for schedule in schedules_for_idol(connection, idol_id):
            existing = datetime.fromisoformat(schedule["starts_at"]).astimezone(timezone.utc)
            if existing == target:
                raise HTTPException(status_code=409, detail="같은 시각에 일정이 이미 있습니다")
        result = add_schedule(connection, idol_id, title, kind, starts_at.isoformat())
        connection.commit()
        return result
    except Exception:
        connection.rollback()
        raise
