from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Local model (primary)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # Cloud fallback (optional)
    cloud_fallback_enabled: bool = False
    cloud_base_url: str = "https://api.openai.com/v1"
    cloud_api_key: str = ""
    cloud_model: str = "gpt-4o-mini"

    # Optional open-source integrations
    searxng_base_url: str = ""
    home_assistant_base_url: str = ""
    home_assistant_token: str = ""

    # Circuit breaker
    cb_failure_threshold: int = 3
    cb_cooldown_seconds: int = 30

    class Config:
        env_file = ".env"


settings = Settings()
