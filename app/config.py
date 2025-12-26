"""
Configuration management for ZivAgent.
Loads settings from environment variables and .env file.
"""

import os
from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "db"
CHROMA_DIR = BASE_DIR / "chroma_db"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Keys
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")

    # Claude model configuration
    claude_model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 4096

    # Application settings
    app_name: str = "ZivAgent"
    debug: bool = True

    # Storage paths
    db_path: Path = DB_DIR
    chroma_path: Path = CHROMA_DIR

    # RAG settings
    rag_collection_name: str = "user_knowledge"
    rag_top_k: int = 5

    # Default user (single-user mode)
    default_user_id: str = "ziv"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Ensure directories exist
def ensure_directories():
    """Create required directories if they don't exist."""
    DB_DIR.mkdir(exist_ok=True)
    CHROMA_DIR.mkdir(exist_ok=True)
    TEMPLATES_DIR.mkdir(exist_ok=True)
    STATIC_DIR.mkdir(exist_ok=True)


# Initialize directories on import
ensure_directories()
