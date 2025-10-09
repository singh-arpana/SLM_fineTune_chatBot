"""
config.py
Configuration settings for the SLM Chatbot
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings"""
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")
    
    # API Settings
    API_TITLE: str = "SLM Chatbot API"
    API_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    
    # Knowledge Base
    KB_FILE_PATH: str = "data/kb/knowledge_base.txt"
    
    # SLM Settings
    SLM_MODEL_NAME: str = "gpt4all-falcon-q4_0.gguf"
    SLM_MODEL_PATH: str = "models"
    SLM_MAX_TOKENS: int = 512
    SLM_TEMPERATURE: float = 0.7
    TOP_K_RESULTS: int = 5
    
    # (Using model_config above to configure env file and ignore extra env keys)

# Create global settings instance
settings = Settings()

# Ensure directories exist
Path(settings.SLM_MODEL_PATH).mkdir(parents=True, exist_ok=True)
Path(Path(settings.KB_FILE_PATH).parent).mkdir(parents=True, exist_ok=True)
