import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/moviedb"
)

# Create the SQLAlchemy engine
engine = create_engine(DATABASE_URL, echo=True)

# Session factory — each request gets its own session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class all ORM models will inherit from
Base = declarative_base()


def get_db():
    """
    FastAPI dependency: yields a DB session per request, always closes it.
    Usage in router:  db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
