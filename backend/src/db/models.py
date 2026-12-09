import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Registered dashboard/operator user synced with database/users.csv."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default="judge")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Farmer(Base):
    """Persistent farmer profile keyed by phone number."""

    __tablename__ = "farmers"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    phone_number: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    village: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    state: Mapped[str] = mapped_column(String(80), default="Maharashtra")
    crops: Mapped[list[str]] = mapped_column(JSON, default=list)
    preferred_language: Mapped[str] = mapped_column(String(8), default="mr")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    calls: Mapped[list["CallSession"]] = relationship(
        back_populates="farmer", cascade="all, delete-orphan"
    )


class CallSession(Base):
    """Single phone or simulator call session."""

    __tablename__ = "call_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    farmer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("farmers.id"), nullable=True
    )
    channel: Mapped[str] = mapped_column(String(20), default="simulator")
    caller_number: Mapped[str] = mapped_column(String(32), default="anonymous")
    detected_language: Mapped[str] = mapped_column(String(8), default="mr")
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    farmer: Mapped[Optional["Farmer"]] = relationship(back_populates="calls")
    turns: Mapped[list["TranscriptTurn"]] = relationship(
        back_populates="call", cascade="all, delete-orphan"
    )


class TranscriptTurn(Base):
    """Individual utterance or tool call logged during a call."""

    __tablename__ = "transcript_turns"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    call_id: Mapped[str] = mapped_column(ForeignKey("call_sessions.id"), index=True)
    speaker: Mapped[str] = mapped_column(String(16))  # farmer | agent | tool
    text: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(8), default="mr")
    tool_name: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    call: Mapped["CallSession"] = relationship(back_populates="turns")
