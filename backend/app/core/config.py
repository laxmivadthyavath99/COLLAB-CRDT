from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    APP_NAME: str = "CollabCRDT"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_ORIGINS: str = "*"  # Changed to allow all by default
    MAX_ROOMS: int = 100
    MAX_CLIENTS_PER_ROOM: int = 20
    DOCUMENT_TTL_SECONDS: int = 3600

    @property
    def origins_list(self) -> List[str]:
        """Return list of allowed origins."""
        origins_str = os.getenv("ALLOWED_ORIGINS", "*")
        
        # Development mode - allow all
        if origins_str == "*" or origins_str == "":
            return ["*"]
        
        # Production mode - parse specific origins
        return [o.strip() for o in origins_str.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()