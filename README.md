# 📚 Course Catalog API — Лаб 8

> **Advanced Web Technologies · Lab 8**  
> GraphQL alongside REST: бір дерекқорға екі кіреберіс

---

## 🗂 Жоба туралы

Бұл жоба FastAPI + SQLAlchemy + PostgreSQL негізіндегі курс каталогы API-ы.  
Лаб 8-де REST-ке қоса **GraphQL (Strawberry)** қосылды — екеуі бір дерекқорды, бір services қабатын пайдаланады.

```
course-catalog-api/
├── main.py          # REST маршруттары + /graphql роутері
├── services.py      # Бизнес ережелер (REST де GraphQL де пайдаланады)
├── problem.py       # REST қателері → Problem Details (RFC 9457)
├── graphql_api.py   # GraphQL схема, типтер, мутациялар, DataLoader, қорғаныс
├── counter.py       # X-SQL-Queries хедері (SQL санауыш)
├── config.py        # .env конфигурациясы
├── db.py            # SQLAlchemy engine + get_db dependency
├── models.py        # ORM модельдері: Course, Student, Enrollment
├── schemas.py       # Pydantic схемалары (REST input/output)
├── seed.sql         # Бастапқы деректер (6 курс, 3 студент, 6 тіркелу)
├── more_students.sql# N+1 эксперименті үшін +17 студент
├── try_errors.py    # Критерий 1 тексеруі → 5 of 5
├── try_graphql.py   # Критерий 2-3 тексеруі → 8 of 8
├── try_n_plus_1.py  # Критерий 4 тексеруі → SQL queries: 3
├── try_protection.py# Критерий 5 тексеруі
├── flood_likes.py   # Alias flood шабуылы тексеруі
├── measure.py       # Критерий 6 тексеруі (REST vs GraphQL өлшеу)
├── print_schema.py  # GraphQL схемасын SDL-мен басып шығарады
└── alembic/         # Миграциялар (0001, 0002)
```

---

## ⚡ Іске қосу

### Алғышарттар
- Python 3.11+
- PostgreSQL 16+
- Node.js 18+ (frontend үшін)

### 1. Дерекқор жасау (postgres superuser ретінде)

```sql
CREATE ROLE catalog_app LOGIN PASSWORD 'change-me';
CREATE DATABASE course_catalog OWNER catalog_app;
```

### 2. Backend іске қосу

```bash
# Виртуалды орта
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows
# source .venv/bin/activate        # Mac/Linux

# Пакеттер орнату
pip install -r requirements.txt

# .env файлын жасау
cp .env.example .env

# Миграциялар (кестелер жасалады)
alembic upgrade head

# Бастапқы деректер жүктеу
psql -h localhost -U catalog_app -d course_catalog -v ON_ERROR_STOP=1 -f seed.sql

# Серверді іске қосу
fastapi dev main.py
```

### 3. Frontend іске қосу (жеке терминалда)

```bash
cd ../course-catalog
npm install
npm run dev
```

### 4. Браузерде ашу

| Адрес | Не |
|---|---|
| http://localhost:8000/docs | REST Swagger UI |
| http://localhost:8000/graphql | **GraphiQL** редактор |
| http://localhost:3000/my-courses | GraphQL беті |
| http://localhost:3000/my-courses-rest | REST беті |

---

## ✅ Тексеру скриптері

Сервер іске қосылған соң (жаңа терминалда):

```bash
python try_errors.py      # → 5 of 5 as expected
python try_graphql.py     # → 8 of 8 as expected
python try_n_plus_1.py    # → SQL queries: 3
python measure.py         # → REST: 5 req | GraphQL: 1 req
```

**Нәтиже:**
```
try_errors.py:
ok   email already taken  409  application/problem+json  email-taken
ok   already enrolled     409  application/problem+json  already-enrolled
ok   unknown course       404  application/problem+json  course-not-found
ok   unknown student      404  application/problem+json  student-not-found
ok   name too short       422  application/json          -
5 of 5 as expected

try_graphql.py:
ok   courses(limit: 2)         ai-integration,modern-frontend
ok   course(id: "api-design")  API Design: REST vs GraphQL
ok   course(id: "nope")        None
ok   student(id: 2) → courses  3
ok   enroll twice              ALREADY_ENROLLED
ok   enroll: unknown course    COURSE_NOT_FOUND
ok   enroll: unknown student   STUDENT_NOT_FOUND
ok   unknown field             Cannot query field 'titel' on type 'Course'
8 of 8 as expected

try_n_plus_1.py:
students → enrollments → course    rows: 3   SQL queries: 3
enrollments → course, student      rows: 6   SQL queries: 3

measure.py:
         requests  rounds  bytes  SQL queries
REST     5         2       1126   5
GraphQL  1         1       341    3
```

---

## 🏗 Не өзгерді — Лаб 8

### 1. Services қабаты (`services.py` + `problem.py`)

Бизнес ережелер бір жерде — `services.py`. Қате болса `ServiceError(code, message)` тастайды.

```python
# services.py — мысал
class ServiceError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code        # "ALREADY_ENROLLED"
        self.message = message  # "Student is already enrolled..."
```

REST оны **Problem Details** форматына аударады (`application/problem+json`):
```json
{
  "type": "https://example.com/problems/already-enrolled",
  "title": "Already enrolled",
  "status": 409,
  "detail": "Student is already enrolled in this course",
  "instance": "/enrollments"
}
```

GraphQL оны **userErrors**-қа аударады:
```json
{
  "data": {
    "enroll": {
      "enrollment": null,
      "userErrors": [{"code": "ALREADY_ENROLLED", "message": "..."}]
    }
  }
}
```

**Басты идея:** бір ереже — екі жерде қайталанбайды.

---

### 2. GraphQL endpoint (`graphql_api.py`)

`/graphql` мекенжайында Strawberry арқылы толық GraphQL API:

```python
# Контекст — әр сұранысқа жеке сессия
class Context(BaseContext):
    def __init__(self, db: Session):
        self.db = db
        self.course = batch_loader(db, Course.id)
        self.enrollments_of_student = batch_loader(db, Enrollment.student_id, many=True)
        # ...
```

**Типтер:**
```graphql
type Course {
  id: ID!
  title: String!
  credits: Int!
  isElective: Boolean!
  likes: Int!
  level: String!
  enrollments: [Enrollment!]!
}

type Student {
  id: ID!
  name: String!
  enrollments: [Enrollment!]!
}

type Enrollment {
  id: ID!
  enrolledAt: DateTime!
  course: Course!
  student: Student!
}
```

---

### 3. "Менің курстарым" — бір GraphQL сұранысы

```graphql
query MyCourses($id: ID!) {
  student(id: $id) {
    name
    enrollments {
      course { title credits level }
    }
  }
}
```

Variables: `{"id": "2"}`

**Жауап:**
```json
{
  "data": {
    "student": {
      "name": "Bekzhan Bexeiit",
      "enrollments": [
        {"course": {"title": "Modern Frontend: React & Next.js", "credits": 5, "level": "intermediate"}},
        {"course": {"title": "Backend Foundations: FastAPI", "credits": 5, "level": "intermediate"}},
        {"course": {"title": "AI/LLM Integration", "credits": 5, "level": "beginner"}}
      ]
    }
  }
}
```

REST-те бұл үшін **5 сұраныс, 2 раунд** кетер еді. GraphQL-де — **1 сұраныс, 1 раунд**.

---

### 4. Мутациялар + userErrors

```graphql
mutation Enroll($input: EnrollInput!) {
  enroll(input: $input) {
    enrollment { id enrolledAt course { title } }
    userErrors { code message }
  }
}
```

Variables: `{"input": {"courseId": "ai-integration", "studentId": "3"}}`

**Екінші рет жіберсе (дубликат):**
```json
{
  "data": {
    "enroll": {
      "enrollment": null,
      "userErrors": [{"code": "ALREADY_ENROLLED", "message": "Student is already enrolled in this course"}]
    }
  }
}
```

**likeCourse мутациясы:**
```graphql
mutation {
  likeCourse(id: "api-design") {
    course { id likes }
    userErrors { code }
  }
}
```

---

### 5. N+1 мәселесі және DataLoader

**DataLoader-сыз (бұрын):**
```
3 студент  → 7 SQL сұраныс  (1 + 3 + 3)
20 студент → 27 SQL сұраныс (1 + 20 + 6)
```

**DataLoader-мен (қазір):**
```
3 студент  → 3 SQL сұраныс  ✅
20 студент → 3 SQL сұраныс  ✅  (студент саны өссе де өзгермейді!)
```

```python
# graphql_api.py — batch_loader
def batch_loader(db: Session, column, many: bool = False) -> DataLoader:
    async def load(keys: list) -> list:
        # Бір WHERE ... IN (...) сұранысы
        rows = db.scalars(select(model).where(column.in_(keys))).all()
        groups = defaultdict(list)
        for row in rows:
            groups[getattr(row, column.key)].append(row)
        if many:
            return [groups[key] for key in keys]      # кілт тәртібімен!
        return [groups[key][0] if groups[key] else None for key in keys]
    return DataLoader(load_fn=load)
```

**Маңызды ереже:** нәтиже кілттер тізімімен бірдей ұзындықта және бірдей тәртіпте болуы керек.

---

### 6. Қорғаныс (`graphql_api.py`)

| Шабуыл | Қорғаныс | Қате хабарламасы |
|---|---|---|
| Тереңдік > 5 | `QueryDepthLimiter(max_depth=5)` | `'Cycle' exceeds maximum operation depth of 5` |
| 12 alias бір сұранысда | `MaxAliasesLimiter(max_alias_count=10)` | `12 aliases found. Allowed: 10` |
| `limit: -1` | `check_limit()` resolver-да | `limit must be between 1 and 100` |
| `id: "abc"` | `parse_id()` resolver-да | `Invalid ID: 'abc'` |
| DB қатесі мәтіні | `MaskErrors` | `Unexpected error.` |
| Introspection | `GRAPHQL_INTROSPECTION` env | Өшіруге болады |

```python
# graphql_api.py — extensions
extensions = [
    QueryDepthLimiter(max_depth=5),
    MaxAliasesLimiter(max_alias_count=10),
    MaskErrors(should_mask_error=should_mask),
]
if not settings.graphql_introspection:
    extensions.append(DisableIntrospection())

schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=extensions)
```

**Flood шабуылы тексеруі:**
```bash
python flood_likes.py
# Қорғанысыз: likes: [12, 13, 14, ... 23]  SQL queries: 24
# Қорғанысты: error: 12 aliases found. Allowed: 10  SQL queries: 0
```

---

### 7. X-SQL-Queries хедері (`counter.py`)

Әр HTTP жауапта SQL сұраныстар санын көрсетеді:

```python
# counter.py — ContextVar арқылы әр сұраныстың өз санауышы
_current: ContextVar[list[int] | None] = ContextVar("sql_counter", default=None)

@event.listens_for(engine, "before_cursor_execute")
def count_query(conn, cursor, statement, ...):
    box = _current.get()
    if box is not None:
        box[0] += 1
```

```bash
curl -i http://localhost:8000/courses
# x-sql-queries: 1
```

---

### 8. Next.js — екі "Менің курстарым" беті

**GraphQL нұсқа** (`app/my-courses/page.tsx`):
```typescript
// lib/graphql.ts — errors тексеру маңызды!
const body = await res.json() as { data: T | null; errors?: GraphQLError[] };
if (body.errors?.length) {
    throw new GraphQLRequestError(body.errors);  // status 200 болса да!
}
```

**REST нұсқа** (`app/my-courses-rest/page.tsx`):
```typescript
// 2 раунд: алдымен студент + тіркелулер, содан курстар
const [student, enrollments] = await Promise.all([
    getJson<Student>("/students/2"),
    getJson<Enrollment[]>("/students/2/enrollments"),
]);
const courses = await Promise.all(
    enrollments.map(e => getJson<Course>(`/courses/${e.courseId}`))
);
```

---

## 📊 REST vs GraphQL салыстыру

"Менің курстарым" беті, студент 2, `measure.py` нәтижесі:

| Критерий | REST | GraphQL |
|---|---|---|
| Сұраныс саны | **5** | **1** |
| Раунд саны | **2** | **1** |
| Деректер мөлшері | **1126 байт** | **341 байт** |
| SQL сұраныс | **5** | **3** |
| SQL өсу (20 студент) | 24–27 (сызықты) | **3** (тұрақты) |
| Query мәтін қатесі | 404/422, HTTP статус | 200, `errors` кілті |
| Ереже қатесі (дубликат) | 409, `application/problem+json` | 200, `userErrors[0].code` |
| HTTP кэш | ✅ URL бойынша кэшке алынады | ❌ POST — кэш жоқ |
| Қымбат query қорғаныс | Маршрутта шектелген | Depth + Alias лимиттер |

**Қорытынды:** REST тұрақты, кэшке алынатын, public ресурстарға (курстар тізімі) ыңғайлы. GraphQL жеке экрандарға (менің курстарым) тиімді — 3× аз байт, 5× аз сұраныс, студент саны өссе де SQL тұрақты.

---

## 🧪 Эксперимент логы

| # | Эксперимент | Не көрдім | Себебі | Қалай түзеттім |
|---|---|---|---|---|
| 1 | `titel` деп жазу қатесі; `is_elective` snake_case | Status 200, `errors[0].message: "Cannot query field 'titel'... Did you mean 'title'?"` | GraphQL движок схемамен салыстырып тексереді; Strawberry snake_case → camelCase аударады | `title` деп түзеттім; `isElective` пайдаландым |
| 2 | `course` query-дан `\| None` алып тастадым | `"Cannot return null for non-nullable field"`, `data: null` болды | `!` белгісі null қайтармауды уәде етеді; бұзса null жоғары тарайды | `\| None` қайтардым |
| 3 | Mutation-ды GET-пен жібердім | HTTP 400: `"mutations are not allowed when using GET"` | GET — safe метод, мутациялар тек POST арқылы | POST пайдалану керек |
| 4 | `more_students.sql` — 20 студент, SQL санауыш | 3 студент: 7 SQL; 20 студент: 27 SQL | Lazy loading: әр студент үшін жеке SELECT | DataLoader қостым → 3 SQL тұрақты |
| 5 | `batch_loader`-да `return list(rows)` | 1-ші query: `WrongNumberOfResultsReturned`; 2-ші query: қате жоқ бірақ 4/6 қате курс | DataLoader кілт тәртібімен бірдей ұзындық күтеді | `groups` dict пайдаланып кілт бойынша сорттадым |
| 6 | 6 қауіпті query қорғаусыз/қорғанысты | Қорғаусыз: DB қатесі мәтіні, SQL, параметрлер клиентке кетті | Шектеу жоқ → сервер бәрін орындайды | Extensions + `check_limit` + `parse_id` қостым |
| 7 | `GRAPHQL_INTROSPECTION=false`, typo | `__schema` query бұғатталды; typo `{cours{title}}` → `"Did you mean 'course'?"` әлі жұмыс істейді | Introspection схема картасын жасырады бірақ өрістерді жасырмайды | Авторизация схема жасырудан тиімді |
| 8 | (a) typo бетте; (b) `errors` тексеру жоқ; (c) API тоқтатылды | (a) `GraphQLRequestError: Cannot query field 'titel'`; (b) `TypeError: Cannot destructure... null`; (c) `TypeError: fetch failed` | (a) `gql` `errors` тексереді; (b) тексермесе себеп жасырылады; (c) HTTP жауап жоқ | (a) typo түзетті; (b) `if (body.errors?.length) throw` қайтардым |

---

## 🔑 Шешімдер

**1. Ережелер неге `services.py`-да?**  
REST де GraphQL де бір ережені пайдаланады. `main.py`-да болса GraphQL үшін көшіру керек еді — 2 көшірме уақыт өте ажырасады. `services.py`-да бір жазылса, жаңа ереже қосқанда тек сол жерді өзгерту жеткілікті.

**2. Loader-лар неге `Context`-та (request-қа жеке)?**  
Loader нәтижені кілт бойынша кэштейді. Application-деңгейінде болса: бір пайдаланушының деректері екіншіге кетеді, дерекқор өзгерісі байқалмайды. `Context` әр сұранысқа жаңа жасалады — оқшаулық кепілдіктелген. Batch функция кілт бойынша сорттайды — позиция бойынша емес, себебі DB тәртібі гарантия емес.

**3. Қорғаныс неге екі қабат (`check_limit`/`parse_id` + `MaskErrors`)?**  
`MaskErrors` бәрін `"Unexpected error."` деп жасырады. Бірақ `limit: -1` немесе `id: "abc"` үшін клиентке нақты хабарлама керек — `"limit must be between 1 and 100"`. Болжай алатын жағдайларды өзіміз тексереміз (нақты хабарлама), болжай алмайтындарды (DB overflow, bug) `MaskErrors` жасырады.

---

## 📝 Commit тарихы

```
1. Add services layer and Problem Details for REST
2. Add GraphQL endpoint with course queries
3. Add Student and Enrollment types
4. Add enroll and likeCourse mutations with userErrors
5. Add SQL query counter and N+1 check
6. Load related objects with DataLoaders
7. Add GraphQL protections
8. Add REST routes for My courses and measure.py
9. Add README with comparison
```

---

*Лаб 8 · Advanced Web Technologies · Bekzhan Bexeiit*
