# Ainestra Cloud 多模态工具集 — Dify 工作流插件

面向 **[Ainestra Cloud](https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal)**（`https://api.ainestracloud.com`）的官方规范 Dify 多模态工作流插件，在 Dify Workflow / Agent 中使用单个 API Key 统一编排**视频、高分辨率生图、音乐与 3D 网格生成**。

- **Dify 官方插件市场（已上架）**：https://marketplace.dify.ai/plugins/athrunchen/ainestra_multimodal （[PR #4518 已合入](https://github.com/langgenius/dify-plugins/pull/4518)）
- **开源仓库**：https://github.com/AthrunChen/dify-plugin-ainestra-multimodal
- **配套 LLM 模型供应商插件（已上架 Dify 官方市场 `v1.2.0`）**：https://marketplace.dify.ai/plugins/athrunchen/ainestra （[PR #4512](https://github.com/langgenius/dify-plugins/pull/4512) / [#4521](https://github.com/langgenius/dify-plugins/pull/4521)）
- **官网与获取 API Key**：https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal&utm_content=readme-zh
- **中文开发文档**：https://docs.ainestracloud.com/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal&utm_content=docs-zh

## 内置 6 个多模态工作流节点

1. **`estimate_video_cost`**：视频渲染前零费用报价与参数校验（`POST /v1/videos/estimate`）。
2. **`generate_video`**：异步视频生成（Seedance 2.0、Veo 3.1、Kling v3 Pro、Wan、MiniMax H3），自动附带 `Idempotency-Key` 防重扣，并支持可选有界轮询。
3. **`generate_image`**：同步或异步 1K–8K 生图（GPT Image 2.6 Sunburst/Flare、Seedream 5.5、Grok Imagine 2.0），同时输出结构化 JSON 与 Dify 图片消息。
4. **`generate_music`**：Suno v6 / v6-wild、FlowMusic v1 与 MiniMax Music 2.6 全曲及纯音乐生成（`POST /v1/music/generations`），自动幂等保护并支持可选轮询。
5. **`generate_3d`**：Tripo H v3.1、Tripo P2、HiTem3D v2、Trellis 文生 3D / 图生 3D（GLB）网格生成。
6. **`get_task_status`**：覆盖 `video`、`image`、`music`、`3d` 的统一可恢复任务状态查询节点，便于构建长周期工作流循环。

## 安全与可靠性保障

- **零成本凭据校验**：保存凭据仅调用免计费 `GET /v1/models`，绝不消耗生成余额。
- **HTTPS 与任务 ID 严格校验**：仅允许 HTTPS 端点并对 `task_id` 做字符集校验，防止路径穿越。
- **有界指数退避轮询**：可选 `wait=true` 严格限制最大等待时长（上限 180 秒），避免工作流超时卡死。

## 一键导入即跑：双插件联合多模态 Dify 工作流模板（DSL）

同时安装 Dify 官方市场双插件（[`athrunchen/ainestra`](https://marketplace.dify.ai/plugins/athrunchen/ainestra) + [`athrunchen/ainestra_multimodal`](https://marketplace.dify.ai/plugins/athrunchen/ainestra_multimodal)）后，在 **Dify 工作室 → 导入 DSL 文件** 中导入下方任意模板并填入 [Ainestra Cloud API Key](https://ainestracloud.com/zh-hans/?utm_source=github&utm_medium=oss&utm_campaign=dify-plugin-ainestra-multimodal&utm_content=dsl-templates-zh) 即可整条链路一键跑通：

- **[AI 短剧一键出图 + 先估价出视频 + 同步配乐流水线](../workflows/short-drama-multimodal-production.yml)**：`claude-sonnet-5-6` 导演分镜 → 同步生成 `gpt-image-2.6-sunburst` 竖屏关键帧 + `estimate_video_cost` 零费报价 → `kling-v3-pro` / `seedance-2.0-mini-720p` 1080p 视频 + `suno-v6` 配乐。
- **[电商新品 2K 海报 + 3D GLB 模型 + 旋转宣传视频工厂](../workflows/ecommerce-3d-promo-video-studio.yml)**：`gpt-6.3-astra` 视觉脚本 → 并行生成 `gpt-image-2.6-flare` 2K 棚拍海报、`tripo-h-v3.1` 3D 网格与 `Veo-3.1-lite-1080P` 宣传视频。

## 开源协议

Apache-2.0
