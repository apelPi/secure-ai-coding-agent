import asyncpg

from src.models.memory import Memory
from src.repositories.base_repo import BaseRepository


def _embedding_to_pgvector(embedding: list[float]) -> str:
    return "[" + ",".join(str(x) for x in embedding) + "]"


def _record_to_memory(record: asyncpg.Record) -> Memory:
    data = {k: v for k, v in dict(record).items() if k != "embedding"}
    return Memory(**data)


class MemoryRepository(BaseRepository):

    async def store(
        self,
        task_id: str,
        task_description: str,
        code: str,
        execution_summary: str | None,
        embedding: list[float],
    ) -> Memory:
        embedding_to_insert = _embedding_to_pgvector(embedding)
        query = """
            INSERT INTO memories (task_id, task_description, code, execution_summary, embedding)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING *
        """
        record = await self.fetch_one(
            query, task_id, task_description, code, execution_summary, embedding_to_insert,
        )
        return _record_to_memory(record)

    async def find_similar(self, embedding: list[float], limit: int = 5) -> list[Memory]:
        embedding_to_query = _embedding_to_pgvector(embedding)
        query = """
            SELECT * FROM memories
            ORDER BY embedding <=> $1
            LIMIT $2
        """
        records = await self.fetch_all(query, embedding_to_query, limit)
        return [_record_to_memory(r) for r in records]