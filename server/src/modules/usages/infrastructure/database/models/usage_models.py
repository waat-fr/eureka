"""SQLAlchemy models of the use cases module."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database import Base
from src.modules.usages.domain.entities.usage_case import (
    Confidence,
    Level,
    Period,
    Pole,
    UsageKind,
    UsageStatus,
)
from src.modules.usages.domain.entities.usage_execution import ExecutionSource


class UsageCaseModel(Base):
    __tablename__ = "usage_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    kind: Mapped[UsageKind] = mapped_column(
        Enum(UsageKind, name="usage_kind", native_enum=False, length=16)
    )
    pole: Mapped[Pole] = mapped_column(
        Enum(Pole, name="usage_pole", native_enum=False, length=32), index=True
    )
    status: Mapped[UsageStatus] = mapped_column(
        Enum(UsageStatus, name="usage_status", native_enum=False, length=16),
        index=True,
    )
    level: Mapped[Level | None] = mapped_column(
        Enum(Level, name="usage_level", native_enum=False, length=4), nullable=True
    )
    champion_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    owner: Mapped[str] = mapped_column(String(255), default="")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    entry: Mapped[dict[str, Any]] = mapped_column(JSONB)
    qualification: Mapped[dict[str, Any]] = mapped_column(JSONB)
    checkpoint: Mapped[dict[str, Any]] = mapped_column(JSONB)
    test: Mapped[dict[str, Any]] = mapped_column(JSONB)
    next_review: Mapped[date | None] = mapped_column(Date, nullable=True)
    possible_duplicate_of_id: Mapped[int | None] = mapped_column(
        ForeignKey("usage_cases.id", ondelete="SET NULL"), nullable=True
    )
    merged_into_id: Mapped[int | None] = mapped_column(
        ForeignKey("usage_cases.id", ondelete="SET NULL"), nullable=True
    )
    interested: Mapped[int] = mapped_column(Integer, default=0)

    targets: Mapped[list["UsageTargetModel"]] = relationship(
        cascade="all, delete-orphan",
        order_by=lambda: UsageTargetModel.position,
        lazy="selectin",
    )
    history: Mapped[list["UsageStatusHistoryModel"]] = relationship(
        cascade="all, delete-orphan",
        order_by=lambda: [UsageStatusHistoryModel.at, UsageStatusHistoryModel.id],
        lazy="selectin",
    )


class UsageTargetModel(Base):
    __tablename__ = "usage_targets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("usage_cases.id", ondelete="CASCADE"), index=True
    )
    #: The order the screen lists them in.
    position: Mapped[int] = mapped_column(Integer, default=0)
    name: Mapped[str] = mapped_column(String(255))
    people: Mapped[int] = mapped_column(Integer)
    frequency: Mapped[float] = mapped_column(Float)
    period: Mapped[Period] = mapped_column(
        Enum(Period, name="usage_period", native_enum=False, length=8)
    )
    per_person: Mapped[bool] = mapped_column(Boolean)
    minutes_before: Mapped[float] = mapped_column(Float)
    minutes_after: Mapped[float] = mapped_column(Float)
    completion_rate: Mapped[float] = mapped_column(Float)
    confidence: Mapped[Confidence] = mapped_column(
        Enum(Confidence, name="usage_confidence", native_enum=False, length=16)
    )
    expected_frequency: Mapped[float] = mapped_column(Float)
    expected_minutes_saved: Mapped[float] = mapped_column(Float)


class UsageStatusHistoryModel(Base):
    __tablename__ = "usage_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("usage_cases.id", ondelete="CASCADE"), index=True
    )
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[UsageStatus] = mapped_column(
        Enum(UsageStatus, name="usage_status", native_enum=False, length=16)
    )
    by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str] = mapped_column(Text, default="")


class UsageExecutionModel(Base):
    __tablename__ = "usage_executions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("usage_cases.id", ondelete="CASCADE"), index=True
    )
    target_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    occurred_on: Mapped[date] = mapped_column(Date, index=True)
    count: Mapped[int] = mapped_column(Integer)
    source: Mapped[ExecutionSource] = mapped_column(
        Enum(
            ExecutionSource, name="usage_execution_source", native_enum=False, length=16
        )
    )
    api_key_id: Mapped[int | None] = mapped_column(
        ForeignKey("api_keys.id", ondelete="SET NULL"), nullable=True
    )
    recorded_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UsageTimeEntryModel(Base):
    __tablename__ = "usage_time_entries"
    __table_args__ = (
        UniqueConstraint("case_id", "user_id", "month", name="uq_usage_time_entry"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("usage_cases.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    month: Mapped[date] = mapped_column(Date)
    hours: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    declared_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
