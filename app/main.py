from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.startup import ensure_first_admin
from app.db import engine
from app.routers.auth import router as auth_router
from app.routers.appointments import router as appointments_router
from app.routers.doctors import router as doctors_router
from app.routers.health import router as health_router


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
app.include_router(health_router)
