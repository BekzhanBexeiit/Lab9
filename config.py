"""Жоба конфигурациясы — .env файлынан оқиды."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://catalog_app:change-me@localhost:5432/course_catalog"
    sql_echo: bool = False
    # GraphQL introspection-ды басқару: өндірісте False, дамытуда True
    graphql_introspection: bool = True

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
