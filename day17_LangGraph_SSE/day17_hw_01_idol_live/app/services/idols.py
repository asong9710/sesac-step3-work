import sqlite3

from fastapi import HTTPException

from app.db.idols import get_idol, list_idols


def all_idols(connection: sqlite3.Connection) -> list[dict]:
    return list_idols(connection)


def idol_profile(connection: sqlite3.Connection, idol_id: int) -> dict:
    idol = get_idol(connection, idol_id)
    if idol is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다")
    return idol
