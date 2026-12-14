# Changelog

## 0.1.0

- 首个版本：零依赖 Python CLI（`scripts/ve_blender.py`），通过 VisionEngine Blender 3D HTTP API 提供：
  - `env` / `doctor` / `capabilities` / `estimate`：环境自检、服务连通性、价格与限额、积分估算；
  - `session ensure/info/reset/close`：有状态云端 Blender 会话生命周期（自动 `ve_studio_sid` 亲和头、本地 `.ve-blender/session.json` 状态）；
  - `exec` / `scene` / `look`（camera / angles / frames 低采样 Cycles 预览，PNG 落盘）/ `checkpoint` / `restore` / `save [--download]`；
  - `render` / `render-status` / `render-cancel` / `render-download`：1080p / 4K 静帧、多机位与动画帧的 GPU Cycles 最终渲染；
  - 按 `standalone` / `veconline` / `skills` 区分工作目录与产物目录；
  - 结构化错误信封（`error_code` / `message` / `retryable`）与 402/409/410/504 恢复指引。
- 文档：`SKILL.md`、`README.md`、`references/`（workflow、bpy-cookbook、camera-lighting、look-qa、troubleshooting、pricing-limits）。
- 模板与示例：`templates/` 三个起步模板、`examples/lakeside-castle/` 完整分步示例。
