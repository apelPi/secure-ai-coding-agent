import uuid

import pytest

from src.repositories.user_repo import UserRepository, DuplicateEmailError
from src.repositories.task_repo import TaskRepository, InvalidStatusTransitionError
from src.repositories.execution_repo import ExecutionRepository
from src.repositories.agent_run_repo import AgentRunRepository
from src.repositories.memory_repo import MemoryRepository
from tests.conftest import unique_email, fake_embedding


# ─────────────────────────────────────────────────────────
# UserRepository
# ─────────────────────────────────────────────────────────

async def test_create_user(db_pool):
    repo = UserRepository(db_pool)
    email = unique_email()
    user = await repo.create_user(email, "hash_abc123")

    assert user.email == email
    assert user.is_active is True
    assert user.rate_limit == 10  # default

    await repo.execute("DELETE FROM users WHERE id = $1", user.id)


async def test_create_user_with_custom_rate_limit(db_pool):
    repo = UserRepository(db_pool)
    user = await repo.create_user(unique_email(), "hash_custom", rate_limit=50)

    assert user.rate_limit == 50

    await repo.execute("DELETE FROM users WHERE id = $1", user.id)


async def test_create_user_duplicate_email_raises(test_user, db_pool):
    repo = UserRepository(db_pool)
    with pytest.raises(DuplicateEmailError):
        await repo.create_user(test_user.email, "differenthash")


async def test_get_by_id_returns_user(test_user, db_pool):
    repo = UserRepository(db_pool)
    fetched = await repo.get_by_id(str(test_user.id))

    assert fetched is not None
    assert fetched.id == test_user.id
    assert fetched.email == test_user.email


async def test_get_by_id_returns_none_when_not_found(db_pool):
    repo = UserRepository(db_pool)
    fetched = await repo.get_by_id(str(uuid.uuid4()))  # random, non-existent UUID

    assert fetched is None


async def test_get_by_api_key_hash_returns_user(test_user, db_pool):
    repo = UserRepository(db_pool)
    fetched = await repo.get_by_api_key_hash(test_user.api_key_hash)

    assert fetched is not None
    assert fetched.id == test_user.id


async def test_get_by_api_key_hash_excludes_inactive_users(test_user, db_pool):
    repo = UserRepository(db_pool)

    # Deactivate the user directly
    await repo.execute("UPDATE users SET is_active = FALSE WHERE id = $1", test_user.id)

    fetched = await repo.get_by_api_key_hash(test_user.api_key_hash)
    assert fetched is None  # inactive users should not authenticate


async def test_update_rate_limit(test_user, db_pool):
    repo = UserRepository(db_pool)
    await repo.update_rate_limit(str(test_user.id), 100)

    updated = await repo.get_by_id(str(test_user.id))
    assert updated.rate_limit == 100


# ─────────────────────────────────────────────────────────
# TaskRepository
# ─────────────────────────────────────────────────────────

async def test_create_task_defaults_max_retries_from_settings(test_user, db_pool):
    repo = TaskRepository(db_pool)
    task = await repo.create(str(test_user.id), "a test task")

    assert task.status == "PENDING"
    assert task.retry_count == 0
    assert task.max_retries == 3  # matches settings.max_retries default

    await repo.execute("DELETE FROM tasks WHERE id = $1", task.id)


async def test_create_task_with_explicit_max_retries(test_user, db_pool):
    repo = TaskRepository(db_pool)
    task = await repo.create(str(test_user.id), "a test task", max_retries=5)

    assert task.max_retries == 5

    await repo.execute("DELETE FROM tasks WHERE id = $1", task.id)


async def test_get_task_by_id(test_task, db_pool):
    repo = TaskRepository(db_pool)
    fetched = await repo.get_by_id(str(test_task.id))

    assert fetched.description == test_task.description


async def test_update_status_valid_transition(test_task, db_pool):
    repo = TaskRepository(db_pool)
    await repo.update_status(str(test_task.id), "PLANNING")

    updated = await repo.get_by_id(str(test_task.id))
    assert updated.status == "PLANNING"


async def test_update_status_invalid_raises(test_task, db_pool):
    repo = TaskRepository(db_pool)
    with pytest.raises(InvalidStatusTransitionError):
        await repo.update_status(str(test_task.id), "BANANA")


async def test_update_fields_multi_column(test_task, db_pool):
    repo = TaskRepository(db_pool)
    await repo.update_fields(
        str(test_task.id), status="COMPLETED", final_output="42"
    )

    updated = await repo.get_by_id(str(test_task.id))
    assert updated.status == "COMPLETED"
    assert updated.final_output == "42"


async def test_update_fields_empty_raises(test_task, db_pool):
    repo = TaskRepository(db_pool)
    with pytest.raises(ValueError):
        await repo.update_fields(str(test_task.id))


async def test_list_by_user_returns_only_that_users_tasks(test_user, db_pool):
    repo = TaskRepository(db_pool)
    task_a = await repo.create(str(test_user.id), "task A")
    task_b = await repo.create(str(test_user.id), "task B")

    tasks = await repo.list_by_user(str(test_user.id))

    assert len(tasks) == 2
    descriptions = {t.description for t in tasks}
    assert descriptions == {"task A", "task B"}

    await repo.execute("DELETE FROM tasks WHERE id = $1", task_a.id)
    await repo.execute("DELETE FROM tasks WHERE id = $1", task_b.id)


async def test_list_by_user_respects_limit(test_user, db_pool):
    repo = TaskRepository(db_pool)
    created = [
        await repo.create(str(test_user.id), f"task {i}") for i in range(5)
    ]

    tasks = await repo.list_by_user(str(test_user.id), limit=2)
    assert len(tasks) == 2

    for task in created:
        await repo.execute("DELETE FROM tasks WHERE id = $1", task.id)


# ─────────────────────────────────────────────────────────
# ExecutionRepository
# ─────────────────────────────────────────────────────────

async def test_create_execution(test_task, db_pool):
    repo = ExecutionRepository(db_pool)
    execution = await repo.create(
        task_id=str(test_task.id), attempt_number=1, code="print(1)",
        stdout="1", stderr=None, exit_code=0, timed_out=False, duration_ms=12,
    )

    assert execution.attempt_number == 1
    assert execution.exit_code == 0


async def test_list_by_task_id_orders_by_attempt_number(test_task, db_pool):
    repo = ExecutionRepository(db_pool)
    await repo.create(
        task_id=str(test_task.id), attempt_number=2, code="print(2)",
        stdout="2", stderr=None, exit_code=0, timed_out=False, duration_ms=10,
    )
    await repo.create(
        task_id=str(test_task.id), attempt_number=1, code="print(1)",
        stdout=None, stderr="error", exit_code=1, timed_out=False, duration_ms=5,
    )

    executions = await repo.list_by_task_id(str(test_task.id))

    assert len(executions) == 2
    assert executions[0].attempt_number == 1  # attempt 1 first, despite insert order
    assert executions[1].attempt_number == 2


async def test_execution_timed_out_flag(test_task, db_pool):
    repo = ExecutionRepository(db_pool)
    execution = await repo.create(
        task_id=str(test_task.id), attempt_number=1, code="while True: pass",
        stdout=None, stderr=None, exit_code=None, timed_out=True, duration_ms=10000,
    )

    assert execution.timed_out is True
    assert execution.exit_code is None


# ─────────────────────────────────────────────────────────
# AgentRunRepository
# ─────────────────────────────────────────────────────────

async def test_create_agent_run_with_empty_event_data(test_task, db_pool):
    repo = AgentRunRepository(db_pool)
    event = await repo.create(str(test_task.id), "PLANNING_STARTED", {})

    assert event.event_type == "PLANNING_STARTED"
    assert event.event_data == {}


async def test_create_agent_run_with_nested_event_data(test_task, db_pool):
    repo = AgentRunRepository(db_pool)
    event = await repo.create(
        str(test_task.id), "PLAN_GENERATED",
        {"plan": {"steps": ["step 1", "step 2"], "language": "python"}},
    )

    assert event.event_data["plan"]["steps"] == ["step 1", "step 2"]
    assert event.event_data["plan"]["language"] == "python"


async def test_list_by_task_id_orders_chronologically(test_task, db_pool):
    repo = AgentRunRepository(db_pool)
    await repo.create(str(test_task.id), "PLANNING_STARTED", {})
    await repo.create(str(test_task.id), "PLAN_GENERATED", {"plan": {}})
    await repo.create(str(test_task.id), "TASK_COMPLETED", {"final_output": "55"})

    events = await repo.list_by_task_id(str(test_task.id))

    assert len(events) == 3
    assert events[0].event_type == "PLANNING_STARTED"
    assert events[1].event_type == "PLAN_GENERATED"
    assert events[2].event_type == "TASK_COMPLETED"


# ─────────────────────────────────────────────────────────
# MemoryRepository
# ─────────────────────────────────────────────────────────

async def test_store_memory(test_task, db_pool):
    repo = MemoryRepository(db_pool)
    memory = await repo.store(
        str(test_task.id), test_task.description, "def f(): pass",
        "output: ok", fake_embedding(1),
    )

    assert memory.task_description == test_task.description
    assert memory.code == "def f(): pass"


async def test_find_similar_ranks_exact_match_first(test_user, db_pool):
    task_repo = TaskRepository(db_pool)
    memory_repo = MemoryRepository(db_pool)

    task1 = await task_repo.create(str(test_user.id), "task 1")
    task2 = await task_repo.create(str(test_user.id), "task 2")
    task3 = await task_repo.create(str(test_user.id), "task 3")

    embedding1 = fake_embedding(1)
    embedding2 = fake_embedding(2)
    embedding3 = fake_embedding(3)

    mem1 = await memory_repo.store(str(task1.id), task1.description, "code1", None, embedding1)
    await memory_repo.store(str(task2.id), task2.description, "code2", None, embedding2)
    await memory_repo.store(str(task3.id), task3.description, "code3", None, embedding3)

    results = await memory_repo.find_similar(embedding1, limit=3)

    assert results[0].id == mem1.id  # exact-match embedding ranks closest

    for task in (task1, task2, task3):
        await task_repo.execute("DELETE FROM tasks WHERE id = $1", task.id)


async def test_find_similar_respects_limit(test_user, db_pool):
    task_repo = TaskRepository(db_pool)
    memory_repo = MemoryRepository(db_pool)

    tasks = [await task_repo.create(str(test_user.id), f"task {i}") for i in range(4)]
    for i, task in enumerate(tasks):
        await memory_repo.store(
            str(task.id), task.description, "code", None, fake_embedding(i)
        )

    results = await memory_repo.find_similar(fake_embedding(0), limit=2)
    assert len(results) <= 2  # mind the ivfflat/probes caveat from earlier

    for task in tasks:
        await task_repo.execute("DELETE FROM tasks WHERE id = $1", task.id)