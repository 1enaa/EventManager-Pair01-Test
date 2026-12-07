
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker


def build_database_url():
    """PostgreSQL when POSTGRES_HOST is set, otherwise a local SQLite file."""

    if os.getenv("DATABASE_URL"):
        return os.getenv("DATABASE_URL")

    if os.getenv("POSTGRES_HOST"):
        return URL.create(
            "postgresql+psycopg2",
            username=os.getenv("POSTGRES_USER", "postgres"),
            password=os.getenv("POSTGRES_PASSWORD"),
            host=os.getenv("POSTGRES_HOST"),
            port=5432,
            database=os.getenv("POSTGRES_DB", "eventsdb"),
        )

    return "sqlite:///./events.db"


DATABASE_URL = build_database_url()

# Configure the engine according to the database type
if str(DATABASE_URL).startswith("sqlite"):
    engine_options = {
        "connect_args": {"check_same_thread": False}
    }
else:
    engine_options = {
        "pool_pre_ping": True
    }

engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
