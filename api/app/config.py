from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Every threshold and env var in one place. Override any field with an env var of the same name."""

    wind_kmh: float = 40.0
    extreme_heat_c: float = 35.0
    tremor_chance: float = 0.03
    weather_cache_seconds: int = 600
    weather_timeout_seconds: float = 3.0
    open_meteo_url: str = "https://api.open-meteo.com/v1/forecast"


settings = Settings()
