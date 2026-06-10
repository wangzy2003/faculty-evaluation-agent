from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "HR Secretary Agent"
    app_env: str = "development"
    database_url: str = "sqlite:///./hr_secretary.db"
    upload_dir: str = "uploads"
    backend_cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        validation_alias="BACKEND_CORS_ORIGINS",
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


settings = Settings()
