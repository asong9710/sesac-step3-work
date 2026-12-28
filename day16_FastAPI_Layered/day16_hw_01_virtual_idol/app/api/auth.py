from fastapi import APIRouter
from pydantic import BaseModel, Field, field_validator

from app.core.dependencies import CurrentUser, Db
from app.services.auth import login, signup

router = APIRouter(prefix="/auth", tags=["회원"])


class SignupRequest(BaseModel):
    username: str = Field(min_length=4)
    password: str = Field(min_length=4)
    nickname: str = Field(min_length=4)

    @field_validator("username", "nickname", mode="before")
    @classmethod
    def strip_public_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def password_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("비밀번호는 공백만 입력할 수 없습니다")
        return value


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)

    @field_validator("username", mode="before")
    @classmethod
    def strip_username(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def password_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("비밀번호는 공백만 입력할 수 없습니다")
        return value


@router.post("/signup", status_code=201)
def signup_fan(connection: Db, request: SignupRequest) -> dict:
    return signup(connection, request.username, request.password, request.nickname)


@router.post("/login")
def login_user(connection: Db, request: LoginRequest) -> dict:
    return login(connection, request.username, request.password)


@router.get("/me")
def read_me(user: CurrentUser) -> dict:
    return {"nickname": user["nickname"], "role": user["role"]}
