from pydantic import BaseModel


class ExecutionError(BaseModel):
    attempt_number: int
    code: str
    stdout: str | None = None
    stderr: str | None = None
    exit_code: int | None = None
    evaluator_feedback: str | None = None