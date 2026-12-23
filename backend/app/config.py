from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_env: str = "development"
    secret_key: str = "development-only-secret-change-before-production"
    database_url: str = "sqlite:///./phase1.db"
    cors_origins: str = "http://localhost:5173"
    max_upload_bytes: int = 25 * 1024 * 1024
    storage_root: str = "./storage"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    def validate_production(self) -> None:
        if self.app_env.lower() == "production" and (len(self.secret_key) < 32 or self.secret_key.startswith(("development", "replace-with", "change-me", "example"))):
            raise ValueError("Production requires a strong SECRET_KEY of at least 32 characters")

@lru_cache
def get_settings() -> Settings:
    value = Settings()
    value.validate_production()
    return value

settings = get_settings()
