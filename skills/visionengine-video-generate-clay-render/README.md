# visionengine-video-generate-clay-render

全能视频生成 白模预演技能：先确定空间布局、人物走位、动作节拍和机位，产出低清白模预演视频；确认后再把预演视频作为参考生成正式成片。

- **默认路径 · 全能视频生成 自生成**：写白模风格提示词，用低分辨率、显式时长直接产出预演，自包含、便宜。
- **精确路径 · 云 Blender**：环境已安装 `visionengine-blender` 时，用云端 Blender 搭简模并渲染关键帧构图，再交 全能视频生成 补全连续预演；不要求本机装 Blender。
- **自带 CLI**：随包带一份 `scripts/ve_video_generate.py`（与 `visionengine-video-generate` 相同），单独安装即可调用模型。

## 安装

```bash
npx skills add vecai-dev/skills --skill visionengine-video-generate-clay-render --agent claude-code --copy -y
# 或手动复制
cp -r skills/visionengine-video-generate-clay-render ~/.claude/skills/visionengine-video-generate-clay-render
```

## 配置

与 `visionengine-video-generate` 相同：

```bash
export VEC_AI_API_KEY=<在 https://www.visionengine-tech.com/keys 获取的密钥>
```

本地素材上传需要 `VE_WORKSPACE_ID`（平台云端自动注入）；下载目录 `VEC_AI_VIDEO_GENERATE_OUTPUT_DIR` 默认 `ve-output`。

## 用法示例

- 帮我把“红人偶从门口走到桌边，蓝人偶坐在桌子另一侧，门边侧向跟拍”做成 8 秒白模预演
- 用这个白模预演 `@视频1` 和角色图生成正式成片，走位和机位保持一致
- 这段分镜怕抽卡，先用白模跑一版看看构图

流程与规则见 `SKILL.md`，提示词配方见 `references/clay-prompts.md`。

## 相关技能

- `visionengine-video-generate`：模型调用与计费规则
- `visionengine-video-generate-pe`：提示词优化
- `visionengine-blender`：精确路径使用的云端 Blender 服务
