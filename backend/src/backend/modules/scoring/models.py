"""Scoring domain model: 1:1 learner stats extension on user_credentials."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String, func, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.core.enums import Rank


class LearnerStats(Base):
    __tablename__ = "learner_stats"

    learner_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("user_credentials.id", ondelete="CASCADE"),
        primary_key=True,
    )
    total_rep: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    rank: Mapped[Rank] = mapped_column(
        SAEnum(Rank, native_enum=False, length=20, values_callable=lambda e: [x.value for x in e]),
        nullable=False,
        default=Rank.NOVICE,
        server_default=text("'novice'"),
    )
    current_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    longest_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    last_solve_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )