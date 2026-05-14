"""
Configuration management using Pydantic Settings.

Why Pydantic Settings?
- Type validation: Ensures API keys are strings, not accidentally None
- Auto-loading from .env: No manual os.getenv() calls
- Validation on startup: Fails fast if required keys are missing
- IDE autocomplete: Better developer experience
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    The model_config tells Pydantic to:
    1. Look for a .env file in the same directory
    2. Be case-insensitive (GROQ_API_KEY = groq_api_key)
    3. Load extra fields without error
    """
    
    # Required API Keys
    groq_api_key: str  # Will raise ValidationError if missing
    tavily_api_key: str
    
    # Optional LangSmith Observability
    langchain_tracing_v2: bool = False
    langchain_api_key: Optional[str] = None
    langchain_project: str = "financial-intel-system"
    
    # Application Settings
    environment: str = "development"
    log_level: str = "INFO"
    
    # LLM Configuration
    model_name: str = "llama-3.3-70b-versatile"  # Groq's LLaMA 3.3 70B
    temperature: float = 0.0  # Deterministic for financial analysis
    max_tokens: int = 4096
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )


# Singleton instance - import this everywhere
settings = Settings()


def validate_settings() -> dict[str, bool]:
    """
    Validate all API keys are properly set.
    Returns dict of service: is_configured status.
    
    Call this in main.py on startup to fail fast.
    """
    return {
        "groq": bool(settings.groq_api_key and settings.groq_api_key != "your_groq_api_key_here"),
        "tavily": bool(settings.tavily_api_key and settings.tavily_api_key != "your_tavily_api_key_here"),
        "langsmith": bool(settings.langchain_tracing_v2 and settings.langchain_api_key),
    }
