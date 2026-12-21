"""Create symptom_logs. Safe on databases made by the first version of the app."""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    if sa.inspect(op.get_bind()).has_table("symptom_logs"):
        return  # existing data is kept as it is
    op.create_table(
        "symptom_logs",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("patient_id", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("severity", sa.Integer, nullable=False),
        sa.Column("timestamp", sa.Text, nullable=False),
        sa.CheckConstraint("length(trim(description)) > 0"),
        sa.CheckConstraint("severity BETWEEN 1 AND 10"),
        sqlite_autoincrement=True,
    )
    op.create_index("idx_logs_patient_time", "symptom_logs", ["patient_id", "timestamp"])


def downgrade():
    op.drop_table("symptom_logs")
