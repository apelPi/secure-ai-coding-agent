from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from src.dependencies import check_rate_limit, get_current_user
from src.models.task import Task
from src.models.user import User
from src.repositories.task_repo import TaskRepository
from src.worker.tasks import run_agent_task

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class TaskCreateRequest(BaseModel):
    description: str = Field(..., min_length=1, max_length=5000)
    max_retries: int | None = Field(default=None, ge=1, le=10)


@router.post("", response_model=Task, status_code=201)
async def submit_task(
    body: TaskCreateRequest,
    request: Request,
    user: User = Depends(get_current_user),
    _: None = Depends(check_rate_limit),
) -> Task:
    task_repo = TaskRepository(request.app.state.db_pool)

    task = await task_repo.create(
        str(user.id), body.description, max_retries=body.max_retries
    )

    run_agent_task.delay(str(task.id))

    return task