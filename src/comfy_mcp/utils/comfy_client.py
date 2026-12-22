"""Minimal async client for the ComfyUI HTTP + websocket API."""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx2 as httpx
from fastmcp.exceptions import ToolError
from websockets.asyncio.client import connect as ws_connect

from comfy_mcp.config.constants import (
    CF_ACCESS_LOGIN_HOST,
    HTTP_CONNECT_TIMEOUT_S,
    HTTP_TIMEOUT_S,
    HTTP_TRANSFER_TIMEOUT_S,
    POLL_INTERVAL_S,
    POLL_STATUS_EVERY_S,
    PROGRESS_SAMPLING_SPAN,
    PROGRESS_STARTED,
    SAMPLER_CLASSES,
    UPLOAD_SUBFOLDER,
    VIEW_PATH,
    WS_OPEN_TIMEOUT_S,
)
from comfy_mcp.config.settings import Settings

log = logging.getLogger(__name__)


class ComfyError(ToolError):
    """A ComfyUI failure. Subclasses ToolError so its message always reaches the client."""


class ComfyAuthError(ComfyError):
    pass


@dataclass
class OutputFile:
    node_id: str
    filename: str
    subfolder: str
    type: str  # "output" | "temp" | "input"

    @property
    def ref(self) -> str:
        """Annotated name ComfyUI loaders accept, e.g. 'video/x_00001_.mp4 [output]'."""
        name = f"{self.subfolder}/{self.filename}" if self.subfolder else self.filename
        return f"{name} [{self.type}]"

    @property
    def view_params(self) -> dict[str, str]:
        """Query parameters for ComfyUI's /view endpoint."""
        return {"filename": self.filename, "subfolder": self.subfolder, "type": self.type}


@dataclass
class ProgressEvent:
    """Overall job progress in [0, 1] plus a human-readable message."""

    fraction: float
    message: str


ProgressCallback = Callable[[ProgressEvent], Awaitable[None]]


@dataclass
class _Tracker:
    """Turns ComfyUI websocket events into a single overall fraction.

    Sampler nodes dominate runtime, so the 5%-95% band is split evenly across
    them and filled from their step `progress` events.
    """

    workflow: dict[str, Any]
    sampler_nodes: list[str] = field(init=False)
    node_frac: dict[str, float] = field(default_factory=dict)
    started: bool = False

    def __post_init__(self) -> None:
        self.sampler_nodes = [
            nid for nid, n in self.workflow.items() if n.get("class_type") in SAMPLER_CLASSES
        ]

    def title(self, node_id: str | None) -> str:
        node = self.workflow.get(str(node_id), {})
        return node.get("_meta", {}).get("title") or node.get("class_type") or str(node_id)

    def fraction(self) -> float:
        if not self.started:
            return 0.0
        if not self.sampler_nodes:
            return PROGRESS_STARTED
        done = sum(self.node_frac.get(n, 0.0) for n in self.sampler_nodes)
        return PROGRESS_STARTED + PROGRESS_SAMPLING_SPAN * done / len(self.sampler_nodes)


class ComfyClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.base_url = settings.comfy_url.rstrip("/")
        self.client_id = uuid.uuid4().hex
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            headers=settings.auth_headers(),
            timeout=httpx.Timeout(HTTP_TIMEOUT_S, connect=HTTP_CONNECT_TIMEOUT_S),
            follow_redirects=False,
        )

    async def __aenter__(self) -> ComfyClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self._http.aclose()

    # ------------------------------------------------------------------ http

    async def _request(self, method: str, path: str, **kw: Any) -> httpx.Response:
        try:
            resp = await self._http.request(method, path, **kw)
        except httpx.HTTPError as e:
            raise ComfyError(f"Could not reach ComfyUI at {self.base_url}: {e}") from e
        if resp.is_redirect and CF_ACCESS_LOGIN_HOST in resp.headers.get("location", ""):
            hint = (
                "service token was rejected"
                if self.settings.auth_headers()
                else "set CF_ACCESS_CLIENT_ID and CF_ACCESS_CLIENT_SECRET"
            )
            raise ComfyAuthError(f"Blocked by Cloudflare Access ({hint}).")
        if resp.status_code in (401, 403):
            raise ComfyAuthError(f"ComfyUI returned {resp.status_code}: {resp.text[:300]}")
        if resp.is_error:
            raise ComfyError(f"ComfyUI {method} {path} -> {resp.status_code}: {resp.text[:1000]}")
        return resp

    async def get_json(self, path: str, **params: Any) -> Any:
        return (await self._request("GET", path, params=params or None)).json()

    async def system_stats(self) -> dict[str, Any]:
        return await self.get_json("/system_stats")

    async def queue(self) -> dict[str, Any]:
        return await self.get_json("/queue")

    async def history(self, prompt_id: str) -> dict[str, Any] | None:
        data = await self.get_json(f"/history/{prompt_id}")
        return data.get(prompt_id)

    async def object_info(self, node_class: str) -> dict[str, Any]:
        return (await self.get_json(f"/object_info/{node_class}")).get(node_class, {})

    async def submit(self, workflow: dict[str, Any]) -> str:
        resp = await self._request(
            "POST", "/prompt", json={"prompt": workflow, "client_id": self.client_id}
        )
        data = resp.json()
        if data.get("node_errors"):
            raise ComfyError(f"Workflow rejected: {json.dumps(data['node_errors'])[:2000]}")
        return data["prompt_id"]

    async def cancel(self, prompt_id: str) -> None:
        """Remove from the queue if pending, interrupt if running. Best effort."""
        for method, path, body in (
            ("POST", "/queue", {"delete": [prompt_id]}),
            ("POST", "/interrupt", {"prompt_id": prompt_id}),
        ):
            try:
                await self._request(method, path, json=body)
            except ComfyError as e:
                log.warning("cancel %s failed: %s", path, e)

    async def upload(self, path: Path, *, subfolder: str = UPLOAD_SUBFOLDER) -> str:
        """Upload a local file to ComfyUI's input dir; return the name loaders expect."""
        with path.open("rb") as f:
            resp = await self._request(
                "POST",
                "/upload/image",
                files={"image": (path.name, f)},
                data={"overwrite": "true", "type": "input", "subfolder": subfolder},
                timeout=httpx.Timeout(HTTP_TRANSFER_TIMEOUT_S, connect=HTTP_CONNECT_TIMEOUT_S),
            )
        info = resp.json()
        return f"{info['subfolder']}/{info['name']}" if info.get("subfolder") else info["name"]

    async def download(self, out: OutputFile) -> bytes:
        resp = await self._request(
            "GET",
            VIEW_PATH,
            params=out.view_params,
            timeout=httpx.Timeout(HTTP_TRANSFER_TIMEOUT_S, connect=HTTP_CONNECT_TIMEOUT_S),
        )
        return resp.content

    # ------------------------------------------------------------- execution

    async def run(
        self,
        workflow: dict[str, Any],
        on_progress: ProgressCallback | None = None,
    ) -> tuple[str, list[OutputFile]]:
        """Submit a workflow, wait for it to finish, and return its output files.

        Uses the websocket for live progress; falls back to polling /history
        if the websocket can't be opened.
        """
        tracker = _Tracker(workflow)
        notify = on_progress or _noop

        ws = await self._open_ws()
        prompt_id = await self.submit(workflow)
        await notify(ProgressEvent(0.0, "Queued on ComfyUI"))
        try:
            async with asyncio.timeout(self.settings.job_timeout_s):
                if ws is not None:
                    try:
                        await self._watch_ws(ws, prompt_id, tracker, notify)
                    except (OSError, ConnectionError) as e:
                        log.warning("websocket dropped (%s); polling instead", e)
                        await self._poll(prompt_id, notify)
                else:
                    await self._poll(prompt_id, notify)
        except (asyncio.CancelledError, TimeoutError):
            await asyncio.shield(self.cancel(prompt_id))
            raise
        finally:
            if ws is not None:
                await ws.close()

        entry = await self.history(prompt_id)
        if entry is None:
            raise ComfyError(f"Prompt {prompt_id} finished but has no history entry")
        _raise_if_failed(entry)
        await notify(ProgressEvent(1.0, "Done"))
        return prompt_id, _collect_outputs(entry)

    async def _open_ws(self):
        ws_url = self.base_url.replace("https://", "wss://", 1).replace("http://", "ws://", 1)
        try:
            return await ws_connect(
                f"{ws_url}/ws?clientId={self.client_id}",
                additional_headers=self.settings.auth_headers(),
                max_size=None,
                open_timeout=WS_OPEN_TIMEOUT_S,
            )
        except Exception as e:  # noqa: BLE001 - any failure -> polling fallback
            log.warning("websocket unavailable (%s); will poll /history", e)
            return None

    async def _watch_ws(self, ws, prompt_id: str, tracker: _Tracker, notify: ProgressCallback):
        async for raw in ws:
            if isinstance(raw, bytes):  # binary preview frames
                continue
            msg = json.loads(raw)
            mtype, data = msg.get("type"), msg.get("data", {})

            if mtype == "status" and not tracker.started:
                remaining = data.get("status", {}).get("exec_info", {}).get("queue_remaining")
                if remaining is not None:
                    await notify(ProgressEvent(0.0, f"Queued ({remaining} job(s) in ComfyUI queue)"))
                continue
            if data.get("prompt_id") != prompt_id:
                continue

            if mtype == "execution_start":
                tracker.started = True
                await notify(ProgressEvent(tracker.fraction(), "Started"))
            elif mtype == "execution_cached":
                for nid in data.get("nodes", []):
                    tracker.node_frac[str(nid)] = 1.0
            elif mtype == "executing":
                node = data.get("node")
                if node is None:  # legacy "finished" signal
                    return
                tracker.started = True
                await notify(ProgressEvent(tracker.fraction(), f"Running: {tracker.title(node)}"))
            elif mtype == "progress":
                node, value, mx = str(data.get("node")), data.get("value", 0), data.get("max", 1)
                tracker.started = True
                tracker.node_frac[node] = value / mx if mx else 0.0
                await notify(
                    ProgressEvent(tracker.fraction(), f"{tracker.title(node)}: step {value}/{mx}")
                )
            elif mtype == "executed":
                tracker.node_frac[str(data.get("node"))] = 1.0
            elif mtype in ("execution_success", "execution_interrupted"):
                return
            elif mtype == "execution_error":
                raise ComfyError(_format_error(data))

    async def _poll(self, prompt_id: str, notify: ProgressCallback, interval: float = POLL_INTERVAL_S):
        last = 0.0
        while True:
            # A history entry only appears once the prompt has finished (ok or not).
            if await self.history(prompt_id):
                return
            if time.monotonic() - last > POLL_STATUS_EVERY_S:
                q = await self.queue()
                running = any(item[1] == prompt_id for item in q.get("queue_running", []))
                await notify(ProgressEvent(PROGRESS_STARTED if running else 0.0,
                                           "Running" if running else "Queued on ComfyUI"))
                last = time.monotonic()
            await asyncio.sleep(interval)


async def _noop(_: ProgressEvent) -> None:
    pass


def _format_error(data: dict[str, Any]) -> str:
    return (
        f"ComfyUI error in node {data.get('node_id')} ({data.get('node_type')}): "
        f"{data.get('exception_type')}: {data.get('exception_message')}"
    )


def _raise_if_failed(entry: dict[str, Any]) -> None:
    status = entry.get("status", {})
    if status.get("status_str") == "error":
        for name, data in status.get("messages", []):
            if name == "execution_error":
                raise ComfyError(_format_error(data))
        raise ComfyError("ComfyUI reported an error")
    if any(name == "execution_interrupted" for name, _ in status.get("messages", [])):
        raise ComfyError("ComfyUI job was interrupted")


def _collect_outputs(entry: dict[str, Any]) -> list[OutputFile]:
    """Every file-like record in the history outputs (images, gifs, videos, ...)."""
    files: list[OutputFile] = []
    for node_id, out in entry.get("outputs", {}).items():
        for value in out.values():
            if not isinstance(value, list):
                continue
            for item in value:
                if isinstance(item, dict) and "filename" in item:
                    files.append(
                        OutputFile(
                            node_id=node_id,
                            filename=item["filename"],
                            subfolder=item.get("subfolder", ""),
                            type=item.get("type", "output"),
                        )
                    )
    return files
