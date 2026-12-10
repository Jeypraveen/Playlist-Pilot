"""All configuration in one place. Values come from the environment or a local .env."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    bot_name: str = "Mood"
    resolver_mode: Literal["catalog_only", "hybrid"] = "catalog_only"
    musicbrainz_max_lookups: int = 8
    musicbrainz_timeout_seconds: float = 6.0
    musicbrainz_user_agent: str = "PlaylistPilot/0.2 (https://github.com/Jeypraveen/Playlist-Pilot)"
    database_path: str = str(ROOT / "data" / "playlist_pilot.db")
    allowed_origins: str = "http://localhost:5500,http://127.0.0.1:5500"

    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-2"
    embedding_dimensions: int = 768
    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-120b"
    llm_timeout_seconds: float = 20.0
    llm_retries: int = 1
    chat_deadline_seconds: float = 45.0

    admin_api_key: SecretStr | None = None

    max_agent_steps: int = 6
    default_playlist_size: int = 10
    max_playlist_size: int = 50
    max_playlists_per_session: int = 20
    max_versions_per_playlist: int = 50
    max_message_chars: int = 500
    max_body_bytes: int = 16_384

    requests_per_minute_per_ip: int = 60
    requests_per_day_per_ip: int = 2000
    chats_per_day_per_ip: int = 60
    sessions_per_day_per_ip: int = 30
    llm_calls_per_day_global: int = 800
    # Number of trusted reverse proxies in front of the app (Render: 1 or more).
    trusted_proxy_hops: int = 0

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
