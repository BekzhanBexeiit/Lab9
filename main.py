"""FastAPI негізгі файлы — REST маршруттары және /graphql роутері.

Қысқаша архитектура:
  - problem.install(app)  → ServiceError + StarletteHTTPException-ды Problem Details-қа аударады
  - counter.install(app)  → әр сұраныста X-SQL-Queries хедерін қосады
  - graphql_app           → /graphql мекенжайында Strawberry GraphQL орнатады
"""

from typing import Annotated

import counter
import problem
import services
from db import get_db
from graphql_api import graphql_app
from models import Course, Enrollment, Student
from schemas import (
    CourseOut,
    EnrollmentDetail,
    EnrollmentIn,
    EnrollmentOut,
    StudentIn,
    StudentOut,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import Depends, FastAPI

# ── App инициализациясы ────────────────────────────────────────────────────

app = FastAPI(title="Course Catalog API")

# Қателерді Problem Details форматына аударатын handler-лерді тіркейміз
problem.install(app)

# SQL санауыш middleware — X-SQL-Queries хедері
counter.install(app)

# GraphQL роутерін /graphql мекенжайына қосамыз
app.include_router(graphql_app, prefix="/graphql")

# ── Dependency ────────────────────────────────────────────────────────────

SessionDep = Annotated[Session, Depends(get_db)]


# ── Courses ───────────────────────────────────────────────────────────────

@app.get("/courses", response_model=list[CourseOut])
def list_courses(db: SessionDep):
    """Барлық курстар тізімі, likes бойынша кему ретімен."""
    stmt = select(Course).order_by(Course.likes.desc(), Course.id)
    return db.scalars(stmt).all()


@app.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, db: SessionDep):
    """Бір курсты id бойынша қайтарады; табылмаса — 404 Problem Details."""
    course = db.get(Course, course_id)
    if course is None:
        # services.ServiceError → problem.py on_service_error → 404 JSON
        raise services.ServiceError("COURSE_NOT_FOUND", "Course not found")
    return course


@app.post("/courses/{course_id}/like", response_model=CourseOut)
def like_course(course_id: str, db: SessionDep):
    """Курстың likes санын +1 арттырады."""
    return services.like_course(db, course_id)


# ── Students ──────────────────────────────────────────────────────────────

@app.post("/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentIn, db: SessionDep):
    """Жаңа студент тіркейді; email бос емес болса — 409."""
    return services.create_student(db, data.name, data.email)


@app.get("/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: SessionDep):
    """Бір студентті id бойынша қайтарады; жоқ болса — 404."""
    student = db.get(Student, student_id)
    if student is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    return student


# ── Enrollments ───────────────────────────────────────────────────────────

def enrollment_details():
    """
    Курс атауы мен студент атын қоса қайтаратын SELECT сұраныс объектісін береді.
    list_enrollments де, list_student_enrollments де осы функцияны пайдаланады,
    тек list_student_enrollments WHERE шарт қосады.
    """
    return (
        select(
            Enrollment.id,
            Enrollment.course_id,
            Enrollment.student_id,
            Enrollment.enrolled_at,
            Course.title.label("course_title"),
            Student.name.label("student_name"),
        )
        .join(Course, Enrollment.course_id == Course.id)
        .join(Student, Enrollment.student_id == Student.id)
        .order_by(Enrollment.id)
    )


@app.get("/enrollments", response_model=list[EnrollmentDetail], response_model_by_alias=True)
def list_enrollments(db: SessionDep):
    """Барлық тіркелулер тізімі (курс атауы мен студент атымен)."""
    return db.execute(enrollment_details()).all()


@app.get("/students/{student_id}/enrollments", response_model=list[EnrollmentDetail], response_model_by_alias=True)
def list_student_enrollments(student_id: int, db: SessionDep):
    """Белгілі студенттің тіркелулері тізімі (Step 8 үшін)."""
    stmt = enrollment_details().where(Enrollment.student_id == student_id)
    return db.execute(stmt).all()


@app.post("/enrollments", response_model=EnrollmentOut, status_code=201, response_model_by_alias=True)
def create_enrollment(data: EnrollmentIn, db: SessionDep):
    """Студентті курсқа жазады; дубликат немесе жоқ entity — 409/404."""
    return services.enroll(db, data.course_id, data.student_id)
