import asyncio
import logging
from app.redis import redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_redis_connection():
    """Тест подключения к Redis после установки Docker"""
    print("🧪 Тестируем подключение к Redis...")
    
    try:
        # Инициализируем Redis
        await redis_client.init_redis()
        print("✅ Redis подключен успешно!")
        
        # Тест записи
        redis_conn = redis_client.get_client()
        await redis_conn.set("docker_test", "redis_is_working_with_docker", ex=60)
        print("✅ Запись в Redis работает!")
        
        # Тест чтения
        value = await redis_conn.get("docker_test")
        print(f"✅ Чтение из Redis работает: {value}")
        
        # Тест кэширования новостей
        from app.cache_utils import CacheManager
        
        test_news = [{"id": 1, "title": "Docker Test News", "content": "Redis работает с Docker!"}]
        await CacheManager.cache_news(test_news)
        cached = await CacheManager.get_cached_news(0, 10)
        print(f"✅ Кэширование новостей работает: {cached}")
        
        await redis_client.close_redis()
        print("🎉 ВСЁ РАБОТАЕТ! Можно запускать приложение!")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        print("💡 Проверь что:")
        print("   1. Docker Desktop запущен")
        print("   2. WSL обновлен (wsl --update)")
        print("   3. Redis контейнер запущен (docker-compose up redis -d)")

if __name__ == "__main__":
    asyncio.run(test_redis_connection())