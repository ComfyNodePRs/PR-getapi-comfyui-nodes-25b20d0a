"""ComfyUI Custom Nodes for GetAPI (https://getapi.pro)."""

from __future__ import annotations

import base64
import json
from typing import Any, Dict, Tuple

try:
    from . import client as _client
except ImportError:
    import client as _client


def _auth_bearer(api_key: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {_client.resolve_api_key(api_key)}",
        "Content-Type": "application/json",
    }


def _extract_video_url(payload: Dict[str, Any]) -> str:
    content = payload.get("content") or {}
    if isinstance(content, dict) and content.get("video_url"):
        return str(content["video_url"])
    if isinstance(content, dict) and content.get("url"):
        return str(content["url"])
    output = payload.get("output") or {}
    if isinstance(output, dict) and output.get("video_url"):
        return str(output["video_url"])
    task = payload.get("task") or {}
    if isinstance(task, dict):
        t_content = task.get("content") or {}
        if isinstance(t_content, dict) and (t_content.get("url") or t_content.get("video_url")):
            return str(t_content.get("url") or t_content.get("video_url"))
    if payload.get("video_url"):
        return str(payload["video_url"])
    return ""


class GetAPISeedanceVideoNode:
    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Architectural travertine courtyard at sunrise, slow dolly"}),
                "model": (["bytedance/seedance-2.5", "bytedance/seedance-2.5-flash", "bytedance/seedance-2.0"],),
                "resolution": (["1080p", "720p", "480p"],),
                "duration": ("INT", {"default": 5, "min": 4, "max": 12}),
                "api_key": ("STRING", {"default": ""}),
            },
            "optional": {
                "image": ("IMAGE",),
                "base_url": ("STRING", {"default": _client.DEFAULT_BASE_URL}),
                "save_to_disk": ("BOOLEAN", {"default": False}),
                "output_dir": ("STRING", {"default": "./output/getapi"}),
                "poll_interval_seconds": ("FLOAT", {"default": 4.0, "min": 0.05, "max": 30.0}),
                "timeout_seconds": ("FLOAT", {"default": 14400.0, "min": 5.0, "max": 14400.0}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_url", "local_mp4_path", "task_id", "generation_id")
    FUNCTION = "generate"
    CATEGORY = "GetAPI/Video"

    def generate(
        self,
        prompt: str,
        model: str,
        resolution: str,
        duration: int,
        api_key: str,
        image: Any = None,
        base_url: str = _client.DEFAULT_BASE_URL,
        save_to_disk: bool = False,
        output_dir: str = "./output/getapi",
        poll_interval_seconds: float = 4.0,
        timeout_seconds: float = 14400.0,
    ) -> Tuple[str, str, str, str]:
        base = _client.normalize_base_url(base_url)
        headers = _auth_bearer(api_key)
        content = [{"type": "text", "text": prompt}]
        if image is not None:
            b64_png = _client.tensor_to_png_base64(image)
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64_png}"},
                "role": "first_frame",
            })

        hdrs, created = _client.http_json(
            "POST",
            f"{base}/api/v3/contents/generations/tasks",
            headers,
            {"model": model, "content": content, "resolution": resolution, "duration": int(duration)},
        )
        task_id = str(created.get("id") or created.get("task_id") or "")
        gen_id = hdrs.get("x-getapi-generation-id", task_id)
        if not task_id:
            raise RuntimeError(f"Seedance submission returned no task ID: {created}")

        def _poll():
            _, res = _client.http_json("GET", f"{base}/api/v3/contents/generations/tasks/{task_id}", headers)
            return str(res.get("status") or ""), res

        completed = _client.poll_until_ready(
            _poll,
            terminal_success=("succeeded", "completed"),
            terminal_failure=("failed", "canceled", "cancelled", "error"),
            interval_seconds=poll_interval_seconds,
            timeout_seconds=timeout_seconds,
        )
        video_url = _extract_video_url(completed)
        local_path = ""
        if save_to_disk and video_url:
            raw_mp4 = _client.download_bytes(video_url)
            local_path = _client.save_media_file(raw_mp4, output_dir, "seedance", "mp4")
        return (video_url, local_path, task_id, gen_id)


class GetAPIKlingWanVideoNode:
    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Editorial studio tracking shot across stone surface"}),
                "model": (["kuaishou/kling-4.0", "kuaishou/kling-4.0-omni", "alibaba/wan-3.0", "alibaba/wan-3.0-prime"],),
                "duration": ("INT", {"default": 5, "min": 5, "max": 10}),
                "resolution": (["1080P", "720P", "480P"],),
                "api_key": ("STRING", {"default": ""}),
            },
            "optional": {
                "image": ("IMAGE",),
                "base_url": ("STRING", {"default": _client.DEFAULT_BASE_URL}),
                "save_to_disk": ("BOOLEAN", {"default": False}),
                "output_dir": ("STRING", {"default": "./output/getapi"}),
                "poll_interval_seconds": ("FLOAT", {"default": 4.0, "min": 0.05, "max": 30.0}),
                "timeout_seconds": ("FLOAT", {"default": 14400.0, "min": 5.0, "max": 14400.0}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_url", "local_mp4_path", "task_id", "generation_id")
    FUNCTION = "generate"
    CATEGORY = "GetAPI/Video"

    def generate(
        self,
        prompt: str,
        model: str,
        duration: int,
        resolution: str,
        api_key: str,
        image: Any = None,
        base_url: str = _client.DEFAULT_BASE_URL,
        save_to_disk: bool = False,
        output_dir: str = "./output/getapi",
        poll_interval_seconds: float = 4.0,
        timeout_seconds: float = 14400.0,
    ) -> Tuple[str, str, str, str]:
        base = _client.normalize_base_url(base_url)
        headers = _auth_bearer(api_key)
        submit_headers = {**headers, "X-DashScope-Async": "enable"}
        if image is not None:
            path = "/api/v1/services/aigc/image2video/video-synthesis"
            b64_png = _client.tensor_to_png_base64(image)
            body: Dict[str, Any] = {
                "model": model,
                "input": {"prompt": prompt, "img_url": f"data:image/png;base64,{b64_png}"},
                "parameters": {"duration": int(duration), "resolution": resolution},
            }
        else:
            path = "/api/v1/services/aigc/video-generation/video-synthesis"
            body = {
                "model": model,
                "input": {"prompt": prompt},
                "parameters": {"duration": int(duration), "resolution": resolution},
            }

        hdrs, created = _client.http_json("POST", f"{base}{path}", submit_headers, body)
        task_id = str((created.get("output") or {}).get("task_id") or created.get("task_id") or "")
        gen_id = hdrs.get("x-getapi-generation-id", task_id)
        if not task_id:
            raise RuntimeError(f"DashScope video submission returned no task_id: {created}")

        def _poll():
            _, res = _client.http_json("GET", f"{base}/api/v1/tasks/{task_id}", headers)
            out = res.get("output") or res
            return str(out.get("task_status") or out.get("status") or ""), res

        completed = _client.poll_until_ready(
            _poll,
            terminal_success=("succeeded", "completed"),
            terminal_failure=("failed", "canceled", "cancelled", "error"),
            interval_seconds=poll_interval_seconds,
            timeout_seconds=timeout_seconds,
        )
        video_url = _extract_video_url(completed)
        local_path = ""
        if save_to_disk and video_url:
            raw_mp4 = _client.download_bytes(video_url)
            local_path = _client.save_media_file(raw_mp4, output_dir, "kling_wan", "mp4")
        return (video_url, local_path, task_id, gen_id)


class GetAPIMiniMaxH3VideoNode:
    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Warm daylight illuminating glass perfume bottle on basalt stone"}),
                "resolution": (["768P", "2K"],),
                "ratio": (["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"],),
                "duration": ("INT", {"default": 4, "min": 4, "max": 10}),
                "api_key": ("STRING", {"default": ""}),
            },
            "optional": {
                "base_url": ("STRING", {"default": _client.DEFAULT_BASE_URL}),
                "save_to_disk": ("BOOLEAN", {"default": False}),
                "output_dir": ("STRING", {"default": "./output/getapi"}),
                "poll_interval_seconds": ("FLOAT", {"default": 4.0, "min": 0.05, "max": 30.0}),
                "timeout_seconds": ("FLOAT", {"default": 14400.0, "min": 5.0, "max": 14400.0}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video_url", "local_mp4_path", "task_id", "generation_id")
    FUNCTION = "generate"
    CATEGORY = "GetAPI/Video"

    def generate(
        self,
        prompt: str,
        resolution: str,
        ratio: str,
        duration: int,
        api_key: str,
        base_url: str = _client.DEFAULT_BASE_URL,
        save_to_disk: bool = False,
        output_dir: str = "./output/getapi",
        poll_interval_seconds: float = 4.0,
        timeout_seconds: float = 14400.0,
    ) -> Tuple[str, str, str, str]:
        base = _client.normalize_base_url(base_url)
        headers = _auth_bearer(api_key)
        payload = {
            "model": "minimax/minimax-h3",
            "content": [{"type": "text", "text": prompt}],
            "resolution": resolution,
            "ratio": ratio,
            "duration": int(duration),
        }
        hdrs, created = _client.http_json("POST", f"{base}/v2/video_generation", headers, payload)
        task_id = str(created.get("task_id") or "")
        gen_id = hdrs.get("x-getapi-generation-id", task_id)
        if not task_id:
            raise RuntimeError(f"MiniMax H3 submission returned no task_id: {created}")

        def _poll():
            _, res = _client.http_json("GET", f"{base}/v2/query/video_generation/{task_id}", headers)
            task = res.get("task") or res
            return str(task.get("status") or ""), res

        completed = _client.poll_until_ready(
            _poll,
            terminal_success=("succeeded", "completed"),
            terminal_failure=("failed", "canceled", "cancelled", "error"),
            interval_seconds=poll_interval_seconds,
            timeout_seconds=timeout_seconds,
        )
        video_url = _extract_video_url(completed)
        local_path = ""
        if save_to_disk and video_url:
            raw_mp4 = _client.download_bytes(video_url)
            local_path = _client.save_media_file(raw_mp4, output_dir, "minimax_h3", "mp4")
        return (video_url, local_path, task_id, gen_id)


class GetAPINanoBananaImageNode:
    _MODEL_WIRE = {
        "google/nano-banana-3": "gemini-nano-banana-3",
        "google/nano-banana-2": "gemini-3.1-flash-image",
    }

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Studio product photography of brushed aluminum audio hardware"}),
                "model": (["google/nano-banana-3", "google/nano-banana-2"],),
                "image_size": (["2K", "1K", "4K"],),
                "aspect_ratio": (["1:1", "16:9", "9:16", "3:4", "4:3"],),
                "api_key": ("STRING", {"default": ""}),
            },
            "optional": {
                "reference_image": ("IMAGE",),
                "base_url": ("STRING", {"default": _client.DEFAULT_BASE_URL}),
                "save_to_disk": ("BOOLEAN", {"default": False}),
                "output_dir": ("STRING", {"default": "./output/getapi"}),
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING")
    RETURN_NAMES = ("image", "saved_path", "generation_id")
    FUNCTION = "generate"
    CATEGORY = "GetAPI/Image"

    def generate(
        self,
        prompt: str,
        model: str,
        image_size: str,
        aspect_ratio: str,
        api_key: str,
        reference_image: Any = None,
        base_url: str = _client.DEFAULT_BASE_URL,
        save_to_disk: bool = False,
        output_dir: str = "./output/getapi",
    ) -> Tuple[Any, str, str]:
        wire_model = self._MODEL_WIRE.get(model, "gemini-nano-banana-3")
        base = _client.normalize_base_url(base_url)
        headers = {
            "x-goog-api-key": _client.resolve_api_key(api_key),
            "Content-Type": "application/json",
        }
        parts = [{"text": prompt}]
        if reference_image is not None:
            parts.append({"inlineData": {"mimeType": "image/png", "data": _client.tensor_to_png_base64(reference_image)}})

        hdrs, res = _client.http_json(
            "POST",
            f"{base}/v1beta/models/{wire_model}:generateContent",
            headers,
            {
                "contents": [{"parts": parts}],
                "generationConfig": {
                    "responseModalities": ["TEXT", "IMAGE"],
                    "imageConfig": {"imageSize": image_size, "aspectRatio": aspect_ratio},
                },
            },
            timeout=240,
        )
        gen_id = hdrs.get("x-getapi-generation-id", "")
        raw_img = b""
        for cand in res.get("candidates", []):
            for part in (cand.get("content") or {}).get("parts", []):
                inline = part.get("inlineData") or {}
                if inline.get("data"):
                    raw_img = base64.b64decode(inline["data"])
                    break
            if raw_img:
                break
        if not raw_img:
            raise RuntimeError(f"Gemini image response did not include inlineData: {json.dumps(res)[:400]}")

        saved_path = _client.save_media_file(raw_img, output_dir, "nano_banana", "png") if save_to_disk else ""
        tensor = _client.png_bytes_to_comfy_tensor(raw_img)
        return (tensor, saved_path, gen_id)


class GetAPIQwenImageNode:
    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "prompt": ("STRING", {"multiline": True, "default": "Minimalist ceramic vase on limestone pedestal, architectural light"}),
                "model": (["qwen/qwen-image-3.0-pro", "qwen/qwen-image-3.0"],),
                "size": (["1024*1024", "1328*1328", "1664*928", "928*1664"],),
                "api_key": ("STRING", {"default": ""}),
            },
            "optional": {
                "base_url": ("STRING", {"default": _client.DEFAULT_BASE_URL}),
            },
        }

    RETURN_TYPES = ("IMAGE", "STRING", "STRING")
    RETURN_NAMES = ("image", "image_url", "generation_id")
    FUNCTION = "generate"
    CATEGORY = "GetAPI/Image"

    def generate(
        self,
        prompt: str,
        model: str,
        size: str,
        api_key: str,
        base_url: str = _client.DEFAULT_BASE_URL,
    ) -> Tuple[Any, str, str]:
        base = _client.normalize_base_url(base_url)
        headers = _auth_bearer(api_key)
        hdrs, res = _client.http_json(
            "POST",
            f"{base}/api/v1/services/aigc/multimodal-generation/generation",
            headers,
            {
                "model": model,
                "input": {"messages": [{"role": "user", "content": [{"text": prompt}]}]},
                "parameters": {"size": size, "n": 1},
            },
            timeout=240,
        )
        gen_id = hdrs.get("x-getapi-generation-id", "")
        image_url = ""
        raw_img = b""
        output = res.get("output") or {}
        for choice in output.get("choices", []):
            for item in (choice.get("message") or {}).get("content", []):
                if isinstance(item, dict) and item.get("image"):
                    image_url = str(item["image"])
                    break
            if image_url:
                break
        if not image_url and output.get("results"):
            image_url = str(output["results"][0].get("url") or "")
        if not image_url:
            raise RuntimeError(f"Qwen image response returned no image URL: {json.dumps(res)[:400]}")

        if image_url.startswith("data:"):
            _, b64_part = image_url.split(",", 1)
            raw_img = base64.b64decode(b64_part)
        else:
            raw_img = _client.download_bytes(image_url)
        tensor = _client.png_bytes_to_comfy_tensor(raw_img)
        return (tensor, image_url, gen_id)


class GetAPIReceiptLookupNode:
    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        return {
            "required": {
                "generation_id": ("STRING", {"default": ""}),
                "api_key": ("STRING", {"default": ""}),
            },
            "optional": {
                "base_url": ("STRING", {"default": _client.DEFAULT_BASE_URL}),
            },
        }

    RETURN_TYPES = ("STRING", "INT", "STRING", "STRING")
    RETURN_NAMES = ("total_cost_usd", "latency_ms", "tokens_summary", "receipt_json")
    FUNCTION = "lookup"
    CATEGORY = "GetAPI/Audit"

    def lookup(
        self,
        generation_id: str,
        api_key: str,
        base_url: str = _client.DEFAULT_BASE_URL,
    ) -> Tuple[str, int, str, str]:
        data = _client.query_generation_receipt(api_key, base_url, generation_id)
        cost = str(data.get("total_cost_usd") or "0")
        latency = int(data.get("latency_ms") or 0)
        summary = (
            f"in={data.get('tokens_prompt', 0)} out={data.get('tokens_completion', 0)} "
            f"cached={data.get('tokens_cached', 0)}"
        )
        return (cost, latency, summary, json.dumps(data, ensure_ascii=False))
