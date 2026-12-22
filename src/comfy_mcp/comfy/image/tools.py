"""Text-to-image tools."""

from __future__ import annotations

from fastmcp.dependencies import Progress
from fastmcp.tools import ToolResult, tool

from comfy_mcp.comfy.image.models import (
    GenerateImageInput,
    GenerateSeedPortraitInput,
    _ImageParams,
)
from comfy_mcp.comfy.image.nodes import (
    IMAGE_GEN,
    SEED_TXT2IMG,
    WORKFLOWS_PACKAGE,
    ImageNodes,
)
from comfy_mcp.config.settings import get_settings
from comfy_mcp.utils.comfy_client import ComfyClient
from comfy_mcp.utils.generation import GENERATION_SCHEMA, run_workflow
from comfy_mcp.utils.workflows import Workflow, load_workflow, random_seed, set_input

_TOOL = {"task": True, "output_schema": GENERATION_SCHEMA, "annotations": {"openWorldHint": True}}


def _build(nodes: ImageNodes, p: _ImageParams) -> tuple[Workflow, int]:
    g = load_workflow(WORKFLOWS_PACKAGE, nodes.template)
    seed = p.seed if p.seed is not None else random_seed()
    set_input(g, nodes.prompt, "text", p.prompt)
    for key in ("width", "height", "batch_size"):
        set_input(g, nodes.latent, key, getattr(p, key))
    for key in ("steps", "cfg", "sampler_name", "scheduler"):
        set_input(g, nodes.sampler, key, getattr(p, key))
    set_input(g, nodes.sampler, "seed", seed)
    set_input(g, nodes.save, "filename_prefix", p.filename_prefix)
    return g, seed


@tool(**_TOOL)
async def generate_image(params: GenerateImageInput, progress: Progress = Progress()) -> ToolResult:
    """Text-to-image with Flux2 Klein (Q3). Defaults: 512x512, 20 steps, guidance 1.5.
    Returns the image(s) inline plus file refs."""
    g, seed = _build(IMAGE_GEN, params)
    set_input(g, IMAGE_GEN.guidance, "guidance", params.guidance)
    async with ComfyClient(get_settings()) as client:
        return await run_workflow(client, g, progress, seed=seed, embed_images=True)


@tool(**_TOOL)
async def generate_seed_portrait(
    params: GenerateSeedPortraitInput, progress: Progress = Progress()
) -> ToolResult:
    """Character seed portrait with Flux2 Klein (Q4). Defaults: 1024x1024, 8 steps.
    Good start frames for animate_image. Returns the image(s) inline plus file refs."""
    g, seed = _build(SEED_TXT2IMG, params)
    async with ComfyClient(get_settings()) as client:
        return await run_workflow(client, g, progress, seed=seed, embed_images=True)


TOOLS = [generate_image, generate_seed_portrait]
