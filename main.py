# ----------------- APP INIT -----------------
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from models import SessionLocal, init_db
import crud, schemas
from dotenv import load_dotenv
import os
import requests
from typing import List, Optional
from datetime import datetime
from urllib.parse import quote_plus

load_dotenv()

# ----------------- CONFIG -----------------
OMDB_API_KEY = os.getenv("OMDB_API_KEY")
if not OMDB_API_KEY:
    raise RuntimeError("OMDB_API_KEY not set in environment")

# ----------------- APP INSTANCE -----------------
app = FastAPI(title="Bucket List API", version="1.0")

# ----------------- STARTUP DB INIT -----------------
@app.on_event("startup")
def startup():
    init_db()

# ----------------- DEPENDENCY: DB SESSION -----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ----------------- HELPERS -----------------
def fetch_from_omdb(title: str):
    # ----------------- OMDB QUERY -----------------
    q = quote_plus(title)
    url = f"http://www.omdbapi.com/?t={q}&apikey={OMDB_API_KEY}&plot=short"
    resp = requests.get(url, timeout=10)
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="OMDb request failed")
    payload = resp.json()
    if payload.get("Response", "False") == "False":
        # ----------------- CLEAR ERROR WHEN NOT FOUND -----------------
        raise HTTPException(status_code=404, detail=f"OMDb: {payload.get('Error', 'Not found')}")
    # ----------------- MAP FIELDS -----------------
    result = {
        "name": payload.get("Title"),
        "type": payload.get("Type"),  # movie, series
        "country": payload.get("Country"),
        "genre": payload.get("Genre"),
        "director": payload.get("Director"),
        "actors": payload.get("Actors"),
        "awards": payload.get("Awards"),
        "released_on": None
    }
    # parse released date
    r = payload.get("Released")
    try:
        if r and r != "N/A":
            # OMDb format: "01 Jan 2000"
            result["released_on"] = datetime.strptime(r, "%d %b %Y").date()
    except Exception:
        result["released_on"] = None
    return result

# ----------------- DROPDOWNS / METADATA -----------------
@app.get("/dropdowns", tags=["metadata"])
def get_dropdowns():
    return {
        "watch_status": ["Not Watched", "Watching", "Completed", "Dropped", "Plan to Watch"],
        "sort_fields": ["type","country","genre","director","actors","awards","watch_status","rating","priority_watch","released_on","added_to_list_on"]
    }

# ----------------- CREATE ITEM (AUTOFETCH) -----------------
@app.post("/items", response_model=schemas.BucketItemOut)
def create_item(name: str, priority_watch: Optional[bool] = Query(False),
                watch_status: Optional[str] = Query("Not Watched"),
                watch_date: Optional[str] = None,
                rating: Optional[float] = None,
                notes: Optional[str] = None,
                industry: Optional[str] = None,
                db: Session = Depends(get_db)):
    # ----------------- CHECK DUPLICATE -----------------
    existing = crud.get_item_by_name(db, name)
    if existing:
        raise HTTPException(status_code=400, detail="Item with this name already exists")

    # ----------------- FETCH FROM OMDB -----------------
    try:
        omdb = fetch_from_omdb(name)
    except HTTPException as e:
        # pass through not-found and other OMDb errors
        raise e

    # ----------------- BUILD CREATE SCHEMA -----------------
    create_obj = schemas.BucketItemCreate(
        name = omdb.get("name") or name,
        type = omdb.get("type"),
        country = omdb.get("country"),
        genre = omdb.get("genre"),
        director = omdb.get("director"),
        actors = omdb.get("actors"),
        awards = omdb.get("awards"),
        released_on = omdb.get("released_on"),
        watch_status = watch_status,
        watch_date = watch_date,
        rating = rating,
        notes = notes,
        priority_watch = priority_watch,
        industry = industry
    )
    # ----------------- CREATE -----------------
    db_item = crud.create_item(db, create_obj)
    return db_item

# ----------------- GET ALL / LIST -----------------
@app.get("/list", response_model=List[schemas.BucketItemOut])
def get_list(skip: int = 0, limit: int = 200, db: Session = Depends(get_db)):
    return crud.list_items(db, skip=skip, limit=limit)

# ----------------- SEARCH -----------------
@app.get("/search", response_model=List[schemas.BucketItemOut])
def search(q: str, db: Session = Depends(get_db), limit: int = 100):
    # ----------------- BASIC SEARCH ON NAME, GENRE, DIRECTOR, ACTORS -----------------
    items = db.query(models.BucketItem).filter(
        (models.BucketItem.name.ilike(f"%{q}%")) |
        (models.BucketItem.genre.ilike(f"%{q}%")) |
        (models.BucketItem.director.ilike(f"%{q}%")) |
        (models.BucketItem.actors.ilike(f"%{q}%"))
    ).limit(limit).all()
    return items

# ----------------- FILTER + SORT -----------------
@app.get("/filter", response_model=List[schemas.BucketItemOut])
def filter_items(
    watch_status: Optional[str] = None,
    min_rating: Optional[float] = None,
    max_rating: Optional[float] = None,
    industry: Optional[str] = None,
    sort_by: Optional[str] = "added_to_list_on",
    order: Optional[str] = "desc",
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db)
):
    q = db.query(models.BucketItem)
    if watch_status:
        q = q.filter(models.BucketItem.watch_status == watch_status)
    if min_rating is not None:
        q = q.filter(models.BucketItem.rating >= min_rating)
    if max_rating is not None:
        q = q.filter(models.BucketItem.rating <= max_rating)
    if industry:
        q = q.filter(models.BucketItem.industry.ilike(f"%{industry}%"))

    # ----------------- SORTING -----------------
    allowed = {"type","country","genre","director","actors","awards","watch_status","rating","priority_watch","released_on","added_to_list_on"}
    if sort_by not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid sort_by field. Allowed: {sorted(list(allowed))}")
    sort_col = getattr(models.BucketItem, sort_by)
    if order.lower() == "desc":
        q = q.order_by(sort_col.desc())
    else:
        q = q.order_by(sort_col.asc())

    items = q.offset(skip).limit(limit).all()
    return items

# ----------------- SINGLE ITEM ENDPOINTS -----------------
@app.get("/item/{item_id}", response_model=schemas.BucketItemOut)
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = crud.get_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.put("/item/{item_id}", response_model=schemas.BucketItemOut)
def update_item(item_id: int, payload: schemas.BucketItemUpdate, db: Session = Depends(get_db)):
    db_item = crud.get_item(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    updated = crud.update_item(db, db_item, payload)
    return updated

@app.delete("/item/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db)):
    db_item = crud.get_item(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    crud.delete_item(db, db_item)
    return JSONResponse({"detail": "Deleted"})
