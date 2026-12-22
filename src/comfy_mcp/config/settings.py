"""Settings read from the environment (or a .env file in the working directory)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from comfy_mcp.config.constants import (
    CF_ACCESS_ID_HEADER,
    CF_ACCESS_SECRET_HEADER,
    DEFAULT_COMFY_URL,
    DEFAULT_ENV_FILE,
    DEFAULT_JOB_TIMEOUT_S,
    DEFAULT_MCP_HOST,
    DEFAULT_MCP_PATH,
    DEFAULT_MCP_PORT,
    DEFAULT_MCP_TRANSPORT,
    DEFAULT_OUTPUT_DIR,
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=DEFAULT_ENV_FILE, extra="ignore", populate_by_name=True
    )

    comfy_url: str = Field(default=DEFAULT_COMFY_URL, alias="COMFY_URL")
    # Browser-reachable ComfyUI base used to build output links, when it differs
    # from comfy_url (e.g. comfy_url is an internal Docker hostname).
    public_url: str | None = Field(default=None, alias="COMFY_PUBLIC_URL")

    # Cloudflare Access service token; only needed when ComfyUI is behind Access.
    cf_access_client_id: str | None = Field(default=None, alias="CF_ACCESS_CLIENT_ID")
    cf_access_client_secret: SecretStr | None = Field(
        default=None, alias="CF_ACCESS_CLIENT_SECRET"
    )

    output_dir: Path = Field(default=DEFAULT_OUTPUT_DIR, alias="COMFY_MCP_OUTPUT_DIR")
    job_timeout_s: float = Field(default=DEFAULT_JOB_TIMEOUT_S, alias="COMFY_JOB_TIMEOUT")

    # How this MCP server is exposed: stdio for local clients, http for containers.
    mcp_transport: Literal["stdio", "http"] = Field(
        default=DEFAULT_MCP_TRANSPORT, alias="MCP_TRANSPORT"
    )
    mcp_host: str = Field(default=DEFAULT_MCP_HOST, alias="MCP_HOST")
    mcp_port: int = Field(default=DEFAULT_MCP_PORT, alias="MCP_PORT")
    mcp_path: str = Field(default=DEFAULT_MCP_PATH, alias="MCP_PATH")

    def auth_headers(self) -> dict[str, str]:
        if self.cf_access_client_id and self.cf_access_client_secret:
            return {
                CF_ACCESS_ID_HEADER: self.cf_access_client_id,
                CF_ACCESS_SECRET_HEADER: self.cf_access_client_secret.get_secret_value(),
            }
        return {}


_settings: Settings | None = None


def configure(**overrides: Any) -> Settings:
    """Build settings from env/.env plus explicit overrides (e.g. CLI flags)."""
    global _settings
    _settings = Settings(**{k: v for k, v in overrides.items() if v is not None})
    return _settings


def get_settings() -> Settings:
    return _settings if _settings is not None else configure()
