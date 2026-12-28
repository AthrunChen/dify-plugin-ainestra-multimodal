# Ainestra Cloud Multimodal — Workflow Tool Plugin for Dify

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](./LICENSE)
[![Dify Official Marketplace](https://img.shields.io/badge/Dify_Marketplace-Live-0066FF)](https://marketplace.dify.ai/plugins/athrunchen/ainestra_multimodal)

Official-schema Dify **Workflow & Agent Tool Plugin** for **[Ainestra Cloud](https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal)** (`https://api.ainestracloud.com`), bringing unified **Video, 1K-8K Image, Music, and 3D Mesh** generation to Dify Workflows on a single API key.

- **Official Dify Marketplace (Live)**: https://marketplace.dify.ai/plugins/athrunchen/ainestra_multimodal ([PR #4518 merged](https://github.com/langgenius/dify-plugins/pull/4518))
- **Source Repository**: https://github.com/AthrunChen/dify-plugin-ainestra-multimodal
- **Companion LLM Model Provider (Live on Dify Marketplace, `v1.2.0`)**: https://marketplace.dify.ai/plugins/athrunchen/ainestra ([PR #4512](https://github.com/langgenius/dify-plugins/pull/4512) / [#4521](https://github.com/langgenius/dify-plugins/pull/4521))
- **Official Website & Get API Key**: https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal&utm_content=readme-en
- **Documentation Hub**: https://docs.ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal&utm_content=docs-en
- **Chinese Documentation**: [readme/README_zh_Hans.md](readme/README_zh_Hans.md)

## Included Tools (6 Composable Multimodal Nodes)

1. **`estimate_video_cost`**: Zero-cost pre-flight cost quote & parameter validation via `POST /v1/videos/estimate` before launching a render.
2. **`generate_video`**: Async video generation (`POST /v1/videos`) for Seedance 2.0, Veo 3.1, Kling v3 Pro, Wan, and MiniMax H3 (`minimax-h3-O`) with automatic `Idempotency-Key` protection and optional bounded polling.
3. **`generate_image`**: Sync (`POST /v1/images/generations`) or async (`POST /v1/images/generations/async`) 1K-8K image generation for GPT Image 2.6 (`gpt-image-2.6-sunburst` / `gpt-image-2.6-flare`), Seedream 5.5, and Grok Imagine 2.0, returning both structured JSON and Dify image messages.
4. **`generate_music`**: Full-song vocal or instrumental generation (`POST /v1/music/generations`) for Suno v6 (`suno-v6` / `suno-v6-wild`), FlowMusic v1 (`flowmusic-v1`), and MiniMax Music 2.6 (`minimax-music-2.6`) with automatic `Idempotency-Key` and optional polling.
5. **`generate_3d`**: Text-to-3D and Image-to-3D GLB mesh generation (`POST /v1/3d/generations`) for Tripo H v3.1, Tripo P2, HiTem3D v2, and Trellis.
6. **`get_task_status`**: Universal resumable status poller across `video`, `image`, `music`, and `3d` tasks for long-running Dify workflow loops.

## Safety & Reliability Highlights

- **Zero-cost credential validation**: Saving credentials calls `GET /v1/models` and never spends generation credits.
- **Strict HTTPS & task ID validation**: Enforces HTTPS endpoints and safe alphanumeric task IDs to prevent path traversal.
- **Automatic `Idempotency-Key` headers**: Mutating generation tools inject per-request idempotency keys to guard against accidental duplicate generation jobs.
- **Bounded backoff polling**: Optional `wait=true` polling caps wait time (`<= 180s`) with exponential backoff (`4s -> 15s`) so Dify workers never hang indefinitely.

## Setup & Configuration

1. Install **Ainestra Cloud Multimodal** from Dify Marketplace (or upload the `.difypkg` release artifact).
2. Open **Tools -> Ainestra Cloud Multimodal -> Authorize**.
3. Paste your **Ainestra Cloud API Key** (validated via `GET https://api.ainestracloud.com/v1/models` without generating media).
4. Add any of the 6 tools (`estimate_video_cost`, `generate_video`, `generate_image`, `generate_music`, `generate_3d`, `get_task_status`) to your Dify Workflow, Chatflow, or Agent.

## 1-Click Importable Dual-Plugin Dify Workflows (`workflows/` · High-Throughput Production DSL)

Install both Official Dify Marketplace plugins ([`athrunchen/ainestra`](https://marketplace.dify.ai/plugins/athrunchen/ainestra) + [`athrunchen/ainestra_multimodal`](https://marketplace.dify.ai/plugins/athrunchen/ainestra_multimodal)), import either DSL file via **Dify Studio -> Import DSL File**, enter your [Ainestra Cloud API Key](https://ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal&utm_content=dsl-templates), and run end-to-end multimodal pipelines immediately:

| Template DSL | End-to-End Pipeline | Frontier Models & Tools Chained |
| --- | --- | --- |
| [`workflows/short-drama-multimodal-production.yml`](./workflows/short-drama-multimodal-production.yml) | Short-Drama Keyframe + 1080p Video + Synced BGM Factory | `claude-sonnet-5-6` (`deepseek-v4-pro` failover) → `generate_image` (`gpt-image-2.6-sunburst`) + `estimate_video_cost` → `generate_video` (`kling-v3-pro` / `seedance-2.0-mini-720p` / `Veo-3.1-lite-1080P`) + `generate_music` (`suno-v6`) |
| [`workflows/ecommerce-3d-promo-video-studio.yml`](./workflows/ecommerce-3d-promo-video-studio.yml) | E-Commerce Studio Poster + 3D GLB + Turntable Promo Video | `gpt-6.3-astra` (`claude-sonnet-5-6` failover) → `generate_image` (`gpt-image-2.6-flare`) + `generate_3d` (`tripo-h-v3.1` / `tripo-p-p2` / `hitem3d-v2`) + `generate_video` (`Veo-3.1-lite-1080P`) |

## Development & Offline Testing

```bash
python3 -m unittest discover -s tests -v
```

## License

Apache-2.0 — see [LICENSE](LICENSE).
