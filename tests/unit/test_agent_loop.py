import asyncio
import json

import pytest
import pytest_asyncio

from src.agent.orchestrator import AgentOrchestrator
from src.agent.state_machine import TaskStatus
from src.execution.docker_executor_mock import DockerExecutorMock
from src.repositories.agent_run_repo import AgentRunRepository
from src.repositories.memory_repo import MemoryRepository
from src.repositories.task_repo import TaskRepository
from src.services.event_bus import EventBus
from src.services.llm_service_mock import LLMServiceMock


@pytest_asyncio.fixture
async def repos(db_pool, redis_client):
    return {
        "task_repo": TaskRepository(db_pool),
        "agent_run_repo": AgentRunRepository(db_pool),
        "memory_repo": MemoryRepository(db_pool),
        "event_bus": EventBus(redis_client),
    }


async def _wait_for_event(pubsub, timeout: float = 5.0) -> dict:
    """Blocks until a real pub/sub message (not a subscribe confirmation) arrives,
    bounded by `timeout` so a missing message fails the test instead of hanging."""
    async def _get():
        while True:
            message = await pubsub.get_message(timeout=1.0)
            if message and message["type"] == "message":
                return message
    return await asyncio.wait_for(_get(), timeout=timeout)


# ── 1. Successful first attempt ─────────────────────────────────────────────

async def test_successful_first_attempt(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "add two numbers")
    llm_service = LLMServiceMock(should_succeed=True)
    docker_executor = DockerExecutorMock(exit_code=0, stdout="55")

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))

    updated = await repos["task_repo"].get_by_id(str(task.id))
    assert updated.status == TaskStatus.COMPLETED.value
    assert updated.final_code is not None
    assert updated.final_output == "55"
    assert llm_service.eval_call_count == 1

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 2. Successful on retry 2 ─────────────────────────────────────────────────

async def test_successful_on_retry_2(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "flaky task", max_retries=3)
    llm_service = LLMServiceMock(should_succeed=True, fail_evals_until_attempt=1)
    docker_executor = DockerExecutorMock(exit_code=0, stdout="ok")

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))

    updated = await repos["task_repo"].get_by_id(str(task.id))
    assert updated.status == TaskStatus.COMPLETED.value
    assert updated.retry_count == 1
    assert llm_service.code_call_count == 2

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 3. Fails after max retries ───────────────────────────────────────────────

async def test_fails_after_max_retries(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "always fails", max_retries=3)
    llm_service = LLMServiceMock(should_succeed=False)
    docker_executor = DockerExecutorMock(exit_code=1, stdout="", stderr="boom")

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))

    updated = await repos["task_repo"].get_by_id(str(task.id))
    assert updated.status == TaskStatus.FAILED.value
    assert "3" in updated.error_message
    assert llm_service.code_call_count == 3

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 4. LLM failure during planning ───────────────────────────────────────────

async def test_llm_failure_during_planning(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "task", max_retries=3)
    llm_service = LLMServiceMock(fail_on="plan")
    docker_executor = DockerExecutorMock()

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))  # must not raise

    updated = await repos["task_repo"].get_by_id(str(task.id))
    assert updated.status == TaskStatus.FAILED.value
    assert updated.error_message is not None
    assert docker_executor.call_count == 0  # never got past planning

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 5. LLM failure during coding ─────────────────────────────────────────────

async def test_llm_failure_during_coding(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "task", max_retries=3)
    llm_service = LLMServiceMock(fail_on="code")
    docker_executor = DockerExecutorMock()

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))

    updated = await repos["task_repo"].get_by_id(str(task.id))
    assert updated.status == TaskStatus.FAILED.value
    assert docker_executor.call_count == 0

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 6. Executor timeout handled ──────────────────────────────────────────────

async def test_executor_timeout_handled(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "infinite loop", max_retries=1)
    llm_service = LLMServiceMock(should_succeed=False)
    docker_executor = DockerExecutorMock(
        timed_out=True, exit_code=-1, stdout=None, stderr=None,
    )

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))  # must not raise on None stdout/stderr

    updated = await repos["task_repo"].get_by_id(str(task.id))
    assert updated.status == TaskStatus.FAILED.value
    assert docker_executor.call_count == 1
    assert llm_service.eval_call_count == 1

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 7. Plan generation called with empty memories (documents U43 TODO) ──────

async def test_plan_generation_called_with_empty_memories(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "task", max_retries=1)
    llm_service = LLMServiceMock(should_succeed=True)
    docker_executor = DockerExecutorMock()

    captured = {}
    original_generate_plan = llm_service.generate_plan

    async def spy_generate_plan(task_description, memories):
        captured["memories"] = memories
        return await original_generate_plan(task_description, memories)

    llm_service.generate_plan = spy_generate_plan

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))

    assert captured["memories"] == []  # placeholder until U43 wires MemoryService

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 8. memory_repo.store never called yet (documents U43 TODO) ──────────────

async def test_memory_store_not_called_yet(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "task", max_retries=1)
    llm_service = LLMServiceMock(should_succeed=True)
    docker_executor = DockerExecutorMock()

    store_calls = []
    original_store = repos["memory_repo"].store

    async def spy_store(*args, **kwargs):
        store_calls.append((args, kwargs))
        return await original_store(*args, **kwargs)

    repos["memory_repo"].store = spy_store

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))

    assert store_calls == []  # orchestrator doesn't call memory_repo.store until U43

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 9. error_history grows across retries ────────────────────────────────────

async def test_error_history_grows_across_retries(test_user, repos):
    task = await repos["task_repo"].create(str(test_user.id), "always fails", max_retries=3)
    llm_service = LLMServiceMock(should_succeed=False)
    docker_executor = DockerExecutorMock(exit_code=1, stdout="", stderr="fail")

    captured_lengths = []
    original_generate_code = llm_service.generate_code

    async def spy_generate_code(task_description, plan, error_history, memories):
        captured_lengths.append(len(error_history))
        return await original_generate_code(task_description, plan, error_history, memories)

    llm_service.generate_code = spy_generate_code

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )
    await orchestrator.run(str(task.id))

    assert captured_lengths == [0, 1, 2]

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)


# ── 10. Events actually published to Redis ───────────────────────────────────

async def test_events_published_to_redis(test_user, repos, redis_client):
    task = await repos["task_repo"].create(str(test_user.id), "task", max_retries=1)
    llm_service = LLMServiceMock(should_succeed=True)
    docker_executor = DockerExecutorMock()

    orchestrator = AgentOrchestrator(
        repos["task_repo"], repos["agent_run_repo"], repos["memory_repo"],
        llm_service, docker_executor, repos["event_bus"],
    )

    pubsub = redis_client.pubsub(ignore_subscribe_messages=True)
    await pubsub.subscribe(EventBus.task_channel(str(task.id)))

    run_coro = asyncio.create_task(orchestrator.run(str(task.id)))
    message = await _wait_for_event(pubsub, timeout=10.0)
    await run_coro

    await pubsub.unsubscribe()
    await pubsub.close()

    payload = json.loads(message["data"])
    assert payload["task_id"] == str(task.id)
    assert "event_type" in payload

    await repos["task_repo"].execute("DELETE FROM tasks WHERE id = $1", task.id)