from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import CurrentAdmin, CurrentUser
from app.models import Announcement
from app.schemas import AnnouncementCreate, AnnouncementOut

router = APIRouter(prefix="/api/announcements", tags=["announcements"])


@router.get("", response_model=list[AnnouncementOut])
def list_announcements(user: CurrentUser, db: Session = Depends(get_db)):
    items = db.scalars(
        select(Announcement)
        .options(joinedload(Announcement.author))
        .order_by(Announcement.created_at.desc(), Announcement.id.desc())
    ).all()
    return [AnnouncementOut.model_validate(item) for item in items]


@router.post("", response_model=AnnouncementOut, status_code=201)
def create_announcement(data: AnnouncementCreate, admin: CurrentAdmin, db: Session = Depends(get_db)):
    item = Announcement(title=data.title, text=data.text, author_id=admin.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return AnnouncementOut.model_validate(item)


@router.delete("/{announcement_id}", status_code=204)
def delete_announcement(announcement_id: int, admin: CurrentAdmin, db: Session = Depends(get_db)):
    item = db.get(Announcement, announcement_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Оповещение не найдено")
    db.delete(item)
    db.commit()
