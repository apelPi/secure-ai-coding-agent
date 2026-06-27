from src.models.execution import Execution
from src.repositories.base_repo import BaseRepository


class ExecutionRepository(BaseRepository):

    async def create(
        self,
        task_id: str,
        attempt_number: int,
        code: str,
        stdout: str | None,
        stderr: str | None,
        exit_code: int | None,
        timed_out: bool,
        duration_ms: int | None,
    ) -> Execution:
        query = """
            INSERT INTO executions
                (task_id, attempt_number, code, stdout, stderr, exit_code, timed_out, duration_ms)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            RETURNING *
        """
        record = await self.fetch_one(
            query, task_id, attempt_number, code, stdout, stderr,
            exit_code, timed_out, duration_ms,
        )
        return Execution(**record)

    async def list_by_task_id(self, task_id: str) -> list[Execution]:
        records = await self.fetch_all(
            "SELECT * FROM executions WHERE task_id = $1 ORDER BY attempt_number ASC",
            task_id,
        )
        return [Execution(**r) for r in records]