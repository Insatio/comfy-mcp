"""Schemas for ComfyUI queue/status tools."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class StatusInput(BaseModel):
    """No parameters."""

    model_config = ConfigDict(extra="forbid")


class QueueStatus(BaseModel):
    comfyui_version: str | None
    devices: list[dict[str, Any]] = Field(description="GPU devices with VRAM stats.")
    running: list[str] = Field(description="prompt_ids currently executing.")
    pending: list[str] = Field(description="prompt_ids waiting in the queue.")


class CancelJobInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_id: str = Field(description="The prompt_id returned by a generation tool.")


class CancelResult(BaseModel):
    prompt_id: str
    message: str
