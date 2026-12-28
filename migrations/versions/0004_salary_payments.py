"""Add salary_payments table for monthly payroll tracking

Revision ID: 0004_salary_payments
Revises: 0003_menu_item_image
Create Date: 2026-12-28 19:55:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_salary_payments"
down_revision: Union[str, None] = "0003_menu_item_image"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "salary_payments",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            autoincrement=True,
            nullable=False,
        ),
        sa.Column(
            "employee_id",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            nullable=False,
        ),
        sa.Column("pay_month", sa.String(length=7), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(length=30), nullable=False, server_default="bank_transfer"),
        sa.Column("reference", sa.String(length=120), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "paid_by",
            sa.BigInteger().with_variant(sa.Integer(), "sqlite"),
            nullable=True,
        ),
        sa.Column("paid_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["employee_id"], ["employees.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["paid_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_salary_payments_employee_id", "salary_payments", ["employee_id"])
    op.create_index("ix_salary_payments_pay_month", "salary_payments", ["pay_month"])
    op.create_index("ix_salary_payments_paid_by", "salary_payments", ["paid_by"])


def downgrade() -> None:
    op.drop_index("ix_salary_payments_paid_by", table_name="salary_payments")
    op.drop_index("ix_salary_payments_pay_month", table_name="salary_payments")
    op.drop_index("ix_salary_payments_employee_id", table_name="salary_payments")
    op.drop_table("salary_payments")
