from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database import engine, Base
from app.routers import embryos, tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup (for demo; use Alembic migrations in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="cellDB API",
    description="RESTful API for Embryo AI Analysis System — backed by PostgreSQL + Redis",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(embryos.router)
app.include_router(tasks.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
