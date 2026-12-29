from fastapi import APIRouter, Depends, status
from pydantic import AwareDatetime, BaseModel, Field, field_validator

from app.core.dependencies import Db, require_manager
from app.services.manager import register_schedule

router = APIRouter(
    prefix="/manager",
    tags=["매니저"],
    dependencies=[Depends(require_manager)],
)


class ScheduleRequest(BaseModel):
    idol_id: int = Field(ge=1)
    title: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    starts_at: AwareDatetime

    @field_validator("title", "kind", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


@router.post("/schedules", status_code=status.HTTP_201_CREATED)
def create_schedule(connection: Db, request: ScheduleRequest) -> dict:
    return register_schedule(
        connection,
        request.idol_id,
        request.title,
        request.kind,
        request.starts_at,
    )
