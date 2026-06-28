from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

class Memory(BaseModel):
    id: UUID
    task_id: UUID
    task_description: str
    code: str
    execution_summary: str | None = None
    created_at: datetime
