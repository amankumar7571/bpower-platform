"""Config + DB session. DATABASE_URL switches SQLite (local) <-> Postgres (deploy).

Local dev:  DATABASE_URL unset -> sqlite:///./bpower.db
Deploy:     DATABASE_URL=postgresql+psycopg2://user:pass@host:5432/db?sslmode=require
            (Supabase pooler URL). No code change needed — same models, same queries.
"""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./bpower.db")
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-only-secret-change-me")
JWT_EXPIRES_HOURS = int(os.environ.get("JWT_EXPIRES_HOURS", "24"))
EXTRACTION_ENABLED = os.environ.get("EXTRACTION_ENABLED", "false").lower() == "true"
CORS_ORIGINS = [o.strip() for o in os.environ.get(
    "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",") if o.strip()]

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
