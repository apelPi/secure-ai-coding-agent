import random
import uuid

import pytest_asyncio
import pytest
import redis.asyncio as aioredis


from src.db import create_db_pool
from src.repositories.user_repo import UserRepository
from src.repositories.task_repo import TaskRepository

from src.config import settings


def unique_email() -> str:
    return f"test_{uuid.uuid4().hex[:8]}@example.com"


def fake_embedding(seed: int) -> list[float]:
    random.seed(seed)
    return [random.uniform(-1, 1) for _ in range(1536)]



def pytest_collection_modifyitems(items):
    for item in items:
        item.own_markers = [
            m for m in item.own_markers
            if m.name != "asyncio"
        ]
        item.add_marker(pytest.mark.asyncio(loop_scope="session"))


@pytest_asyncio.fixture(scope="session", loop_scope = "session")
async def db_pool():
    pool = await create_db_pool()
    yield pool
    await pool.close()


@pytest_asyncio.fixture
async def test_user(db_pool):
    repo = UserRepository(db_pool)
    user = await repo.create_user(unique_email(), f"hash_{uuid.uuid4().hex[:8]}")
    yield user
    await repo.execute("DELETE FROM users WHERE id = $1", user.id)


@pytest_asyncio.fixture
async def test_task(test_user, db_pool):
    repo = TaskRepository(db_pool)
    task = await repo.create(str(test_user.id), "some task description")
    yield task
    await repo.execute("DELETE FROM tasks WHERE id = $1", task.id)

@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def redis_client():
    client = aioredis.from_url(settings.redis_url)
    yield client
    await client.close()