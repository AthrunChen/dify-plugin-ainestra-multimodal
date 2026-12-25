from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import (
    AinestraMultimodalClient,
    clamp_wait_seconds,
    extract_media_urls,
    extract_task_id,
)


class GenerateImageTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or "").strip()
        client = AinestraMultimodalClient(api_key=api_key, base_url=base_url)

        model = str(tool_parameters.get("model") or "gpt-image-2.6-sunburst").strip()
        prompt = str(tool_parameters.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("prompt is required")

        body: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "size": str(tool_parameters.get("size") or "1024x1024").strip(),
            "response_format": "url",
        }
        async_mode = bool(tool_parameters.get("async_mode"))
        path = "/v1/images/generations/async" if async_mode else "/v1/images/generations"
        result = client.request("POST", path, payload=body, idempotency_prefix="dify-img")

        if async_mode and bool(tool_parameters.get("wait", True)):
            task_id = extract_task_id(result)
            if task_id:
                budget = clamp_wait_seconds(tool_parameters.get("max_wait_seconds"), default=120)
                result = client.poll_task("image", task_id, max_wait_seconds=budget)

        yield self.create_json_message(result)
        for url in extract_media_urls(result):
            yield self.create_image_message(url)
