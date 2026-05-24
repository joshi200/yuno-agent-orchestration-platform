from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "llama3.2:3b"
    database_url: str = "sqlite:///./yuno_agents.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    telegram_bot_token: str = ""
    telegram_polling: bool = False
    mock_llm: bool = False

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
