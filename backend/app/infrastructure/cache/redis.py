from __future__ import annotations

import json
import logging
from collections.abc import AsyncGenerator
from typing import Any, Optional

from redis.asyncio import ConnectionPool, Redis
from redis.asyncio.client import Pipeline

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisManager:
    _instance: Optional[RedisManager] = None
    _pool: Optional[ConnectionPool] = None
    _client: Optional[Redis] = None

    def __new__(cls) -> RedisManager:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    async def initialize(self) -> None:
        if self._client is not None:
            return
        self._pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=50,
            socket_keepalive=True,
            socket_connect_timeout=5,
            retry_on_timeout=True,
        )
        self._client = Redis.from_pool(self._pool)
        logger.info("Redis connection pool initialized")

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None
        if self._pool:
            await self._pool.aclose()
            self._pool = None
        logger.info("Redis connection pool closed")

    @property
    def client(self) -> Redis:
        if self._client is None:
            raise RuntimeError("RedisManager not initialized. Call initialize() first.")
        return self._client

    async def get(self, key: str) -> Optional[Any]:
        val = await self.client.get(key)
        if val is None:
            return None
        try:
            return json.loads(val)
        except (json.JSONDecodeError, TypeError):
            return val

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        serialized = json.dumps(value, default=str) if not isinstance(value, (str, bytes)) else value
        if ttl is not None:
            return await self.client.set(key, serialized, ex=ttl)
        return await self.client.set(key, serialized)

    async def delete(self, *keys: str) -> int:
        return await self.client.delete(*keys)

    async def exists(self, key: str) -> bool:
        return await self.client.exists(key) > 0

    async def expire(self, key: str, ttl: int) -> bool:
        return await self.client.expire(key, ttl)

    async def incr(self, key: str, amount: int = 1) -> int:
        return await self.client.incr(key, amount)

    async def setnx(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        serialized = json.dumps(value, default=str) if not isinstance(value, (str, bytes)) else value
        result = await self.client.setnx(key, serialized)
        if result and ttl is not None:
            await self.client.expire(key, ttl)
        return bool(result)

    def pipeline(self) -> Pipeline:
        return self.client.pipeline()

    async def flush_all(self) -> None:
        await self.client.flushall()

    async def health_check(self) -> bool:
        try:
            return bool(await self.client.ping())
        except Exception:
            logger.exception("Redis health check failed")
            return False


redis_manager = RedisManager()


async def get_redis() -> AsyncGenerator[RedisManager, None]:
    if redis_manager._client is None:
        await redis_manager.initialize()
    yield redis_manager
