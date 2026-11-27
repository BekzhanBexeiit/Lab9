"""Pydantic схемалары — REST endpoint-тарының input/output форматы."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator


def _camel(s: str) -> str:
    parts = s.split("_")
    return parts[0] + "".join(w.capitalize() for w in parts[1:])


class CamelModel(BaseModel):
    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
        "alias_generator": _camel,
    }


class CourseOut(BaseModel):
    id: str
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str
    model_config = {"from_attributes": True}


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


class EnrollmentIn(CamelModel):
    course_id: str
    student_id: int


class EnrollmentOut(CamelModel):
    id: int
    course_id: str
    student_id: int
    enrolled_at: datetime


class EnrollmentDetail(CamelModel):
    id: int
    course_id: str
    student_id: int
    enrolled_at: datetime
    course_title: str
    student_name: str


class Token(BaseModel):
    """RFC 6749 форматы — snake_case, camelCase ережесіне ерекшелік."""

    access_token: str
    token_type: str = "bearer"


class UserOut(CamelModel):
    id: int
    email: EmailStr
    role: str
    student_id: int | None
