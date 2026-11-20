"""create catalog tables

Revision ID: 0001
Revises:
Create Date: 2026-01-01 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "courses",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False, server_default=""),
        sa.Column("credits", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("is_elective", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("likes", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id", name="courses_pkey"),
    )
    op.create_table(
        "students",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="students_pkey"),
        sa.UniqueConstraint("email", name="students_email_key"),
    )
    op.create_table(
        "enrollments",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("course_id", sa.String(), nullable=False),
        sa.Column("student_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "enrolled_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["course_id"], ["courses.id"], name="enrollments_course_id_fkey"
        ),
        sa.ForeignKeyConstraint(
            ["student_id"], ["students.id"], name="enrollments_student_id_fkey"
        ),
        sa.PrimaryKeyConstraint("id", name="enrollments_pkey"),
        sa.UniqueConstraint(
            "course_id", "student_id", name="enrollments_course_id_student_id_key"
        ),
    )


def downgrade() -> None:
    op.drop_table("enrollments")
    op.drop_table("students")
    op.drop_table("courses")
