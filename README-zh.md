# VisionEngine Skills

[![English](https://img.shields.io/badge/English-Click-yellow)](README.md)
[![中文文档](https://img.shields.io/badge/中文文档-点击查看-orange)](README-zh.md)

VisionEngine（视擎科技）的 Agent Skills 集合：把平台的媒体 AI 能力打包成 Claude Code / 任意 agent 可直接调用的技能。

![icon](skills/visionengine/icon.png)

## 安装

```bash
# 方式一：一键安装（skills CLI）
npx skills add vecai-dev/skills
npx skills add vecai-dev/skills --skill visionengine --agent claude-code --copy -y  # 非交互

# 方式二：手动复制到技能目录
cp -r skills/visionengine ~/.claude/skills/visionengine          # 用户级
cp -r skills/visionengine <项目根>/.claude/skills/visionengine   # 项目级
```

交互式安装会询问装到哪些 agent、装哪些技能；加 `-y` 跳过询问，加 `--copy` 以复制代替符号链接
（Windows 上符号链接需要开发者模式或管理员权限，推荐用 `--copy`）。

## 配置

所有技能共用一个密钥（服务地址有内置默认值，无需配置）：

```bash
export VEC_AI_API_KEY=<在 https://www.visionengine-tech.com/keys 获取的密钥>
```

## 可用技能

### /visionengine

零依赖 Python CLI（仅标准库），覆盖图片生成/编辑/识别/反推、图片/视频 AI 抠像、图片转可编辑 SVG（矢量化）、语音合成与音色克隆、字幕生成与打轴、图生视频/文生视频/风格重绘/视频理解、数字人对口型、公共资源库检索与下载（字体/图片/视频/3D 模型/音效/背景音乐/Remotion 模板）、Remotion 工作区文件管理与远端渲染、LLM 文案生成。

示例提示词：

- 生成一张 9:16 的竖版封面图，主题是赛博朋克城市夜景
- 把这张 logo 图片转成可编辑的 SVG
- 用这段说话视频克隆我的音色，再用这个音色念一段欢迎语
- 把 ./bgm.mp3 上传到我的 Remotion 工作区，然后渲染 MyVideo 成片
- 给这段视频生成中文字幕，并输出 .srt 文件
- 在资源库里找一个粗黑体字体，用到我的 Remotion 工程里
- 在资源库里找一个转场音效和一首卡点背景音乐，用在我的短视频里

详见 [skills/visionengine/SKILL.md](skills/visionengine/SKILL.md)。

### /visionengine-bgm

给视频手搓原创 BGM：看懂画面和剪辑点，先推荐曲风，再用真实乐器采样写谱，调用开源 music-skill 引擎（FluidSynth + 约 4.5 GB 的 CC0 / 自由授权音色库）渲染，最后合成成片。渲染完全在本地完成，不需要 API Key；第一次使用需按 [skills/visionengine-bgm/references/setup.md](skills/visionengine-bgm/references/setup.md) 做一次性安装。4GB 云端单次上限 5min（推荐 3min），10min 需要 8GB+。

示例提示词：

- 给这条 9:16 视频配一段 Lo-fi BGM，重音要落在每个剪辑点上
- 看看这段旅拍的情绪，推荐两三个曲风
- 口播时把音乐压低，不要抢人声
- 给这条产品发布片写一段史诗管弦短曲

详见 [skills/visionengine-bgm/SKILL.md](skills/visionengine-bgm/SKILL.md)。

## 目录结构

```
skills/                       # 仓库根（GitHub: vecai-dev/skills）
├── README.md                 # 英文文档
├── README-zh.md              # 本文件
├── LICENSE                   # MIT
├── skills/visionengine/      # 媒体 AI CLI 技能
│   ├── SKILL.md              # 触发说明、命令地图、核心工作流
│   ├── README.md             # 技能级说明（安装、配置、能力一览）
│   ├── CHANGELOG.md          # 更新记录
│   ├── icon.png              # 图标
│   ├── scripts/              # ve.py（入口）+ _ve_client.py / _ve_commands.py
│   ├── references/           # 按域拆分的详细文档
│   └── assets/               # 随包分发的离线音色目录
└── skills/visionengine-bgm/  # 画面配乐技能
    ├── SKILL.md              # 主流程和硬规则
    ├── README.md             # 安装、运行时、示例
    ├── CREDITS.md            # 引擎与音色库授权
    ├── genres/               # 11 份曲风配方
    ├── examples/             # 每种曲风一份验证过的 compose.py
    ├── scripts/              # 自检、分析、渲染、合成、口播工具
    └── references/           # 安装、云端运行时、写谱速查
```

## 许可

[MIT](LICENSE)
