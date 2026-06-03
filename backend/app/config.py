from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    app_name: str = "Agent Platform"
    secret_key: str = "changethis"
    debug: bool = False
    cors_origins: str = "http://localhost:3000"
    database_url: str = "postgresql+asyncpg://agentuser:agentpass@localhost:5432/agentplatform"
    redis_url: str = "redis://localhost:6379/0"
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    telegram_bot_token: Optional[str] = None
    slack_bot_token: Optional[str] = None
    slack_app_token: Optional[str] = None

    @property
    def cors_list(self):
        return [o.strip() for o in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()