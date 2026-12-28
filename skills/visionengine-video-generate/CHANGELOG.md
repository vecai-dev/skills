# Changelog

## 0.1.0

- 首个版本：零依赖 Python CLI（`scripts/ve_video_generate.py`），通过 `ve-backend` `/api/v1/video-generate` 提供：
  - `doctor` / `capabilities` / `estimate`：环境自检、价目与限制、预测试算；
  - `submit` / `query` / `wait` / `download`：五种任务（文生、首尾帧、多参考、编辑、延长）的异步提交、轮询与下载；
  - 本地素材经 `/save` 上传（`FILE_MODE=remote`）或映射 `/shared`（`FILE_MODE=local`）；
  - 预扣按上限（`duration=-1` 45 秒、带参考视频 45 秒输入），成功多退少补、失败自动退款。
- 文档：`SKILL.md`、`references/modes.md`、`references/media-specs.md`、`references/pricing.md`。
