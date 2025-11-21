from .auth import router as auth_router
from .github_auth import router as github_auth_router
from .news import router as news_router
from .comments import router as comments_router
from .admin import router as admin_router

__all__ = [
    "auth_router",
    "github_auth_router", 
    "news_router",
    "comments_router",
    "admin_router"
]
