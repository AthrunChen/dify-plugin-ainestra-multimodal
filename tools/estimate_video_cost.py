from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import AinestraMultimodalClient


class EstimateVideoCostTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or "").strip()
        client = AinestraMultimodalClient(api_key=api_key, base_url=base_url)

        model = str(tool_parameters.get("model") or "").strip()
        if not model:
            raise ValueError("model is required")

        body: dict[str, Any] = {"model": model}
        if tool_parameters.get("duration") not in (None, ""):
            body["duration"] = float(tool_parameters["duration"])
        aspect_ratio = str(tool_parameters.get("aspect_ratio") or "").strip()
        if aspect_ratio:
            body["aspect_ratio"] = aspect_ratio
        resolution = str(tool_parameters.get("resolution") or "").strip()
        if resolution:
            body["resolution"] = resolution

        result = client.request("POST", "/v1/videos/estimate", payload=body)
        yield self.create_json_message(result)
