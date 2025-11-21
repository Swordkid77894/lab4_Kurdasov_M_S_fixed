# News API - Система новостей с авторизацией

## 🚀 Быстрый старт

### Установка и запуск:
```bash
# 1. Клонировать репозиторий
git clone <your-repo-url>
cd news_api

# 2. Установить зависимости
pip install -r requirements.txt

# 3. Настроить окружение
cp .env.example .env
# Отредактируйте .env при необходимости

# 4. Создать базу данных
python -c "from app.database import engine; from app.models import Base; Base.metadata.create_all(bind=engine); print('✅ База создана!')"

# 5. Запустить сервер
uvicorn main:app --reload --port 8000