from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expires_minutes: int = 1440
    shopify_api_key: str #Apps public identifier
    shopify_api_secret: str #Used to sign and verify everything
    shopify_api_version: str = "2026-01"
    shopify_redirect_url: str
    shopify_scopes: str
    shopify_webhook_callback_url: str
    database_url: str
    encryption_key: str

    class Config:
        env_file = ".env"

settings = Settings()
