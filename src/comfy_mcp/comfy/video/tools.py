"""Image-to-video and video re-timing tools."""

from __future__ import annotations

from fastmcp.dependencies import Progress
from fastmcp.tools import ToolResult, tool

from comfy_mcp.comfy.video.models import AnimateImageInput, SpeedUpVideoInput
from comfy_mcp.comfy.video.nodes import WORKFLOWS_PACKAGE
from comfy_mcp.comfy.video.nodes import VideoGen as N
from comfy_mcp.comfy.video.nodes import VideoSpeedup as S
from comfy_mcp.config.constants import VIDEO_FAST_SUFFIX
from comfy_mcp.config.settings import get_settings
from comfy_mcp.utils.comfy_client import ComfyClient
from comfy_mcp.utils.generation import GENERATION_SCHEMA, resolve_input, run_workflow
from comfy_mcp.utils.workflows import load_workflow, random_seed, set_input

_TOOL = {"task": True, "output_schema": GENERATION_SCHEMA, "annotations": {"openWorldHint": True}}


@tool(**_TOOL)
async def animate_image(params: AnimateImageInput, progress: Progress = Progress()) -> ToolResult:
    """Image-to-video with Wan 2.2 I2V (first/last frame, 4-step Lightning). Saves a
    normal-speed video and a sped-up copy. Slow: expect minutes."""
    g = load_workflow(WORKFLOWS_PACKAGE, N.TEMPLATE)
    seed = params.seed if params.seed is not None else random_seed()

    async with ComfyClient(get_settings()) as client:
        await progress.set_message("Uploading input frames")
        set_input(g, N.START_IMAGE, "image", await resolve_input(client, params.image))
        if params.end_image:
            g[N.END_IMAGE] = {
                "inputs": {"image": await resolve_input(client, params.end_image)},
                "class_type": "LoadImage",
                "_meta": {"title": "Load Image (last frame)"},
            }
            g[N.I2V]["inputs"]["end_image"] = [N.END_IMAGE, 0]

        set_input(g, N.PROMPT, "text", params.prompt)
        set_input(g, N.NEGATIVE, "text", params.negative_prompt)
        set_input(g, N.FRAMES, "value", params.frames)
        set_input(g, N.I2V, "width", params.width)
        set_input(g, N.I2V, "height", params.height)
        set_input(g, N.CREATE, "fps", params.fps)
        set_input(g, N.FAST_FPS, "value", params.fast_fps)
        set_input(g, N.SHIFT_HIGH, "shift", params.shift)
        set_input(g, N.SHIFT_LOW, "shift", params.shift)
        set_input(g, N.SAMPLER_HIGH, "noise_seed", seed)
        set_input(g, N.SAMPLER_LOW, "noise_seed", seed)
        set_input(g, N.SAVE, "filename_prefix", params.filename_prefix)
        set_input(g, N.SAVE_FAST, "filename_prefix", f"{params.filename_prefix}{VIDEO_FAST_SUFFIX}")

        return await run_workflow(client, g, progress, seed=seed, embed_images=False)


@tool(**_TOOL)
async def speed_up_video(params: SpeedUpVideoInput, progress: Progress = Progress()) -> ToolResult:
    """Re-time a video by re-encoding its frames at a new FPS (audio is dropped)."""
    g = load_workflow(WORKFLOWS_PACKAGE, S.TEMPLATE)
    async with ComfyClient(get_settings()) as client:
        set_input(g, S.LOAD, "file", await resolve_input(client, params.video))
        set_input(g, S.FPS, "value", params.fps)
        set_input(g, S.SAVE, "filename_prefix", params.filename_prefix)
        return await run_workflow(client, g, progress, seed=None, embed_images=False)


TOOLS = [animate_image, speed_up_video]
