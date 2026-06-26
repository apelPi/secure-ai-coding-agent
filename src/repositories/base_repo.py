import asyncpg


class RepositoryError(Exception):
    """Raised when a repository operation fails."""


class BaseRepository:
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    async def execute(self, query: str, *args) -> str:
        """For INSERT/UPDATE/DELETE. Returns the command status string."""
        try:
            async with self.pool.acquire() as conn:
                return await conn.execute(query, *args)
        except asyncpg.PostgresError as e:
            raise RepositoryError(f"Database execute failed: {e}") from e

    async def fetch_one(self, query: str, *args) -> asyncpg.Record | None:
        """For queries expecting zero or one row."""
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchrow(query, *args)
        except asyncpg.PostgresError as e:
            raise RepositoryError(f"Database fetch_one failed: {e}") from e

    async def fetch_all(self, query: str, *args) -> list[asyncpg.Record]:
        """For queries expecting multiple rows."""
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetch(query, *args)
        except asyncpg.PostgresError as e:
            raise RepositoryError(f"Database fetch_all failed: {e}") from e

    async def fetch_val(self, query: str, *args):
        """For queries expecting a single scalar value."""
        try:
            async with self.pool.acquire() as conn:
                return await conn.fetchval(query, *args)
        except asyncpg.PostgresError as e:
            raise RepositoryError(f"Database fetch_val failed: {e}") from e