import json

from src.models.agent_event import AgentRun
from src.repositories.base_repo import BaseRepository


def _record_to_agent_run(record) -> AgentRun:
    data = dict(record)
    if isinstance(data.get("event_data"), str):
        data["event_data"] = json.loads(data["event_data"])
    return AgentRun(**data)


class AgentRunRepository(BaseRepository):

    async def create(self, task_id: str, event_type: str, event_data: dict) -> AgentRun:
        query = """
            INSERT INTO agent_runs (task_id, event_type, event_data)
            VALUES ($1, $2, $3)
            RETURNING *
        """
        record = await self.fetch_one(query, task_id, event_type, json.dumps(event_data))
        return _record_to_agent_run(record)

    async def list_by_task_id(self, task_id: str) -> list[AgentRun]:
        records = await self.fetch_all(
            "SELECT * FROM agent_runs WHERE task_id = $1 ORDER BY created_at ASC",
            task_id,
        )
        return [_record_to_agent_run(r) for r in records]