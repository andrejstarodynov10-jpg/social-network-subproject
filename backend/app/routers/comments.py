from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser
from app.models import Comment

router = APIRouter(prefix="/api/comments", tags=["comments"])


@router.delete("/{comment_id}", status_code=204)
def delete_comment(comment_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    """Один адрес удаления и для комментариев к постам, и для комментариев к новостям."""
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Комментарий не найден")
    if user.role != "admin" and comment.author_id != user.id:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    db.delete(comment)
    db.commit()
