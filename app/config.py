from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://merkle:merkle@localhost:5434/screencache"
    redis_url: str = "redis://localhost:6380/0"
    cache_ttl_seconds: int = 120

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
