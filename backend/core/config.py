from typing import List
from pydantic_settings import BaseSettings
from pydantic import field_validator
import os


class Settings(BaseSettings):
    DATABASE_URL: str = None    
    API_PREFIX: str = "/api"
    DEBUG: bool = False
    ALLOW_ORIGINS: List[str] = []
    OPENAPI_API_KEY: str

    @field_validator("ALLOW_ORIGINS", mode="before")
    @classmethod
    def parse_allow_origins(cls, v) -> List[str]:
        if isinstance(v, str):
            return v.split(",") if v else []
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()