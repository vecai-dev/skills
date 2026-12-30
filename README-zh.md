# VEC AI Skills

[![English](https://img.shields.io/badge/English-Click-yellow)](README.md)
[![中文文档](https://img.shields.io/badge/中文文档-点击查看-orange)](README-zh.md)

VEC AI 的 Agent Skills 集合：把平台的媒体 AI 能力打包成 Claude Code / 任意 agent 可直接调用的技能。

![icon](skills/visionengine/icon.png)

## 安装

```bash
# 方式一：一键安装（skills CLI）
npx skills add vecai-dev/skills
npx skills add vecai-dev/skills --skill visionengine --agent claude-code --copy -y  # 非交互

# 方式二：手动复制到技能目录
cp -r skills/visionengine ~/.claude/skills/visionengine          # 用户级
cp -r skills/visionengine <项目根>/.claude/skills/visionengine   # 项目级

# 方式三：作为插件安装（支持整包安装或按分组安装）
# Claude Code
/plugin marketplace add vecai-dev/skills
/plugin install vecai@vecai                 # 全部 8 个技能
/plugin install vecai-media@vecai           # 分组：visionengine、visionengine-bgm、visionengine-blender
/plugin install vecai-video-generate@vecai        # 分组：visionengine-video-generate、-pe、-clay-render
/plugin install vecai-system@vecai          # 分组：visionengine-system、visionengine-pricing
# 或一步安装（Claude Code 2.1.275+）
/plugin install vecai --marketplace vecai-dev/skills

# Codex CLI（v0.117+）
codex plugin marketplace add vecai-dev/skills
codex plugin add vecai@vecai                # 全部 8 个技能
codex plugin add vecai-media@vecai          # 分组插件，同样支持 vecai-video-generate / vecai-system
```

分组插件：`vecai-media`（visionengine、visionengine-bgm、visionengine-blender）、`vecai-video-generate`（visionengine-video-generate、visionengine-video-generate-pe、visionengine-video-generate-clay-render）、`vecai-system`（visionengine-system、visionengine-pricing）；`vecai` 是包含全部 8 个技能的总包。

交互式安装会询问装到哪些 agent、装哪些技能；加 `-y` 跳过询问，加 `--copy` 以复制代替符号链接
（Windows 上符号链接需要开发者模式或管理员权限，推荐用 `--copy`）。

## 配置

所有技能共用一个密钥（服务地址有内置默认值，无需配置）：

```bash
export VEC_AI_API_KEY=<在 https://www.visionengine-tech.com/keys 获取的密钥>
```

## 可用技能

### /visionengine

零依赖 Python CLI（仅标准库），覆盖图片生成/编辑/识别/反推、图片/视频 AI 抠像、图片转可编辑 SVG（矢量化）、语音合成与音色克隆、字幕生成与打轴、视频理解、数字人对口型、公共资源库检索与下载（字体/图片/视频/3D 模型/音效/背景音乐/Remotion 模板）、Remotion 工作区文件管理与远端渲染、LLM 文案生成。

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

### /visionengine-blender

在云端用无头 Blender 做 3D 建模与渲染：零依赖 Python CLI（仅标准库，无需本机安装 Blender 或 Node.js）。它维持一个有状态的云端 Blender 会话，可以分步执行 `bpy` 代码、用 `look` 渲染低清 Cycles 预览图看图迭代、`checkpoint`/`restore` 回滚、`save` 导出 `.blend`，并按需提交 1080p/4K 的 Cycles GPU 最终渲染（静帧、最多 4 机位或动画帧）。计费透明：会话按实际时长多退少补，渲染按交付单元结算，失败/取消自动退回；`ve_studio_sid` 会话亲和键由服务端按用户派生（与工作区无关）。

示例提示词：

- 在云端 Blender 里搭一个湖边城堡 3D 场景，先给我看预览图
- 用 Blender 做一张 3D 产品静物图：磨砂玻璃香水瓶放在圆形展台上，柔光棚拍风
- 把这个低多边形小房子的屋顶改成红色，再加一盏暖色夕阳灯
- 帮我写一段 bpy 脚本生成一套程序化城市街区，保存成 .blend 文件
- 渲染这个场景的四个机位 4K 静帧，大概需要多少积分？

详见 [skills/visionengine-blender/SKILL.md](skills/visionengine-blender/SKILL.md)。

### /visionengine-video-generate

视频生成统一入口：全能视频生成（主力版 / 专业版 / 专业优速版）通过零依赖 Python CLI 支持文生、首尾帧、多参考（最多 50 图 / 10 视频 / 10 音频）、视频编辑与延长，单次最长 45 秒；同时通过平台 MCP 提供普通视频生成 `img2video`（图生视频）、`text2video`（文生视频）、`style-transfer`（视频风格重绘）。支持 `doctor`、`capabilities`、`estimate` 试算、`submit`、`query`/`wait` 与下载；全能视频生成预扣按上限冻结（`duration=-1` 按 45 秒、带参考视频再按 45 秒输入），成功后按实际用量多退少补，失败自动退款。与同仓库的 `visionengine-video-generate-pe`（提示词优化）和 `visionengine-video-generate-clay-render`（白模预演）配合使用。

示例提示词：

- 用全能视频生成生成一段 10 秒雨夜屋顶橘猫奔跑的视频，768P，先告诉我大概多少积分
- 参考这三张图和一段运镜视频，做一个 15 秒的短片，镜头 2 的运镜照参考视频来
- 把这段视频的办公室背景换成海边玻璃房，人物和口播别动
- 把这段 6 秒的视频往后延长 5 秒

详见 [skills/visionengine-video-generate/SKILL.md](skills/visionengine-video-generate/SKILL.md)。

### /visionengine-video-generate-pe

纯指令的 全能视频生成 提示词优化技能（不联网、无脚本）：把创意、分镜草稿或已有提示词改写成结构化提示词，绑定 `@图1`/`@视频1`/`@音频1` 参考素材，覆盖文生、首尾帧、多参考、白模、音频驱动、编辑与延长。

示例提示词：

- 帮我优化这段 全能视频生成 提示词：一只猫在雨夜屋顶奔跑
- 把这个 3 镜分镜写成 全能视频生成 能直接用的提示词，15 秒，9:16
- 女主参考 @图1，场景参考 @图2，镜头 2 的运镜照 @视频1 来写

详见 [skills/visionengine-video-generate-pe/SKILL.md](skills/visionengine-video-generate-pe/SKILL.md)。

### /visionengine-video-generate-clay-render

白模预演工作流：先把创意拆成空间布局、走位、动作节拍和机位，用低分辨率显式时长生成白模预演；确认后再把预演视频作为参考生成正式成片。默认用 全能视频生成 自生成白模；环境装有 `visionengine-blender` 时可用云端 Blender 搭简模渲染关键帧做精确走位。自带 全能视频生成 CLI。

示例提示词：

- 先帮我用白模预演一个 8 秒镜头：红色人偶从门口走到桌边，蓝色人偶坐在桌子另一侧
- 这个白模预演确认了，用 @视频1 的走位配角色图生成正式成片
- 这段分镜怕抽卡，先出一版白模看看构图和机位

详见 [skills/visionengine-video-generate-clay-render/SKILL.md](skills/visionengine-video-generate-clay-render/SKILL.md)。

### /visionengine-system

与 VisionEngine 平台系统功能交互。当前支持把一个本地技能包（文件夹、`.zip` 或 `.skill`）上传到 VEC AI Skills 的「我的技能」，创建为未发布的私有包，只需要 `VEC_AI_API_KEY`。同名包可用 `--replace` 原位覆盖更新，保留包 ID、价格、可见性与发布状态。缺少三轴分类时由平台自动补全（会消耗分类积分）。不负责发布或运行技能包。

示例提示词：

- 把 ./my-skill 上传到我的技能
- 把这个 .skill 技能包导入到 VEC AI Skills，先别发布
- 帮我把这个技能文件夹传到我的技能里
- 重新上传 ./my-skill 并用 --replace 覆盖更新我的技能里的同名包

详见 [skills/visionengine-system/SKILL.md](skills/visionengine-system/SKILL.md)。

### /visionengine-pricing

查询平台公开价目表：按量计费服务的细分单价（含智能体输入 / 输出 / 缓存命中 / 缓存写入分项参考价与高峰时段），以及月付 / 年付套餐与积分包价格。零依赖 Python CLI，数据来自公开只读 RPC，不需要 API Key。

示例提示词：

- Opus 5.6 怎么计费？输入输出分别是多少
- 生成一张图片 / 一段 10 秒 768P 视频大概要多少积分
- 现在的套餐和积分包都是什么价格
- 把平台所有视频生成服务的单价列出来

详见 [skills/visionengine-pricing/SKILL.md](skills/visionengine-pricing/SKILL.md)。

## 目录结构

```
skills/                       # 仓库根（GitHub: vecai-dev/skills）
├── README.md                 # 英文文档
├── README-zh.md              # 本文件
├── LICENSE                   # MIT
├── .claude-plugin/
│   └── marketplace.json      # 插件市场清单（Claude Code / Codex 共用，含 vecai 总包与 3 个分组插件）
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
└── skills/visionengine-blender/  # 云端 Blender 3D 建模与渲染技能
    ├── SKILL.md              # 触发说明、硬规则、工作流、错误速查
    ├── README.md             # 安装、配置、命令、示例提示词
    ├── CHANGELOG.md          # 更新记录
    ├── icon.png              # 图标
    ├── scripts/              # ve_blender.py（入口）+ 客户端/上下文/命令模块
    ├── references/           # 工作流、bpy 速查、相机灯光、预览自检、排错、计费限额
    ├── templates/            # 可直接 exec 的起步模板（产品棚拍/建筑/地形）
    └── examples/             # 验证过的湖边城堡分步示例（脚本、run.py、预览图与成图）
├── skills/visionengine-video-generate/            # 全能视频生成 全能参考视频 CLI 技能
│   ├── SKILL.md / README.md / CHANGELOG.md
│   ├── scripts/ve_video_generate.py               # 零依赖 CLI（doctor/estimate/submit/query/wait…）
│   └── references/                          # 模式、素材规格、计费与预扣
├── skills/visionengine-video-generate-pe/         # 纯指令提示词优化技能
│   ├── SKILL.md / README.md / CHANGELOG.md
│   └── references/                          # 镜头语言、声音记号、示例
└── skills/visionengine-video-generate-clay-render/ # 白模预演工作流（自带 CLI 副本）
    ├── SKILL.md / README.md / CHANGELOG.md
    ├── scripts/ve_video_generate.py
    └── references/clay-prompts.md
├── skills/visionengine-system/              # 平台系统操作（上传技能包到「我的技能」）
│   ├── SKILL.md / CHANGELOG.md
│   ├── scripts/ve_system.py                 # 零依赖 CLI（只用 VEC_AI_API_KEY）
│   └── references/skill-upload.md           # 打包规则、分类写法与错误码
└── skills/visionengine-pricing/             # 平台价目表查询（按量单价 / 套餐 / 积分包）
    ├── SKILL.md / README.md / CHANGELOG.md
    └── scripts/ve_pricing.py                # 零依赖 CLI（公开只读 RPC，无需 API Key）
```

## 许可

[MIT](LICENSE)
