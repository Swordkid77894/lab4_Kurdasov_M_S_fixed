from fastapi import Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import verify_token
from app.models import User, News, Comment
from app.schemas import TokenData
from app.cache_utils import CacheManager  # ДОБАВЛЯЕМ ИМПОРТ
import logging

logger = logging.getLogger(__name__)

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload.get("user_id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )
    
    # 🔥 ИСПРАВЛЕНИЕ: Сначала проверяем кэш
    cached_user = await CacheManager.get_cached_user(user_id)
    if cached_user:
        logger.info(f"✅ Cache HIT for user {user_id} in get_current_user")
        # Создаем объект User из кэшированных данных
        user = User(
            id=cached_user["id"],
            email=cached_user["email"],
            username=cached_user["username"],
            is_verified_author=cached_user.get("is_verified_author", False),
            is_admin=cached_user.get("is_admin", False)
        )
        return user
    
    # 🔥 Если нет в кэше - запрос к БД
    logger.info(f"📥 Cache MISS for user {user_id}, querying database")
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    # 🔥 Сохраняем пользователя в кэш для будущих запросов
    user_cache_data = {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "is_verified_author": user.is_verified_author,
        "is_admin": user.is_admin,
        "is_active": True  # Добавляем поле для совместимости
    }
    await CacheManager.cache_user(user_cache_data)
    logger.info(f"✅ User {user_id} cached from get_current_user")
    
    return user

# Остальные функции остаются без изменений...
def get_current_verified_author(current_user: User = Depends(get_current_user)):
    if not current_user.is_verified_author and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not a verified author"
        )
    return current_user

def get_current_admin(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user

async def get_user_agent(user_agent: str = Header(None)):
    return user_agent or "unknown"

# Dependency для проверки прав на редактирование новости
def check_news_ownership(
    news_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    news = db.query(News).filter(News.id == news_id).first()
    if not news:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="News not found"
        )
    
    if news.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to edit this news"
        )
    
    return news

# Dependency для проверки прав на редактирование комментария
def check_comment_ownership(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found"
        )
    
    if comment.author_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to edit this comment"
        )
    
    return comment