# Lab 9 — JWT аутентификация, рөлдер және GraphQL рұқсаттары

## Нөлден бастау (жаңа машинада)

```bash
# 1. Репозиторийді клондау
git clone https://github.com/BekzhanBexeiit/Lab9.git
cd Lab9

# 2. Виртуалды орта және тәуелділіктер
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# 3. .env файлын жасау (.env.example негізінде)
copy .env.example .env
# .env ішінде DATABASE_URL және SECRET_KEY-ді толтыру

# 4. Миграцияларды іске қосу
alembic upgrade head

# 5. Демо деректер
python seed.py          # курстар мен студенттер
python seed_users.py    # 4 демо пайдаланушы

# 6. Серверді іске қосу
python -m fastapi dev main.py
```

---

## Рұқсат матрицасы

| Маршрут | Анонимді | Студент | Әкімші |
|---|---|---|---|
| `GET /courses` | ✅ 200 | ✅ 200 | ✅ 200 |
| `GET /me` | ❌ 401 | ✅ 200 | ✅ 200 |
| `GET /enrollments` | ❌ 401 | ❌ 403 | ✅ 200 |
| `POST /enrollments` өзіне | ❌ 401 | ✅ 201 | ✅ 201 |
| `POST /enrollments` басқаға | ❌ 401 | ❌ 403 | ✅ 201 |
| `POST /students` | ❌ 401 | ❌ 403 | ✅ 201 |

**Ереже:** Студент тек өз тіркелуін жасай алады (`studentId == user.student_id`). Әкімші барлығын жасай алады.

---

## Демо пайдаланушылар

| Email | Пароль | Рөл |
|---|---|---|
| `admin@example.com` | `admin-demo-pass` | admin |
| `aigerim@example.com` | `aigerim-demo-pass` | student (id=1) |
| `daniyar@example.com` | `daniyar-demo-pass` | student (id=2) |
| `asel@example.com` | `asel-demo-pass` | student (id=3) |

---

## Шешімдер

**1. Неге Argon2id?**
Argon2id — 2015 жылғы Password Hashing Competition жеңімпазы. MD5/SHA-256-дан айырмашылығы: жады мен уақытты көп жұмсайды, яғни GPU-мен brute-force жасау өте қымбат. `pwdlib[argon2]` кітапханасы `m=65536` (64 MB жады) және `t=3` итерация қолданады.

**2. Неге DUMMY_HASH?**
Email табылмаса да хэш тексеруін жасаймыз (DUMMY_HASH арқылы). Себебі: хэш тексеру ~200 мс уақыт алады. Егер email жоқ кезде бірден `401` қайтарсақ, шабуылдаушы тіркелген email-дерді уақыт айырмашылығы арқылы табады (`timing attack`). DUMMY_HASH екі жағдайда да бірдей уақыт алдырады.

**3. Неге `Bearer` схемасы?**
`Authorization: Bearer <token>` — стандартты OAuth2/JWT схемасы. Cookie-ден айырмашылығы: мобильді қосымшалар мен үшінші тарап сервистері де қолдана алады. Біздің жүйеде frontend cookie-де сақтайды (HttpOnly), backend Bearer-мен тексереді.

---

## Эксперименттер журналы

### Эксперимент 1 — Кіру және `/me` (try_auth.py)

**Не тексереміз:** Дұрыс пароль → токен береді, қате пароль → 401, токенсіз `/me` → 401.

**Нәтиже:**
```
ok   login: right password       200  www-authenticate: -
ok   login: wrong password       401  www-authenticate: Bearer
ok   login: unknown e-mail       401  www-authenticate: Bearer
ok   /me without a token         401  www-authenticate: Bearer
ok   /me with a token            200  www-authenticate: -
ok   /me with a garbage token    401  www-authenticate: Bearer
6 of 6 as expected
```

**Бақылау:** Қате пароль мен белгісіз email бірдей хабарлама қайтарады (`Incorrect email or password`). Шабуылдаушы email тіркелген-тіркелмегенін білмейді.

---

### Эксперимент 2 — Уақыт шабуылы (try_timing.py)

**Не тексереміз:** Белгілі email мен белгісіз email үшін кіру уақыты бірдей болуы керек.

**Нәтиже (40 сұраныс):**
```
wrong password, 40 requests per case
unknown e-mail  median  210.3 ms
known e-mail    median  208.7 ms
```

**Бақылау:** Медиан уақыт айырмашылығы ~2 мс — бұл статистикалық шу, мағыналы айырмашылық емес. DUMMY_HASH timing attack-тан қорғайды. Argon2id бір тексерудің өзі ~200 мс уақыт алады — брутфорсты мүмкін емес етеді.

---

### Эксперимент 3 — Токен манипуляциясы (try_tokens.py)

**Не тексереміз:** 9 түрлі жалған токен — бәрі 401 болуы керек, тек бірінші (нақты) токен 200.

**Нәтиже:**
```
ok   valid token                 200  aigerim@example.com
ok   expired                     401  Invalid or expired token
ok   signed with another key     401  Invalid or expired token
ok   another issuer              401  Invalid or expired token
ok   no exp                      401  Invalid or expired token
ok   sub is not a number         401  Invalid or expired token
ok   sub of a missing user       401  Invalid or expired token
ok   payload edited, old sig     401  Invalid or expired token
ok   alg none, no signature      401  Invalid or expired token
9 of 9 as expected
```

**Бақылау:**
- **Мерзімі өткен токен** — `exp` өткен кезде JWT кітапханасы автоматты отказ береді.
- **Басқа кілтпен қол қойылған** — HMAC қолтаңбасы сәйкес келмейді → 401.
- **Payload өзгертілді, ескі қолтаңба** — қолтаңба header+payload негізінде есептеледі, payload өзгерсе сәйкес келмейді.
- **`alg: none`** — сервер тек `HS256` қабылдайды, `none` алгоритмін қабылдамайды.

---

### Эксперимент 4 — REST рұқсаттары (try_access.py)

**Не тексереміз:** Анонимді/студент/әкімші үш рөл × 5 маршрут матрицасы.

**Нәтиже:**
```
request                           anonymous      student        admin
GET /courses                      200            200            200
GET /me                           401            200            200
GET /enrollments                  401            403            200
POST /enrollments, for yourself   401            201            -
POST /enrollments, for another    401            403            201
14 of 14 as expected
```

**Бақылау:** Студент өзінің тіркелуін жасай алады (`studentId=1`, `user.student_id=1` сәйкес келеді). Студент басқаның тіркелуін жасағанда 403 алады — рөл емес, иелік тексеріледі.

---

### Эксперимент 5 — Қате жауаптар (try_errors.py)

**Не тексереміз:** Дубликат, жоқ ресурс, валидация қателерінің форматы.

**Нәтиже:**
```
ok   email already taken     409  application/json  email-taken
ok   already enrolled        409  application/json  already-enrolled
ok   unknown course          404  application/json  course-not-found
ok   unknown student         404  application/json  student-not-found
ok   name too short          422  application/json  -
5 of 5 as expected
```

**Бақылау:** Барлық қателер JSON форматында, `type` өрісінде машина оқитын slug бар. Frontend slug арқылы қатені локализациялай алады.

---

### Эксперимент 6 — GraphQL рұқсаттары (try_graphql_access.py)

**Не тексереміз:** GraphQL өрістеріне рөл бойынша рұқсат — 9 жағдай.

**Нәтиже:**
```
ok   me, no token             Authentication required
ok   me, student              aigerim@example.com student
ok   students, student        Admin role required
ok   students, admin          3
ok   student(2).email, student   Daniyar Bekov, email None
ok   student(1).email, student   aigerim@example.com
ok   student(2).email, admin     daniyar@example.com
ok   enrollments → email     2 shown, 2 hidden
ok   bad token                HTTP 401
9 of 9 as expected
```

**Бақылау:**
- `student(2).email` студент ретінде кіргенде `None` — GraphQL field-деңгей рұқсат жұмыс істейді.
- `enrollments` ішіндегі `student.email` — өзінікі (`aigerim`) көрінеді, басқалары `None`.
- `bad token` → HTTP 401 (GraphQL деңгейіне жетпей HTTP-деңгейде тоқтатылады).

---

### Эксперимент 7 — REST сканері (scan_routes.py)

**Не тексереміз:** Барлық REST маршруттарын автоматты сканерлеу — ашық маршруттарды анықтау.

**Нәтиже:**
```
route                            anonymous   student     admin
GET /courses                     200         200         200
GET /courses/{course_id}         200         200         200
GET /students/{student_id}       200         200         200
GET /me                          401         200         200
GET /enrollments                 401         403         200
POST /enrollments                401         422         201
POST /students                   401         403         201
...

open without a token:
  GET /courses
  GET /courses/{course_id}
  GET /students/{student_id}
```

**Бақылау:** `GET /courses` және `GET /students/{id}` анонимді қол жетімді — бұл дұрыс (каталог жалпыға ашық). `POST` маршруттары барлығы кіруді талап етеді.

---

### Эксперимент 8 — GraphQL сканері (scan_graphql.py)

**Не тексереміз:** Барлық GraphQL өрістерін токенсіз сканерлеу.

**Нәтиже:**
```
field                 anonymous
Query.courses         open
Query.course          open
Query.me              Authentication required
Query.students        Admin role required
Query.student         open
Query.enrollments     open
Course.enrollments    open
Student.enrollments   open
Student.email         open (өзінікі көрінеді, басқалары None)
Mutation.enroll       Authentication required
Mutation.likeCourse   open
```

**Бақылау:** `Query.me` және `Mutation.enroll` токен талап етеді. `Student.email` ашық — бірақ field resolver деңгейінде иелік тексеріледі (өзінікі ғана қайтарады). `Query.students` тек admin.

---

## Қауіп кестесі

| Қауіп | Шабуыл түрі | Шешім |
|---|---|---|
| Пароль дерекқорда ашық сақталады | Data breach | Argon2id хэш, тек хэш сақталады |
| Уақыт шабуылы (timing attack) | Side-channel | DUMMY_HASH — email табылмаса да хэш тексереді |
| Жалған токен жасау | Token forgery | HMAC-SHA256 қолтаңбасы, SECRET_KEY тек серверде |
| Мерзімі өткен токен | Replay attack | `exp` claim, 15 минут мерзімі |
| `alg: none` шабуылы | Algorithm confusion | Сервер тек `HS256` қабылдайды |
| Payload өзгерту | Tampering | Қолтаңба header+payload екеуін де қамтиды |
| Рөлді көтеру | Privilege escalation | Рөл JWT-де емес, дерекқорда сақталады |
| Басқаның деректерін өзгерту | IDOR | `can_access_student()` иелік тексереді |

---

## Жоба құрылымы

```
course-catalog-api/
├── main.py              — FastAPI қосымшасы, маршруттар
├── auth.py              — JWT dependency-лері, рөл тексеру
├── security.py          — Argon2id хэш, JWT create/read
├── graphql_api.py       — Strawberry GraphQL, рұқсат класстары
├── models.py            — SQLAlchemy модельдері (User қосылды)
├── schemas.py           — Pydantic схемалар
├── config.py            — .env конфигурация
├── db.py                — Дерекқор сессиясы
├── seed_users.py        — 4 демо пайдаланушы жасайды
├── check_users.py       — Пайдаланушыларды тексеру (4/4)
├── try_auth.py          — Эксперимент 1: кіру, /me (6/6)
├── try_timing.py        — Эксперимент 2: уақыт шабуылы
├── try_tokens.py        — Эксперимент 3: токен манипуляциясы (9/9)
├── try_access.py        — Эксперимент 4: REST матрицасы (14/14)
├── try_errors.py        — Эксперимент 5: қате форматтары (5/5)
├── try_graphql_access.py— Эксперимент 6: GraphQL рұқсаттары (9/9)
├── scan_routes.py       — Эксперимент 7: REST сканері
├── scan_graphql.py      — Эксперимент 8: GraphQL сканері
└── alembic/versions/
    └── 0003_create_users.py — users кестесі миграциясы

course-catalog/          — Next.js 15 frontend
├── app/login/           — Login беті (Server Action)
├── app/account/         — Аккаунт беті (verifySession)
├── lib/session.ts       — HttpOnly cookie басқару
├── lib/dal.ts           — verifySession() — /me API тексеру
└── middleware.ts        — /account/* маршруттарын қорғау
```
