import sqlite3
from collections.abc import Iterator

from app.db.database import connect


def get_db() -> Iterator[sqlite3.Connection]:
    connection = connect()
    try:
        yield connection
    finally:
        connection.close()
