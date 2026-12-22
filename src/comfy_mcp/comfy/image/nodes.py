"""Node ids in the image workflow templates (comfy/image/workflows/*.json)."""

from __future__ import annotations

from dataclasses import dataclass

WORKFLOWS_PACKAGE = "comfy_mcp.comfy.image.workflows"


@dataclass(frozen=True)
class ImageNodes:
    template: str
    prompt: str
    sampler: str
    latent: str
    save: str
    guidance: str | None = None


IMAGE_GEN = ImageNodes(
    template="image-gen", prompt="5", sampler="7", latent="8", save="10", guidance="18"
)
SEED_TXT2IMG = ImageNodes(
    template="seed-txt2img", prompt="23", sampler="27", latent="32", save="17"
)
