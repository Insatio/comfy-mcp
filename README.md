# comfy-mcp

A FastMCP server that runs the bundled ComfyUI workflows on a remote ComfyUI server.
Generation tools are [background tasks](https://gofastmcp.com/docs/servers/tasks) that report sampler progress.

## Tools

| Tool | Workflow | Notes |
|---|---|---|
| `generate_image` | `image-gen` (Flux2 Klein Q3) | 512², 20 steps, guidance 1.5; returns images inline |
| `generate_seed_portrait` | `seed-txt2img` (Flux2 Klein Q4) | 1024², 8 steps |
| `animate_image` | `video-gen` (Wan 2.2 I2V + Lightning) | first/last frame → normal and sped-up video |
| `speed_up_video` | `video-speedup` | re-encode at a new FPS |
| `comfy_status` | – | version, GPUs, queue |
| `cancel_job` | – | dequeue or interrupt by `prompt_id` |

Each tool takes one pydantic `params` model. Model weights (UNet/CLIP/VAE/LoRA) are pinned by the templates and can't be selected.
Every output has a `ref` (e.g. `seed/candidate_00001_.png [output]`) that can be passed to `animate_image` or `speed_up_video` without re-uploading. Local file paths are uploaded automatically.

## Setup

```sh
cp .env.example .env   # fill in the Cloudflare Access service token
uv run comfy-mcp       # stdio
```

`comfy.insat.io` is behind Cloudflare Access, so a service token
(`CF_ACCESS_CLIENT_ID` / `CF_ACCESS_CLIENT_SECRET`) is required. The service
token must also be added to an Access policy for the app (action: **Service Auth**).

Claude Code: `claude mcp add comfy -- uv --directory /path/to/comfy-mcp run comfy-mcp`

### Flags

Flags override env vars / `.env`:

| Flag | Env | Purpose |
|---|---|---|
| `-t/--transport` | `MCP_TRANSPORT` | `stdio` (default) or `http` (implied by `--port`) |
| `--host`, `-p/--port`, `--path` | `MCP_HOST`, `MCP_PORT`, `MCP_PATH` | HTTP bind (default `127.0.0.1:8000/mcp`) |
| `-u/--comfy-url` | `COMFY_URL` | ComfyUI the server talks to |
| `-H/--public-url` | `COMFY_PUBLIC_URL` | browser-reachable ComfyUI; outputs get a `url` link |
| `-o/--output-dir` | `COMFY_MCP_OUTPUT_DIR` | where outputs are saved |

A local ComfyUI needs no auth: `comfy-mcp -u http://127.0.0.1:8188`.

### Docker

The image builds nothing. On start it runs `uvx` against this repo (`COMFY_MCP_REF`, default `main`) and passes flags through:

```sh
docker build -t comfy-mcp .
docker run --network <comfy-net> -p 8000:8000 \
  -v comfy-mcp-uv:/home/app/.cache/uv -v comfy-mcp-out:/data/outputs \
  comfy-mcp -u http://comfyui-cu130:8188 -H https://comfy.insat.io
```

Set `-e GITHUB_TOKEN=...` if the repo is private. `/health` serves the healthcheck.

Or with compose, which joins the existing ComfyUI network (`COMFY_NETWORK`):

```sh
cp .env.docker.example .env.docker   # edit as needed
docker compose --env-file .env.docker up -d
```

## Layout

```
src/comfy_mcp/
  comfy/server.py           FastMCP app; registers every tools.py
  comfy/<area>/tools.py     tools (image, video, queue)
  comfy/<area>/models.py    pydantic schemas for those tools
  comfy/<area>/nodes.py     node-id maps for that area's templates
  comfy/<area>/workflows/   ComfyUI API-format JSON templates
  config/settings.py        settings read from env / .env
  config/constants.py       defaults and fixed values used elsewhere
  utils/                    ComfyUI client, template + run helpers
  middleware/               (empty)
```
