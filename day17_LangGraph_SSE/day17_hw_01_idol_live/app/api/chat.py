from typing import Annotated

from fastapi import APIRouter, Path
from pydantic import BaseModel, Field, field_validator

from app.core.dependencies import AgentRegistry, CurrentUser, Db
from app.services.chat import conversation_for_user, send_message

router = APIRouter(prefix="/idols/{idol_id}/messages", tags=["대화"])


class MessageRequest(BaseModel):
    content: str = Field(min_length=1)

    @field_validator("content", mode="before")
    @classmethod
    def trim_content(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


@router.post("", responses={503: {"description": "모델 답변 실패"}})
def create_message(
    connection: Db,
    user: CurrentUser,
    agents: AgentRegistry,
    idol_id: Annotated[int, Path(ge=1)],
    request: MessageRequest,
) -> dict:
    return send_message(connection, agents, user["id"], idol_id, request.content)


@router.get("")
def read_messages(
    connection: Db,
    user: CurrentUser,
    idol_id: Annotated[int, Path(ge=1)],
) -> list[dict]:
    return conversation_for_user(connection, user["id"], idol_id)
