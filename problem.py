"""REST: қателерді Problem Details форматына аудару (RFC 9457).

Problem Details — API қателерін JSON-мен стандартты сипаттау жолы.
Content-Type: application/problem+json болады.
"""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from services import ServiceError

# Барлық type URI-лердің басы
BASE = "https://example.com/problems/"

# ServiceError коды -> (HTTP статус, type соңы, title)
PROBLEMS = {
    "EMAIL_TAKEN":      (409, "email-taken",       "Email already in use"),
    "ALREADY_ENROLLED": (409, "already-enrolled",  "Already enrolled"),
    "COURSE_NOT_FOUND": (404, "course-not-found",  "Course not found"),
    "STUDENT_NOT_FOUND":(404, "student-not-found", "Student not found"),
}


def problem(
    request: Request,
    status: int,
    title: str,
    detail: str | None = None,
    type: str = "about:blank",
    headers: dict | None = None,
    **extra,          # кез-келген қосымша өрістер (мысалы errors= bonus task-та)
) -> JSONResponse:
    """RFC 9457 форматындағы JSONResponse жасайды."""
    body: dict = {
        "type": type,
        "title": title,
        "status": status,
    }
    if detail is not None:
        body["detail"] = detail          # detail болғанда ғана қосамыз
    body["instance"] = request.url.path  # қай endpoint-та болды
    body.update(extra)                   # қосымша өрістер (bonus)

    return JSONResponse(
        body,
        status_code=status,
        headers=headers,
        media_type="application/problem+json",
    )


def install(app: FastAPI) -> None:
    """app-қа екі exception handler тіркейді."""

    @app.exception_handler(ServiceError)
    async def on_service_error(request: Request, exc: ServiceError):
        # ServiceError кодын PROBLEMS кестесінен іздейміз
        entry = PROBLEMS.get(exc.code)
        if entry is None:
            # белгісіз код — әдепкі 500
            return problem(request, 500, "Internal Server Error")
        status, slug, title = entry
        return problem(
            request,
            status,
            title,
            detail=exc.message,
            type=BASE + slug,     # мысалы https://example.com/problems/email-taken
        )

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, exc: StarletteHTTPException):
        # FastAPI + Starlette жүйелік қателері: 404 (жоқ route), 405 (тыйым метод) т.б.
        title = HTTPStatus(exc.status_code).phrase  # "Not Found", "Method Not Allowed"
        # detail тек title-дан өзгеше болса ғана қосамыз
        detail = exc.detail if exc.detail != title else None
        return problem(
            request,
            exc.status_code,
            title,
            detail=detail,
            headers=exc.headers,  # мысалы Allow: GET хедері 405-те сақталсын
        )
