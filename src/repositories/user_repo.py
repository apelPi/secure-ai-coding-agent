import asyncpg

from src.models.user import User
from src.repositories.base_repo import BaseRepository, RepositoryError


class DuplicateEmailError(Exception):
    """Raised when attempting to create a user with an email that already exists."""


class UserRepository(BaseRepository):

    async def create_user(
        self, email: str, api_key_hash: str, rate_limit: int = 10
    ) -> User:
        query = """
            INSERT INTO users (email, api_key_hash, rate_limit)
            VALUES ($1, $2, $3)
            RETURNING *
        """
        try:
            async with self.pool.acquire() as conn:
                record = await conn.fetchrow(query, email, api_key_hash, rate_limit)
        except asyncpg.UniqueViolationError as e:
            raise DuplicateEmailError(f"Email already registered: {email}") from e
        except asyncpg.PostgresError as e:
            raise RepositoryError(f"Failed to create user: {e}") from e

        return User(**record)

    async def get_by_id(self, user_id: str) -> User | None:
        record = await self.fetch_one("SELECT * FROM users WHERE id = $1", user_id)
        return User(**record) if record else None

    async def get_by_api_key_hash(self, api_key_hash: str) -> User | None:
        record = await self.fetch_one(
            "SELECT * FROM users WHERE api_key_hash = $1 AND is_active = TRUE",
            api_key_hash,
        )
        return User(**record) if record else None

    async def update_rate_limit(self, user_id: str, new_limit: int) -> None:
        await self.execute(
            "UPDATE users SET rate_limit = $1 WHERE id = $2",
            new_limit, user_id,
        )