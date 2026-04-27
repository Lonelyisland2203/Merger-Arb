from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    anthropic_api_key: str = Field(validation_alias="ANTHROPIC_API_KEY")
    edgar_user_agent: str = Field(validation_alias="EDGAR_USER_AGENT")
    fred_api_key: str = Field(validation_alias="FRED_API_KEY")
    slack_webhook_url: str = Field(validation_alias="SLACK_WEBHOOK_URL")

    db_path: Path = Path("./data/deals.db")
    log_level: str = "INFO"
    env: str = "dev"
    llm_model: str = "claude-opus-4-7"
    llm_max_tokens: int = 4000
    run_hour_utc: int = 7
    alert_threshold_pp: float = 5.0
    kelly_fraction: float = 0.5
    max_position_pct: float = 5.0
    min_recommendation_prob: float = 0.60

    model_config = SettingsConfigDict(
        env_prefix="DEAL_MONITOR_",
        env_file=".env",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("run_hour_utc")
    @classmethod
    def validate_run_hour(cls, value: int) -> int:
        if not 0 <= value <= 23:
            raise ValueError("run_hour_utc must be between 0 and 23")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
