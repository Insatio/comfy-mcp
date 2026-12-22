"""Input schemas for video tools.

Model weights (Wan UNets, umt5 CLIP, VAE, Lightning LoRAs) and the 4-step
schedule they require are pinned by the templates and not selectable.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from comfy_mcp.config import constants as C


class AnimateImageInput(BaseModel):
    """Wan 2.2 I2V (first/last frame, 4-step Lightning) image-to-video."""

    model_config = ConfigDict(extra="forbid")

    image: str = Field(description=(
        "Start frame: a local file path (uploaded automatically) or a ComfyUI ref such as "
        "'seed/candidate_00001_.png [output]' from a previous result."
    ))
    prompt: str = Field(description="Describe the motion.")
    end_image: str | None = Field(default=None, description=(
        "Optional last frame (same formats as image). Omit to reuse the start image, "
        "which makes a seamless loop."
    ))
    negative_prompt: str = C.VIDEO_NEGATIVE_PROMPT
    frames: int = Field(default=C.VIDEO_FRAMES, ge=5, le=161, description="Must be 4n+1 (33, 49, 81, ...).")
    width: int = Field(default=C.VIDEO_WIDTH, ge=128, le=1280, multiple_of=16)
    height: int = Field(default=C.VIDEO_HEIGHT, ge=128, le=1280, multiple_of=16)
    fps: float = Field(default=C.VIDEO_FPS, gt=0, le=120, description="FPS of the normal-speed video.")
    fast_fps: float = Field(default=C.VIDEO_FAST_FPS, gt=0, le=120, description="FPS of the sped-up copy.")
    shift: float = Field(default=C.VIDEO_SHIFT, ge=0, le=20, description="ModelSamplingSD3 shift.")
    seed: int | None = Field(default=None, ge=0, description="Omit for a random seed.")
    filename_prefix: str = Field(
        default=C.VIDEO_PREFIX, description="The sped-up copy gets '_fast' appended."
    )

    @field_validator("frames")
    @classmethod
    def _four_n_plus_one(cls, v: int) -> int:
        if (v - 1) % 4:
            raise ValueError(f"frames must be 4n+1 (e.g. 33, 49, 81); got {v}")
        return v


class SpeedUpVideoInput(BaseModel):
    """Re-encode a video's frames at a new FPS (audio dropped)."""

    model_config = ConfigDict(extra="forbid")

    video: str = Field(description=(
        "A local video path (uploaded automatically) or a ComfyUI ref such as "
        "'video/idle_loop_00002_.mp4 [output]'."
    ))
    fps: float = Field(default=C.SPEEDUP_FPS, gt=0, le=240, description=(
        "Output FPS. Frames are kept, so 32 on a 16 fps source is 2x speed."
    ))
    filename_prefix: str = C.SPEEDUP_PREFIX
