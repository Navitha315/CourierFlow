import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    for table in ("employees", "expense_categories"):
        op.create_table(table, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("name", sa.String(100), nullable=False))
    op.create_table("daily_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("employee_id", sa.Integer, sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("day", sa.Date, nullable=False),
        sa.Column("distance_km", sa.Numeric(8, 2), nullable=False),
        sa.Column("taken", sa.Integer, nullable=False),
        sa.Column("delivered", sa.Integer, nullable=False),
        sa.UniqueConstraint("employee_id", "day"),
        sa.CheckConstraint("distance_km >= 0 AND delivered >= 0 AND taken >= delivered"))
    op.create_table("expenses",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("daily_log_id", sa.Integer, sa.ForeignKey("daily_logs.id"), nullable=False),
        sa.Column("category_id", sa.Integer, sa.ForeignKey("expense_categories.id"), nullable=False),
        sa.Column("paise", sa.Integer, nullable=False),
        sa.CheckConstraint("paise > 0"))
    for table, names in [
        ("employees", ["Demo A", "Demo B"]),
        ("expense_categories", ["Petrol", "Lunch", "Extra petrol", "Other"])
    ]:
        for name in names:
            op.execute(sa.table(table, sa.column("name")).insert().values(name=name))


def downgrade():
    for table in ("expenses", "daily_logs", "expense_categories", "employees"):
        op.drop_table(table)
