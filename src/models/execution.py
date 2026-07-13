from uuid import UUID
from datetime import datetime
from pydantic import BaseModel


class Execution(BaseModel):
    id: UUID
    task_id: UUID
    attempt_number: int
    code: str | None = None
    stdout: str | None = None
    stderr: str | None = None
    exit_code: int | None = None
    timed_out: bool
    duration_ms: int | None = None
    created_at : datetime 

class ExecutionResult(BaseModel):
    stdout: str | None
    stderr: str | None
    exit_code: int
    duration_ms: int
    timed_out: bool = False
    container_id: str | None
