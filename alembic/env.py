"""
Alembic Environment Configuration
====================================

THIS IS THE BRAIN OF MIGRATIONS.

WHAT IT DOES:
1. Connects to database
2. Reads all models (from Base.metadata)
3. Compares current DB schema with model definitions
4. Generates migration scripts for differences

HOW MIGRATIONS WORK:

Step 1: You define/change a model
  class User(Base):
      __tablename__ = "users"
      id = Column(Integer, ...)
      email = Column(String, ...)
      phone = Column(String, ...)   ← NEW COLUMN

Step 2: Generate migration
  alembic revision --autogenerate -m "add phone to users"
  
  Creates file: alembic/versions/2024_01_15_abc123_add_phone_to_users.py

Step 3: Apply migration
  alembic upgrade head
  
  Runs the SQL: ALTER TABLE users ADD COLUMN phone VARCHAR;

Step 4: If something breaks
  alembic downgrade -1
  
  Reverses the last migration
"""

from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add the parent directory to sys.path so we can import app
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load .env file
load_dotenv()

# Alembic Config object
config = context.config

# Setup logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ─────────────────────────────────────────
# IMPORTANT: Import all models here
# ─────────────────────────────────────────
# Alembic needs to see all models to detect changes.
# If you forget to import a model, Alembic won't track it.

from app.db.base import Base
from app.models import User, UserRole, AIRequest  # noqa

# Tell Alembic about our models
target_metadata = Base.metadata

# ─────────────────────────────────────────
# Database URL from environment
# ─────────────────────────────────────────
# Use SYNC url for Alembic (Alembic doesn't support async)
database_url = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://postgres:postgres@localhost:5432/nexuscore_api"  # NexusCoreAPI DB
)
config.set_main_option("sqlalchemy.url", database_url)


def run_migrations_offline():
    """
    Run migrations in 'offline' mode.
    Generates SQL script without connecting to DB.
    Useful for review before applying.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """
    Run migrations in 'online' mode.
    Connects to DB and applies changes directly.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()