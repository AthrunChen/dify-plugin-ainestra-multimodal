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


class Generate3DTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or "").strip()
        client = AinestraMultimodalClient(api_key=api_key, base_url=base_url)

        model = str(tool_parameters.get("model") or "tripo-h-v3.1-text-to-3d").strip()
        prompt = str(tool_parameters.get("prompt") or "").strip()
        image_url = validate_optional_https_url(tool_parameters.get("image_url"), "image_url")
        if not prompt and not image_url:
            raise ValueError("Either prompt or image_url is required")

        body: dict[str, Any] = {"model": model}
        if prompt:
            body["prompt"] = prompt
        if image_url:
            body["image_url"] = image_url

        result = client.request("POST", "/v1/3d/generations", payload=body, idempotency_prefix="dify-3d")
        if bool(tool_parameters.get("wait")):
            task_id = extract_task_id(result)
            if task_id:
                budget = clamp_wait_seconds(tool_parameters.get("max_wait_seconds"), default=120)
                result = client.poll_task("3d", task_id, max_wait_seconds=budget)

        yield self.create_json_message(result)
        for url in extract_media_urls(result):
            yield self.create_link_message(url)
