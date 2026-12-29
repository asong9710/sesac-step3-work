import json
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import APIRouter, Path
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, Field, field_validator

from app.core.dependencies import AgentRegistry, CurrentUser, Db, ExistingIdol
from app.services.chat import conversation_for_user, send_message, stream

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


@router.post("/stream", response_class=EventSourceResponse,
             responses={503: {"description": "모델 답변 실패"}})
async def stream_message(
    connection: Db,
    user: CurrentUser,
    agents: AgentRegistry,
    idol: ExistingIdol,
    request: MessageRequest,
) -> AsyncIterable[ServerSentEvent]:
    """답을 만드는 대로 SSE 이벤트로 보냅니다. 401, 404, 422 는 이벤트 전에 답합니다."""
    async for name, payload in stream(connection, agents, user["id"], idol, request.content):
        yield ServerSentEvent(event=name, raw_data=json.dumps(payload, ensure_ascii=False))
