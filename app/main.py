from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from app.startup import ensure_first_admin
from app.db import engine, get_session
from app.routers.auth import router as auth_router
from app.routers.appointments import router as appointments_router
from app.routers.doctors import router as doctors_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_first_admin()
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(auth_router)
app.include_router(doctors_router)
app.include_router(appointments_router)


@app.get("/health")
async def health(
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from exc

    return {"status": "ok", "database": "connected"}
