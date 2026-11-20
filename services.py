"""Services layer: application rules without HTTP and without GraphQL.

Бұл файл барлық бизнес логиканы ұстайды. REST де, GraphQL де осы
функцияларды шақырады. Қате болса ServiceError тастайды,
ал әр қабат оны өз форматына аударады.
"""

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import Course, Enrollment, Student

# Constraint аты -> (код, хабарлама).
# Атаулар db.py-дағы naming_convention-нан шығады.
CONSTRAINT_ERRORS = {
    "students_email_key": (
        "EMAIL_TAKEN",
        "Student with this email already exists",
    ),
    "enrollments_course_id_student_id_key": (
        "ALREADY_ENROLLED",
        "Student is already enrolled in this course",
    ),
    "enrollments_course_id_fkey": (
        "COURSE_NOT_FOUND",
        "Course not found",
    ),
    "enrollments_student_id_fkey": (
        "STUDENT_NOT_FOUND",
        "Student not found",
    ),
}


class ServiceError(Exception):
    """Күтілген қате: REST пен GraphQL әрқайсысы өз тіліне аударатын код."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code        # мысалы "ALREADY_ENROLLED"
        self.message = message  # адамға оқылатын мәтін


def commit(db: Session) -> None:
    """db.commit() орындайды; IntegrityError-ды ServiceError-ға айналдырады.

    Белгісіз violation болса — қайта тастайды (бұл баг, 500 болсын).
    """
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()  # транзакцияны тазалау керек, әйтпесе сессия сынып тұрады
        # psycopg диагностикасынан constraint атын аламыз
        name = exc.orig.diag.constraint_name  # type: ignore[union-attr]
        known = CONSTRAINT_ERRORS.get(name)
        if known is None:
            raise  # белгісіз — бағдарламашыға 500 беріледі
        raise ServiceError(*known) from exc


def create_student(db: Session, name: str, email: str) -> Student:
    """Жаңа студент жасайды және базаға сақтайды."""
    student = Student(name=name, email=email)
    db.add(student)
    commit(db)
    return student


def enroll(db: Session, course_id: str, student_id: int) -> Enrollment:
    """Студентті курсқа жазады."""
    enrollment = Enrollment(course_id=course_id, student_id=student_id)
    db.add(enrollment)
    commit(db)
    return enrollment


def like_course(db: Session, course_id: str) -> Course:
    """Курстың likes санын 1-ге арттырады және жаңартылған курсты қайтарады."""
    stmt = (
        update(Course)
        .where(Course.id == course_id)
        .values(likes=Course.likes + 1)
        .returning(Course)
    )
    course = db.scalars(stmt).one_or_none()
    if course is None:
        # курс жоқ — ServiceError тастаймыз
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    commit(db)
    return course
