"""Бір POST сұранысында 12 likeCourse mutation alias арқылы жібереді (Step 7).

Қорғаусыз: 12 like бірден жазылады, SQL queries: 24
Қорғанысы бар: "12 aliases found. Allowed: 10" қатесі, SQL queries: 0

Іске қосу алдында seed.sql деректері болуы керек (api-design курсы 11 likes-пен).
"""

import httpx

URL = "http://localhost:8000/graphql"

# a1...a12 alias-пен 12 likeCourse mutation бір сұранысқа жиналды
operations = " ".join(
    f'a{i}: likeCourse(id: "api-design") {{ course {{ likes }} }}'
    for i in range(1, 13)
)
response = httpx.post(URL, json={"query": "mutation { " + operations + " }"})
body = response.json()

print("HTTP status:", response.status_code)
if body.get("errors"):
    print("error:", body["errors"][0]["message"])
else:
    print("likes:", [body["data"][f"a{i}"]["course"]["likes"] for i in range(1, 13)])
print("SQL queries:", response.headers["x-sql-queries"])
