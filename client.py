"""Lightweight GetAPI HTTP client and tensor/media utilities for ComfyUI."""

from __future__ import annotations

import base64
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

try:
    import requests as _requests
except ImportError:
    _requests = None

try:
    import numpy as _np
except Exception:
    _np = None

try:
    import torch as _torch
except Exception:
    _torch = None

from PIL import Image

DEFAULT_BASE_URL = "https://api.getapi.pro"
ALLOWED_BASE_HOSTS = ("api.getapi.pro", "cnapi.getapi.pro", "relay-api.getapi.pro")


def _is_truthy_env(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _validate_base_url_hygiene(url: str) -> urllib.parse.SplitResult:
    parsed = urllib.parse.urlsplit(url)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError(f"Unsupported GetAPI base_url scheme: {url!r}")
    if not parsed.hostname:
        raise ValueError(f"Invalid GetAPI base_url (missing hostname): {url!r}")
    # Accessing parsed.port validates malformed ports.
    _ = parsed.port
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(f"Refusing GetAPI base_url with embedded credentials: {url!r}")
    if parsed.query or parsed.fragment:
        raise ValueError(f"Refusing GetAPI base_url with query or fragment: {url!r}")
    if ".." in parsed.path:
        raise ValueError(f"Refusing GetAPI base_url with path traversal: {url!r}")
    return parsed


def _canonical_origin(url: str) -> str:
    parsed = _validate_base_url_hygiene(url)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower().rstrip(".")
    port = parsed.port
    default_port = 443 if scheme == "https" else 80
    netloc = f"{host}:{port}" if (port is not None and port != default_port) else host
    return f"{scheme}://{netloc}{parsed.path.rstrip('/')}"


def _is_official_getapi_url(url: str) -> bool:
    parsed = _validate_base_url_hygiene(url)
    if parsed.scheme.lower() != "https":
        return False
    if parsed.port not in (None, 443):
        return False
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host or host.startswith("."):
        return False
    return host in ALLOWED_BASE_HOSTS or host.endswith(".getapi.pro")


def resolve_api_key(explicit: str = "") -> str:
    key = (explicit or "").strip() or os.environ.get("GETAPI_API_KEY", "").strip()
    if not key:
        raise ValueError(
            "Missing GetAPI API key. Pass api_key to the node or set GETAPI_API_KEY (https://getapi.pro/keys)."
        )
    return key


def normalize_base_url(base_url: str = "") -> str:
    env_base = os.environ.get("GETAPI_BASE_URL", "").strip()
    val = (base_url or "").strip() or env_base or DEFAULT_BASE_URL
    _validate_base_url_hygiene(val)

    if _is_official_getapi_url(val):
        return val.rstrip("/")
    if _is_truthy_env("GETAPI_ALLOW_CUSTOM_BASE_URL"):
        return val.rstrip("/")
    if env_base and _canonical_origin(val) == _canonical_origin(env_base):
        return val.rstrip("/")

    raise ValueError(
        f"Refusing untrusted GetAPI base_url {val!r}. "
        "By default only https://api.getapi.pro and https://*.getapi.pro are allowed so workflow JSON files "
        "cannot redirect GETAPI_API_KEY. Set host-level GETAPI_BASE_URL to match your relay or "
        "GETAPI_ALLOW_CUSTOM_BASE_URL=1 to explicitly allow custom endpoints."
    )


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError(f"Refusing HTTP {code} redirect on authenticated GetAPI request ({req.full_url})")


def http_json(
    method: str,
    url: str,
    headers: Dict[str, str],
    payload: Optional[Dict[str, Any]] = None,
    timeout: int = 120,
) -> Tuple[Dict[str, str], Dict[str, Any]]:
    if _requests is not None:
        resp = _requests.request(
            method,
            url,
            headers=headers,
            json=payload,
            timeout=timeout,
            allow_redirects=False,
        )
        if 300 <= resp.status_code < 400:
            raise RuntimeError(f"Refusing HTTP {resp.status_code} redirect on authenticated GetAPI request ({url})")
        if resp.status_code >= 400:
            raise RuntimeError(f"GetAPI HTTP {resp.status_code} ({url}): {resp.text[:500]}")
        hdrs = {k.lower(): v for k, v in resp.headers.items()}
        return hdrs, resp.json()

    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    for k, v in headers.items():
        req.add_header(k, v)
    opener = urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(req, timeout=timeout) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return hdrs, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_text = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GetAPI HTTP {exc.code} ({url}): {err_text[:500]}") from exc


def download_bytes(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 180) -> bytes:
    scheme = urllib.parse.urlsplit(url).scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError(f"Unsupported media download URL scheme: {url!r}")
    if _requests is not None:
        resp = _requests.get(url, headers=headers or {}, timeout=timeout)
        if resp.status_code >= 400:
            raise RuntimeError(f"Download failed HTTP {resp.status_code}: {url}")
        return resp.content

    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def save_media_file(raw: bytes, output_dir: str, prefix: str, ext: str) -> str:
    target_dir = Path(output_dir or "./output/getapi").expanduser().resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    ts = int(time.time() * 1000)
    out = target_dir / f"{prefix}_{ts}.{ext.lstrip('.')}"
    out.write_bytes(raw)
    return str(out)


def tensor_to_png_base64(image_tensor: Any) -> str:
    """Convert ComfyUI IMAGE tensor [B, H, W, C] (float 0..1) into a base64 PNG string."""
    if image_tensor is None:
        return ""
    frame = image_tensor[0] if hasattr(image_tensor, "__getitem__") else image_tensor
    if hasattr(frame, "detach"):
        try:
            frame = frame.detach().cpu().numpy()
        except Exception:
            frame = frame.detach().cpu().tolist()
    if _np is not None and isinstance(frame, _np.ndarray):
        arr = (_np.clip(frame, 0.0, 1.0) * 255.0).astype(_np.uint8)
        pil_img = Image.fromarray(arr).convert("RGB")
    elif isinstance(frame, Image.Image):
        pil_img = frame.convert("RGB")
    elif isinstance(frame, list):
        height = len(frame)
        width = len(frame[0]) if height else 0
        pil_img = Image.new("RGB", (width, height))
        flat = [
            tuple(max(0, min(255, int(round(ch * 255.0)))) for ch in px[:3])
            for row in frame
            for px in row
        ]
        pil_img.putdata(flat)
    else:
        raise TypeError("Unsupported ComfyUI image input; expected Tensor, list, or PIL.Image")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def png_bytes_to_comfy_tensor(raw: bytes) -> Any:
    """Convert PNG/JPEG/WebP bytes into ComfyUI IMAGE tensor [1, H, W, 3] float32."""
    pil_img = Image.open(io.BytesIO(raw)).convert("RGB")
    if _np is not None and _torch is not None:
        try:
            arr = _np.array(pil_img, dtype=_np.float32) / 255.0
            return _torch.from_numpy(arr)[None, ...]
        except Exception:
            pass
    width, height = pil_img.size
    pixels = list(pil_img.getdata())
    rows = []
    for y in range(height):
        row = pixels[y * width : (y + 1) * width]
        rows.append([[r / 255.0, g / 255.0, b / 255.0] for (r, g, b) in row])
    if _torch is not None:
        return _torch.tensor([rows], dtype=_torch.float32)
    return [rows]


def poll_until_ready(
    poll_fn,
    terminal_success: Tuple[str, ...],
    terminal_failure: Tuple[str, ...],
    interval_seconds: float,
    timeout_seconds: float,
) -> Dict[str, Any]:
    deadline = time.monotonic() + max(5.0, timeout_seconds)
    sleep_for = max(0.05, interval_seconds)
    while True:
        state, payload = poll_fn()
        norm = (state or "").strip().lower()
        if norm in terminal_success:
            return payload
        if norm in terminal_failure:
            raise RuntimeError(f"GetAPI async task failed with state={state}: {json.dumps(payload)[:500]}")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"GetAPI async task timed out after {timeout_seconds}s (last state={state})")
        time.sleep(sleep_for)


def query_generation_receipt(api_key: str, base_url: str, generation_id: str) -> Dict[str, Any]:
    url = f"{normalize_base_url(base_url)}/v1/generation?{urllib.parse.urlencode({'id': generation_id.strip()})}"
    _, body = http_json("GET", url, {"Authorization": f"Bearer {resolve_api_key(api_key)}"})
    return body.get("data") or {}
