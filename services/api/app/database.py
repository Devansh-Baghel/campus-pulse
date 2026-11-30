"""Portable SQLAlchemy tables. Production/dev Compose uses PostgreSQL."""
import os
from pathlib import Path

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SessionRow(Base):
    __tablename__ = "monitoring_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[str] = mapped_column(String(40))
    checkpoint: Mapped[dict] = mapped_column(JSON)


class TwinRow(Base):
    __tablename__ = "asset_twins"
    session_id: Mapped[str] = mapped_column(ForeignKey("monitoring_sessions.id"), primary_key=True)
    asset_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    snapshot: Mapped[dict] = mapped_column(JSON)
    runtime: Mapped[dict] = mapped_column(JSON)


class ReadingRow(Base):
    __tablename__ = "readings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("monitoring_sessions.id"))
    asset_id: Mapped[str] = mapped_column(String(80))
    minute: Mapped[int] = mapped_column(Integer)
    observation: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (UniqueConstraint("session_id", "asset_id", "minute"),
                      Index("ix_reading_history", "session_id", "asset_id", "minute"))


class AlertRow(Base):
    __tablename__ = "alerts"
    session_id: Mapped[str] = mapped_column(ForeignKey("monitoring_sessions.id"), primary_key=True)
    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), default="open")
    acknowledged_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    resolved_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    note: Mapped[str] = mapped_column(String(1000), default="")


class ExperimentRow(Base):
    __tablename__ = "experiments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20))
    request: Mapped[dict] = mapped_column(JSON)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    total: Mapped[int] = mapped_column(Integer)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(String(1000), nullable=True)


class EventRow(Base):
    __tablename__ = 'event_log'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey('monitoring_sessions.id'), index=True)
    created_at: Mapped[str] = mapped_column(String(40))
    kind: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict] = mapped_column(JSON)
    notified: Mapped[bool] = mapped_column(Boolean, default=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt: Mapped[str | None] = mapped_column(String(40), nullable=True)


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "sqlite:///data/campus.db")


def connect(url: str):
    if url.startswith("sqlite"):
        Path("data").mkdir(exist_ok=True)
        return create_engine(url, connect_args={"check_same_thread": False}, pool_pre_ping=True)
    return create_engine(url, pool_pre_ping=True)
