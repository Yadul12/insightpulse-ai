"""Initial schema for InsightPulse AI with pgvector support.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-28 18:00:00
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

from app.database import Base
import app.models  # noqa: F401

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
