"""Shared plumbing for generation tools: inputs, progress, running, and results."""

from __future__ import annotations

import base64
import json
import mimetypes
from pathlib import Path
from urllib.parse import urlencode

from fastmcp.dependencies import Progress
from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_context
from fastmcp.tools import ToolResult
from mcp.types import ImageContent, TextContent
from pydantic import BaseModel, Field

from comfy_mcp.config.constants import PROGRESS_TOTAL, VIEW_PATH
from comfy_mcp.config.settings import get_settings
from comfy_mcp.utils.comfy_client import ComfyClient, OutputFile, ProgressEvent
from comfy_mcp.utils.workflows import Workflow, node_title


class OutputFileInfo(BaseModel):
    ref: str = Field(description="Pass this to another tool's image/video field to chain.")
    node: str | None = Field(description="Title of the ComfyUI node that saved it.")
    local_path: str = Field(description="Where the MCP server saved its copy.")
    url: str | None = Field(
        default=None, description="Browser link to the file on ComfyUI, if a public URL is set."
    )
    mime_type: str
    bytes: int


class GenerationResult(BaseModel):
    prompt_id: str
    seed: int | None = Field(default=None, description="Seed used, for reproducing the result.")
    files: list[OutputFileInfo]


GENERATION_SCHEMA = GenerationResult.model_json_schema()


class ProgressBridge:
    """Maps ComfyUI's 0..1 fraction onto the monotonic integer Progress API."""

    TOTAL = PROGRESS_TOTAL

    def __init__(self, progress: Progress) -> None:
        self.progress = progress
        self.sent = 0

    async def start(self) -> None:
        await self.progress.set_total(self.TOTAL)

    async def __call__(self, ev: ProgressEvent) -> None:
        target = min(self.TOTAL, int(ev.fraction * self.TOTAL))
        if target > self.sent:
            await self.progress.increment(target - self.sent)
            self.sent = target
        await self.progress.set_message(ev.message)
        # Background tasks surface the above via task status. Foreground calls
        # (clients without task support) need a regular progress notification.
        try:
            ctx = get_context()
        except RuntimeError:
            return
        if not ctx.is_background_task:
            await ctx.report_progress(self.sent, self.TOTAL, ev.message)


async def resolve_input(client: ComfyClient, value: str) -> str:
    """A local file path is uploaded; anything else passes through as a ComfyUI name/ref."""
    path = Path(value).expanduser()
    if path.is_file():
        return await client.upload(path)
    if value.startswith(("/", "~", ".")):
        raise ToolError(f"Local file not found: {value}")
    return value


def _public_link(out: OutputFile) -> str | None:
    base = get_settings().public_url
    if not base:
        return None
    return f"{base.rstrip('/')}{VIEW_PATH}?{urlencode(out.view_params)}"


async def _save(client: ComfyClient, out: OutputFile) -> tuple[Path, bytes]:
    data = await client.download(out)
    dest = get_settings().output_dir / out.subfolder / out.filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return dest, data


async def run_workflow(
    client: ComfyClient,
    workflow: Workflow,
    progress: Progress,
    *,
    seed: int | None,
    embed_images: bool,
) -> ToolResult:
    """Run a workflow to completion, download its outputs, and build the tool result."""
    bridge = ProgressBridge(progress)
    await bridge.start()
    prompt_id, outputs = await client.run(workflow, on_progress=bridge)
    await progress.set_message(f"Downloading {len(outputs)} output file(s)")

    files: list[OutputFileInfo] = []
    images: list[ImageContent] = []
    for out in outputs:
        path, data = await _save(client, out)
        mime = mimetypes.guess_type(out.filename)[0] or "application/octet-stream"
        files.append(OutputFileInfo(
            ref=out.ref,
            node=node_title(workflow, out.node_id),
            local_path=str(path),
            url=_public_link(out),
            mime_type=mime,
            bytes=len(data),
        ))
        if embed_images and mime.startswith("image/"):
            images.append(ImageContent(data=base64.b64encode(data).decode(), mimeType=mime))

    dumped = GenerationResult(prompt_id=prompt_id, seed=seed, files=files).model_dump(mode="json")
    return ToolResult(
        content=[TextContent(text=json.dumps(dumped, indent=2)), *images],
        structured_content=dumped,
    )
