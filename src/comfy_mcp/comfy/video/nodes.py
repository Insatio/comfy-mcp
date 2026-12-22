"""Node ids in the video workflow templates (comfy/video/workflows/*.json)."""

from __future__ import annotations

WORKFLOWS_PACKAGE = "comfy_mcp.comfy.video.workflows"


class VideoGen:
    TEMPLATE = "video-gen"
    START_IMAGE = "1"
    SHIFT_HIGH = "8"
    SHIFT_LOW = "9"
    PROMPT = "10"
    NEGATIVE = "11"
    I2V = "12"
    SAMPLER_HIGH = "13"
    SAMPLER_LOW = "14"
    CREATE = "16"
    SAVE = "17"
    FAST_FPS = "18"
    SAVE_FAST = "20"
    FRAMES = "21"
    END_IMAGE = "1e"  # added on demand when a separate last frame is given


class VideoSpeedup:
    TEMPLATE = "video-speedup"
    LOAD = "1"
    FPS = "3"
    SAVE = "5"
