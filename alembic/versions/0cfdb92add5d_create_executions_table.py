"""create executions_table

Revision ID: 0cfdb92add5d
Revises: e81519d60b7f
Create Date: 2026-06-25 18:04:13.887032

"""

from typing import Sequence, Union
from sqlalchemy.dialects import postgresql
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0cfdb92add5d'
down_revision: Union[str, None] = 'e81519d60b7f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table(
        "executions",
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "task_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("attempt_number", sa.Integer, nullable=False),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("stdout", sa.Text, nullable=True),
        sa.Column("stderr", sa.Text, nullable=True),
        sa.Column("exit_code", sa.Integer, nullable=True),
        sa.Column("timed_out", sa.Boolean, nullable=False, server_default=sa.text("FALSE")),
        sa.Column("duration_ms", sa.Integer, nullable=True),
        sa.Column(
            "created_at", sa.TIMESTAMP(timezone=True), nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )

    op.create_index("idx_executions_task_id", "executions", ["task_id"])


def downgrade() -> None:
    op.drop_index("idx_executions_task_id", table_name="executions")
    op.drop_table("executions")