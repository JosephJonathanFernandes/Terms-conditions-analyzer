"""Models for saved Decision Brief preferences."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class ReportPreference(Base):
    """One row of saved report defaults per user.

    ``rights_framework`` is nullable: no value means "auto-detect from the
    document", which is the behavior for users who have not saved a choice.
    ``lens_priorities`` stores a comma-separated subset in canonical order.
    """

    __tablename__ = "report_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    default_format: Mapped[str] = mapped_column(
        String(10), default="pdf", server_default="pdf", nullable=False
    )
    rights_framework: Mapped[str | None] = mapped_column(String(20), nullable=True)
    lens_priorities: Mapped[str] = mapped_column(
        String(100),
        default="privacy,money,disputes,ownership,exit",
        server_default="privacy,money,disputes,ownership,exit",
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
