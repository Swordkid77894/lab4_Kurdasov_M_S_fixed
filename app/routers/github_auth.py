from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.database import get_db
from app.auth import verify_password, get_password_hash, create_access_token, create_refresh_token
from app.models import User, RefreshSession
from app.schemas import UserCreate, UserLogin, Token, UserResponse, RefreshSessionResponse
from app.dependencies import get_current_user, get_user_agent
from app.config import settings
from app.cache_utils import CacheManager  # Добавляем кэширование пользователей
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    # Check if user already exists
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        username=user_data.username,
        hashed_password=hashed_password
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # 🔥 ИСПРАВЛЕНИЕ: Используем правильные поля пользователя
    user_cache_data = {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "is_verified_author": user.is_verified_author,  # Правильное поле
        "is_admin": user.is_admin,  # Правильное поле
        "is_active": True  # Добавляем поле для совместимости
    }
    await CacheManager.cache_user(user_cache_data)
    logger.info(f"User {user.id} registered and cached in Redis")
    
    return user

@router.post("/login", response_model=Token)
async def login(
    user_data: UserLogin,
    db: Session = Depends(get_db),
    user_agent: str = Depends(get_user_agent)
):
    user = db.query(User).filter(User.email == user_data.email).first()
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # 🔥 ИСПРАВЛЕНИЕ: Используем правильные поля пользователя
    user_cache_data = {
        "id": user.id,
        "email": user.email,
        "username": user.username,
        "is_verified_author": user.is_verified_author,  # Правильное поле
        "is_admin": user.is_admin,  # Правильное поле
        "is_active": True  # Добавляем поле для совместимости
    }
    await CacheManager.cache_user(user_cache_data)
    
    # Create tokens
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"user_id": user.id}, expires_delta=access_token_expires
    )
    refresh_token = create_refresh_token()
    
    # Create refresh session
    refresh_session = RefreshSession(
        user_id=user.id,
        refresh_token=refresh_token,
        user_agent=user_agent,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    
    db.add(refresh_session)
    db.commit()
    
    # 🔥 ИСПРАВЛЕНИЕ: Добавляем created_at в сессию
    session_data = {
        "session_id": refresh_token,
        "user_id": user.id,
        "user_agent": user_agent,
        "expires_at": refresh_session.expires_at.isoformat(),
        "created_at": datetime.utcnow().isoformat()  # Добавляем дату создания
    }
    await CacheManager.cache_session(session_data)
    
    logger.info(f"User {user.id} logged in, data cached in Redis")
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )

@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str,
    db: Session = Depends(get_db),
    user_agent: str = Depends(get_user_agent)
):
    # Сначала проверяем кэш сессий
    cached_session = await CacheManager.get_cached_session(refresh_token)
    if cached_session:
        logger.info(f"Refresh session found in cache for token")
        user_id = cached_session["user_id"]
    else:
        # Если нет в кэше - проверяем БД
        session = db.query(RefreshSession).filter(
            RefreshSession.refresh_token == refresh_token,
            RefreshSession.expires_at > datetime.utcnow()
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        user_id = session.user_id
    
    # Create new tokens
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"user_id": user_id}, expires_delta=access_token_expires
    )
    new_refresh_token = create_refresh_token()
    
    # Update refresh session в БД
    session = db.query(RefreshSession).filter(RefreshSession.refresh_token == refresh_token).first()
    if session:
        session.refresh_token = new_refresh_token
        session.user_agent = user_agent
        session.expires_at = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        db.commit()
    
    # 🔥 ИСПРАВЛЕНИЕ: Добавляем created_at в новую сессию
    new_session_data = {
        "session_id": new_refresh_token,
        "user_id": user_id,
        "user_agent": user_agent,
        "expires_at": session.expires_at.isoformat() if session else None,
        "created_at": datetime.utcnow().isoformat()  # Добавляем дату создания
    }
    await CacheManager.cache_session(new_session_data)
    
    # Удаляем старую сессию из кэша
    await CacheManager.delete_session(refresh_token)
    
    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer"
    )

@router.post("/logout")
async def logout(refresh_token: str, db: Session = Depends(get_db)):
    session = db.query(RefreshSession).filter(RefreshSession.refresh_token == refresh_token).first()
    if session:
        db.delete(session)
        db.commit()
    
    # Удаляем сессию из кэша
    await CacheManager.delete_session(refresh_token)
    logger.info(f"Session invalidated in cache for logout")
    
    return {"message": "Successfully logged out"}

@router.get("/sessions", response_model=list[RefreshSessionResponse])
async def get_my_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 🔥 КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Используем Redis вместо БД
    cached_sessions = await CacheManager.get_user_sessions(current_user.id)
    
    # Конвертируем в формат Response
    sessions = []
    for session_data in cached_sessions:
        sessions.append(RefreshSessionResponse(
            id=0,  # В Redis нет ID, используем заглушку
            user_agent=session_data.get("user_agent", ""),
            created_at=datetime.fromisoformat(session_data.get("created_at", datetime.utcnow().isoformat())),
            expires_at=datetime.fromisoformat(session_data.get("expires_at", datetime.utcnow().isoformat()))
        ))
    
    logger.info(f"Retrieved {len(sessions)} sessions from Redis for user {current_user.id}")
    return sessions

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    # 🔥 ИСПРАВЛЕНИЕ: Используем правильные поля пользователя
    user_cache_data = {
        "id": current_user.id,
        "email": current_user.email,
        "username": current_user.username,
        "is_verified_author": current_user.is_verified_author,  # Правильное поле
        "is_admin": current_user.is_admin,  # Правильное поле
        "is_active": True  # Добавляем поле для совместимости
    }
    await CacheManager.cache_user(user_cache_data)
    
    return current_user