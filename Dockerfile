# syntax=docker/dockerfile:1
#
# Thin runtime: nothing is built into the image. On start, uvx installs
# comfy-mcp from GitHub (at COMFY_MCP_REF) and runs it. Any arguments to
# `docker run` are passed through as comfy-mcp flags, e.g.
#
#   docker run --network <net> -p 8000:8000 -e GITHUB_TOKEN=... comfy-mcp \
#     -u http://comfyui-cu130:8188 -H https://comfy.insat.io
#
# GITHUB_TOKEN is only needed while the repo is private; it is read at
# runtime and never stored in the image.

FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system app \
    && useradd --system --gid app --create-home --home-dir /home/app app \
    && mkdir -p /data/outputs /home/app/.cache/uv \
    && chown -R app:app /data /home/app

ENV COMFY_MCP_REPO=github.com/Qinbeans/comfy-mcp.git \
    COMFY_MCP_REF=main \
    UV_CACHE_DIR=/home/app/.cache/uv \
    PYTHONUNBUFFERED=1 \
    MCP_TRANSPORT=http \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8000 \
    COMFY_MCP_OUTPUT_DIR=/data/outputs

USER app
WORKDIR /home/app
# Mount the uv cache to make restarts fast; outputs to keep generated files.
VOLUME ["/data/outputs", "/home/app/.cache/uv"]
EXPOSE 8000

# Generous start period: the first start installs the package.
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"MCP_PORT\"]}/health', timeout=4)"

ENTRYPOINT ["sh", "-c", "\
auth=\"${GITHUB_TOKEN:+oauth2:${GITHUB_TOKEN}@}\"; \
exec uvx --refresh-package comfy-mcp \
  --from \"git+https://${auth}${COMFY_MCP_REPO}@${COMFY_MCP_REF}\" comfy-mcp \"$@\"", \
"comfy-mcp"]
