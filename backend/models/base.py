"""Declarative base and shared mixins for ORM models.

All models inherit from Base and can optionally use TimestampMixin
to get automatic created_at / updated_at columns.
"""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy declarative base. All models inherit from this."""
    pass


class TimestampMixin:
    """Mixin that adds created_at and updated_at columns.

    Usage:
        class User(Base, TimestampMixin):
            ...
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
