"""
RAG Test Harness — Notifications Service
WebSocket-based real-time notifications and Redis pub/sub listener.
"""

import json
from typing import Any

import structlog
import redis.asyncio as aioredis
from fastapi import WebSocket

from app.config import get_settings

logger = structlog.get_logger()
settings = get_settings()


class NotificationManager:
    """Manages WebSocket connections and Redis pub/sub for real-time alerts."""

    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self._redis: aioredis.Redis | None = None
        self._pubsub = None
        self._running = False

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("WebSocket connected", total=len(self.active_connections))

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info("WebSocket disconnected", total=len(self.active_connections))

    async def broadcast(self, message: dict[str, Any]):
        """Broadcast a message to all connected WebSocket clients."""
        text = json.dumps(message, default=str)
        for connection in self.active_connections[:]:
            try:
                await connection.send_text(text)
            except Exception:
                self.active_connections.remove(connection)

    async def publish(self, channel: str, message: dict[str, Any]):
        """Publish a message to a Redis channel."""
        if self._redis is None:
            self._redis = aioredis.from_url(settings.redis_url)
        await self._redis.publish(channel, json.dumps(message, default=str))

    async def start_redis_listener(self):
        """Listen for messages on the 'notifications' Redis channel and broadcast them."""
        try:
            self._redis = aioredis.from_url(settings.redis_url)
            self._pubsub = self._redis.pubsub()
            await self._pubsub.subscribe("notifications")
            self._running = True

            logger.info("Redis notification listener started")
            async for message in self._pubsub.listen():
                if not self._running:
                    break
                if message["type"] == "message":
                    data = json.loads(message["data"])
                    await self.broadcast(data)
        except Exception as e:
            logger.error("Redis listener error", error=str(e))

    async def stop_redis_listener(self):
        self._running = False
        if self._pubsub:
            await self._pubsub.unsubscribe("notifications")


# Global instance
manager = NotificationManager()
