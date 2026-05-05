"""
database.py
SQLAlchemy engine, session factory, and dependency for FastAPI.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from config import settings

# Create the engine (pool_pre_ping keeps connections alive across restarts)
engine = create_engine(settings.database_url, pool_pre_ping=True)

# Session factory used throughout the app
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


def get_db():
    """
    FastAPI dependency – yields a DB session and ensures it is closed
    after the request completes (even on error).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()