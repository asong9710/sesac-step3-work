import sqlite3

from fastapi import HTTPException

from app.core.security import (
    create_access_token,
    hash_access_token,
    hash_password,
    verify_password,
)
from app.db.auth import create_user, get_user_by_username, save_access_token


def signup(connection: sqlite3.Connection, username: str, password: str, nickname: str) -> dict:
    if get_user_by_username(connection, username) is not None:
        raise HTTPException(status_code=409, detail="이미 사용 중인 아이디입니다")
    try:
        return create_user(connection, username, hash_password(password), nickname)
    except sqlite3.IntegrityError as error:
        raise HTTPException(status_code=409, detail="이미 사용 중인 아이디입니다") from error


def login(connection: sqlite3.Connection, username: str, password: str) -> dict:
    user = get_user_by_username(connection, username)
    if user is None or not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="아이디 또는 비밀번호가 올바르지 않습니다",
                            headers={"WWW-Authenticate": "Bearer"})
    token = create_access_token()
    save_access_token(connection, hash_access_token(token), user["id"])
    return {"access_token": token, "token_type": "bearer"}


def public_user(user: dict) -> dict:
    return {"id": user["id"], "username": user["username"],
            "nickname": user["nickname"], "role": user["role"]}
