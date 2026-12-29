import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.core.dependencies import get_db
from app.services.idols import all_idols, idol_profile

router = APIRouter(prefix="/idols", tags=["아이돌"])
Db = Annotated[sqlite3.Connection, Depends(get_db)]


@router.get("")
def read_idols(connection: Db) -> list[dict]:
    return all_idols(connection)


@router.get("/{idol_id}")
def read_idol(connection: Db, idol_id: Annotated[int, Path(ge=1)]) -> dict:
    return idol_profile(connection, idol_id)
