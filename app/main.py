from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.db import async_session, init_db
from app.routers import bottlenecks_router, reports_router
from app.scheduler import create_scheduler
from app.services.bottlenecks_store import seed_defaults


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    factory = async_session()
    async with factory() as session:
        await seed_defaults(session)

    settings = get_settings()
    scheduler = create_scheduler(settings=settings)
    scheduler.start()
    app.state.scheduler = scheduler
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)


app = FastAPI(title="Oculus Daily Intelligence", lifespan=lifespan)
app.include_router(reports_router)
app.include_router(bottlenecks_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
