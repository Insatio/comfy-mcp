"""Default values and fixed constants shared across the package."""

from __future__ import annotations

from pathlib import Path

from platformdirs import user_data_path

# --------------------------------------------------------------- settings defaults

DEFAULT_COMFY_URL = "https://comfy.insat.io"
DEFAULT_OUTPUT_DIR: Path = user_data_path("comfy-mcp") / "outputs"
DEFAULT_JOB_TIMEOUT_S = 1800.0
DEFAULT_ENV_FILE = ".env"

# ------------------------------------------------------------------ MCP transport

DEFAULT_MCP_TRANSPORT = "stdio"
DEFAULT_MCP_HOST = "127.0.0.1"
DEFAULT_MCP_PORT = 8000
DEFAULT_MCP_PATH = "/mcp"
HEALTH_PATH = "/health"

# ------------------------------------------------------------- ComfyUI transport

HTTP_TIMEOUT_S = 60.0
HTTP_TRANSFER_TIMEOUT_S = 300.0  # uploads and downloads of media
HTTP_CONNECT_TIMEOUT_S = 15.0
WS_OPEN_TIMEOUT_S = 15.0
POLL_INTERVAL_S = 2.0  # /history polling when the websocket is unavailable
POLL_STATUS_EVERY_S = 10.0  # how often polling also checks /queue for a status message
VIEW_PATH = "/view"  # ComfyUI endpoint that serves output files
UPLOAD_SUBFOLDER = "mcp"  # subfolder of ComfyUI's input/ for files we upload

CF_ACCESS_LOGIN_HOST = "cloudflareaccess.com"
CF_ACCESS_ID_HEADER = "CF-Access-Client-Id"
CF_ACCESS_SECRET_HEADER = "CF-Access-Client-Secret"

# ---------------------------------------------------------------------- progress

SAMPLER_CLASSES = ("KSampler", "KSamplerAdvanced", "SamplerCustom", "SamplerCustomAdvanced")
PROGRESS_TOTAL = 100
PROGRESS_STARTED = 0.05  # fraction reported once execution starts
PROGRESS_SAMPLING_SPAN = 0.90  # fraction covered by sampler steps (5% -> 95%)

MAX_SEED = 2**50

# --------------------------------------------------------------- image defaults

IMAGE_CFG = 1.0
IMAGE_SAMPLER = "euler_ancestral"
IMAGE_SCHEDULER = "simple"
IMAGE_BATCH_SIZE = 1

IMAGE_GEN_WIDTH = 512
IMAGE_GEN_HEIGHT = 512
IMAGE_GEN_STEPS = 20
IMAGE_GEN_GUIDANCE = 1.5
IMAGE_GEN_PREFIX = "ComfyUI"

SEED_PORTRAIT_WIDTH = 1024
SEED_PORTRAIT_HEIGHT = 1024
SEED_PORTRAIT_STEPS = 8
SEED_PORTRAIT_PREFIX = "seed/candidate"

# --------------------------------------------------------------- video defaults

VIDEO_FRAMES = 33
VIDEO_WIDTH = 640
VIDEO_HEIGHT = 640
VIDEO_FPS = 16.0
VIDEO_FAST_FPS = 32.0
VIDEO_SHIFT = 5.0
VIDEO_PREFIX = "video/idle_loop"
VIDEO_FAST_SUFFIX = "_fast"

SPEEDUP_FPS = 60.0
SPEEDUP_PREFIX = "video/speedup"

VIDEO_NEGATIVE_PROMPT = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，"
    "JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，"
    "手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走，露出牙齿，张开嘴，闭眼，闭着眼睛，长时间闭眼，"
    "closed eyes, eyes closed, sleeping，摇头，转头，头部晃动，shaking head, turning head, head movement"
)
