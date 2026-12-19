"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BACKEND_ROOT / "data" / "pulseml.db"


class Settings(BaseSettings):
    """Runtime settings for the PulseML API."""

    model_config = SettingsConfigDict(env_prefix="PULSEML_", extra="ignore")

    app_name: str = "PulseML"
    app_version: str = "1.0.0"
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH}"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    seed_on_startup: bool = True
    drift_psi_warning: float = 0.10
    drift_psi_critical: float = 0.25
    drift_ks_warning: float = 0.10
    drift_ks_critical: float = 0.20
    drift_ks_pvalue_alpha: float = 0.05

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
