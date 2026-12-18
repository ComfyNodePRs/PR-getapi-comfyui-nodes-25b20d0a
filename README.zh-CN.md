# GetAPI 官方 ComfyUI 节点插件（视频 / 商业生图 / 账单核验）

**简体中文** | [English](./README.md)

在 **ComfyUI** 中直接用一把 GetAPI 美元密钥一键调用全球主流视频与生图模型：支持 **Seedance 2.5**、**可灵 Kling 4.0**、**万相 Wan 3.0**、**MiniMax H3**、**Nano Banana 3** 与 **Qwen-Image 3.0 Pro**；**0% 充值手续费**、**固定标准满血档 (`1x`)**、**长达 4 小时异步队列追踪**、**24 小时 Cloudflare R2 零流量直链下载**。

## 内置节点一览

| 节点名称 | 分类 | 支持模型 | 接口协议 |
| --- | --- | --- | --- |
| `GetAPI Seedance Video` | `GetAPI/Video` | `bytedance/seedance-2.5`、`seedance-2.5-flash`、`seedance-2.0` | `POST /api/v3/contents/generations/tasks` |
| `GetAPI Kling & Wan Video` | `GetAPI/Video` | `kuaishou/kling-4.0`、`kling-4.0-omni`、`alibaba/wan-3.0`、`wan-3.0-prime` | `POST /api/v1/services/aigc/...` |
| `GetAPI MiniMax H3 Video` | `GetAPI/Video` | `minimax/minimax-h3` | `POST /v2/video_generation` |
| `GetAPI Nano Banana Image` | `GetAPI/Image` | `google/nano-banana-3`、`google/nano-banana-2` | `POST /v1beta/models/...:generateContent` |
| `GetAPI Qwen Image` | `GetAPI/Image` | `qwen/qwen-image-3.0-pro`、`qwen/qwen-image-3.0` | `POST /api/v1/services/aigc/multimodal-generation/generation` |
| `GetAPI Generation Receipt` | `GetAPI/Audit` | 任意调用返回的 `generation_id` | `GET /v1/generation?id=<id>` |

## 快速安装

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/getapi-pro/getapi-comfyui-nodes.git
cd getapi-comfyui-nodes
pip install -r requirements.txt
```

在系统环境变量配置 `GETAPI_API_KEY`（或在节点输入框直接填写），重启 ComfyUI 后即可从 `workflows/` 目录拖入示例工作流直接运行。

安全说明：默认情况下，工作流中的 `base_url` 仅允许 `https://api.getapi.pro` 及 `https://*.getapi.pro`，防止不可信工作流静默将 `GETAPI_API_KEY` 发往第三方地址。如需连接自建中转或本地测试服务，请在宿主机显式设置环境变量 `GETAPI_BASE_URL`（需与节点地址完全一致）或 `GETAPI_ALLOW_CUSTOM_BASE_URL=1`。

- [ComfyUI 接入专页](https://getapi.pro/zh-cn/docs/comfyui) ｜ [AI 视频 API 方案与实时价格](https://getapi.pro/zh-cn/solutions/ai-video-api) ｜ [透明美元价目表](https://getapi.pro/zh-cn/pricing) ｜ [Telegram 开发者群](https://t.me/getapipro)
