"""Өлшеу құралы: HTTP сұраныс ішіндегі SQL сұраныстар саны (X-SQL-Queries хедері).

ContextVar арқылы әр HTTP сұранысының өз санауышы болады.
SQLAlchemy before_cursor_execute оқиғасына жазылып, ол санауышты арттырады.
"""

from contextvars import ContextVar

from fastapi import FastAPI, Request
from sqlalchemy import event

from db import engine

# Санауыш — тізім, себебі FastAPI ішіндегі тасктар мен тредтер
# мутабельді объектті бөліседі (int болса бөлісілмейді).
_current: ContextVar[list[int] | None] = ContextVar("sql_counter", default=None)


@event.listens_for(engine, "before_cursor_execute")
def count_query(conn, cursor, statement, parameters, context, executemany):
    """Әр SQL нұсқауы орындалар алдында шақырылады."""
    box = _current.get()
    if box is not None:
        box[0] += 1


def install(app: FastAPI) -> None:
    """app-қа HTTP middleware тіркейді."""

    @app.middleware("http")
    async def add_sql_count(request: Request, call_next):
        box = [0]                    # жаңа сұраныс — жаңа санауыш
        token = _current.set(box)
        try:
            response = await call_next(request)
        finally:
            _current.reset(token)   # ContextVar-ды алдыңғы мәніне қайтарамыз
        # нәтижені хедерге жазамыз
        response.headers["X-SQL-Queries"] = str(box[0])
        return response
