# ----------------- CRUD OPERATIONS -----------------
from sqlalchemy.orm import Session
from models import BucketItem
from schemas import BucketItemCreate, BucketItemUpdate
from datetime import datetime
from typing import List, Optional

def get_item_by_name(db: Session, name: str) -> Optional[BucketItem]:
    return db.query(BucketItem).filter(BucketItem.name.ilike(name)).first()

def get_item(db: Session, item_id: int) -> Optional[BucketItem]:
    return db.query(BucketItem).filter(BucketItem.id == item_id).first()

def list_items(db: Session, skip: int = 0, limit: int = 100) -> List[BucketItem]:
    return db.query(BucketItem).offset(skip).limit(limit).all()

def create_item(db: Session, item_in: BucketItemCreate) -> BucketItem:
    # ensure "watched" removes from priority
    if item_in.watch_status and item_in.watch_status.lower() in ("completed","watched"):
        item_in.priority_watch = False

    db_item = BucketItem(
        name=item_in.name,
        type=item_in.type,
        country=item_in.country,
        genre=item_in.genre,
        director=item_in.director,
        actors=item_in.actors,
        awards=item_in.awards,
        released_on=item_in.released_on,
        added_to_list_on=datetime.utcnow(),
        watch_date=item_in.watch_date,
        watch_status=item_in.watch_status,
        rating=item_in.rating,
        notes=item_in.notes,
        priority_watch=item_in.priority_watch,
        industry=item_in.industry
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

def update_item(db: Session, db_obj: BucketItem, updates: BucketItemUpdate) -> BucketItem:
    for field, value in updates.dict(exclude_unset=True).items():
        if field == "watch_status" and value and value.lower() in ("completed","watched"):
            setattr(db_obj, "priority_watch", False)
        setattr(db_obj, field, value)
    db.commit()
    db.refresh(db_obj)
    return db_obj

def delete_item(db: Session, db_obj: BucketItem):
    db.delete(db_obj)
    db.commit()
    return
