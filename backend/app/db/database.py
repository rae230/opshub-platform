from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

DATABASE_URL = URL.create(
    "postgresql+psycopg",
    username=settings.POSTGRES_USER,
    password=settings.POSTGRES_PASSWORD.get_secret_value(),
    host=settings.POSTGRES_HOST,
    port=settings.POSTGRES_PORT,
    database=settings.POSTGRES_DB,
)
runtime_url = DATABASE_URL
if settings.RUNTIME_PASSWORD and settings.RUNTIME_PASSWORD.get_secret_value():
    runtime_url = DATABASE_URL.set(
        username="opshub_runtime", password=settings.RUNTIME_PASSWORD.get_secret_value()
    )
engine = create_engine(
    runtime_url, pool_pre_ping=True, connect_args={"connect_timeout": 5}
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
