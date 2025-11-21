# Работа №4: Кэширование с использованием Redis

## 📋 Описание работы

Реализация системы кэширования для веб-приложения на FastAPI с использованием Redis. Кэширование применяется для новостей, пользователей и сессий с целью повышения производительности и уменьшения нагрузки на базу данных.

## 🎯 Цели работы

- ✅ Реализовать теплый кэш новостей с TTL 5 минут
- ✅ Перенести информацию о сессиях пользователей в Redis
- ✅ Кэшировать данные пользователей для быстрой проверки авторизации
- ✅ Обеспечить логирование операций с кэшем

## 🏗️ Архитектура решения
FastAPI App
│
├── Запрос новостей
│ ├── Проверка Redis (ключ: news:{skip}:{limit})
│ ├── Cache HIT → возврат данных из Redis
│ └── Cache MISS → запрос к PostgreSQL → сохранение в Redis
│
├── Запрос пользователя
│ ├── Проверка Redis (ключ: user:{user_id})
│ ├── Cache HIT → возврат безопасных данных
│ └── Cache MISS → запрос к PostgreSQL → сохранение в Redis
│
└── Работа с сессиями
├── Создание сессии → сохранение в Redis
├── Проверка сессии → чтение из Redis
└── Удаление сессии → удаление из Redis


## 📁 Структура файлов

### Основные компоненты:

1. **`app/redis.py`** - Клиент Redis с асинхронной поддержкой
2. **`app/cache_utils.py`** - Менеджер кэширования (CacheManager)
3. **`app/config.py`** - Конфигурация Redis и TTL
4. **`app/routers/news.py`** - Роутер новостей с кэшированием
5. **`app/routers/auth.py`** - Роутер аутентификации с кэшированием
6. **`docker-compose.yml`** - Конфигурация Redis контейнера

## 🔧 Ключевые особенности

1.  Кэширование новостей

```python
# Получение новости с кэшированием
async def get_news(news_id: int, db: Session = Depends(get_db)):
    # Сначала проверяем кэш
    cached_news = await CacheManager.get_cached_news_item(news_id)
    if cached_news:
        logger.info(f"Cache HIT for news item: {news_id}")
        return cached_news
    
    # Если нет в кэше - запрос к БД
    news = db.query(News).filter(News.id == news_id).first()
    
    # Сохраняем в кэш на 5 минут
    await CacheManager.cache_news_item(news_data, news_id)
    return news

2. Кэширование пользователей

# Безопасное кэширование данных пользователя
safe_user_data = {
    "id": user.id,
    "email": user.email,
    "username": user.username, 
    "role": user.role,
    "is_active": user.is_active
    # Пароль НЕ кэшируется!
}
await CacheManager.cache_user(safe_user_data)

3. Кэширование сессий
# При логине кэшируем сессию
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

Cache HIT - данные получены из кэша

Cache MISS - данные получены из БД и закэшированы

News cached - новость сохранена в кэш

User cached - пользователь закэширован

Session cached - сессия сохранена в кэш

🔄 Инвалидация кэша
Кэш автоматически инвалидируется при:

Создании новой новости

Обновлении существующей новости

Удалении новости

Выходе пользователя (для сессий)

🛠️ Технологии
FastAPI - веб-фреймворк

Redis - кэш-хранилище

SQLAlchemy - ORM

Docker - контейнеризация

Python 3.10+ - язык программирования

✅ Результаты
Ускорение ответов API для часто запрашиваемых данных

Уменьшение нагрузки на базу данных

Прозрачное кэширование с логированием

Поддержка асинхронных операций

Готовность к масштабированию

