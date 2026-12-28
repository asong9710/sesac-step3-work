import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.idols import router as idols_router
from app.api.manager import router as manager_router
from app.api.memos import router as memos_router
from app.api.schedules import router as schedules_router
from app.db.database import BASE_DIR, initialize_database

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="버추얼 아이돌 API", lifespan=lifespan)
app.include_router(idols_router)
app.include_router(schedules_router)
app.include_router(auth_router)
app.include_router(memos_router)
app.include_router(manager_router)
app.include_router(chat_router)
app.mount("/profiles", StaticFiles(directory=Path(BASE_DIR / "data" / "profiles")), name="profiles")
photos_dir = Path(BASE_DIR / "photos")
photos_dir.mkdir(exist_ok=True)
app.mount("/photos", StaticFiles(directory=photos_dir), name="photos")
