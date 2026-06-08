from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_KEY: str
    JWT_ALGORITHM: str
    MAIL_USERNAME: str
    MAIL_PASSWORD: str
    MAIL_PORT: int
    MAIL_SERVER: str
    MAIL_FROM: str
    MAIL_FROM_NAME: str
    PAYSTACK_SECRET_KEY: str
    DOMAIN_NAME: str
    REDIS_HOST: str
    REDIS_PORT: int
    FRONTEND_DOMAIN: str
    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
