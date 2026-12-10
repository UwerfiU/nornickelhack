from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.core.db import engine
from src.models import Base, UserRole
from src.routers import pipeline, users
from src.auth import router as auth

from src.auth.security import security
# from src.schemas.user import UserCreate, UserUpdate

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pipeline.router)
app.include_router(users.router)
app.include_router(auth.router)

security.handle_errors(app)

# Мини-веб-интерфейс: http://localhost:7000/ui
app.mount("/ui", StaticFiles(directory="static", html=True), name="ui")

@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)