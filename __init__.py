from .nodes import (
    GetAPIKlingWanVideoNode,
    GetAPIMiniMaxH3VideoNode,
    GetAPINanoBananaImageNode,
    GetAPIQwenImageNode,
    GetAPIReceiptLookupNode,
    GetAPISeedanceVideoNode,
)

NODE_CLASS_MAPPINGS = {
    "GetAPISeedanceVideoNode": GetAPISeedanceVideoNode,
    "GetAPIKlingWanVideoNode": GetAPIKlingWanVideoNode,
    "GetAPIMiniMaxH3VideoNode": GetAPIMiniMaxH3VideoNode,
    "GetAPINanoBananaImageNode": GetAPINanoBananaImageNode,
    "GetAPIQwenImageNode": GetAPIQwenImageNode,
    "GetAPIReceiptLookupNode": GetAPIReceiptLookupNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "GetAPISeedanceVideoNode": "GetAPI Seedance Video",
    "GetAPIKlingWanVideoNode": "GetAPI Kling & Wan Video",
    "GetAPIMiniMaxH3VideoNode": "GetAPI MiniMax H3 Video",
    "GetAPINanoBananaImageNode": "GetAPI Nano Banana Image",
    "GetAPIQwenImageNode": "GetAPI Qwen Image",
    "GetAPIReceiptLookupNode": "GetAPI Generation Receipt",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
