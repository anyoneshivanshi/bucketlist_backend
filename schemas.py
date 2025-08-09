# ----------------- Pydantic SCHEMAS -----------------
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import date, datetime

class BucketItemBase(BaseModel):
    name: str = Field(..., example="Inception")
    type: Optional[str] = None
    country: Optional[str] = None
    genre: Optional[str] = None
    director: Optional[str] = None
    actors: Optional[str] = None
    awards: Optional[str] = None
    released_on: Optional[date] = None
    watch_date: Optional[date] = None
    watch_status: Optional[str] = "Not Watched"
    rating: Optional[float] = None
    notes: Optional[str] = None
    priority_watch: Optional[bool] = False
    industry: Optional[str] = None

class BucketItemCreate(BucketItemBase):
    pass

class BucketItemUpdate(BaseModel):
    type: Optional[str] = None
    country: Optional[str] = None
    genre: Optional[str] = None
    director: Optional[str] = None
    actors: Optional[str] = None
    awards: Optional[str] = None
    released_on: Optional[date] = None
    watch_date: Optional[date] = None
    watch_status: Optional[str] = None
    rating: Optional[float] = None
    notes: Optional[str] = None
    priority_watch: Optional[bool] = None
    industry: Optional[str] = None

class BucketItemOut(BucketItemBase):
    id: int
    added_to_list_on: datetime

    class Config:
        from_attributes = True
