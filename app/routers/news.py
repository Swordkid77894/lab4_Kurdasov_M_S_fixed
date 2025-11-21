from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, News
from app.schemas import NewsCreate, NewsUpdate, NewsResponse
from app.dependencies import get_current_user, get_current_verified_author, check_news_ownership
from app.cache_utils import CacheManager  # Используем наш CacheManager
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/news", tags=["news"])

@router.get("/", response_model=list[NewsResponse])
async def get_news_list(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    # Кэшируем списки новостей с пагинацией
    cache_key = f"news_list:{skip}:{limit}"
    
    # Проверяем кэш
    cached_news = await CacheManager.get_cached_news(skip, limit)
    if cached_news:
        logger.info(f"News list {skip}-{limit} retrieved from Redis cache")
        return cached_news
    
    # Если нет в кэше - берем из БД
    logger.info(f"Cache miss for news list {skip}-{limit}, querying database")
    news = db.query(News).offset(skip).limit(limit).all()
    
    # Конвертируем в словари для кэширования
    news_data = [
        {
            "id": item.id,
            "title": item.title,
            "content": item.content,
            "author_id": item.author_id,
            "created_at": item.created_at.isoformat() if item.created_at else None,
            "updated_at": item.updated_at.isoformat() if item.updated_at else None
        }
        for item in news
    ]
    
    # Сохраняем в кэш на 5 минут
    await CacheManager.cache_news(news_data, skip, limit)
    logger.info(f"News list {skip}-{limit} cached in Redis")
    
    return news

@router.get("/{news_id}", response_model=NewsResponse)
async def get_news(news_id: int, db: Session = Depends(get_db)):
    # Сначала проверяем кэш
    cached_news = await CacheManager.get_cached_news_item(news_id)
    if cached_news:
        logger.info(f"News {news_id} retrieved from Redis cache")
        return NewsResponse(**cached_news)
    
    # Если нет в кэше - берем из БД
    logger.info(f"Cache miss for news {news_id}, querying database")
    news = db.query(News).filter(News.id == news_id).first()
    if not news:
        raise HTTPException(status_code=404, detail="News not found")
    
    # Подготавливаем данные для кэша
    news_data = {
        "id": news.id,
        "title": news.title,
        "content": news.content,
        "author_id": news.author_id,
        "created_at": news.created_at.isoformat() if news.created_at else None,
        "updated_at": news.updated_at.isoformat() if news.updated_at else None
    }
    
    # Сохраняем в кэш на 5 минут
    await CacheManager.cache_news_item(news_data, news_id)
    logger.info(f"News {news_id} retrieved from database and cached in Redis")
    
    return news

@router.post("/", response_model=NewsResponse)
async def create_news(
    news_data: NewsCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_verified_author)
):
    news = News(
        title=news_data.title,
        content=news_data.content,
        author_id=current_user.id
    )
    
    db.add(news)
    db.commit()
    db.refresh(news)
    
    # При создании новости сразу закэшируем
    news_cache_data = {
        "id": news.id,
        "title": news.title,
        "content": news.content,
        "author_id": news.author_id,
        "created_at": news.created_at.isoformat() if news.created_at else None,
        "updated_at": news.updated_at.isoformat() if news.updated_at else None
    }
    
    await CacheManager.cache_news_item(news_cache_data, news.id)
    
    # Инвалидируем кэш списков новостей
    await CacheManager.invalidate_news_cache()
    logger.info(f"New news {news.id} created and cache invalidated")
    
    return news

@router.put("/{news_id}", response_model=NewsResponse)
async def update_news(
    news_data: NewsUpdate,
    news: News = Depends(check_news_ownership),
    db: Session = Depends(get_db)
):
    # Обновляем данные
    if news_data.title is not None:
        news.title = news_data.title
    if news_data.content is not None:
        news.content = news_data.content
    
    db.commit()
    db.refresh(news)
    
    # Обновляем кэш этой новости
    updated_news_data = {
        "id": news.id,
        "title": news.title,
        "content": news.content,
        "author_id": news.author_id,
        "created_at": news.created_at.isoformat() if news.created_at else None,
        "updated_at": news.updated_at.isoformat() if news.updated_at else None
    }
    
    await CacheManager.cache_news_item(updated_news_data, news.id)
    
    # Инвалидируем кэш списков новостей
    await CacheManager.invalidate_news_cache()
    logger.info(f"News {news.id} updated and cache refreshed")
    
    return news

@router.delete("/{news_id}")
async def delete_news(
    news: News = Depends(check_news_ownership),
    db: Session = Depends(get_db)
):
    news_id = news.id
    
    db.delete(news)
    db.commit()
    
    # Удаляем из кэша
    await CacheManager.delete_news_item_cache(news_id)
    
    # Инвалидируем кэш списков новостей
    await CacheManager.invalidate_news_cache()
    logger.info(f"News {news_id} deleted and removed from cache")
    
    return {"message": "News deleted successfully"}