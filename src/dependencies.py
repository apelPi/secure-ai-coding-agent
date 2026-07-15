import hashlib
import time
import uuid

from fastapi import Header, HTTPException, Request, Depends

from src.models.user import User
from src.repositories.user_repo import UserRepository

RATE_LIMIT_WINDOW_S = 3600


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


async def get_current_user(
    request: Request,
    x_api_key: str = Header(..., alias="X-API-Key"),
) -> User:
    user_repo = UserRepository(request.app.state.db_pool)

    key_hash = hash_api_key(x_api_key)
    user = await user_repo.get_by_api_key_hash(key_hash)

    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or inactive API key")

    return user


async def check_rate_limit(
    request: Request,
    user: User = Depends(get_current_user),
) -> None:
    redis_client = request.app.state.redis
    key = f"ratelimit:{user.id}"
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW_S

    pipe = redis_client.pipeline()
    pipe.zremrangebyscore(key, "-inf", window_start)
    pipe.zcard(key)
    _, current_count = await pipe.execute()

    if current_count >= user.rate_limit:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: {user.rate_limit} requests per hour",
        )

    member = f"{now}-{uuid.uuid4()}"
    pipe = redis_client.pipeline()
    pipe.zadd(key, {member: now})
    pipe.expire(key, RATE_LIMIT_WINDOW_S)
    await pipe.execute()