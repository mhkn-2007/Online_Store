from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    PROJECT_NAME: str
    API_V1_STR: str
    REDIS_URL: str = "redis://localhost:6379/0"

    # SMTP settings used by the reusable email delivery service.
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_USE_TLS: bool = True

    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Set to false only for plain-HTTP development on a non-localhost host.
    COOKIE_SECURE: bool = True

    S3_ENDPOINT_URL: str = "http://localhost:8333"
    # Address the browser uses; presigned URLs are signed for this host.
    S3_PUBLIC_ENDPOINT_URL: str = "http://localhost:8333"
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_BUCKET: str = "online-store"
    S3_URL_EXPIRE_SECONDS: int = 3600

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
