import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models import RefreshSession

def clean_refresh_sessions():
    db = SessionLocal()
    try:
        # Удаляем все существующие сессии
        count = db.query(RefreshSession).delete()
        db.commit()
        print(f"✅ Удалено {count} refresh сессий из базы данных")
    except Exception as e:
        print(f"❌ Ошибка при очистке сессий: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    print("🧹 Очистка базы данных от конфликтующих сессий...")
    clean_refresh_sessions()
    print("🎉 Теперь можно тестировать логин заново!")