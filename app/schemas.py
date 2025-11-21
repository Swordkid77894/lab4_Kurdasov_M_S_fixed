from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# User schemas
class UserBase(BaseModel):
    email: str
    username: str

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(UserBase):
    id: int
    is_verified_author: bool
    is_admin: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Token schemas
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[int] = None

# News schemas
class NewsBase(BaseModel):
    title: str
    content: str

class NewsCreate(NewsBase):
    pass

class NewsUpdate(NewsBase):
    pass

class NewsResponse(NewsBase):
    id: int
    author_id: int
    created_at: datetime
    updated_at: datetime
    author: UserResponse
    
    class Config:
        from_attributes = True

# Comment schemas
class CommentBase(BaseModel):
    content: str

class CommentCreate(CommentBase):
    news_id: int

class CommentUpdate(CommentBase):
    pass

class CommentResponse(CommentBase):
    id: int
    author_id: int
    news_id: int
    created_at: datetime
    updated_at: datetime
    author: UserResponse
    
    class Config:
        from_attributes = True

# Session schemas
class RefreshSessionResponse(BaseModel):
    id: int
    user_agent: str
    created_at: datetime
    expires_at: datetime
    
    class Config:
        from_attributes = True