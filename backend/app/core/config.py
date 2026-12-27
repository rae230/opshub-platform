from pydantic import Field, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    POSTGRES_USER: str
    POSTGRES_PASSWORD: SecretStr = Field(min_length=1)
    JWT_SECRET: SecretStr = Field(min_length=48)
    RUNTIME_PASSWORD: SecretStr | None = None
    COOKIE_SECURE: bool = True
    LAB_OBSERVE: bool = False
    LOCAL_CHECKS: bool = False
    ACTIONS_DISPATCH_TOKEN: SecretStr | None = None
    REVIEW_TOKEN: SecretStr | None = None
    REHEARSAL_ENABLED: bool = False
    RECOVERY_PASSWORD: SecretStr | None = None
    RECOVERY_PORT: int = Field(5432, ge=1, le=65535)
    SLA_HOURS: tuple[PositiveInt, PositiveInt, PositiveInt, PositiveInt] = (
        1,
        4,
        24,
        72,
    )
    POSTGRES_DB: str
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = Field(5432, ge=1, le=65535)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
        extra="ignore",
    )


settings = Settings()
