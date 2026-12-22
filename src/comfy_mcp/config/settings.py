"""Settings read from the environment (or a .env file in the working directory)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from comfy_mcp.config.constants import (
    CF_ACCESS_ID_HEADER,
    CF_ACCESS_SECRET_HEADER,
    DEFAULT_COMFY_URL,
    DEFAULT_ENV_FILE,
    DEFAULT_JOB_TIMEOUT_S,
    DEFAULT_OUTPUT_DIR,
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=DEFAULT_ENV_FILE, extra="ignore")

    comfy_url: str = Field(default=DEFAULT_COMFY_URL, alias="COMFY_URL")

    # Cloudflare Access service token; only needed when ComfyUI is behind Access.
    cf_access_client_id: str | None = Field(default=None, alias="CF_ACCESS_CLIENT_ID")
    cf_access_client_secret: SecretStr | None = Field(
        default=None, alias="CF_ACCESS_CLIENT_SECRET"
    )

    output_dir: Path = Field(default=DEFAULT_OUTPUT_DIR, alias="COMFY_MCP_OUTPUT_DIR")
    job_timeout_s: float = Field(default=DEFAULT_JOB_TIMEOUT_S, alias="COMFY_JOB_TIMEOUT")

    def auth_headers(self) -> dict[str, str]:
        if self.cf_access_client_id and self.cf_access_client_secret:
            return {
                CF_ACCESS_ID_HEADER: self.cf_access_client_id,
                CF_ACCESS_SECRET_HEADER: self.cf_access_client_secret.get_secret_value(),
            }
        return {}


@lru_cache
def get_settings() -> Settings:
    return Settings()
