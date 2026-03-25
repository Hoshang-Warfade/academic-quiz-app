from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List


class Settings(BaseSettings):
    # MongoDB
    MONGODB_URL: str

    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # CORS
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: str = ""

    # App
    DEBUG: bool = False

    class Config:
        env_file = ".env"

    def get_allowed_origins(self) -> List[str]:
        """Return normalized allowed origins from FRONTEND_URL and CORS_ORIGINS."""
        origins: List[str] = []

        if self.FRONTEND_URL:
            origins.append(self.FRONTEND_URL.strip())

        if self.CORS_ORIGINS:
            origins.extend(
                origin.strip()
                for origin in self.CORS_ORIGINS.split(",")
                if origin.strip()
            )

        # Remove duplicates while preserving order
        seen = set()
        deduped: List[str] = []
        for origin in origins:
            if origin not in seen:
                seen.add(origin)
                deduped.append(origin)

        return deduped

@lru_cache()
def get_settings():
    return Settings()
