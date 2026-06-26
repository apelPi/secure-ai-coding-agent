"""create logs table

Revision ID: ab73d4c5d43e
Revises: 6ab3d74299d9
Create Date: 2026-06-25 18:23:45.225941

"""
from typing import Sequence, Union
from sqlalchemy.dialects import postgresql
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ab73d4c5d43e'
down_revision: Union[str, None] = '6ab3d74299d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "logs",
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True,
        ),
        sa.Column("endpoint", sa.Text, nullable=False),
        sa.Column("method", sa.Text, nullable=False),
        sa.Column("status_code", sa.Integer, nullable=True),
        sa.Column("ip_address", sa.Text, nullable=True),
        sa.Column("duration_ms", sa.Integer, nullable=True),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )

    op.create_index("idx_logs_created_at", "logs", [sa.text("created_at DESC")])
    op.create_index("idx_logs_user_id", "logs", ["user_id"])


def downgrade() -> None:
    op.drop_index("idx_logs_user_id", table_name="logs")
    op.drop_index("idx_logs_created_at", table_name="logs")
    op.drop_table("logs")
