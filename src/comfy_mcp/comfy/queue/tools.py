"""ComfyUI health and queue management tools."""

from __future__ import annotations

from fastmcp.tools import tool

from comfy_mcp.comfy.queue.models import (
    CancelJobInput,
    CancelResult,
    QueueStatus,
    StatusInput,
)
from comfy_mcp.config.settings import get_settings
from comfy_mcp.utils.comfy_client import ComfyClient


@tool(annotations={"readOnlyHint": True, "openWorldHint": True})
async def comfy_status(params: StatusInput | None = None) -> QueueStatus:
    """ComfyUI health: version, GPU/VRAM, and what's running or queued."""
    async with ComfyClient(get_settings()) as client:
        stats = await client.system_stats()
        q = await client.queue()
    return QueueStatus(
        comfyui_version=stats.get("system", {}).get("comfyui_version"),
        devices=stats.get("devices", []),
        running=[item[1] for item in q.get("queue_running", [])],
        pending=[item[1] for item in q.get("queue_pending", [])],
    )


@tool(annotations={"destructiveHint": True, "openWorldHint": True})
async def cancel_job(params: CancelJobInput) -> CancelResult:
    """Remove a ComfyUI job from the queue, or interrupt it if it's running."""
    async with ComfyClient(get_settings()) as client:
        await client.cancel(params.prompt_id)
    return CancelResult(prompt_id=params.prompt_id, message="Cancel requested")


TOOLS = [comfy_status, cancel_job]
