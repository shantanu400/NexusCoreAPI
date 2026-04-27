"""
Database Base Model
===================

Every SQLAlchemy model inherits from this Base class.

WHY:
- SQLAlchemy needs a registry of all models
- Alembic reads this to know what tables should exist
- Single source of truth for model registration

ANALOGY:
Base = the template/blueprint format.
All building blueprints (models) must follow this format
so the construction system (Alembic) can read them.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass