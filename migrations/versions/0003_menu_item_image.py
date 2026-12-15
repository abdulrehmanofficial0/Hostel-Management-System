"""Add image_url column to menu_items table

Revision ID: 0003_menu_item_image
Revises: 0002_employee_salary
Create Date: 2026-12-04 10:18:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_menu_item_image"
down_revision: Union[str, None] = "0002_employee_salary"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "menu_items",
        sa.Column("image_url", sa.String(length=500), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("menu_items", "image_url")
