from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class User(BaseModel):
    id: UUID
    email: str
    api_key_hash: str
    created_at: datetime
    is_active: bool
    rate_limit: int
