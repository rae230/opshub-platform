import re
from typing import Literal
from uuid import UUID

from pydantic import Field, PositiveInt, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LAB_REPOSITORY = "rae230/opshub-platform"


class Settings(BaseSettings):
    SHARE_ROOT: str = ""
    SHARE_TEAM: str = Field("", pattern=r"^([a-z][a-z0-9]{0,23})?$")
    TEAM_ROUTER: bool = False
    TEAM_ID: str = Field("", pattern=r"^([a-z][a-z0-9]{0,23})?$")
    TEAM_DIRECTORY: dict[str, str] = {}

    @model_validator(mode="after")
    def validate_team(self):
        if bool(self.SHARE_ROOT) != bool(self.SHARE_TEAM) or (
            self.SHARE_TEAM and self.TEAM_ID and self.TEAM_ID != self.SHARE_TEAM
        ):
            raise ValueError("Incomplete or mismatched backup workspace")
        if not self.TEAM_ID:
            if self.TEAM_DIRECTORY:
                raise ValueError("A team directory needs a team ID")
            return self
        if not self.COMPANY_MODE or self.POSTGRES_DB != f"opshub_{self.TEAM_ID}":
            raise ValueError("Team database or company mode mismatch")
        if self.TEAM_ID in self.TEAM_DIRECTORY:
            raise ValueError("Directory cannot link to itself")
        for name, origin in self.TEAM_DIRECTORY.items():
            if not re.fullmatch(r"[a-z][a-z0-9]{0,23}", name) or not re.fullmatch(
                r"https://(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}|http://127\.0\.0\.(?:[2-9]|[1-9][0-9]|1[0-9]{2}|2[0-4][0-9]|25[0-4]):8080",
                origin,
            ):
                raise ValueError("Use a team name and an approved origin")
            if self.COOKIE_SECURE and not origin.startswith("https://"):
                raise ValueError("Secure workspaces require HTTPS links")
        return self

    @property
    def session_audience(self) -> str:
        return f"opshub:{self.TEAM_ID}" if self.TEAM_ID else "opshub"

    ENTRA_ENABLED: bool = False
    ENTRA_TENANT: UUID | None = None
    ENTRA_CLIENT: UUID | None = None
    ENTRA_SECRET: SecretStr | None = None
    ENTRA_REDIRECT: str = ""
    ENTRA_USERS: dict[UUID, PositiveInt] = {}

    @model_validator(mode="after")
    def validate_entra(self):
        if self.ENTRA_ENABLED and not (
            self.COOKIE_SECURE
            and self.ENTRA_CLIENT
            and self.ENTRA_TENANT
            and self.ENTRA_SECRET
            and self.ENTRA_SECRET.get_secret_value().strip()
            and re.fullmatch(
                r"https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?/", self.ENTRA_REDIRECT
            )
            and self.ENTRA_USERS
            and len(set(self.ENTRA_USERS.values())) == len(self.ENTRA_USERS)
        ):
            raise ValueError("Incomplete Entra configuration or duplicate user mapping")
        return self

    COMPANY_MODE: bool = False
    COMPANY_NAME: str = Field(
        "OpsHub", min_length=1, max_length=48, pattern=r"^[^\x00-\x1f\x7f]+$"
    )
    REGISTRATION_OPEN: bool = True
    REGISTRATION_DOMAIN: str | None = None
    DELIVERY_ENABLED: bool = True
    DELIVERY_REPOSITORY: str = LAB_REPOSITORY
    DELIVERY_READ_TOKEN: SecretStr | None = None
    DELIVERY_ACCESS: Literal["admin", "operator", "viewer"] | None = None

    @field_validator("DELIVERY_REPOSITORY")
    @classmethod
    def valid_repository(cls, value: str) -> str:
        if not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,99}", value
        ):
            raise ValueError("Expected an owner and repository name")
        return value.lower()

    @field_validator("REGISTRATION_DOMAIN")
    @classmethod
    def valid_domain(cls, value: str | None) -> str | None:
        if not value:
            return None
        if len(value) > 253 or not re.fullmatch(
            r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}", value
        ):
            raise ValueError("Expected one exact email domain")
        return value.lower()

    @model_validator(mode="after")
    def validate_company(self):
        if not self.COMPANY_NAME.strip():
            raise ValueError("Company name cannot be blank")
        if self.COMPANY_MODE and self.DELIVERY_REPOSITORY == LAB_REPOSITORY:
            raise ValueError("Company mode requires a separate repository")
        if (
            self.DELIVERY_READ_TOKEN
            and self.DELIVERY_READ_TOKEN.get_secret_value()
            and self.DELIVERY_REPOSITORY == LAB_REPOSITORY
        ):
            raise ValueError(
                "Provide a separate company repository for authenticated reads"
            )
        return self

    @property
    def lab_delivery(self) -> bool:
        return (
            self.DELIVERY_ENABLED
            and self.DELIVERY_REPOSITORY == LAB_REPOSITORY
            and not (
                self.DELIVERY_READ_TOKEN and self.DELIVERY_READ_TOKEN.get_secret_value()
            )
        )

    @property
    def minimum_access(self) -> str:
        return self.DELIVERY_ACCESS or ("viewer" if self.lab_delivery else "admin")

    def can_read_delivery(self, role: str) -> bool:
        levels = {"viewer": 0, "operator": 1, "admin": 2}
        return (
            self.DELIVERY_ENABLED
            and role in levels
            and levels[role] >= levels[self.minimum_access]
        )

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
    POSTGRES_ALTERNATE_HOST: str = Field("", pattern=r"^[a-zA-Z0-9_.:-]*$")
    POSTGRES_ALTERNATE_PORT: int = Field(5432, ge=1, le=65535)

    @model_validator(mode="after")
    def validate_endpoints(self):
        if self.POSTGRES_ALTERNATE_HOST and (
            "," in self.POSTGRES_HOST
            or (self.POSTGRES_HOST.lower(), self.POSTGRES_PORT)
            == (self.POSTGRES_ALTERNATE_HOST.lower(), self.POSTGRES_ALTERNATE_PORT)
        ):
            raise ValueError("Use two distinct PostgreSQL endpoints")
        return self

    POSTGRES_PORT: int = Field(5432, ge=1, le=65535)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
        extra="ignore",
    )


settings = Settings()
