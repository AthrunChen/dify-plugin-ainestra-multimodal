"""Offline deterministic unit tests for dify-plugin-ainestra-multimodal v1.0.0 (zero external deps, zero network)."""

from __future__ import annotations

import json
import pathlib
import re
import sys
import unittest
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from utils.client import (  # noqa: E402
    AinestraApiError,
    AinestraMultimodalClient,
    clamp_wait_seconds,
    extract_media_urls,
    extract_status,
    extract_task_id,
    normalize_base_url,
    validate_optional_https_url,
    validate_task_id,
)


class FakeResponse:
    def __init__(self, status_code: int = 200, body: Any = None, text: str | None = None) -> None:
        self.status_code = status_code
        self._body = body if body is not None else {}
        self.text = text if text is not None else json.dumps(self._body)

    def json(self) -> Any:
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


class FakeSession:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def request(self, **kwargs: Any) -> FakeResponse:
        self.calls.append(kwargs)
        return self.responses.pop(0)


class TestManifestAndToolSchemas(unittest.TestCase):
    def test_required_files_and_manifest_metadata(self) -> None:
        for rel in [
            "manifest.yaml",
            "main.py",
            "requirements.txt",
            "PRIVACY.md",
            "README.md",
            "readme/README_zh_Hans.md",
            "LICENSE",
            "_assets/icon.svg",
            "_assets/icon-dark.svg",
            "provider/ainestra_multimodal.yaml",
            "provider/ainestra_multimodal.py",
        ]:
            self.assertTrue((ROOT / rel).exists(), f"Missing {rel}")

        manifest = (ROOT / "manifest.yaml").read_text(encoding="utf-8")
        self.assertIn("author: athrunchen", manifest)
        self.assertIn("name: ainestra_multimodal", manifest)
        self.assertIn("version: 1.0.0", manifest)
        self.assertIn("privacy: PRIVACY.md", manifest)
        self.assertIn("api.ainestracloud.com", manifest)
        self.assertIn("provider/ainestra_multimodal.yaml", manifest)

        reqs = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("dify_plugin>=0.10.2,<0.11.0", reqs)
        self.assertIn("requests>=2.32.4,<3.0.0", reqs)

        # README.md must stay pure English (zero CJK) for marketplace checks
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://github.com/AthrunChen/dify-plugin-ainestra-multimodal", readme)
        self.assertFalse(any("\u4e00" <= ch <= "\u9fff" for ch in readme), "README.md must not contain CJK")

    def test_all_six_tool_yamls_and_sources_valid(self) -> None:
        prov = (ROOT / "provider/ainestra_multimodal.yaml").read_text(encoding="utf-8")
        tool_paths = re.findall(r"^\s*-\s+(tools/[a-z0-9_]+\.yaml)\s*$", prov, re.MULTILINE)
        self.assertEqual(len(tool_paths), 6)
        for tool_rel in tool_paths:
            tp = ROOT / tool_rel
            self.assertTrue(tp.exists(), f"Missing {tool_rel}")
            text = tp.read_text(encoding="utf-8")
            self.assertIn("author: athrunchen", text)
            m = re.search(r"source:\s+(tools/[a-z0-9_]+\.py)", text)
            self.assertIsNotNone(m, f"Missing python source in {tool_rel}")
            assert m is not None
            self.assertTrue((ROOT / m.group(1)).exists(), f"Missing {m.group(1)}")


class TestMultimodalClientSafetyAndFlows(unittest.TestCase):
    def test_normalize_base_url_enforces_public_https(self) -> None:
        self.assertEqual(normalize_base_url(""), "https://api.ainestracloud.com")
        self.assertEqual(normalize_base_url("https://api.ainestracloud.com/v1/"), "https://api.ainestracloud.com")
        for bad in [
            "http://api.ainestracloud.com",
            "https://127.0.0.1",
            "https://localhost",
            "https://10.0.0.5",
            "file:///etc/passwd",
        ]:
            with self.assertRaises(ValueError):
                normalize_base_url(bad)

    def test_task_id_and_optional_https_validation(self) -> None:
        self.assertEqual(validate_task_id("vid_123-abc.1"), "vid_123-abc.1")
        for bad in ["", "../etc/passwd", "a/b", "id?x=1", "id#frag", "a..b"]:
            with self.assertRaises(ValueError):
                validate_task_id(bad)
        self.assertIsNone(validate_optional_https_url(""))
        self.assertEqual(validate_optional_https_url("https://cdn.example.com/a.png"), "https://cdn.example.com/a.png")
        with self.assertRaises(ValueError):
            validate_optional_https_url("http://insecure.example.com/a.png")

    def test_clamp_wait_seconds_bounds(self) -> None:
        self.assertEqual(clamp_wait_seconds(None, 120), 120)
        self.assertEqual(clamp_wait_seconds(1), 5)
        self.assertEqual(clamp_wait_seconds(9999), 180)
        self.assertEqual(clamp_wait_seconds("45"), 45)

    def test_validate_credentials_uses_zero_cost_models_endpoint(self) -> None:
        sess = FakeSession([FakeResponse(200, {"data": [{"id": "deepseek-v4-pro"}]})])
        client = AinestraMultimodalClient("sk-test-unit", session=sess)
        res = client.validate_credentials()
        self.assertEqual(len(res["data"]), 1)
        self.assertEqual(sess.calls[0]["method"], "GET")
        self.assertEqual(sess.calls[0]["url"], "https://api.ainestracloud.com/v1/models")
        self.assertEqual(sess.calls[0]["headers"]["Authorization"], "Bearer sk-test-unit")

    def test_idempotency_key_and_http_error_handling(self) -> None:
        sess = FakeSession(
            [
                FakeResponse(202, {"id": "vid_001", "status": "queued"}),
                FakeResponse(429, {"error": "rate_limited"}),
            ]
        )
        client = AinestraMultimodalClient("sk-test-unit", session=sess)
        res = client.request("POST", "/v1/videos", payload={"model": "seedance-2.0-mini-720p"}, idempotency_prefix="dify-vid")
        self.assertEqual(extract_task_id(res), "vid_001")
        self.assertTrue(sess.calls[0]["headers"]["Idempotency-Key"].startswith("dify-vid-"))

        with self.assertRaises(AinestraApiError) as ctx:
            client.request("POST", "/v1/videos", payload={})
        self.assertEqual(ctx.exception.status_code, 429)

    def test_poll_task_exponential_backoff_and_media_extraction(self) -> None:
        now = [0.0]
        sleeps: list[float] = []

        def fake_sleep(sec: float) -> None:
            sleeps.append(sec)
            now[0] += sec

        sess = FakeSession(
            [
                FakeResponse(200, {"id": "vid_9", "status": "queued"}),
                FakeResponse(200, {"id": "vid_9", "status": "processing"}),
                FakeResponse(
                    200,
                    {
                        "id": "vid_9",
                        "status": "completed",
                        "video_url": "https://cdn.ainestracloud.com/vid_9.mp4",
                    },
                ),
            ]
        )
        client = AinestraMultimodalClient("sk-test-unit", session=sess, sleep_fn=fake_sleep, monotonic_fn=lambda: now[0])
        final = client.poll_task("video", "vid_9", max_wait_seconds=60)
        self.assertEqual(extract_status(final), "completed")
        self.assertEqual(extract_media_urls(final), ["https://cdn.ainestracloud.com/vid_9.mp4"])
        self.assertEqual(sleeps, [4.0, 6.0])
        self.assertEqual(sess.calls[0]["url"], "https://api.ainestracloud.com/v1/videos/vid_9")


if __name__ == "__main__":
    unittest.main()
