"""N+1 мәселесін байқайтын скрипт (Steps 5-6).

DataLoader-лардан БҰРЫН (Step 5):
  3 студент:  7 SQL сұраныс
  20 студент: 27 SQL сұраныс

DataLoader-лардан КЕЙІН (Step 6):
  3 студент:  3 SQL сұраныс
  20 студент: 3 SQL сұраныс

X-SQL-Queries хедерін counter.py middleware орнатады.
"""

import httpx

URL = "http://localhost:8000/graphql"

QUERIES = [
    (
        "students → enrollments → course",
        "{ students { name enrollments { course { title } } } }",
    ),
    (
        "enrollments → course, student",
        "{ enrollments { id course { title } student { name } } }",
    ),
]

for title, query in QUERIES:
    response = httpx.post(URL, json={"query": query})
    response.raise_for_status()
    rows = len(next(iter(response.json()["data"].values())))
    queries = response.headers["x-sql-queries"]
    print(f"{title:<34} rows: {rows:<3} SQL queries: {queries}")
