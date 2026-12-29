import sqlite3

from fastapi import HTTPException

from app.db.memos import delete_memo, get_memo_owner, list_user_memos


def memos_for_user(connection: sqlite3.Connection, user_id: int) -> list[dict]:
    return list_user_memos(connection, user_id)


def remove_memo(connection: sqlite3.Connection, memo_id: int, user_id: int) -> None:
    owner_id = get_memo_owner(connection, memo_id)
    if owner_id is None:
        raise HTTPException(status_code=404, detail="메모를 찾을 수 없습니다")
    if owner_id != user_id:
        raise HTTPException(status_code=403, detail="다른 회원의 메모는 지울 수 없습니다")
    delete_memo(connection, memo_id)
