from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.auth import DB
from app.db.database import WRITABLE
from app.delivery import router as delivery_router
from app.engine import lifespan
from app.engine import router as operations_router
from app.entra import router as entra_router
from app.incidents import router
from app.lab import router as lab_router
from app.previews import router as previews_router
from app.services import router as services_router
from app.telemetry import install

app = FastAPI(
    lifespan=lifespan,
    title="OpsHub API",
    description="Cloud-native IT Operations Management Platform",
    version="0.1.0",
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to OpsHub",
        "service": "OpsHub API",
        "version": "0.1.0",
    }


@app.get("/live")
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "opshub-api",
    }


@app.get("/health/database")
def database_health_check(db: DB):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "service": "opshub-api",
            "database": "connected",
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "database": "disconnected",
            },
        )


install(app)
app.include_router(entra_router)
app.include_router(router)
app.include_router(operations_router)
app.include_router(services_router)
app.include_router(delivery_router)
app.include_router(lab_router)
app.include_router(previews_router)


@app.get("/ready")
def ready(db: DB):
    if not db.scalar(text(WRITABLE)):
        raise HTTPException(503, "Writable database unavailable")
    db.execute(
        text(
            "SELECT users.role, incidents.id, logins.id, events.id, operations.id, artifacts.operation_id FROM users, incidents, logins, events, operations, artifacts LIMIT 0"
        )
    )
    return {"status": "ready"}
