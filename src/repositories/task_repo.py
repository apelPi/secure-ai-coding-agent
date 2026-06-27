import json
from datetime import datetime

import asyncpg

from src.config import settings
from src.models.task import Task
from src.repositories.base_repo import BaseRepository, RepositoryError, CheckConstraintViolationError


class InvalidStatusTransitionError(Exception):
    """Raised when attempting to set a task status outside the allowed CHECK constraint values."""


def _record_to_task(record: asyncpg.Record) -> Task:
    data = dict(record)
    # asyncpg returns JSONB as a raw string — parse it before handing to Pydantic
    if isinstance(data.get("metadata"), str):
        data["metadata"] = json.loads(data["metadata"])
    return Task(**data)


class TaskRepository(BaseRepository):

    async def create(
        self, user_id: str, description: str, max_retries: int | None = None
    ) -> Task:
        effective_max_retries = max_retries if max_retries is not None else settings.max_retries

        query = """
            INSERT INTO tasks (user_id, description, max_retries)
            VALUES ($1, $2, $3)
            RETURNING *
        """
        record = await self.fetch_one(query, user_id, description, effective_max_retries)
        return _record_to_task(record)

    async def get_by_id(self, task_id: str) -> Task | None:
        record = await self.fetch_one("SELECT * FROM tasks WHERE id = $1", task_id)
        return _record_to_task(record) if record else None

    async def update_status(self, task_id: str, new_status: str) -> None:
        try:
            await self.update_fields(task_id, status=new_status)
        except CheckConstraintViolationError as e:
            raise InvalidStatusTransitionError(
                f"'{new_status}' is not a valid task status"
            ) from e
    async def update_fields(self, task_id: str, **fields) -> None:
        if not fields:
            raise ValueError("update_fields called with no fields to update")

        set_clauses = [f"{key} = ${i + 2}" for i, key in enumerate(fields.keys())]
        query = f"UPDATE tasks SET {', '.join(set_clauses)} WHERE id = $1"

        await self.execute(query, task_id, *fields.values())

    async def list_by_user(self, user_id: str, limit: int = 20) -> list[Task]:
        records = await self.fetch_all(
            "SELECT * FROM tasks WHERE user_id = $1 ORDER BY created_at DESC LIMIT $2",
            user_id, limit,
        )
        return [_record_to_task(r) for r in records]