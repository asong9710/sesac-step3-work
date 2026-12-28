import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import get_db
from app.services.schedules import schedules_for

router = APIRouter(prefix="/schedules", tags=["일정"])
Db = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("")
def read_schedules(
    connection: Db,
    idol_id: Annotated[int | None, Query(ge=1)] = None,
    month: str | None = None,
) -> list[dict]:
    return schedules_for(connection, idol_id, month)
