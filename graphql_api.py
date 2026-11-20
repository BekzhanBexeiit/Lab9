"""GraphQL endpoint: Strawberry арқылы /graphql мекенжайында жұмыс істейді.

Файл структурасы (жоғарыдан төмен):
  1. Imports
  2. batch_loader()   — DataLoader фабрикасы (Step 6)
  3. Context          — сессия + loader-лар (Step 2 & 6)
  4. GraphQL типтері: CourseType, StudentType, EnrollmentType (Steps 2-3)
  5. UserError, input типтері, payload типтері (Step 4)
  6. Query            — барлық query resolver-лары (Steps 2-3)
  7. Mutation         — enroll, likeCourse (Step 4)
  8. Validation helpers: check_limit, parse_id (Step 7)
  9. extensions тізімі + Schema (Step 7)
 10. GraphQLRouter    — FastAPI-ға қосылатын роутер
"""

from collections import defaultdict
from datetime import datetime
from typing import Annotated

import services
import strawberry
from db import get_db
from fastapi import Depends
from graphql import GraphQLError
from models import Course, Enrollment, Student
from sqlalchemy import select
from sqlalchemy.orm import Session
from strawberry.dataloader import DataLoader
from strawberry.extensions import (
    DisableIntrospection,
    MaskErrors,
    MaxAliasesLimiter,
    QueryDepthLimiter,
)
from strawberry.fastapi import BaseContext, GraphQLRouter
from strawberry.types import Info

from config import settings

# ── 1. DataLoader batch фабрикасы ─────────────────────────────────────────

def batch_loader(db: Session, column, many: bool = False) -> DataLoader:
    """Барлық кілттер бойынша бір IN (...) сұранысымен жүктейді.

    Args:
        db:     SQLAlchemy сессиясы
        column: іздеу бағаны, мысалы Course.id, Enrollment.student_id
        many:   True — тізім қайтарады (enrollments), False — бір объект
    """
    model = column.class_  # бағаннан модель класын аламыз

    async def load(keys: list) -> list:
        # Бір WHERE ... IN (...) сұранысы — N+1 жоқ
        rows = db.scalars(select(model).where(column.in_(keys))).all()

        # Жолдарды кілт бойынша топтаймыз
        # (мысалы student_id=1 → [enrollment1, enrollment3])
        groups: dict = defaultdict(list)
        for row in rows:
            groups[getattr(row, column.key)].append(row)

        if many:
            # Кілт тәртібімен тізімдер қайтарамыз (DataLoader шарты!)
            return [groups[key] for key in keys]

        # Бір объект: бірінші немесе None
        return [groups[key][0] if groups[key] else None for key in keys]

    return DataLoader(load_fn=load)


# ── 2. Context — сессия + loader-лар ──────────────────────────────────────

class Context(BaseContext):
    """Әр HTTP сұранысына жеке context жасалады.

    Loader-лар осында тұрады — global болса бір пайдаланушының деректері
    екіншіге кетіп қалар еді.
    """

    def __init__(self, db: Session):
        super().__init__()
        self.db = db

        # Курсты кодымен табу (enrollments.course_id → Course.id)
        self.course = batch_loader(db, Course.id)

        # Студентті санымен табу (enrollments.student_id → Student.id)
        self.student = batch_loader(db, Student.id)

        # Курстың тіркелулері (Course.id → [Enrollment, ...])
        self.enrollments_of_course = batch_loader(
            db, Enrollment.course_id, many=True
        )

        # Студенттің тіркелулері (Student.id → [Enrollment, ...])
        self.enrollments_of_student = batch_loader(
            db, Enrollment.student_id, many=True
        )


def get_context(db: Annotated[Session, Depends(get_db)]) -> Context:
    """FastAPI Depends арқылы context жасайды."""
    return Context(db)


# ── 3. GraphQL типтері ─────────────────────────────────────────────────────

@strawberry.type(name="Course")
class CourseType:
    """GraphQL Course типі.

    Strawberry snake_case → camelCase ауыстырады: is_elective → isElective.
    """
    id: strawberry.ID
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str

    @strawberry.field
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        """Курстың тіркелулерін DataLoader арқылы жүктейді (N+1 жоқ)."""
        # self.id — курс коды (str), Enrollment.course_id-мен сәйкес
        return await info.context.enrollments_of_course.load(self.id)


@strawberry.type(name="Student")
class StudentType:
    """GraphQL Student типі."""
    id: strawberry.ID
    name: str
    email: str

    @strawberry.field
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        """Студенттің тіркелулерін DataLoader арқылы жүктейді."""
        # Student.id — сан, бірақ GraphQL-де ID → str, сондықтан int() керек
        return await info.context.enrollments_of_student.load(int(self.id))


@strawberry.type(name="Enrollment")
class EnrollmentType:
    """GraphQL Enrollment типі.

    course_id мен student_id — Python объектісінде бар,
    бірақ схемада көрінбейді (strawberry.Private).
    """
    id: strawberry.ID
    enrolled_at: datetime

    # Схемаға кірмейді, бірақ loader-лар үшін керек
    course_id: strawberry.Private[str]
    student_id: strawberry.Private[int]

    @strawberry.field
    async def course(self, info: Info) -> CourseType:
        """Тіркелудің курсын DataLoader арқылы жүктейді."""
        return await info.context.course.load(self.course_id)

    @strawberry.field
    async def student(self, info: Info) -> StudentType:
        """Тіркелудің студентін DataLoader арқылы жүктейді."""
        return await info.context.student.load(self.student_id)


# ── 4. Mutation типтері ────────────────────────────────────────────────────

@strawberry.type
class UserError:
    """Күтілген қате коды мен хабарламасы (data ішінде, errors-та емес)."""
    code: str
    message: str


@strawberry.input
class EnrollInput:
    """enroll mutation кірісі."""
    course_id: strawberry.ID   # → courseId JSON-да
    student_id: strawberry.ID  # → studentId JSON-да


@strawberry.type
class EnrollPayload:
    """enroll mutation шығысы — не enrollment, не userErrors."""
    enrollment: EnrollmentType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


@strawberry.type
class LikePayload:
    """likeCourse mutation шығысы."""
    course: CourseType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


def as_user_errors(err: services.ServiceError) -> list[UserError]:
    """ServiceError-ды userErrors тізіміне айналдырады."""
    return [UserError(code=err.code, message=err.message)]


# ── 5. Argument validation helpers ────────────────────────────────────────

def check_limit(limit: int) -> int:
    """limit аргументі 1..100 аралығында болуын тексереді.

    GraphQLError тастайды — MaskErrors жасырмайды,
    себебі бұл GraphQLError-дің өзі (original_error жоқ).
    """
    if limit < 1 or limit > 100:
        raise GraphQLError("limit must be between 1 and 100")
    return limit


def parse_id(value: strawberry.ID) -> int:
    """ID-ны санға айналдырады; сан емес болса GraphQLError тастайды."""
    try:
        return int(value)
    except ValueError:
        raise GraphQLError(f"Invalid ID: {value!r}") from None


def should_mask(error: GraphQLError) -> bool:
    """Қай қателерді жасыру керектігін шешеді.

    Логика:
    - original_error жоқ  → схемадан табылған қате (typo т.б.) → ЖАСЫРМАЙМЫЗ
    - original_error GraphQLError → біздің check_limit/parse_id → ЖАСЫРМАЙМЫЗ
    - basқа exception → күтілмеген (DB қатесі, bug) → ЖАСЫРАМЫЗ ("Unexpected error.")
    """
    original = error.original_error
    return original is not None and not isinstance(original, GraphQLError)


# ── 6. Query ───────────────────────────────────────────────────────────────

@strawberry.type
class Query:
    """Барлық GraphQL query resolver-лары."""

    @strawberry.field
    def courses(
        self, info: Info, is_elective: bool | None = None, limit: int = 20
    ) -> list[CourseType]:
        """Курстар тізімі; likes бойынша кему, limit — 1..100."""
        limit = check_limit(limit)
        stmt = (
            select(Course)
            .order_by(Course.likes.desc(), Course.id)
            .limit(limit)
        )
        if is_elective is not None:
            # isElective: true/false фильтрі
            stmt = stmt.where(Course.is_elective == is_elective)
        return info.context.db.scalars(stmt).all()

    @strawberry.field
    def course(self, info: Info, id: strawberry.ID) -> CourseType | None:
        """Бір курсты кодымен қайтарады; жоқ болса null."""
        return info.context.db.get(Course, id)

    @strawberry.field
    def students(self, info: Info, limit: int = 20) -> list[StudentType]:
        """Студенттер тізімі, id бойынша өсу ретімен."""
        limit = check_limit(limit)
        stmt = select(Student).order_by(Student.id).limit(limit)
        return info.context.db.scalars(stmt).all()

    @strawberry.field
    def student(self, info: Info, id: strawberry.ID) -> StudentType | None:
        """Бір студентті id бойынша қайтарады; жоқ болса null."""
        return info.context.db.get(Student, parse_id(id))

    @strawberry.field
    def enrollments(self, info: Info, limit: int = 20) -> list[EnrollmentType]:
        """Тіркелулер тізімі, id бойынша өсу ретімен."""
        limit = check_limit(limit)
        stmt = select(Enrollment).order_by(Enrollment.id).limit(limit)
        return info.context.db.scalars(stmt).all()


# ── 7. Mutation ────────────────────────────────────────────────────────────

@strawberry.type
class Mutation:
    """GraphQL mutation resolver-лары."""

    @strawberry.mutation
    def enroll(self, info: Info, input: EnrollInput) -> EnrollPayload:
        """Студентті курсқа жазады.

        ServiceError болса — userErrors қайтарады (status 200, data ішінде).
        Басқа exception — MaskErrors жасырады.
        """
        try:
            enrollment = services.enroll(
                info.context.db,
                str(input.course_id),
                parse_id(input.student_id),
            )
            return EnrollPayload(enrollment=enrollment)
        except services.ServiceError as err:
            return EnrollPayload(user_errors=as_user_errors(err))

    @strawberry.mutation
    def like_course(self, info: Info, id: strawberry.ID) -> LikePayload:
        """Курстың likes санын +1 арттырады."""
        try:
            course = services.like_course(info.context.db, str(id))
            return LikePayload(course=course)
        except services.ServiceError as err:
            return LikePayload(user_errors=as_user_errors(err))


# ── 8. Extensions + Schema + Router ───────────────────────────────────────

extensions = [
    # Максималды query тереңдігі: student→enrollments→course тереңдігі 3,
    # шегі 5 — заңды сұраныстарға жетеді, цикл шабуылдарын кеседі
    QueryDepthLimiter(max_depth=5),

    # Бір сұраныста 10-нан артық alias жіберуге тыйым (flood_likes шабуылы)
    MaxAliasesLimiter(max_alias_count=10),

    # Күтілмеген қате мәтінін клиенттен жасырады ("Unexpected error.")
    # Схема қателері (typo, Did you mean) ашық қалады
    MaskErrors(should_mask_error=should_mask),
]

# Introspection тек settings.graphql_introspection=True болғанда ғана қосулы
# .env-де GRAPHQL_INTROSPECTION=false деп жазса өшіріледі
if not settings.graphql_introspection:
    extensions.append(DisableIntrospection())

schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=extensions)

# FastAPI-ға include_router арқылы қосылатын роутер
# context_getter — әр сұраныста жаңа Context(db) жасайды
graphql_app = GraphQLRouter(schema, context_getter=get_context)
