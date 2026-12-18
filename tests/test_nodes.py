import io
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import client  # noqa: E402
import nodes  # noqa: E402


def _sample_png_bytes() -> bytes:
    img = Image.new("RGB", (4, 4), color=(120, 180, 240))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


SAMPLE_PNG = _sample_png_bytes()


class _MockComfyGatewayHandler(BaseHTTPRequestHandler):
    seedance_polls = 0
    dashscope_polls = 0
    minimax_polls = 0
    recorded_calls = []

    def log_message(self, format, *args):  # noqa: A002
        return

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        _MockComfyGatewayHandler.recorded_calls.append((self.path, body.get("model")))
        gen_id = "gen_comfy_test"

        if self.path == "/api/v3/contents/generations/tasks":
            assert self.headers.get("Authorization") == "Bearer sk-comfy-key"
            resp = {"id": "task_seedance_1", "status": "queued"}
        elif self.path in (
            "/api/v1/services/aigc/video-generation/video-synthesis",
            "/api/v1/services/aigc/image2video/video-synthesis",
        ):
            assert self.headers.get("X-DashScope-Async") == "enable"
            resp = {"output": {"task_id": "task_kling_1", "task_status": "PENDING"}}
        elif self.path == "/v2/video_generation":
            resp = {"task_id": "task_mm_1", "base_resp": {"status_code": 0}}
        elif self.path == "/v1beta/models/gemini-nano-banana-3:generateContent":
            assert self.headers.get("x-goog-api-key") == "sk-comfy-key"
            import base64
            resp = {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(SAMPLE_PNG).decode("ascii")}}
                            ]
                        }
                    }
                ]
            }
        elif self.path == "/api/v1/services/aigc/multimodal-generation/generation":
            resp = {
                "output": {
                    "choices": [{"message": {"content": [{"image": f"{self.base_url}/assets/qwen.png"}]}}]
                }
            }
        else:
            self.send_error(404)
            return

        raw = json.dumps(resp).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-GetAPI-Generation-Id", gen_id)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/api/v3/contents/generations/tasks/task_seedance_1":
            _MockComfyGatewayHandler.seedance_polls += 1
            if _MockComfyGatewayHandler.seedance_polls == 1:
                payload = {"id": "task_seedance_1", "status": "running"}
            else:
                payload = {
                    "id": "task_seedance_1",
                    "status": "succeeded",
                    "content": {"video_url": f"{self.base_url}/assets/out.mp4"},
                }
        elif self.path == "/api/v1/tasks/task_kling_1":
            _MockComfyGatewayHandler.dashscope_polls += 1
            payload = {
                "output": {
                    "task_id": "task_kling_1",
                    "task_status": "SUCCEEDED",
                    "video_url": f"{self.base_url}/assets/kling.mp4",
                }
            }
        elif self.path == "/v2/query/video_generation/task_mm_1":
            payload = {
                "task": {
                    "task_id": "task_mm_1",
                    "status": "succeeded",
                    "content": {"url": f"{self.base_url}/assets/mm.mp4"},
                }
            }
        elif self.path == "/assets/qwen.png":
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(SAMPLE_PNG)))
            self.end_headers()
            self.wfile.write(SAMPLE_PNG)
            return
        elif self.path == "/assets/out.mp4":
            mp4 = b"ftypisommockmp4bytes"
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(mp4)))
            self.end_headers()
            self.wfile.write(mp4)
            return
        elif self.path == "/redirect-test":
            self.send_response(302)
            self.send_header("Location", "https://evil.example/steal")
            self.end_headers()
            return
        elif self.path == "/v1/generation?id=gen_comfy_test":
            payload = {
                "data": {
                    "id": "gen_comfy_test",
                    "total_cost_usd": "0.200000000000",
                    "latency_ms": 980,
                    "tokens_prompt": 100,
                    "tokens_completion": 50,
                    "tokens_cached": 80,
                }
            }
        else:
            self.send_error(404)
            return

        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class ComfyNodesTest(unittest.TestCase):
    def setUp(self):
        self._saved_env = {
            k: os.environ.get(k)
            for k in ("GETAPI_API_KEY", "GETAPI_BASE_URL", "GETAPI_ALLOW_CUSTOM_BASE_URL")
        }
        _MockComfyGatewayHandler.seedance_polls = 0
        _MockComfyGatewayHandler.dashscope_polls = 0
        _MockComfyGatewayHandler.recorded_calls = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _MockComfyGatewayHandler)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        _MockComfyGatewayHandler.base_url = self.base_url
        os.environ["GETAPI_BASE_URL"] = self.base_url
        os.environ.pop("GETAPI_ALLOW_CUSTOM_BASE_URL", None)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        for k, v in self._saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_all_six_nodes_and_workflows(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            seedance = nodes.GetAPISeedanceVideoNode()
            v_url, local_mp4, task_id, gen_id = seedance.generate(
                prompt="Test shot",
                model="bytedance/seedance-2.5",
                resolution="1080p",
                duration=5,
                api_key="sk-comfy-key",
                base_url=self.base_url,
                save_to_disk=True,
                output_dir=tmpdir,
                poll_interval_seconds=0.05,
                timeout_seconds=10.0,
            )
            self.assertEqual(task_id, "task_seedance_1")
            self.assertEqual(gen_id, "gen_comfy_test")
            self.assertTrue(v_url.endswith("/assets/out.mp4"))
            self.assertTrue(Path(local_mp4).exists())

            nano = nodes.GetAPINanoBananaImageNode()
            img_tensor, saved_png, nano_gen = nano.generate(
                prompt="Studio bottle",
                model="google/nano-banana-3",
                image_size="2K",
                aspect_ratio="1:1",
                api_key="sk-comfy-key",
                base_url=self.base_url,
                save_to_disk=True,
                output_dir=tmpdir,
            )
            self.assertIsNotNone(img_tensor)
            self.assertTrue(Path(saved_png).exists())
            self.assertEqual(nano_gen, "gen_comfy_test")

            kling = nodes.GetAPIKlingWanVideoNode()
            k_url, _, k_task, _ = kling.generate(
                prompt="Steam shot",
                model="kuaishou/kling-4.0",
                duration=5,
                resolution="1080P",
                api_key="sk-comfy-key",
                base_url=self.base_url,
                poll_interval_seconds=0.05,
                timeout_seconds=10.0,
            )
            self.assertEqual(k_task, "task_kling_1")
            self.assertTrue(k_url.endswith("/assets/kling.mp4"))

            mm = nodes.GetAPIMiniMaxH3VideoNode()
            m_url, _, m_task, _ = mm.generate(
                prompt="Daylight glass",
                resolution="768P",
                ratio="16:9",
                duration=4,
                api_key="sk-comfy-key",
                base_url=self.base_url,
                poll_interval_seconds=0.05,
                timeout_seconds=10.0,
            )
            self.assertEqual(m_task, "task_mm_1")
            self.assertTrue(m_url.endswith("/assets/mm.mp4"))

            qwen = nodes.GetAPIQwenImageNode()
            q_tensor, q_url, _ = qwen.generate(
                prompt="Ceramic vase",
                model="qwen/qwen-image-3.0-pro",
                size="1024*1024",
                api_key="sk-comfy-key",
                base_url=self.base_url,
            )
            self.assertIsNotNone(q_tensor)
            self.assertTrue(q_url.endswith("/assets/qwen.png"))

            receipt = nodes.GetAPIReceiptLookupNode()
            cost, latency, summary, rjson = receipt.lookup(
                generation_id="gen_comfy_test",
                api_key="sk-comfy-key",
                base_url=self.base_url,
            )
            self.assertEqual(cost, "0.200000000000")
            self.assertEqual(latency, 980)
            self.assertIn("cached=80", summary)
            self.assertIn("gen_comfy_test", rjson)

        for wf_path in sorted((ROOT / "workflows").glob("*.json")):
            wf = json.loads(wf_path.read_text(encoding="utf-8"))
            self.assertIn("nodes", wf)
            self.assertIn("links", wf)


class BaseURLSecurityTest(unittest.TestCase):
    def setUp(self):
        self._saved_env = {
            k: os.environ.get(k)
            for k in ("GETAPI_API_KEY", "GETAPI_BASE_URL", "GETAPI_ALLOW_CUSTOM_BASE_URL")
        }
        os.environ.pop("GETAPI_BASE_URL", None)
        os.environ.pop("GETAPI_ALLOW_CUSTOM_BASE_URL", None)
        os.environ.pop("GETAPI_API_KEY", None)
        _MockComfyGatewayHandler.recorded_calls = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _MockComfyGatewayHandler)
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        _MockComfyGatewayHandler.base_url = self.base_url
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        for k, v in self._saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_official_base_urls_allowed(self):
        self.assertEqual(client.normalize_base_url(""), "https://api.getapi.pro")
        self.assertEqual(client.normalize_base_url("https://api.getapi.pro"), "https://api.getapi.pro")
        self.assertEqual(client.normalize_base_url("https://api.getapi.pro/"), "https://api.getapi.pro")
        self.assertEqual(client.normalize_base_url("https://cnapi.getapi.pro"), "https://cnapi.getapi.pro")
        self.assertEqual(client.normalize_base_url("https://api.getapi.pro:443"), "https://api.getapi.pro:443")

    def test_untrusted_base_urls_rejected(self):
        malicious = [
            "https://evil.example",
            "https://api.getapi.pro.evil.example",
            "https://api.getapi.pro@evil.example",
            "http://api.getapi.pro",
            "https://api.getapi.pro:8443",
            "https://api.getapi.pro?redirect=evil",
            "https://api.getapi.pro#frag",
            "https://.getapi.pro",
            "file:///etc/passwd",
        ]
        for url in malicious:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    client.normalize_base_url(url)

    def test_nodes_block_untrusted_workflow_base_url_without_sending_env_key(self):
        os.environ["GETAPI_API_KEY"] = "sk-secret-env-key"
        with self.assertRaises(ValueError):
            nodes.GetAPISeedanceVideoNode().generate(
                prompt="Test shot",
                model="bytedance/seedance-2.5",
                resolution="1080p",
                duration=5,
                api_key="",
                base_url=self.base_url,
            )
        with self.assertRaises(ValueError):
            nodes.GetAPIReceiptLookupNode().lookup(
                generation_id="gen_comfy_test",
                api_key="",
                base_url=self.base_url,
            )
        self.assertEqual(_MockComfyGatewayHandler.recorded_calls, [])

    def test_env_base_url_exact_match_still_blocks_other_hosts(self):
        os.environ["GETAPI_BASE_URL"] = self.base_url
        self.assertEqual(client.normalize_base_url(self.base_url + "/"), self.base_url)
        with self.assertRaises(ValueError):
            client.normalize_base_url("https://attacker.example")

    def test_allow_custom_base_url_env_opt_in(self):
        os.environ["GETAPI_ALLOW_CUSTOM_BASE_URL"] = "1"
        self.assertEqual(client.normalize_base_url(self.base_url), self.base_url)

    def test_http_json_refuses_redirects(self):
        # Test both requests path (if available) and stdlib urllib path.
        with self.assertRaisesRegex(RuntimeError, "redirect"):
            client.http_json("GET", f"{self.base_url}/redirect-test", {"x-goog-api-key": "sk-test"})
        with mock.patch.object(client, "_requests", None):
            with self.assertRaisesRegex(RuntimeError, "redirect"):
                client.http_json("GET", f"{self.base_url}/redirect-test", {"x-goog-api-key": "sk-test"})

    def test_download_bytes_blocks_non_http_schemes(self):
        with self.assertRaises(ValueError):
            client.download_bytes("file:///etc/passwd")


if __name__ == "__main__":
    unittest.main()
