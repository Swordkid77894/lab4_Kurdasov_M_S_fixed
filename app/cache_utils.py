import json
import logging
from typing import Optional, Dict, Any
from app.redis import redis_client
from app.config import settings

logger = logging.getLogger(__name__)

class CacheManager:
    @staticmethod
    async def cache_news(news_data: list, skip: int = 0, limit: int = 10):
        """Кэширование списка новостей"""
        cache_key = f"news:{skip}:{limit}"
        try:
            await redis_client.get_client().setex(
                cache_key,
                settings.NEWS_CACHE_TTL,
                json.dumps(news_data)
            )
            logger.info(f"News cached with key: {cache_key}")
        except Exception as e:
            logger.error(f"Failed to cache news: {e}")

    @staticmethod
    async def get_cached_news(skip: int = 0, limit: int = 10) -> Optional[list]:
        """Получение новостей из кэша"""
        cache_key = f"news:{skip}:{limit}"
        try:
            cached_data = await redis_client.get_client().get(cache_key)
            if cached_data:
                logger.info(f"Cache HIT for news: {cache_key}")
                return json.loads(cached_data)
            logger.info(f"Cache MISS for news: {cache_key}")
            return None
        except Exception as e:
            logger.error(f"Failed to get cached news: {e}")
            return None

    @staticmethod
    async def cache_news_item(news_item: Dict[str, Any], news_id: int):
        """Кэширование отдельной новости"""
        cache_key = f"news_item:{news_id}"
        try:
            await redis_client.get_client().setex(
                cache_key,
                settings.NEWS_CACHE_TTL,
                json.dumps(news_item)
            )
            logger.info(f"News item {news_id} cached")
        except Exception as e:
            logger.error(f"Failed to cache news item: {e}")

    @staticmethod
    async def get_cached_news_item(news_id: int) -> Optional[Dict[str, Any]]:
        """Получение новости из кэша"""
        cache_key = f"news_item:{news_id}"
        try:
            cached_data = await redis_client.get_client().get(cache_key)
            if cached_data:
                logger.info(f"Cache HIT for news item: {news_id}")
                return json.loads(cached_data)
            logger.info(f"Cache MISS for news item: {news_id}")
            return None
        except Exception as e:
            logger.error(f"Failed to get cached news item: {e}")
            return None

    @staticmethod
    async def cache_user(user_data: Dict[str, Any]):
        """Кэширование данных пользователя (без чувствительной информации)"""
        safe_user_data = {
            "id": user_data.get("id"),
            "email": user_data.get("email"),
            "username": user_data.get("username"),
            "is_verified_author": user_data.get("is_verified_author", False),
            "is_admin": user_data.get("is_admin", False),
            "is_active": user_data.get("is_active", True)
        }
        cache_key = f"user:{safe_user_data['id']}"
        try:
            await redis_client.get_client().setex(
                cache_key,
                settings.USER_CACHE_TTL,
                json.dumps(safe_user_data)
            )
            logger.info(f"User {safe_user_data['id']} cached")
        except Exception as e:
            logger.error(f"Failed to cache user: {e}")

    @staticmethod
    async def get_cached_user(user_id: int) -> Optional[Dict[str, Any]]:
        """Получение пользователя из кэша"""
        cache_key = f"user:{user_id}"
        try:
            cached_data = await redis_client.get_client().get(cache_key)
            if cached_data:
                logger.info(f"Cache HIT for user: {user_id}")
                return json.loads(cached_data)
            logger.info(f"Cache MISS for user: {user_id}")
            return None
        except Exception as e:
            logger.error(f"Failed to get cached user: {e}")
            return None

    @staticmethod
    async def cache_session(session_data: Dict[str, Any]):
        """Кэширование сессии"""
        cache_key = f"session:{session_data.get('session_id')}"
        try:
            await redis_client.get_client().setex(
                cache_key,
                settings.SESSION_CACHE_TTL,
                json.dumps(session_data)
            )
            logger.info(f"Session cached: {cache_key}")
        except Exception as e:
            logger.error(f"Failed to cache session: {e}")

    @staticmethod
    async def get_cached_session(session_id: str) -> Optional[Dict[str, Any]]:
        """Получение сессии из кэша"""
        cache_key = f"session:{session_id}"
        try:
            cached_data = await redis_client.get_client().get(cache_key)
            if cached_data:
                logger.info(f"Cache HIT for session: {session_id}")
                return json.loads(cached_data)
            logger.info(f"Cache MISS for session: {session_id}")
            return None
        except Exception as e:
            logger.error(f"Failed to get cached session: {e}")
            return None

    @staticmethod
    async def delete_session(session_id: str):
        """Удаление сессии из кэша"""
        cache_key = f"session:{session_id}"
        try:
            await redis_client.get_client().delete(cache_key)
            logger.info(f"Session deleted: {cache_key}")
        except Exception as e:
            logger.error(f"Failed to delete session: {e}")

    @staticmethod
    async def invalidate_user_cache(user_id: int):
        """Инвалидация кэша пользователя"""
        cache_key = f"user:{user_id}"
        try:
            await redis_client.get_client().delete(cache_key)
            logger.info(f"User cache invalidated: {user_id}")
        except Exception as e:
            logger.error(f"Failed to invalidate user cache: {e}")

    # ДОБАВЛЕННЫЕ МЕТОДЫ:

    @staticmethod
    async def invalidate_news_cache():
        """Инвалидация всего кэша новостей"""
        try:
            # Получаем все ключи новостей
            keys = await redis_client.get_client().keys("news:*")
            if keys:
                await redis_client.get_client().delete(*keys)
                logger.info(f"News cache invalidated: {len(keys)} keys deleted")
            else:
                logger.info("No news cache keys found to invalidate")
        except Exception as e:
            logger.error(f"Failed to invalidate news cache: {e}")

    @staticmethod
    async def delete_news_item_cache(news_id: int):
        """Удаление конкретной новости из кэша"""
        cache_key = f"news_item:{news_id}"
        try:
            await redis_client.get_client().delete(cache_key)
            logger.info(f"News item cache deleted: {news_id}")
        except Exception as e:
            logger.error(f"Failed to delete news item cache: {e}")

    @staticmethod
    async def cache_user_verification(user_id: int, verification_data: Dict[str, Any]):
        """Кэширование данных верификации пользователя"""
        cache_key = f"user_verification:{user_id}"
        try:
            await redis_client.get_client().setex(
                cache_key,
                3600,  # 1 час TTL для верификации
                json.dumps(verification_data)
            )
            logger.info(f"User verification cached: {user_id}")
        except Exception as e:
            logger.error(f"Failed to cache user verification: {e}")

    @staticmethod
    async def get_cached_user_verification(user_id: int) -> Optional[Dict[str, Any]]:
        """Получение данных верификации из кэша"""
        cache_key = f"user_verification:{user_id}"
        try:
            cached_data = await redis_client.get_client().get(cache_key)
            if cached_data:
                logger.info(f"Cache HIT for user verification: {user_id}")
                return json.loads(cached_data)
            return None
        except Exception as e:
            logger.error(f"Failed to get cached user verification: {e}")
            return None

    @staticmethod
    async def delete_user_verification_cache(user_id: int):
        """Удаление кэша верификации пользователя"""
        cache_key = f"user_verification:{user_id}"
        try:
            await redis_client.get_client().delete(cache_key)
            logger.info(f"User verification cache deleted: {user_id}")
        except Exception as e:
            logger.error(f"Failed to delete user verification cache: {e}")

    @staticmethod
    async def get_cache_stats() -> Dict[str, Any]:
        """Получение статистики кэша"""
        try:
            redis_conn = redis_client.get_client()
            
            # Получаем все ключи
            all_keys = await redis_conn.keys("*")
            
            # Группируем по типам
            stats = {
                "total_keys": len(all_keys),
                "news_keys": len([k for k in all_keys if k.startswith("news:")]),
                "user_keys": len([k for k in all_keys if k.startswith("user:")]),
                "session_keys": len([k for k in all_keys if k.startswith("session:")]),
                "verification_keys": len([k for k in all_keys if k.startswith("user_verification:")])
            }
            
            return stats
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {"error": str(e)}

    # 🔥 НОВЫЙ МЕТОД ДЛЯ ПОЛУЧЕНИЯ СЕССИЙ ПОЛЬЗОВАТЕЛЯ
    @staticmethod
    async def get_user_sessions(user_id: int) -> list[Dict[str, Any]]:
        """Получение всех сессий пользователя из Redis"""
        try:
            redis_conn = redis_client.get_client()
            # Ищем все ключи сессий
            session_keys = await redis_conn.keys("session:*")
            user_sessions = []
            
            for key in session_keys:
                session_data = await redis_conn.get(key)
                if session_data:
                    session = json.loads(session_data)
                    if session.get("user_id") == user_id:
                        user_sessions.append(session)
            
            logger.info(f"Found {len(user_sessions)} sessions for user {user_id}")
            return user_sessions
        except Exception as e:
            logger.error(f"Failed to get user sessions: {e}")
            return []