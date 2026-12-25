from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import (
    AinestraMultimodalClient,
    clamp_wait_seconds,
    extract_media_urls,
    extract_task_id,
    validate_optional_https_url,
)


class GenerateVideoTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or "").strip()
        client = AinestraMultimodalClient(api_key=api_key, base_url=base_url)

        model = str(tool_parameters.get("model") or "seedance-2.0-mini-720p").strip()
        prompt = str(tool_parameters.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("prompt is required")

        body: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "duration": float(tool_parameters.get("duration") or 5),
            "aspect_ratio": str(tool_parameters.get("aspect_ratio") or "16:9").strip(),
        }
        image_url = validate_optional_https_url(tool_parameters.get("image_url"), "image_url")
        if image_url:
            body["image_url"] = image_url

        submitted = client.request("POST", "/v1/videos", payload=body, idempotency_prefix="dify-vid")
        result = submitted
        if bool(tool_parameters.get("wait")):
            task_id = extract_task_id(submitted)
            if task_id:
                budget = clamp_wait_seconds(tool_parameters.get("max_wait_seconds"), default=120)
                result = client.poll_task("video", task_id, max_wait_seconds=budget)

        yield self.create_json_message(result)
        for url in extract_media_urls(result):
            yield self.create_link_message(url)
