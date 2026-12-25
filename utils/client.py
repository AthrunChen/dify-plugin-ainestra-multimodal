from __future__ import annotations

import ipaddress
import re
import time
import uuid
from typing import Any, Callable
from urllib.parse import urlparse

try:
    import requests
    _REQUEST_EXCEPTION: type[BaseException] = requests.RequestException
except ImportError:  # pragma: no cover - allows zero-dep offline unit tests with fake session
    requests = None  # type: ignore[assignment]
    _REQUEST_EXCEPTION = OSError

DEFAULT_BASE_URL = "https://api.ainestracloud.com"
MAX_POLL_SECONDS = 180
DEFAULT_REQUEST_TIMEOUT = 60

TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
TASK_STATUS_PATHS = {
    "video": "/v1/videos/{task_id}",
    "image": "/v1/images/tasks/{task_id}",
    "music": "/v1/music/tasks/{task_id}",
    "3d": "/v1/3d/tasks/{task_id}",
}
TERMINAL_STATUSES = {
    "completed",
    "succeeded",
    "success",
    "done",
    "failed",
    "error",
    "cancelled",
    "canceled",
}


class AinestraApiError(RuntimeError):
    """Raised when an Ainestra Cloud API call fails."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def normalize_base_url(raw_url: str | None) -> str:
    """Validate and normalize an HTTPS Ainestra Cloud gateway root URL."""
    url = (raw_url or "").strip() or DEFAULT_BASE_URL
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("base_url must be a valid HTTPS URL (for example https://api.ainestracloud.com)")
    host = (parsed.hostname or "").strip().lower()
    if not host or host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise ValueError("base_url must point to a public HTTPS host")
    try:
        ip_obj = ipaddress.ip_address(host)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
        ):
            raise ValueError("base_url must not target private or loopback IP addresses")
    except ValueError as exc:
        if "must not target" in str(exc):
            raise
    cleaned = url.rstrip("/")
    if cleaned.endswith("/v1"):
        cleaned = cleaned[:-3]
    return cleaned


def validate_task_id(task_id: str) -> str:
    """Validate an opaque task ID to prevent path traversal."""
    cleaned = (task_id or "").strip()
    if not TASK_ID_PATTERN.match(cleaned) or ".." in cleaned:
        raise ValueError("task_id must contain 1-128 safe characters (letters, digits, '.', '_', '-')")
    return cleaned


def validate_optional_https_url(url: str | None, field_name: str = "image_url") -> str | None:
    """Ensure optional media reference URLs use HTTPS."""
    cleaned = (url or "").strip()
    if not cleaned:
        return None
    parsed = urlparse(cleaned)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{field_name} must be a valid public HTTPS URL")
    return cleaned


def clamp_wait_seconds(raw_value: Any, default: int = 120) -> int:
    """Clamp polling wait seconds to safe bounds for Dify tool execution."""
    if raw_value is None or raw_value == "":
        return default
    try:
        parsed = int(float(raw_value))
    except (TypeError, ValueError):
        return default
    return max(5, min(parsed, MAX_POLL_SECONDS))


def extract_task_id(payload: dict[str, Any]) -> str | None:
    """Extract a task identifier from standard multimodal API responses."""
    for key in ("id", "task_id"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    data = payload.get("data")
    if isinstance(data, dict):
        for key in ("id", "task_id"):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def extract_status(payload: dict[str, Any]) -> str:
    """Extract normalized lowercase status string from a task payload."""
    for candidate in (payload.get("status"), payload.get("state")):
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip().lower()
    data = payload.get("data")
    if isinstance(data, dict):
        for candidate in (data.get("status"), data.get("state")):
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip().lower()
    return ""


def extract_media_urls(payload: dict[str, Any]) -> list[str]:
    """Extract public HTTPS media URLs from multimodal task responses."""
    found: list[str] = []

    def _add(val: Any) -> None:
        if isinstance(val, str) and val.startswith("https://") and val not in found:
            found.append(val)

    for key in ("url", "video_url", "output_url", "audio_url", "model_url", "mesh_url"):
        _add(payload.get(key))

    data = payload.get("data")
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                for key in ("url", "video_url", "output_url", "audio_url", "model_url"):
                    _add(item.get(key))
    elif isinstance(data, dict):
        for key in ("url", "video_url", "output_url", "audio_url", "model_url", "mesh_url"):
            _add(data.get(key))

    for list_key in ("outputs", "assets", "clips", "tracks"):
        items = payload.get(list_key)
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    for key in ("url", "video_url", "audio_url", "image_url", "model_url"):
                        _add(item.get(key))
    return found


class AinestraMultimodalClient:
    """Minimal, hardened HTTP client for Ainestra Cloud multimodal endpoints."""

    def __init__(
        self,
        api_key: str,
        base_url: str | None = None,
        timeout_sec: int = DEFAULT_REQUEST_TIMEOUT,
        session: Any | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        monotonic_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        cleaned_key = (api_key or "").strip()
        if not cleaned_key:
            raise ValueError("api_key is required")
        self._api_key = cleaned_key
        self.base_url = normalize_base_url(base_url)
        self.timeout_sec = max(5, min(int(timeout_sec), 120))
        self._session = session if session is not None else requests
        if self._session is None:
            raise RuntimeError("requests package is required when no HTTP session is provided")
        self._sleep = sleep_fn
        self._monotonic = monotonic_fn

    def _headers(self, idempotency_prefix: str | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "User-Agent": "dify-plugin-ainestra-multimodal/1.0.0",
        }
        if idempotency_prefix:
            headers["Idempotency-Key"] = f"{idempotency_prefix}-{uuid.uuid4().hex[:12]}"
        return headers

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        idempotency_prefix: str | None = None,
        timeout_sec: int | None = None,
    ) -> dict[str, Any]:
        if not path.startswith("/"):
            raise ValueError("API path must start with '/'")
        url = f"{self.base_url}{path}"
        headers = self._headers(idempotency_prefix=idempotency_prefix)
        req_timeout = timeout_sec or self.timeout_sec
        try:
            resp = self._session.request(
                method=method.upper(),
                url=url,
                headers=headers,
                json=payload if payload is not None else None,
                timeout=req_timeout,
            )
        except _REQUEST_EXCEPTION as exc:
            raise AinestraApiError(f"Network error calling {path}: {exc.__class__.__name__}") from exc

        status = int(getattr(resp, "status_code", 0))
        text = getattr(resp, "text", "") or ""
        if status >= 400:
            snippet = text[:280].replace("\n", " ").strip()
            raise AinestraApiError(f"Ainestra API HTTP {status} on {path}: {snippet}", status_code=status)
        try:
            parsed = resp.json()
        except ValueError as exc:
            raise AinestraApiError(f"Invalid JSON response from {path} (HTTP {status})", status_code=status) from exc
        if isinstance(parsed, dict):
            return parsed
        return {"data": parsed}

    def validate_credentials(self) -> dict[str, Any]:
        """Validate API key via zero-cost GET /v1/models."""
        return self.request("GET", "/v1/models", timeout_sec=15)

    def get_task_status(self, task_type: str, task_id: str) -> dict[str, Any]:
        """Fetch status for a video, image, music, or 3D task."""
        kind = (task_type or "").strip().lower()
        template = TASK_STATUS_PATHS.get(kind)
        if not template:
            raise ValueError("task_type must be one of: video, image, music, 3d")
        safe_id = validate_task_id(task_id)
        return self.request("GET", template.format(task_id=safe_id))

    def poll_task(self, task_type: str, task_id: str, max_wait_seconds: int = 120) -> dict[str, Any]:
        """Poll a multimodal task with capped exponential backoff until terminal or budget elapsed."""
        budget = clamp_wait_seconds(max_wait_seconds, default=120)
        deadline = self._monotonic() + budget
        interval = 4.0
        latest = self.get_task_status(task_type, task_id)
        while extract_status(latest) not in TERMINAL_STATUSES:
            remaining = deadline - self._monotonic()
            if remaining <= 0:
                latest["_poll_timed_out"] = True
                return latest
            self._sleep(min(interval, remaining))
            interval = min(interval * 1.5, 15.0)
            latest = self.get_task_status(task_type, task_id)
        return latest
