from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    redis_url: str
    queue_name: str = "jobs"
    
    high_load_threshold: int = 50
    low_max_batch: int = 8
    low_window_ms: int = 5
    high_max_batch: int = 64
    high_window_ms: int = 20

    class Config:
        env_prefix = ""
        case_sensitive = False

settings = Settings()