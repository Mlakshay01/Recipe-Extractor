"""
config.py
Centralised settings loaded from .env via pydantic-settings.
All other modules import `settings` from here instead of calling os.environ directly.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # LLM
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"

    # Database
    database_url: str

    # CORS
    frontend_origin: str = "http://localhost:3000"


# Single shared instance 
settings = Settings()