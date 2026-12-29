from typing import Annotated

from fastapi import APIRouter, Path, Response, status

from app.core.dependencies import CurrentUser, Db
from app.services.memos import memos_for_user, remove_memo

router = APIRouter(prefix="/memos", tags=["메모"])


@router.get("")
def read_memos(connection: Db, user: CurrentUser) -> list[dict]:
    return memos_for_user(connection, user["id"])


@router.delete("/{memo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_memo(
    connection: Db,
    user: CurrentUser,
    memo_id: Annotated[int, Path(ge=1)],
) -> Response:
    remove_memo(connection, memo_id, user["id"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)
