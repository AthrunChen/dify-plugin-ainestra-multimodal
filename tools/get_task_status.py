from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from utils.client import AinestraMultimodalClient, extract_media_urls


class GetTaskStatusTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        api_key = str(self.runtime.credentials.get("api_key") or "").strip()
        base_url = str(self.runtime.credentials.get("base_url") or "").strip()
        client = AinestraMultimodalClient(api_key=api_key, base_url=base_url)

        task_type = str(tool_parameters.get("task_type") or "video").strip().lower()
        task_id = str(tool_parameters.get("task_id") or "").strip()
        result = client.get_task_status(task_type=task_type, task_id=task_id)

        yield self.create_json_message(result)
        for url in extract_media_urls(result):
            if task_type == "image":
                yield self.create_image_message(url)
            else:
                yield self.create_link_message(url)
