"""N+1 мәселесін тексеру — DataLoader арқылы шешілген.
students сұранысы енді тек әкімшіге арналған: токен жіберіледі.
Lab 9-да SQL queries: 4 (DataLoader-дан + get_optional_user-дан 1 қосылды).
"""

import httpx

BASE = "http://localhost:8000"
URL = BASE + "/graphql"

# students сұранысы тек әкімшіге арналған
login = httpx.post(
    f"{BASE}/auth/login",
    data={"username": "admin@example.com", "password": "admin-demo-password"},
)
HEADERS = {"Authorization": f"Bearer {login.json()['access_token']}"}

QUERIES = [
    (
        "students → enrollments → course",
        "{ students { name enrollments { course { title } } } }",
    ),
    (
        "enrollments → course, student",
        "{ enrollments { course { title } student { name } } }",
    ),
]

for title, query in QUERIES:
    response = httpx.post(URL, json={"query": query}, headers=HEADERS)
    data = response.json()["data"]
    if "students" in data:
        rows = len(data["students"])
    else:
        rows = len(data["enrollments"])
    sql = int(response.headers.get("x-sql-queries", 0))
    print(f"{title:<40} rows: {rows}   SQL queries: {sql}")
