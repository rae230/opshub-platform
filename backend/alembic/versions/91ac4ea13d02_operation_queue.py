"""Persist review requests and immutable artifacts."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "91ac4ea13d02"
down_revision = "16b8fa6f65ae"


def upgrade():
    op.create_table(
        "operations",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("requester", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reviewer", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("target", sa.String(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("history", JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("requester <> reviewer", name="distinct_reviewer"),
    )
    op.create_index(
        "one_active_operation",
        "operations",
        ["target"],
        unique=True,
        postgresql_where=sa.text("state IN ('pending','queued','running')"),
    )
    op.create_table(
        "artifacts",
        sa.Column(
            "operation_id",
            sa.String(),
            sa.ForeignKey("operations.id"),
            primary_key=True,
        ),
        sa.Column("content", JSONB(), nullable=False),
    )
    op.execute("""DO $$ BEGIN
      IF EXISTS (SELECT FROM pg_roles WHERE rolname='opshub_runtime') THEN
        GRANT SELECT, INSERT, UPDATE(state, reviewer, history, updated_at) ON operations TO opshub_runtime;
        GRANT SELECT, INSERT ON artifacts TO opshub_runtime;
      END IF;
    END $$""")


def downgrade():
    raise RuntimeError("Operation history is retained. Use a forward migration.")
