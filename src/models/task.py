from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class Task(BaseModel):
    id: UUID
    user_id: UUID
    description: str
    status: str
    final_code: str | None = None
    final_output: str | None = None
    error_message: str | None = None
    retry_count: int
    max_retries: int
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    metadata: dict[str, Any]