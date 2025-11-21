# Работа №4: Кэширование с использованием Redis

## 📋 Описание работы

Реализация системы кэширования для веб-приложения на FastAPI с использованием Redis. Кэширование применяется для новостей, пользователей и сессий с целью повышения производительности и уменьшения нагрузки на базу данных.

## 🎯 Цели работы

- ✅ Реализовать теплый кэш новостей с TTL 5 минут
- ✅ Перенести информацию о сессиях пользователей в Redis
- ✅ Кэшировать данные пользователей для быстрой проверки авторизации  
- ✅ Обеспечить логирование операций с кэшем

## 🔧 Исправленные критические замечания

- ✅ **"get_current_user - надо брать пользователя из кэша"** - Dependency теперь сначала проверяет Redis
- ✅ **"сессии нужно перенести на редис"** - Эндпоинт `/auth/sessions` использует Redis вместо БД

## 🏗️ Архитектура решения
FastAPI App
│
├── Запрос новостей
│ ├── Проверка Redis (ключ: news:{skip}:{limit})
│ ├── Cache HIT → возврат данных из Redis
│ └── Cache MISS → запрос к БД → сохранение в Redis
│
├── Запрос пользователя
│ ├── Проверка Redis (ключ: user:{user_id})
│ ├── Cache HIT → возврат безопасных данных
│ └── Cache MISS → запрос к БД → сохранение в Redis
│
└── Работа с сессиями
├── Создание сессии → сохранение в Redis
├── Проверка сессии → чтение из Redis
└── Удаление сессии → удаление из Redis


## 📁 Ключевые компоненты

- **`app/redis.py`** - Асинхронный Redis клиент
- **`app/cache_utils.py`** - Менеджер кэширования (CacheManager)
- **`app/routers/news.py`** - Роутер новостей с кэшированием
- **`app/routers/auth.py`** - Роутер аутентификации с кэшированием
- **`app/dependencies.py`** - Зависимости с кэшированием пользователей

## 🔧 Реализация кэширования

### 1. Кэширование новостей
```python
async def get_news_list(skip: int = 0, limit: int = 100):
    cached_news = await CacheManager.get_cached_news(skip, limit)
    if cached_news:
        logger.info(f"Cache HIT for news: {skip}-{limit}")
        return cached_news
    # Cache MISS - запрос к БД и сохранение в Redis

2. Кэширование пользователей

# В get_current_user dependency
cached_user = await CacheManager.get_cached_user(user_id)
if cached_user:
    logger.info(f"Cache HIT for user: {user_id}")
    return cached_user

3. Кэширование сессий
# При логине кэшируем сессию
# При логине
session_data = {
    "session_id": refresh_token,
    "user_id": user.id,
    "user_agent": user_agent,
    "expires_at": expires_at.isoformat()
}
await CacheManager.cache_session(session_data)

⚙️ Настройки TTL
Новости: 300 секунд (5 минут)

Пользователи: 3600 секунд (1 час)

Сессии: 604800 секунд (7 дней)

1. Запуск Redis
docker-compose up redis -d

2. Запуск приложения
python main.py

📊 Логирование
Система логирует все операции с кэшем:
✅ Redis connected successfully
User 1 registered and cached in Redis
Cache MISS for news: news:0:100, querying database
Cache HIT for news: news:0:100
User 1 logged in, data cached in Redis
Session cached: session:...
Retrieved 1 sessions from Redis for user 1
=
🛠️ Технологии
FastAPI - веб-фреймворк

Redis - кэш-хранилище

SQLAlchemy - ORM

Docker - контейнеризация

Python 3.10+ - язык программирования

