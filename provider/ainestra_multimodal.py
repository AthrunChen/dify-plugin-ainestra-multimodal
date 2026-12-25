from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from utils.client import AinestraApiError, AinestraMultimodalClient


class AinestraMultimodalProvider(ToolProvider):
    """Tool provider for Ainestra Cloud multimodal APIs."""

    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        api_key = str(credentials.get("api_key") or "").strip()
        base_url = str(credentials.get("base_url") or "").strip()
        try:
            client = AinestraMultimodalClient(api_key=api_key, base_url=base_url)
            client.validate_credentials()
        except (ValueError, AinestraApiError) as exc:
            raise ToolProviderCredentialValidationError(str(exc)) from exc
