# Changelog

## 0.2.0

- 迁入原 `visionengine` 主技能的普通视频生成能力：`img2video`、`text2video`、`style-transfer`（含 `submit` / `query --wait`）。
- 保持原有调用方式：通过 `@visionengine/img2video`、`@visionengine/text2video`、`@visionengine/video-style-transfer` MCP 包（stdio JSON-RPC）调用，支持 `VEC_AI_OUTPUT_DIR` / `VEC_AI_FILE_MODE` / `VE_WORKSPACE_ID` 等上下文契约。
- 新增 `references/standard-video.md`，文档与描述覆盖全能视频生成 + 普通视频生成。

## 0.1.0

- 首个版本：零依赖 Python CLI（`scripts/ve_video_generate.py`），通过 `ve-backend` `/api/v1/video-generate` 提供：
  - `doctor` / `capabilities` / `estimate`：环境自检、价目与限制、预测试算；
  - `submit` / `query` / `wait` / `download`：五种任务（文生、首尾帧、多参考、编辑、延长）的异步提交、轮询与下载；
  - 本地素材经 `/save` 上传（`FILE_MODE=remote`）或映射 `/shared`（`FILE_MODE=local`）；
  - 预扣按上限（`duration=-1` 45 秒、带参考视频 45 秒输入），成功多退少补、失败自动退款。
- 文档：`SKILL.md`、`references/modes.md`、`references/media-specs.md`、`references/pricing.md`。
