# ----------------- MODELS & DB SETUP -----------------
from sqlalchemy import Column, Integer, String, Date, Float, Boolean, DateTime, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

Base = declarative_base()

# ----------------- DB URL DECIDER -----------------
USE_SQLITE = os.getenv("USE_SQLITE", "false").lower() == "true"
if USE_SQLITE:
    DB_URL = "sqlite:///./local.db"
else:
    user = os.getenv("MYSQL_USER", "root")
    pwd = os.getenv("MYSQL_PASSWORD", "0000")
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    db = os.getenv("MYSQL_DB", "shivanshi")
    DB_URL = f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{db}?charset=utf8mb4"

engine = create_engine(DB_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ----------------- BUCKET LIST MODEL -----------------
class BucketItem(Base):
    __tablename__ = "bucket_list"  # user requested table name

    id = Column(Integer, primary_key=True, index=True)  # index field
    name = Column(String(512), unique=True, nullable=False, index=True)
    type = Column(String(64), nullable=True)  # drama, web series, movie, etc.
    country = Column(String(128), nullable=True)
    genre = Column(String(256), nullable=True)
    director = Column(String(256), nullable=True)
    actors = Column(String(1024), nullable=True)
    awards = Column(String(1024), nullable=True)
    released_on = Column(Date, nullable=True)
    added_to_list_on = Column(DateTime, default=datetime.utcnow)
    watch_date = Column(Date, nullable=True)
    watch_status = Column(String(64), default="Not Watched")
    rating = Column(Float, nullable=True)
    notes = Column(String(2048), nullable=True)
    priority_watch = Column(Boolean, default=False)
    industry = Column(String(64), nullable=True)  # bollywood, hollywood, others

# ----------------- CREATE TABLES (if not exists) -----------------
def init_db():
    Base.metadata.create_all(bind=engine)
