from contextlib import asynccontextmanager

import asyncpg
import redis.asyncio as redis
from fastapi import FastAPI, Depends

from src.config import settings
from src.db import create_db_pool

from src.services.event_bus import EventBus

from src.dependencies import get_current_user
from src.dependencies import check_rate_limit
from src.api.tasks import router as tasks_router
from src.models.user import User

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_pool = await create_db_pool()
    app.state.redis = redis.from_url(settings.redis_url)
    app.state.event_bus = EventBus(app.state.redis)
    yield
    await app.state.db_pool.close()
    await app.state.redis.aclose()

app = FastAPI(title="Secure AI Coding Agent", lifespan=lifespan)
app.include_router(tasks_router)

@app.get("/health")
async def health_check():
    services = {"db": "error", "redis": "error"}

    try:
        async with app.state.db_pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        services["db"] = "ok"
    except Exception:
        pass

    try:
        await app.state.redis.ping()
        services["redis"] = "ok"
    except Exception:
        pass

    overall_status = "ok" if all(v == "ok" for v in services.values()) else "degraded"

    return {"status": overall_status, "services": services}


@app.get("/whoami")
async def whoami(user: User = Depends(get_current_user)):
    return {"user_id": str(user.id), "email": user.email}

@app.get("/rl-test")
async def rl_test(user: User = Depends(get_current_user), _: None = Depends(check_rate_limit)):
    return {"ok": True, "user_id": str(user.id)}