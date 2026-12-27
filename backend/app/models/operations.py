from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Login(Base):
    __tablename__ = "logins"
    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    nonce: Mapped[str]
    expires: Mapped[int]


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str]
    severity: Mapped[int]
    priority: Mapped[int]
    status: Mapped[str] = mapped_column(default="open")
    assignee: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[int] = mapped_column(ForeignKey("users.id"))
    incident_id: Mapped[int | None] = mapped_column(
        ForeignKey("incidents.id"), index=True
    )
    action: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Operation(Base):
    __tablename__ = "operations"
    id: Mapped[str] = mapped_column(primary_key=True)
    requester: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reviewer: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    target: Mapped[str]
    state: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSONB)
    history: Mapped[list] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    __table_args__ = (
        CheckConstraint("requester <> reviewer", name="distinct_reviewer"),
        Index(
            "one_active_operation",
            "target",
            unique=True,
            postgresql_where=text("state IN ('pending','queued','running')"),
        ),
    )


class Artifact(Base):
    __tablename__ = "artifacts"
    operation_id: Mapped[str] = mapped_column(
        ForeignKey("operations.id"), primary_key=True
    )
    content: Mapped[dict] = mapped_column(JSONB)
