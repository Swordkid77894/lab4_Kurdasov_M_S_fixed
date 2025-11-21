from fastapi import FastAPI
from contextlib import asynccontextmanager
import logging
from app.redis import redis_client

# Прямые импорты каждого роутера
from app.routers.news import router as news_router
from app.routers.auth import router as auth_router
from app.routers.github_auth import router as github_auth_router
from app.routers.comments import router as comments_router
from app.routers.admin import router as admin_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    try:
        await redis_client.init_redis()
        logger.info("✅ Redis connected successfully")
    except Exception as e:
        logger.error(f"❌ Redis connection failed: {e}")
        # Приложение все равно запустится, но без Redis
    
    yield
    
    # Shutdown
    await redis_client.close_redis()

app = FastAPI(lifespan=lifespan, title="News API with Redis Cache")

# Подключаем ВСЕ роутеры
app.include_router(news_router)
app.include_router(auth_router)
app.include_router(github_auth_router)
app.include_router(comments_router)
app.include_router(admin_router)

@app.get("/")
def read_root():
    return {"message": "🚀 News API with Redis Cache is running!"}

@app.get("/health")
async def health_check():
    try:
        redis_conn = redis_client.get_client()
        await redis_conn.ping()
        redis_status = "connected"
    except:
        redis_status = "disconnected"
    
    return {
        "status": "healthy", 
        "redis": redis_status,
        "message": "API is running with Redis caching"
    }

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting News API with Redis Cache...")
    print("📍 Endpoints:")
    print("   GET /              - Основная страница")
    print("   GET /health        - Проверка здоровья")
    print("   GET /news/         - Новости (с кэшированием)")
    print("   GET /news/{id}     - Конкретная новость")
    print("   POST /auth/login   - Авторизация")
    print("   GET /auth/github/login - GitHub OAuth")
    print("🌐 Server: http://localhost:8000")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
