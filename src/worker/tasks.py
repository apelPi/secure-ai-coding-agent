import asyncio

import redis.asyncio as redis
from openai import AsyncOpenAI

from src.agent.orchestrator import AgentOrchestrator
from src.config import settings
from src.db import create_db_pool
from src.execution.docker_executor import DockerExecutor
from src.repositories.agent_run_repo import AgentRunRepository
from src.repositories.memory_repo import MemoryRepository
from src.repositories.task_repo import TaskRepository
from src.services.event_bus import EventBus
from src.services.llm_service import LLMService
from src.worker.celery_app import celery_app


async def run_orchestrator(task_id: str) -> None:
    db_pool = await create_db_pool()
    redis_client = redis.from_url(settings.redis_url)

    try:
        llm_client = AsyncOpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
        )
        event_bus = EventBus(redis_client)

        task_repo = TaskRepository(db_pool)
        agent_run_repo = AgentRunRepository(db_pool)
        memory_repo = MemoryRepository(db_pool)

        llm_service = LLMService(llm_client)
        docker_executor = DockerExecutor()

        agent_orchestrator = AgentOrchestrator(
            task_repo,
            agent_run_repo,
            memory_repo,
            llm_service,
            docker_executor,
            event_bus,
        )

        await agent_orchestrator.run(task_id)
    finally:
        await db_pool.close()
        await redis_client.aclose()


@celery_app.task(name="run_agent_task")
def run_agent_task(task_id: str) -> None:
    asyncio.run(run_orchestrator(task_id))