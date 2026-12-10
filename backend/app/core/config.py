"""Application settings, read from environment variables or a .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration.

    Values come from environment variables first, then from `.env`.
    `extra="ignore"` lets one .env file serve both Docker Compose and local runs.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Smart Road Safety Médenine"
    app_version: str = "0.1.0"

    # PostGIS database used by the application.
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/road_safety"
    # Separate database used by pytest. Never equals database_url.
    test_database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/road_safety_test"


settings = Settings()
