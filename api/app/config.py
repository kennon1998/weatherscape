from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Every threshold and env var in one place. Override any field with an env var of the same name."""

    wind_kmh: float = 40.0
    extreme_heat_c: float = 35.0
    tremor_chance: float = 0.03
    weather_cache_seconds: int = 600
    weather_timeout_seconds: float = 3.0
    open_meteo_url: str = "https://api.open-meteo.com/v1/forecast"
    geocode_url: str = "https://geocoding-api.open-meteo.com/v1/search"
    # Local docker-compose credentials only; production sets DATABASE_URL in the host's env.
    database_url: str = "postgresql+psycopg://weatherscape:weatherscape@localhost:5432/weatherscape"
    rate_limit_per_minute: int = 60
    max_body_bytes: int = 16_384

    # Stretch features (milestone 7), each behind a flag.
    stats_enabled: bool = True
    narrator_enabled: bool = False
    narrator_model: str = "claude-opus-5-5"
    narrator_timeout_seconds: float = 5.0
    narrator_daily_cap: int = 200
    anthropic_api_key: str = ""
    notifications_enabled: bool = False
    notify_every_minutes: int = 30
    expo_push_url: str = "https://exp.host/--/api/v2/push/send"

    @field_validator("database_url")
    @classmethod
    def _use_psycopg3(cls, url: str) -> str:
        """Hosts like Neon hand out postgres:// URLs; SQLAlchemy needs the psycopg (v3) driver named."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url.removeprefix(prefix)
        return url


settings = Settings()
