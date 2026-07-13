from datetime import datetime

import structlog

from src.agent.state_machine import TaskStatus, can_transition
from src.config import settings
from src.execution.docker_executor import DockerExecutor
from src.models.execution_error import ExecutionError
from src.repositories.agent_run_repo import AgentRunRepository
from src.repositories.memory_repo import MemoryRepository
from src.repositories.task_repo import TaskRepository, InvalidStatusTransitionError
from src.services.event_bus import EventBus
from src.services.llm_service import LLMService

logger = structlog.get_logger()


class AgentOrchestrator:

    def __init__(
        self,
        task_repo: TaskRepository,
        agent_run_repo: AgentRunRepository,
        memory_repo: MemoryRepository,
        llm_service: LLMService,
        docker_executor: DockerExecutor,
        event_bus: EventBus,
    ):
        self.task_repo = task_repo
        self.agent_run_repo = agent_run_repo
        self.memory_repo = memory_repo
        self.llm_service = llm_service
        self.docker_executor = docker_executor
        self.event_bus = event_bus

    async def _publish_event(self, task_id: str, event_type: str, event_data: dict) -> None:
        await self.agent_run_repo.create(task_id, event_type, event_data)
        await self.event_bus.publish(
            self.event_bus.task_channel(task_id),
            {"event_type": event_type, "task_id": task_id, **event_data},
        )

    async def _transition(
        self, task_id: str, current_status: TaskStatus, new_status: TaskStatus
    ) -> TaskStatus:
        if not can_transition(current_status, new_status):
            raise InvalidStatusTransitionError(
                f"Cannot transition {current_status} → {new_status}"
            )
        await self.task_repo.update_status(task_id, new_status)
        logger.info(
            "task_transition",
            task_id=task_id,
            from_status=current_status.value,
            to_status=new_status.value,
        )
        await self._publish_event(task_id, f"{new_status.value}_STARTED", {})
        return new_status  # caller updates current_status from return value

    async def run(self, task_id: str) -> None:
        try:
            await self._run_internal(task_id)
        except Exception as e:
            logger.error("agent_loop_failed", task_id=task_id, error=str(e))
            try:
                await self.task_repo.update_fields(
                    task_id,
                    status=TaskStatus.FAILED,
                    error_message=str(e),
                    completed_at=datetime.utcnow(),
                )
                await self._publish_event(task_id, "TASK_FAILED", {"error": str(e)})
            except Exception as cleanup_error:
                logger.error("cleanup_failed", task_id=task_id, error=str(cleanup_error))

    async def _run_internal(self, task_id: str) -> None:
        # ── Fetch task ────────────────────────────────────────────────────────
        task = await self.task_repo.get_by_id(task_id)
        if task is None:
            raise ValueError(f"Task {task_id} not found")

        current_status = TaskStatus(task.status)

        # ── Memory retrieval (placeholder until U43) ──────────────────────────
        memories = []  # TODO U43: embed task.description and call memory_repo.find_similar

        # ── Planning phase ────────────────────────────────────────────────────
        current_status = await self._transition(task_id, current_status, TaskStatus.PLANNING)
        await self.task_repo.update_fields(task_id, started_at=datetime.utcnow())

        plan = await self.llm_service.generate_plan(task.description, memories)
        await self._publish_event(task_id, "PLAN_GENERATED", {
            "approach": plan.approach,
            "steps": plan.steps,
        })

        # ── Coding + retry loop ───────────────────────────────────────────────
        current_status = await self._transition(task_id, current_status, TaskStatus.CODING)
        error_history: list[ExecutionError] = []

        for attempt in range(1, task.max_retries + 1):
            logger.info("attempt_started", task_id=task_id, attempt=attempt)

            # Generate code
            code = await self.llm_service.generate_code(
                task.description, plan, error_history, memories
            )
            await self._publish_event(task_id, "CODE_GENERATED", {"code": code.source})

            # Execute
            current_status = await self._transition(task_id, current_status, TaskStatus.EXECUTING)
            result = await self.docker_executor.run_code(code.source)
            await self._publish_event(task_id, "EXECUTION_COMPLETED", {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.exit_code,
                "timed_out": result.timed_out,
                "duration_ms": result.duration_ms,
            })

            # Evaluate
            current_status = await self._transition(task_id, current_status, TaskStatus.EVALUATING)
            evaluation = await self.llm_service.generate_evaluation(
                task.description,
                code.source,
                result.stdout,
                result.stderr,
                result.exit_code,
                result.timed_out,
            )
            await self._publish_event(task_id, "EVALUATION_COMPLETED", {
                "success": evaluation.success,
                "reasoning": evaluation.reasoning,
            })

            # ── Success path ──────────────────────────────────────────────────
            if evaluation.success:
                await self.task_repo.update_fields(
                    task_id,
                    status=TaskStatus.COMPLETED,
                    final_code=code.source,
                    final_output=result.stdout,
                    completed_at=datetime.utcnow(),
                )
                await self._publish_event(task_id, "TASK_COMPLETED", {
                    "final_output": result.stdout,
                    "attempt": attempt,
                })
                logger.info("task_completed", task_id=task_id, attempt=attempt)
                return

            # ── Failure path — build error history ────────────────────────────
            error_history.append(ExecutionError(
                attempt_number=attempt,
                code=code.source,
                stdout=result.stdout,
                stderr=result.stderr,
                exit_code=result.exit_code,
                evaluator_feedback=(
                    f"Reasoning: {evaluation.reasoning}\n"
                    f"Suggestions: {evaluation.suggestions}"
                ),
            ))

            if attempt < task.max_retries:
                current_status = await self._transition(
                    task_id, current_status, TaskStatus.DEBUGGING
                )
                await self.task_repo.update_fields(task_id, retry_count=attempt)
                current_status = await self._transition(
                    task_id, current_status, TaskStatus.CODING
                )

        # ── All retries exhausted ─────────────────────────────────────────────
        await self.task_repo.update_fields(
            task_id,
            status=TaskStatus.FAILED,
            error_message=f"Failed after {task.max_retries} attempts",
            completed_at=datetime.utcnow(),
        )
        await self._publish_event(task_id, "TASK_FAILED", {
            "reason": "max_retries_exceeded",
            "attempts": task.max_retries,
        })
        logger.info("task_failed", task_id=task_id, attempts=task.max_retries)