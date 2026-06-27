from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class AgentRun(BaseModel):
    id: UUID
    task_id: UUID
    event_type: str
    event_data: dict[str, Any]
    created_at: datetime