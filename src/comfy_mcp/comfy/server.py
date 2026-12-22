"""The ComfyUI MCP server."""

from __future__ import annotations

from fastmcp import FastMCP
from fastmcp_tasks import TasksExtension

from comfy_mcp.comfy.image.tools import TOOLS as IMAGE_TOOLS
from comfy_mcp.comfy.queue.tools import TOOLS as QUEUE_TOOLS
from comfy_mcp.comfy.video.tools import TOOLS as VIDEO_TOOLS

mcp = FastMCP(
    "ComfyUI",
    instructions=(
        "Generate images and videos on a remote ComfyUI server. Generation tools run as "
        "background tasks and report sampler progress. Each output file has a `ref` "
        "(e.g. 'seed/candidate_00001_.png [output]') that can be passed straight into "
        "animate_image or speed_up_video without re-uploading. Models are fixed per tool."
    ),
)
mcp.add_extension(TasksExtension())

for _tool in (*IMAGE_TOOLS, *VIDEO_TOOLS, *QUEUE_TOOLS):
    mcp.add_tool(_tool)


def main() -> None:
    mcp.run()
