from datetime import time

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    environment: str = "development"
    secret_key: str = Field(min_length=32)
    database_url: str
    redis_url: str
    frontend_url: str
    timezone: str = "Asia/Kolkata"
    shift_start: time = time(9, 30)
    shift_end: time = time(18, 0)
    upload_dir: str = "/data/uploads"
    access_minutes: int = 15
    refresh_days: int = 7
    smtp_host: str
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_tls: bool = True
    mail_from: str

    @property
    def secure_cookies(self) -> bool:
        return self.environment == "production"


settings = Settings()
