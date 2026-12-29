import sqlite3
from dataclasses import dataclass
from datetime import datetime


@dataclass
class AgentContext:
    connection: sqlite3.Connection
    user_id: int
    idol_id: int
    now: datetime
    photo_url: str | None = None
