"""create agent runs table

Revision ID: c7358452a952
Revises: 0cfdb92add5d
Create Date: 2026-06-25 18:08:59.732082

"""
from typing import Sequence, Union
from sqlalchemy.dialects import postgresql
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c7358452a952'
down_revision: Union[str, None] = '0cfdb92add5d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agent_runs",
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "task_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("event_type", sa.Text, nullable=False),
        sa.Column(
            "event_data", postgresql.JSONB, nullable=False, server_default=sa.text("'{}'"),
        ),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )

    op.create_index("idx_agent_runs_task_id", "agent_runs", ["task_id"])


def downgrade() -> None:
    op.drop_index("idx_agent_runs_task_id", table_name="agent_runs")
    op.drop_table("agent_runs")