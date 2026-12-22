"""Input schemas for image tools.

Only generation parameters are exposed. Model weights (UNet, CLIP, VAE) are
pinned by the workflow templates and are deliberately not selectable.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from comfy_mcp.config import constants as C

Sampler = Literal[
    "euler", "euler_ancestral", "heun", "dpm_2", "dpm_2_ancestral", "lms",
    "dpmpp_2s_ancestral", "dpmpp_sde", "dpmpp_2m", "dpmpp_2m_sde", "dpmpp_3m_sde",
    "ddim", "uni_pc", "lcm", "res_multistep",
]
Scheduler = Literal[
    "simple", "normal", "karras", "exponential", "sgm_uniform", "beta",
    "linear_quadratic", "ddim_uniform",
]


class _ImageParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(description="Text prompt for the image.")
    seed: int | None = Field(default=None, ge=0, description="Omit for a random seed.")
    cfg: float = Field(default=C.IMAGE_CFG, ge=0, le=30)
    sampler_name: Sampler = C.IMAGE_SAMPLER
    scheduler: Scheduler = C.IMAGE_SCHEDULER
    batch_size: int = Field(default=C.IMAGE_BATCH_SIZE, ge=1, le=8)
    filename_prefix: str = Field(default=C.IMAGE_GEN_PREFIX, description="ComfyUI output filename prefix.")


class GenerateImageInput(_ImageParams):
    """Flux2 Klein (Q3) text-to-image: the general-purpose image workflow."""

    width: int = Field(default=C.IMAGE_GEN_WIDTH, ge=64, le=2048, multiple_of=16)
    height: int = Field(default=C.IMAGE_GEN_HEIGHT, ge=64, le=2048, multiple_of=16)
    steps: int = Field(default=C.IMAGE_GEN_STEPS, ge=1, le=100)
    guidance: float = Field(default=C.IMAGE_GEN_GUIDANCE, ge=0, le=20, description="FluxGuidance strength.")


class GenerateSeedPortraitInput(_ImageParams):
    """Flux2 Klein (Q4) text-to-image tuned for character seed portraits."""

    prompt: str = Field(
        description="Character description; front-facing, plain background works best."
    )
    width: int = Field(default=C.SEED_PORTRAIT_WIDTH, ge=64, le=2048, multiple_of=16)
    height: int = Field(default=C.SEED_PORTRAIT_HEIGHT, ge=64, le=2048, multiple_of=16)
    steps: int = Field(default=C.SEED_PORTRAIT_STEPS, ge=1, le=100)
    filename_prefix: str = Field(
        default=C.SEED_PORTRAIT_PREFIX, description="ComfyUI output filename prefix."
    )
