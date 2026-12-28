# visionengine-video-generate-pe

全能视频生成 提示词优化技能（Prompt Engineering）：把一句创意、分镜草稿或已有提示词，改写成可直接交给 全能视频生成 的结构化视频提示词。

- **纯指令技能**：不联网、无脚本、无需 API Key 或服务配置。
- **素材编号对齐调用接口**：`@图1`、`@视频1`、`@音频1` 按同类型素材传入顺序编号，不新增、不重排。
- **覆盖全部任务类型**：文生、首尾帧、多参考、白模参考、音频驱动、视频编辑、延长/补齐。
- **只输出提示词正文**，需要时再附简短改动说明。

## 安装

```bash
npx skills add vecai-dev/skills --skill visionengine-video-generate-pe --agent claude-code --copy -y
# 或手动复制
cp -r skills/visionengine-video-generate-pe ~/.claude/skills/visionengine-video-generate-pe
```

## 用法

在支持 Skill 的 AI 工具里触发 `visionengine-video-generate-pe`，直接给创意或草稿：

- 写一个 10 秒的雨夜屋顶橘猫奔跑提示词
- 把这段分镜改写成 3 个镜头的 全能视频生成 提示词
- 女主外貌参考 @图1，场景参考 @图2，镜头 2 运镜参考 @视频1 第 2 到 4 秒，优化一下
- 把这段视频的办公室背景换成海边玻璃房，人物和口播别动

产出提示词后，交给 `visionengine-video-generate` 技能（或 `video-generate` MCP）调用模型。参数与素材合法组合见 `visionengine-video-generate/references/modes.md`。

## 文档

- `SKILL.md`：完整流程与交付检查
- `references/camera-language.md`：景别、运镜、光影、表演
- `references/sound-notation.md`：台词、音效、音乐记号
- `references/examples.md`：六类任务示例
