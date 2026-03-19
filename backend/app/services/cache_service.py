import json
import redis.asyncio as aioredis
from typing import Optional
from app.core.config import settings


class CacheService:
    def __init__(self):
        self._redis: Optional[aioredis.Redis] = None

    async def _get_client(self) -> aioredis.Redis:
        if not self._redis:
            self._redis = await aioredis.from_url(
                settings.REDIS_URL, encoding="utf-8", decode_responses=True
            )
        return self._redis

    async def get(self, key: str) -> Optional[str]:
        try:
            client = await self._get_client()
            return await client.get(key)
        except Exception:
            return None

    async def set(self, key: str, value: str, ttl: int = None) -> None:
        try:
            client = await self._get_client()
            await client.set(key, value, ex=ttl or settings.CACHE_TTL)
        except Exception:
            pass

    async def delete(self, key: str) -> None:
        try:
            client = await self._get_client()
            await client.delete(key)
        except Exception:
            pass

    async def invalidate_pattern(self, pattern: str) -> None:
        try:
            client = await self._get_client()
            keys = await client.keys(pattern)
            if keys:
                await client.delete(*keys)
        except Exception:
            pass

    async def publish(self, channel: str, message: str) -> None:
        try:
            client = await self._get_client()
            await client.publish(channel, message)
        except Exception:
            pass
