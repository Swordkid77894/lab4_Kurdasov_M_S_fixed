from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Comment
from app.schemas import CommentCreate, CommentUpdate, CommentResponse
from app.dependencies import get_current_user, check_comment_ownership

router = APIRouter(prefix="/comments", tags=["comments"])

@router.post("/", response_model=CommentResponse)
def create_comment(
    comment_data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    comment = Comment(
        content=comment_data.content,
        author_id=current_user.id,
        news_id=comment_data.news_id
    )
    
    db.add(comment)
    db.commit()
    db.refresh(comment)
    
    return comment

@router.put("/{comment_id}", response_model=CommentResponse)
def update_comment(
    comment_data: CommentUpdate,
    comment: Comment = Depends(check_comment_ownership),
    db: Session = Depends(get_db)
):
    comment.content = comment_data.content
    
    db.commit()
    db.refresh(comment)
    
    return comment

@router.delete("/{comment_id}")
def delete_comment(
    comment: Comment = Depends(check_comment_ownership),
    db: Session = Depends(get_db)
):
    db.delete(comment)
    db.commit()
    
    return {"message": "Comment deleted successfully"}