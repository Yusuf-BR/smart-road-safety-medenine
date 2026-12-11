"""Application settings, read from environment variables or a .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration.

    Values come from environment variables first, then from `.env`.
    `extra="ignore"` lets one .env file serve both Docker Compose and local runs.

    Secrets have no default in the code: `JWT_SECRET` and the three DEMO
    passwords must be set in `.env` (see `.env.example`).
    """

    # `.env` next to the working directory (Docker) or at the repo root (local run
    # from backend/). Real environment variables always win.
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "Smart Road Safety Médenine"
    app_version: str = "0.1.0"

    # PostGIS database used by the application.
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/road_safety"
    # Separate database used by pytest. Never equals database_url.
    test_database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/road_safety_test"

    # Authentication (UT-01..UT-04). No hard-coded secret.
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Comma-separated list. Never a wildcard.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # DEMO accounts created by the seed (labelled DEMO in the user name).
    demo_admin_password: str
    demo_responsable_password: str
    demo_citoyen_password: str

    # bcrypt work factor (D6). 12 in production; tests set 4 to stay fast.
    bcrypt_rounds: int = 12

    # Directory where citizen-report photos are stored. Mounted as a Docker volume
    # in production; gitignored. Default is relative to the working directory.
    upload_dir: str = "uploads"

    @property
    def cors_origin_list(self) -> list[str]:
        """Allowed CORS origins as a list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()  # pyright: ignore[reportCallIssue]  # values come from the environment
