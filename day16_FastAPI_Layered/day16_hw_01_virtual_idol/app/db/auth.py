import sqlite3


def get_user_by_username(connection: sqlite3.Connection, username: str) -> dict | None:
    row = connection.execute(
        "SELECT id, username, password_hash, nickname, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    return dict(row) if row is not None else None


def create_user(
    connection: sqlite3.Connection, username: str, password_hash: str, nickname: str
) -> dict:
    cursor = connection.execute(
        "INSERT INTO users (username, password_hash, nickname, role) VALUES (?, ?, ?, 'fan')",
        (username, password_hash, nickname),
    )
    row = connection.execute(
        "SELECT id, username, nickname, role FROM users WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    connection.commit()
    return dict(row)


def save_access_token(connection: sqlite3.Connection, token_hash: str, user_id: int) -> None:
    connection.execute(
        "INSERT INTO access_tokens (token_hash, user_id) VALUES (?, ?)", (token_hash, user_id)
    )
    connection.commit()


def get_user_by_access_token(connection: sqlite3.Connection, token_hash: str) -> dict | None:
    row = connection.execute(
        """SELECT users.id, users.username, users.nickname, users.role
           FROM access_tokens JOIN users ON users.id = access_tokens.user_id
           WHERE access_tokens.token_hash = ? AND access_tokens.revoked_at IS NULL""",
        (token_hash,),
    ).fetchone()
    return dict(row) if row is not None else None
