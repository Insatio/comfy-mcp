"""The ComfyUI MCP server."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from fastmcp import FastMCP
from fastmcp_tasks import TasksExtension
from starlette.requests import Request
from starlette.responses import JSONResponse

from comfy_mcp.comfy.image.tools import TOOLS as IMAGE_TOOLS
from comfy_mcp.comfy.queue.tools import TOOLS as QUEUE_TOOLS
from comfy_mcp.comfy.video.tools import TOOLS as VIDEO_TOOLS
from comfy_mcp.config.constants import HEALTH_PATH
from comfy_mcp.config.settings import configure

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


@mcp.custom_route(HEALTH_PATH, methods=["GET"])
async def health(_: Request) -> JSONResponse:
    """Liveness for HTTP deployments; does not touch ComfyUI."""
    return JSONResponse({"status": "ok"})


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="comfy-mcp",
        description="ComfyUI MCP server. Flags override env vars / .env.",
    )
    parser.add_argument("-t", "--transport", choices=["stdio", "http"],
                        help="MCP transport (env MCP_TRANSPORT). Implied 'http' by --port.")
    parser.add_argument("--host", help="HTTP bind address (env MCP_HOST).")
    parser.add_argument("-p", "--port", type=int, help="HTTP port (env MCP_PORT).")
    parser.add_argument("--path", help="HTTP MCP endpoint path (env MCP_PATH).")
    parser.add_argument("-u", "--comfy-url",
                        help="ComfyUI base URL the server talks to (env COMFY_URL).")
    parser.add_argument("-H", "--public-url",
                        help="Browser-reachable ComfyUI URL for output links (env COMFY_PUBLIC_URL).")
    parser.add_argument("-o", "--output-dir", help="Where outputs are saved (env COMFY_MCP_OUTPUT_DIR).")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = _parse_args(argv)
    settings = configure(
        mcp_transport=args.transport or ("http" if args.port else None),
        mcp_host=args.host,
        mcp_port=args.port,
        mcp_path=args.path,
        comfy_url=args.comfy_url,
        public_url=args.public_url,
        output_dir=args.output_dir,
    )
    if settings.mcp_transport == "http":
        mcp.run(
            transport="http",
            host=settings.mcp_host,
            port=settings.mcp_port,
            path=settings.mcp_path,
        )
    else:
        mcp.run()
