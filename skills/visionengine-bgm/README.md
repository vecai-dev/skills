# visionengine-bgm

**给视频手搓 BGM 的 Skill。** 丢一段视频进去，说一句曲风，AI 看懂画面，用真实乐器采样现写一首原创配乐，直接交给你一条合成好的成片。

实拍、Vlog、运动混剪、游戏画面、口播、产品发布片、代码生成的动效，都能配。

## 它解决什么

- **AI 味**：大模型直接写音乐，每个声音都是代码算出来的，电子味重、没有灵魂。这个 Skill 给它配了一整支乐队：13 套开源音色库（约 4.5 GB），60 多种乐器，一万多个真人演奏的采样（施坦威钢琴、整编制弦乐、铜管、木管、定音鼓、吉他、贝斯、真鼓）。
- **曲风**：内置 10 种曲风配方（Lo-fi、Bossa Nova、民谣、新古典、摇滚、Funk、合成器浪潮、芯片音乐、史诗管弦、暗黑氛围），外加一份口播底乐。每种写清了配器、速度、和弦、鼓、混音，以及适合和不适合的画面。不知道配什么，它会先看画面给你推荐。
- **抢戏**：口播视频里，有人说话时音乐自动压低约 10 dB，乐器留在中央 C 以下，不跟人声抢。`voice_segments.py` 会先找出说话区间。
- **卡点**：先量出画面里每个情绪点、剪辑点的时间，再算出让它们落在重拍上的速度；写完逐个检查，误差超过 50 ms 就返工。
- **竖屏/横屏**：`mux.py` / `cut.py` 默认保持源视频比例，9:16 不会被拉成 16:9。

## 怎么用

### 云端（VECONLINE / VECSKILL 内置技能）

平台侧由管理员预置运行时，不需要安装。进入会话后先自检：

```bash
python <skill>/scripts/doctor.py
```

通过后直接说：

```
用 visionengine-bgm 给这段视频配一段 Lo-fi 风格的 BGM
```

它会先推荐曲风、出一张配乐表等你确认，再写谱、渲染、合成，最后交给你成片。

### 本地（Claude Code / 自己的电脑）

1. 按 [`references/setup.md`](references/setup.md) 安装 music-skill 和音色库（约 4.5 GB，只装一次）。
2. 把整个文件夹放进你的 Skill 目录（比如 Claude Code 的 `~/.claude/skills/`）。
3. 先跑 `python <skill>/scripts/doctor.py`，再调用。

### 运行时怎么找

`scripts/_env.py` / `scripts/_bootstrap.py` 会自动按顺序找：

- venv：`VE_BGM_PYTHON` → `/opt/ve-bgm/venv` → `/vec/tools/ve-bgm/venvs/*` → `~/.music-skill/.venv`
- 引擎：`MUSIC_SKILL_SCRIPTS` → `<skill>/engine/...` → `/vec/tools/ve-bgm/...` → `~/.music-skill/music-skill/...`
- 配置：`MUSIC_SKILL_CONFIG` / `VE_BGM_CONFIG` → `/vec/tools/ve-bgm/configs/<APP_VERSION>.json` → `configs/current.json` → `~/.music-skill/local-config.studio.json`

所以云端和本地可以用同一套命令；管理员侧的 NAS 约定见 [`references/cloud-runtime.md`](references/cloud-runtime.md)。

## 时长与资源

BGM 渲染是 CPU/内存密集型。`doctor.py` 会打印当前环境的 `Budget`，`pipeline.py render` 会按同一个预算拒绝超长素材和同容器并发。实测（9 声部大编制、`--jobs 1`、2 vCPU）：

| 目标时长 | 峰值内存 | 墙钟 | 磁盘（含缓存） | 4GB 云端 |
|---|---:|---:|---:|---|
| 30s | 0.75 GiB | 87s | 0.7 GB | 可跑 |
| 3min | 1.91 GiB | 281s | 3.2 GB | 可跑，推荐舒适值 |
| 5min | 2.42 GiB | 433s | 5.1 GB | 单会话上限 |
| 10min | 4.00 GiB | 894s | 10.0 GB | 不可用，需 8GB+ |

- 当前 `ve-veconline-ai` 是 4GB / 2vCPU：正式上限 **单次 5min**，推荐 **3min**；10min 会 OOM，需要 8GB+ 或专用渲染函数。
- 同一容器一次只跑一个 render，`--jobs 1`；第二个会被 `/tmp/ve-bgm-render.lock` 拦下。
- 超过上限：先剪短、分段制作，或让管理员提高内存；`pipeline.py` 不会自动拆分。
- 磁盘约 1.1 GB/分钟（含 `r1/` 和 cache），10min 约 10GB；交付后可清理缓存。
- 本地：4GB 内存按 5min、8GB 内存按 10min；`doctor.py` 会按本机内存自动算。

## 目录

- `SKILL.md`：主流程和硬规则
- `genres/`：11 份曲风配方
- `examples/`：每种曲风一份验证过的完整谱子
- `scripts/`：自检、资源/时长预算、看素材、找速度、剪镜头、写谱辅助、审阅渲染、对拍和爆音检查、口播区间、口播压低、合成
- `references/`：安装说明、云端运行时、写谱速查
- `CREDITS.md`：引擎和每个音色库的出处与授权

## 版本

- Skill：0.2.1
- 引擎：music-skill 0.12.1（commit 40e35e8，MIT）

## 版权

- 本仓库代码与文档：MIT License。
- 渲染引擎 [music-skill](https://github.com/owoevan-dev/music-skill)：MIT License，本仓库只调用，不包含它的代码。
- 音色库：CC0 或同等授权，详见 [`CREDITS.md`](CREDITS.md)。
- 用它生成的音乐是你自己的原创作品，可以商用。
