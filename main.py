"""FastAPI негізгі файлы — REST маршруттары және /graphql роутері."""

from typing import Annotated

import auth
import counter
import problem
import services
from auth import AdminUser, CurrentUser, can_access_student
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
    UserOut,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import Depends, FastAPI, HTTPException

# ── App инициализациясы ────────────────────────────────────────────────────

app = FastAPI(title="Course Catalog API")

problem.install(app)
counter.install(app)

app.include_router(auth.router)
app.include_router(graphql_app, prefix="/graphql")

# ── Dependency ────────────────────────────────────────────────────────────

SessionDep = Annotated[Session, Depends(get_db)]


# ── Root ──────────────────────────────────────────────────────────────────

@app.get("/")
def read_root():
    return {"message": "Course Catalog API"}


# ── Me ────────────────────────────────────────────────────────────────────

@app.get("/me", response_model=UserOut)
def get_me(user: CurrentUser):
    """Ағымдағы пайдаланушының деректерін қайтарады."""
    return user


# ── Courses ───────────────────────────────────────────────────────────────

@app.get("/courses", response_model=list[CourseOut])
def list_courses(db: SessionDep):
    stmt = select(Course).order_by(Course.likes.desc(), Course.id)
    return db.scalars(stmt).all()


@app.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, db: SessionDep):
    course = db.get(Course, course_id)
    if course is None:
        raise services.ServiceError("COURSE_NOT_FOUND", "Course not found")
    return course


@app.post("/courses/{course_id}/like", response_model=CourseOut)
def like_course(course_id: str, db: SessionDep):
    return services.like_course(db, course_id)


# ── Students ──────────────────────────────────────────────────────────────

@app.post("/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentIn, db: SessionDep):
    return services.create_student(db, data.name, data.email)


@app.get("/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: SessionDep):
    student = db.get(Student, student_id)
    if student is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    return student


# ── Enrollments ───────────────────────────────────────────────────────────

def enrollment_details():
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


@app.get(
    "/enrollments",
    response_model=list[EnrollmentDetail],
    response_model_by_alias=True,
)
def list_enrollments(db: SessionDep, _: AdminUser):
    """Тек әкімші барлық тіркелулерді көре алады."""
    return db.execute(enrollment_details()).all()


@app.get(
    "/students/{student_id}/enrollments",
    response_model=list[EnrollmentDetail],
    response_model_by_alias=True,
)
def list_student_enrollments(student_id: int, db: SessionDep):
    stmt = enrollment_details().where(Enrollment.student_id == student_id)
    return db.execute(stmt).all()


@app.post(
    "/enrollments",
    response_model=EnrollmentOut,
    status_code=201,
    response_model_by_alias=True,
)
def create_enrollment(data: EnrollmentIn, db: SessionDep, user: CurrentUser):
    """Студент тек өзін тіркей алады; әкімші кімді болса да тіркей алады."""
    if not can_access_student(user, data.student_id):
        raise HTTPException(status_code=403, detail="You can enroll only yourself")
    return services.enroll(db, data.course_id, data.student_id)


# ── Stats ─────────────────────────────────────────────────────────────────

@app.get("/stats/courses")
def stats_courses(db: SessionDep):
    courses = db.scalars(select(Course)).all()
    return [{"id": c.id, "title": c.title, "likes": c.likes} for c in courses]
