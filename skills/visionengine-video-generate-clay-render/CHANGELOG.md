# Changelog

## 0.1.1

- 同步 `scripts/ve_video_generate.py` 及其 MCP 依赖模块（新增 `img2video` / `text2video` / `style-transfer` 子命令）。

## 0.1.0

- 首个版本：白模预演工作流。
- 默认路径：全能视频生成 自生成白模视频（低分辨率、显式时长控制预扣）。
- 精确路径：配合 `visionengine-blender` 搭简模、渲染关键帧或走位帧条后交 全能视频生成 生成预演。
- 自带 `scripts/ve_video_generate.py`；文档：`SKILL.md`、`references/clay-prompts.md`。
