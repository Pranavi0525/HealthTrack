"""Store rate-limit hits so the limit survives restarts."""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_table("rate_hits",
                    sa.Column("client", sa.Text, nullable=False),
                    sa.Column("at", sa.Float, nullable=False))
    op.create_index("idx_rate_hits", "rate_hits", ["client", "at"])


def downgrade():
    op.drop_table("rate_hits")
