from pydantic_settings import BaseSettings
from functools import lru_cache
 
 
class Settings(BaseSettings):
    # MongoDB
    MONGODB_URL: str
 
    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
 
    # CORS
    FRONTEND_URL: str = "http://localhost:5173"
 
    # App
    DEBUG: bool = False
 
    class Config:
        env_file = ".env"
 
 
@lru_cache()
def get_settings():
    return Settings()
