import re
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from app.db.schedules import list_schedules

KST = ZoneInfo("Asia/Seoul")


def schedules_for(connection: sqlite3.Connection, idol_id: int | None, month: str | None) -> list[dict]:
    start = end = None
    if month is not None:
        if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month) is None:
            raise HTTPException(status_code=422, detail="month는 YYYY-MM 형식이어야 합니다")
        year, number = map(int, month.split("-"))
        start_dt = datetime(year, number, 1, tzinfo=KST)
        end_dt = datetime(year + (number == 12), 1 if number == 12 else number + 1, 1, tzinfo=KST)
        start = start_dt.isoformat(timespec="seconds")
        end = end_dt.isoformat(timespec="seconds")
    return list_schedules(connection, idol_id, start, end)
