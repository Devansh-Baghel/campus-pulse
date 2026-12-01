"""Durable monitoring events and notification outbox."""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('event_log',
                    sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
                    sa.Column('session_id', sa.String(36), sa.ForeignKey('monitoring_sessions.id'), nullable=False),
                    sa.Column('created_at', sa.String(40), nullable=False),
                    sa.Column('kind', sa.String(40), nullable=False),
                    sa.Column('payload', sa.JSON(), nullable=False),
                    sa.Column('notified', sa.Boolean(), nullable=False),
                    sa.Column('attempts', sa.Integer(), nullable=False),
                    sa.Column('next_attempt', sa.String(40), nullable=True))
    op.create_index('ix_event_log_session_id', 'event_log', ['session_id'])


def downgrade():
    op.drop_table('event_log')
