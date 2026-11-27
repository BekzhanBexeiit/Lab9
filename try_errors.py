"""Step 3-тен кейінгі нұсқа: тіркелулер енді аутентификацияны талап етеді.
Скрипт әкімші ретінде кіреді — ол кез-келген студентті тіркей алады.
"""

import httpx

BASE = "http://localhost:8000"

# Тіркелулер енді кіруді талап етеді; әкімші кез-келген студентті тіркей алады.
login = httpx.post(
    f"{BASE}/auth/login",
    data={"username": "admin@example.com", "password": "admin-demo-pass"},
)
HEADERS = {"Authorization": f"Bearer {login.json()['access_token']}"}

CASES = [
    # (сипаттама, жол, body, күтілген статус, күтілген slug/мәтін)
    ("email already taken",  "/students",    {"name": "Aigerim Sadykova", "email": "aigerim@example.com"}, 409, "email-taken"),
    ("already enrolled",     "/enrollments", {"courseId": "modern-frontend", "studentId": 1},              409, "already-enrolled"),
    ("unknown course",       "/enrollments", {"courseId": "no-such-course", "studentId": 1},               404, "course-not-found"),
    ("unknown student",      "/enrollments", {"courseId": "modern-frontend", "studentId": 999},            404, "student-not-found"),
    ("name too short",       "/students",    {"name": "X", "email": "new@example.com"},                    422, "-"),
]

failed = 0
for title, path, body, status, slug in CASES:
    response = httpx.post(BASE + path, json=body, headers=HEADERS)
    ct = response.headers.get("content-type", "")
    ok = response.status_code == status and (slug == "-" or slug in response.text)
    failed += not ok
    mark = "ok  " if ok else "FAIL"
    print(f"{mark} {title:<20} {response.status_code}  {ct.split(';')[0]}  {slug}")
print(f"{len(CASES) - failed} of {len(CASES)} as expected")
