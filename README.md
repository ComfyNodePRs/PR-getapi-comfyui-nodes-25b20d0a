# GetAPI Custom Nodes for ComfyUI

[简体中文](./README.zh-CN.md) | **English**

Generate 1080p–4K commercial AI videos and high-res images directly inside **ComfyUI** using one unified USD API key from [**GetAPI (`https://getapi.pro`)**](https://getapi.pro) — **0% top-up fee**, **24h Cloudflare R2 asset links**, **4-hour resilient async polling**, and **Zero Prompt Data Retention**.

## Included Nodes

| Node Name | Category | Models Supported | Protocol Path |
| --- | --- | --- | --- |
| `GetAPI Seedance Video` | `GetAPI/Video` | `bytedance/seedance-2.5`, `seedance-2.5-flash`, `seedance-2.0` | `POST /api/v3/contents/generations/tasks` |
| `GetAPI Kling & Wan Video` | `GetAPI/Video` | `kuaishou/kling-4.0`, `kling-4.0-omni`, `alibaba/wan-3.0`, `wan-3.0-prime` | `POST /api/v1/services/aigc/...` |
| `GetAPI MiniMax H3 Video` | `GetAPI/Video` | `minimax/minimax-h3` | `POST /v2/video_generation` |
| `GetAPI Nano Banana Image` | `GetAPI/Image` | `google/nano-banana-3`, `google/nano-banana-2` | `POST /v1beta/models/...:generateContent` |
| `GetAPI Qwen Image` | `GetAPI/Image` | `qwen/qwen-image-3.0-pro`, `qwen/qwen-image-3.0` | `POST /api/v1/services/aigc/multimodal-generation/generation` |
| `GetAPI Generation Receipt` | `GetAPI/Audit` | Any generation ID | `GET /v1/generation?id=<id>` |

## Live Standard (`1x`) Pricing Highlights

- `bytedance/seedance-2.5`: `$2.465 / 1M` tokens (Save 15% vs official)
- `kuaishou/kling-4.0`: `$0.168 / sec` (Official parity) · `kuaishou/kling-4.0-omni`: `$0.101 / sec` (Save 40%)
- `alibaba/wan-3.0-prime`: `$0.040 / sec` (Save 41%)
- `minimax/minimax-h3`: `$0.080 / sec` (Official parity)
- `google/nano-banana-3`: `$0.025 / image` (Save 26%) · `google/nano-banana-2`: `$0.025 / image` (Save 63%)
- `qwen/qwen-image-3.0-pro`: `$0.038 / image` (Save 5%)

## Installation

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/getapi-pro/getapi-comfyui-nodes.git
cd getapi-comfyui-nodes
pip install -r requirements.txt
```

Set your key once in the environment (or paste directly into any node's `api_key` field):

```bash
export GETAPI_API_KEY="sk-getapi-..."
```

By default, workflow-supplied `base_url` values are restricted to `https://api.getapi.pro` and `https://*.getapi.pro` so untrusted workflow JSON files cannot redirect `GETAPI_API_KEY` to arbitrary hosts. To use a custom relay or local mock endpoint, explicitly set host-level `GETAPI_BASE_URL` (exact origin match) or `GETAPI_ALLOW_CUSTOM_BASE_URL=1`.

Restart ComfyUI, or import ready-made workflows from [`workflows/`](./workflows/).

## Official Links

- GetAPI ComfyUI Docs: [`https://getapi.pro/docs/comfyui`](https://getapi.pro/docs/comfyui)
- AI Video API Solutions & Rate Card: [`https://getapi.pro/solutions/ai-video-api`](https://getapi.pro/solutions/ai-video-api)
- Transparent USD Pricing Calculator: [`https://getapi.pro/pricing`](https://getapi.pro/pricing)
- Telegram Community Support: [`https://t.me/getapipro`](https://t.me/getapipro)
