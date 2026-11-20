"""GraphQL схемасын SDL мәтін ретінде басып шығарады.

Пайдалану: python print_schema.py
Нәтиже: Course, Student, Enrollment типтері мен Query, Mutation
"""

from graphql_api import schema

print(schema.as_str())
