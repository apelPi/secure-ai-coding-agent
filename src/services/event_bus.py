import json
from typing import AsyncGenerator

import redis.asyncio as aioredis


class EventBus:

    def __init__(self, redis_client: aioredis.Redis):
        self.redis_client = redis_client

    @staticmethod
    def task_channel(task_id: str) -> str:
        return f"agent:{task_id}:events"

    async def publish(self, channel: str, event: dict) -> None:
        await self.redis_client.publish(channel, json.dumps(event))

    async def subscribe(self, channel: str) -> AsyncGenerator[dict, None]:
        pubsub = self.redis_client.pubsub()
        await pubsub.subscribe(channel)
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    yield json.loads(message["data"])
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()