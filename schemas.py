"""Pydantic схемалары — REST endpoint-тарының input/output форматы."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator


# ── Course ──────────────────────────────────────────────────────────────────

class CourseOut(BaseModel):
    id: str
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str

    model_config = {"from_attributes": True}


# ── Student ──────────────────────────────────────────────────────────────────

class StudentIn(BaseModel):
    name: str
    email: EmailStr

    @field_validator("name")
    @classmethod
    def name_min_length(cls, v: str) -> str:
        if len(v.strip()) < 2:
            raise ValueError("Name must have at least 2 characters")
        return v


class StudentOut(BaseModel):
    id: int
    name: str
    email: str

    model_config = {"from_attributes": True}


# ── Enrollment ───────────────────────────────────────────────────────────────

class EnrollmentIn(BaseModel):
    # JSON-да courseId / studentId болып келеді (camelCase),
    # alias арқылы екі нұсқаны да қабылдаймыз
    course_id: str
    student_id: int

    model_config = {
        "populate_by_name": True,
        "alias_generator": lambda s: "".join(
            w.capitalize() if i else w for i, w in enumerate(s.split("_"))
        ),
    }


class EnrollmentOut(BaseModel):
    id: int
    course_id: str
    student_id: int
    enrolled_at: datetime

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "alias_generator": lambda s: "".join(
            w.capitalize() if i else w for i, w in enumerate(s.split("_"))
        ),
    }


class EnrollmentDetail(BaseModel):
    """GET /enrollments үшін JOIN нәтижесі — camelCase JSON шығарады."""
    id: int
    course_id: str
    student_id: int
    enrolled_at: datetime
    course_title: str
    student_name: str

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "alias_generator": lambda s: "".join(
            w.capitalize() if i else w for i, w in enumerate(s.split("_"))
        ),
    }
