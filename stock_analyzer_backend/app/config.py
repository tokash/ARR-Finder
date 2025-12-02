from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database - supports both PostgreSQL and MySQL via DATABASE_URL
    # PostgreSQL: postgresql://user:pass@host:port/db
    # MySQL: mysql+pymysql://user:pass@host:port/db
    database_url: str = "sqlite:///./stock_analyzer.db"
    
    # FMP API
    fmp_api_key: str = ""
    
    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    openai_model_mini: str = "gpt-4o-mini"
    
    # App settings
    app_name: str = "Asymmetric Stock Analyzer"
    debug: bool = False
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
