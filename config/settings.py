import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # App Mode
    TRADING_MODE: str = "PAPER"  # PAPER or LIVE
    
    # DB & Cache
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/trading_db"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Kotak Neo API Credentials
    KOTAK_NEO_CONSUMER_KEY: str = "your_consumer_key"
    KOTAK_NEO_CONSUMER_SECRET: str = "your_consumer_secret"
    KOTAK_NEO_USERNAME: str = "your_username"
    KOTAK_NEO_PASSWORD: str = "your_password"
    KOTAK_NEO_PIN: str = "your_mpin"
    KOTAK_NEO_TOTP_SECRET: str = "your_totp_secret"
    
    # Ollama / AI Settings
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "deepseek-r1:8b"  # Default model
    
    # Telegram Bot
    TELEGRAM_BOT_TOKEN: str = "your_bot_token"
    TELEGRAM_CHAT_ID: str = "your_chat_id"
    
    # Risk Limits
    MAX_DAILY_LOSS_PCT: float = 2.0  # % of total capital
    MAX_DRAWDOWN_PCT: float = 10.0  # % of peak capital
    MAX_OPEN_POSITIONS: int = 5
    CONSECUTIVE_LOSS_LIMIT: int = 3
    MAX_MARGIN_UTILIZATION_PCT: float = 80.0
    EMERGENCY_KILL_SWITCH: bool = False
    
    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Strategy Parameters
    NIFTY_LOT_SIZE: int = 75
    BANKNIFTY_LOT_SIZE: int = 15
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
