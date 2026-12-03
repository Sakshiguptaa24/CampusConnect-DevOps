from typing import Optional
from pydantic import model_validator
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

DEV_DEFAULT_SECRET_KEY = "dev-only-insecure-secret-key-change-before-production"

KNOWN_INSECURE_SECRET_KEYS = frozenset(
    {
        "",
        DEV_DEFAULT_SECRET_KEY,
        "campusconnect-secret-key-change-in-production-2024",
        "test-secret-key-for-ci-pipeline",
        "changeme",
        "secret",
        "your-secret-key",
        "replace-with-secure-secret",
    }
)

VALID_ENVIRONMENTS = frozenset({"development", "dev", "local", "test", "testing", "staging", "production", "prod"})
PRODUCTION_ENVIRONMENTS = frozenset({"production", "prod"})


class Settings(BaseSettings):
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite+aiosqlite:///./campusconnect.db"
    SECRET_KEY: Optional[str] = None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ENABLE_DEMO_SEED: Optional[bool] = None
    CORS_ORIGINS: str = ""
    ADMIN_EMAIL: str = "admin@campusconnect.com"
    ADMIN_PASSWORD: str = "Admin@123"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT in PRODUCTION_ENVIRONMENTS

    @property
    def demo_seed_enabled(self) -> bool:
        return bool(self.ENABLE_DEMO_SEED)

    @model_validator(mode="after")
    def validate_environment_and_security(self) -> "Settings":
        env = (self.ENVIRONMENT or "development").strip().lower()
        if env not in VALID_ENVIRONMENTS:
            raise ValueError(
                f"Invalid ENVIRONMENT '{self.ENVIRONMENT}'. Must be one of: {', '.join(sorted(VALID_ENVIRONMENTS))}."
            )
        self.ENVIRONMENT = env

        secret = (self.SECRET_KEY or "").strip()

        if self.is_production:
            if not secret:
                raise ValueError(
                    "Production startup refused: SECRET_KEY must be set to a strong cryptographic value in production."
                )
            if secret in KNOWN_INSECURE_SECRET_KEYS or secret.lower() in KNOWN_INSECURE_SECRET_KEYS:
                raise ValueError(
                    "Production startup refused: SECRET_KEY cannot match a known development or example default."
                )
            if len(secret) < 16:
                raise ValueError(
                    "Production startup refused: SECRET_KEY must be at least 16 characters (32+ bytes recommended)."
                )
            self.SECRET_KEY = secret

            if self.ENABLE_DEMO_SEED is None:
                self.ENABLE_DEMO_SEED = False
            elif self.ENABLE_DEMO_SEED:
                raise ValueError(
                    "Production startup refused: ENABLE_DEMO_SEED=true is not permitted in production mode."
                )
        else:
            self.SECRET_KEY = secret or DEV_DEFAULT_SECRET_KEY
            if self.ENABLE_DEMO_SEED is None:
                self.ENABLE_DEMO_SEED = True

        return self

    def validate_runtime_security(self) -> None:
        """Re-validate secret key and demo-seeding invariants prior to serving or signing."""
        self.validate_environment_and_security()

    def get_validated_secret_key(self) -> str:
        """Return validated JWT signing/verification key, enforcing production safety."""
        self.validate_runtime_security()
        assert self.SECRET_KEY is not None
        return self.SECRET_KEY


settings = Settings()
