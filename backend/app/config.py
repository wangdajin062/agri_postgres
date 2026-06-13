from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://agri_user:agri_secure_pass_2024@postgres:5432/agri_supply_chain"
    redis_url: str = "redis://redis:6379/0"
    mqtt_broker: str = "mosquitto"
    mqtt_port: int = 1883
    jwt_secret_key: str = "change-this-to-a-random-256-bit-secret-key-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480
    environment: str = "development"
    allowed_origins: str = "http://localhost,http://localhost:80,http://localhost:3000"
    admin_username: str = "admin"
    admin_password: str = "Admin@2024!"

    @property
    def origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    return Settings()