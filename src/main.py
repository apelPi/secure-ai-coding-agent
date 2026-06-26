from contextlib import asynccontextmanager

import asyncpg
import redis.asyncio as redis
from fastapi import FastAPI

from src.config import settings
from src.db import create_db_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── STARTUP ──────────────────────────────────────────────
    # Single connection for now — U06 replaces this with a real pool
    app.state.db_pool = await create_db_pool()
    app.state.redis = redis.from_url(settings.redis_url)

    yield  # app serves requests here

    # ── SHUTDOWN ─────────────────────────────────────────────
    await app.state.db_pool.close()
    await app.state.redis.close()


app = FastAPI(title="Secure AI Coding Agent", lifespan=lifespan)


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