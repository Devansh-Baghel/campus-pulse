"""Durable monitoring and experiments."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("monitoring_sessions", sa.Column("id", sa.String(36), primary_key=True),
                    sa.Column("active", sa.Boolean(), nullable=False),
                    sa.Column("created_at", sa.String(40), nullable=False),
                    sa.Column("checkpoint", sa.JSON(), nullable=False))
    op.create_index("ix_monitoring_sessions_active", "monitoring_sessions", ["active"])
    op.create_table("asset_twins",
                    sa.Column("session_id", sa.String(36), sa.ForeignKey("monitoring_sessions.id"), primary_key=True),
                    sa.Column("asset_id", sa.String(80), primary_key=True),
                    sa.Column("snapshot", sa.JSON(), nullable=False), sa.Column("runtime", sa.JSON(), nullable=False))
    op.create_table("readings", sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
                    sa.Column("session_id", sa.String(36), sa.ForeignKey("monitoring_sessions.id"), nullable=False),
                    sa.Column("asset_id", sa.String(80), nullable=False), sa.Column("minute", sa.Integer(), nullable=False),
                    sa.Column("observation", sa.JSON(), nullable=False),
                    sa.UniqueConstraint("session_id", "asset_id", "minute"))
    op.create_index("ix_reading_history", "readings", ["session_id", "asset_id", "minute"])
    op.create_table("alerts",
                    sa.Column("session_id", sa.String(36), sa.ForeignKey("monitoring_sessions.id"), primary_key=True),
                    sa.Column("id", sa.String(120), primary_key=True), sa.Column("payload", sa.JSON(), nullable=False),
                    sa.Column("status", sa.String(20), nullable=False),
                    sa.Column("acknowledged_at", sa.String(40)), sa.Column("resolved_at", sa.String(40)),
                    sa.Column("note", sa.String(1000), nullable=False))
    op.create_table("experiments", sa.Column("id", sa.String(36), primary_key=True),
                    sa.Column("created_at", sa.String(40), nullable=False), sa.Column("status", sa.String(20), nullable=False),
                    sa.Column("request", sa.JSON(), nullable=False), sa.Column("progress", sa.Integer(), nullable=False),
                    sa.Column("total", sa.Integer(), nullable=False), sa.Column("result", sa.JSON()),
                    sa.Column("error", sa.String(1000)))


def downgrade():
    for table in ["experiments", "alerts", "readings", "asset_twins", "monitoring_sessions"]:
        op.drop_table(table)
