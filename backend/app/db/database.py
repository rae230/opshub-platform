from sqlalchemy import URL, create_engine, event, exc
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
connection_options: dict[str, int | str] = {"connect_timeout": 5}
if settings.POSTGRES_ALTERNATE_HOST:
    connection_options.update(
        host=f"{settings.POSTGRES_HOST},{settings.POSTGRES_ALTERNATE_HOST}",
        port=f"{settings.POSTGRES_PORT},{settings.POSTGRES_ALTERNATE_PORT}",
        target_session_attrs="read-write",
    )

engine = create_engine(runtime_url, pool_pre_ping=True, connect_args=connection_options)
WRITABLE = "SELECT NOT pg_is_in_recovery() AND current_setting('transaction_read_only') = 'off'"


def check_writer(connection, record, proxy):
    # A previously writable pooled connection may now point at a demoted server.
    with connection.transaction(), connection.cursor() as cursor:
        cursor.execute(WRITABLE)
        if not cursor.fetchone()[0]:
            raise exc.DisconnectionError("Database is no longer writable")


if settings.POSTGRES_ALTERNATE_HOST:
    event.listen(engine, "checkout", check_writer)


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
