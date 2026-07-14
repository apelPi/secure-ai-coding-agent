import hashlib

from fastapi import Header, HTTPException, Request

from src.models.user import User
from src.repositories.user_repo import UserRepository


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