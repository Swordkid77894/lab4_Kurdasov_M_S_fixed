import redis.asyncio as redis
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self):
        self.redis_client = None
        self.is_connected = False
    
    async def init_redis(self):
        """Инициализация Redis подключения"""
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD or None,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,  # Таймаут 5 секунд
                retry_on_timeout=True
            )
            # Проверяем подключение
            await self.redis_client.ping()
            self.is_connected = True
            logger.info("✅ Redis client initialized successfully")
            return self.redis_client
        except Exception as e:
            logger.error(f"❌ Failed to initialize Redis: {e}")
            self.is_connected = False
            raise
    
    async def close_redis(self):
        """Закрытие Redis подключения"""
        if self.redis_client:
            await self.redis_client.aclose()
            self.is_connected = False
            logger.info("✅ Redis client closed")
    
    def get_client(self):
        """Получение Redis клиента"""
        if not self.redis_client or not self.is_connected:
            raise RuntimeError("Redis client not initialized or not connected")
        return self.redis_client

# Глобальный экземпляр
redis_client = RedisClient()

async def get_redis():
    return redis_client.get_client()