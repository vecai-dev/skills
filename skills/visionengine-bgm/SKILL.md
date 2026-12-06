---
name: visionengine-bgm
description: 看画面配 BGM：给一段视频（实拍、动效、口播、代码生成画面都行），看懂剪辑点和情绪，建议曲风，用真实乐器采样写出对点的原创配乐并合成成片。用户说"给这段视频配 BGM / 配乐 / 配个 Lo-fi / 按画面写段音乐"时使用。
license: "MIT"
compatibility: "Python 3.10+；numpy/Pillow/scipy/soundfile；FluidSynth 2.x；FFmpeg 6+。云端由平台预置运行时，本地见 references/setup.md"
metadata:
  author: "VisionEngine 视擎科技"
  version: "0.2.1"
  engine: "music-skill 0.12.1 (commit 40e35e8)"
---

# 画面配乐 visionengine-bgm

把一段视频变成"有配乐的成片"：音乐是现写的原创曲，乐器是真实录音采样（全部开源、CC0 或同等授权），剪辑点落在拍点上，情绪跟着画面走。

渲染引擎是开源项目 **music-skill**（MIT，owoevan-dev），本技能固定使用 **0.12.1 / commit 40e35e8**。云端（VECONLINE / VECSKILL）由平台预置运行时；本地安装见 `references/setup.md`。

## 先做一次环境自检

`<skill>` 指本文件所在目录。会话的 cwd 是工作区，不是技能目录，所以下面的命令都带 `<skill>/`。

```
python <skill>/scripts/doctor.py
```

- 通过：继续。
- 云端失败：**不要** `git clone`、`pip install` 或改环境；直接告诉用户"配乐运行时未就绪，请联系平台管理员"。
- 本地失败：按 `references/setup.md` 安装。

`doctor.py` 还会打印 `Runtime / Memory / CPU / Disk / Budget`；`Budget` 是当前环境**单次渲染的硬上限**，先看它再决定素材长度（见下一节）。

脚本会自动找到有 numpy/Pillow/scipy/soundfile 的 venv（云端 `/opt/ve-bgm/venv`、`/vec/tools/ve-bgm/venvs/*`，本地 `~/.music-skill/.venv`），也会自动找 music-skill 引擎和渲染配置；不需要手工设环境变量。

## 工作目录与产物

- 项目目录放在 cwd 下的 `bgm/<项目名>/`：`compose.py`、`song.json`、`an/`、`r1/` 都在这里。
- **不要**把项目或产物写进 `<skill>` 或 `/vec/builtin-skills`（共享缓存会被替换）。
- 最终成片：
  - VECONLINE（cwd 含 `sys-veconline`）：`out/<项目名>-bgm.mp4`
  - VECSKILL 使用轮（cwd 含 `sys-skills`）：`artifact/visionengine-bgm/<项目名>-bgm.mp4`
  - 本地：`bgm/<项目名>/out/<项目名>-bgm.mp4`
- 不要覆盖原视频。

## 环境与单次最大时长（硬上限）

`doctor.py` 会打印 `Runtime / Memory / CPU / Disk / Budget`。`Budget` 是**当前容器单次渲染的硬上限**，`pipeline.py render` 会强制检查；不要绕过。

当前 4GB / 2vCPU 云端实例的正式口径：

| 目标时长 | 峰值内存 | 墙钟（2 vCPU） | 4GB FC |
|---|---:|---:|---|
| 30s | 0.75 GiB | ~1.5 min | 可跑 |
| 3min | 1.91 GiB | ~5 min | 可跑（推荐舒适值） |
| 5min | 2.42 GiB | ~7 min | **单会话上限**；不要并发 |
| 10min | 4.00 GiB | ~15 min | **不可用**；需 8GB+ 或专用渲染函数 |

规则：

- 视频时长超过 `Budget` 的 `max`（4GB 上为 5min）时，**不要开始写谱/渲染**。先告诉用户：
  1. 剪短到上限内；
  2. 分段制作（每段单独渲染，最后拼接）；
  3. 让管理员提高 `ve-veconline-ai` 内存（8 GiB 可支持单次 10min）。
- 同一容器一次只跑一个 render；`--jobs 1`。4GB 上并发两个 render 会 OOM。
- `pipeline.py` 会读 `an/analysis.json` 的视频时长和 `song.json` 的音乐时长，超过上限直接退出；看到这个报错就按上面三个选项处理，不要改脚本或绕过。
- 5min 渲染约 7 分钟，10min 约 15 分钟；Bash 单次 10 分钟会超时，必须后台运行。
- 本地：4GB 内存按 5min 上限、8GB 内存按 10min 上限；仍然 `--jobs 1`。`doctor.py` 会按本机内存自动算。

## 总流程（两处必须等用户确认）

### 1. 看懂素材

```
python <skill>/scripts/analyze.py 视频.mp4 bgm/<项目名>/an
```

输出 `analysis.json`（时长、宽高、帧率、剪辑点、运动强度、亮度）、逐秒抽帧和缩略图条 `strip.jpg`。**一定要看 strip.jpg 和关键帧**，用自己的话写出：

- 每个镜头是什么、情绪是什么；
- 情绪最高点在第几秒；
- 有没有人声（口播），有就标出说话区间（口播区间用第 4 步的 `voice_segments.py`，不要猜）。

分析完先读 `analysis.json` 的 `duration`，对照 `doctor.py` 的 `Budget`；超过就先按「环境与单次最大时长」处理，不要继续写谱。

如果当前模型读不了图片，不要假装看过：直接读 `analysis.json` 的数字，并明确告诉用户"我看不到画面细节"，请用户确认曲风。

### 2. 建议曲风 ⟶ 用户确认

从 `genres/` 里挑 2–3 个最贴画面的，每个一句话说明为什么（引用画面里的具体东西）。用户已经点名曲风就跳过这一步。

**画面撑不起来的曲风要直说。** 音乐只能放大画面里已有的情绪，造不出来：平静的空镜配史诗管弦，只会显得空。

### 3. 配乐表 ⟶ 用户确认

写一张表给用户看，确认后才渲染（渲染要几分钟，返工浪费时间）：

- **速度**：剪辑点要落在小节第一拍（至少半小节）上。素材已剪好就用
  `python <skill>/scripts/tempo_fit.py an/analysis.json --min 60 --max 150` 找最合适的速度；
  素材还没剪，就先定速度，再用
  `python <skill>/scripts/cut.py 成片.mp4 源:起点:时长 ...` 把每个镜头剪成整小节。
  `cut.py` 默认沿用第一个素材的尺寸，竖屏不会变横屏；只有确实要改尺寸才传 `--size WxH`。
- **段落**：每段对应哪几个镜头、哪些乐器进出、整体强弱走向。
- **对点**：哪个剪辑点有一记镲或鼓点、哪个画面动作配一记铜管短和弦、哪个镜头旋律升到最高。每种曲风的对点手法写在它的配方文件里。
- **口播**：音乐只做底，说话时压低。

### 4. 写谱、检查、渲染、合成

1. 在 `bgm/<项目名>/` 新建 `compose.py`。**从 `examples/` 里同曲风的范例改起**，不要从零写：范例里的乐器、音量、混音都是验证过的。复制到项目目录后再改，不要直接在 `examples/` 里写。
2. 检查：`python <skill>/scripts/pipeline.py review bgm/<项目名>`。审阅会提问题（不协和、平行五度、计划和谱面不符……）。要么改音符，要么在 `decisions` 里写 `问题id: 理由` 说明是故意的。直到没有问题。
3. 渲染：`python <skill>/scripts/pipeline.py render bgm/<项目名> --jobs 1`，得到 `r1/render/master.wav`。`pipeline.py` 会打印本次 Budget，并自动拒绝超长素材和同容器并发；云端一次只跑一个 render。
4. 体检：`python <skill>/scripts/sync_check.py --render bgm/<项目名>/r1/render --bpm 速度 --analysis bgm/<项目名>/an/analysis.json`。每个剪辑点误差应在 ±50 ms 内；任何一轨标成 `CLIP?`，就降那一轨的力度或音量重渲（这是"呲"的爆音来源）。
5. 合成：
   - 普通画面：`python <skill>/scripts/mux.py 视频.mp4 bgm/<项目名>/r1/render/master.wav 成片.mp4 --end 视频时长+3 --fade 2 --lufs -16 --black 视频时长`
   - `mux.py` **默认保持输入视频的宽高比**（竖屏仍是竖屏）；只有确实要改尺寸才传 `--size WxH`，不同比例默认加黑边，想裁切用 `--fit crop`。
   - 口播：先用 `python <skill>/scripts/voice_segments.py 说话视频.mp4 --out bgm/<项目名>/voice.json` 找说话区间，再
     `python <skill>/scripts/voice_duck.py --voice 说话视频.mp4 --music bgm/<项目名>/r1/render/master.wav --out bgm/<项目名>/mix.wav --length 成片时长 --seg-file bgm/<项目名>/voice.json`，
     最后用 mux.py 合成。
   - 口播区间也可以用平台 `visionengine` 技能的字幕/ASR 生成后转成同样的 JSON；比能量检测更准。
6. 交付成片，并用一两句话告诉用户：用了什么曲风、什么乐器、哪几个点是对上的。再用 ffprobe 检查成片的宽高、帧率和音轨：

   ```
   ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate -of json 成片.mp4
   ```

## 长任务

- `analyze.py` 对长视频会逐帧抽图，`pipeline.py render` 通常几分钟；Bash 默认 2 分钟会超时。用 Bash 的 `timeout: 600000`，或放后台运行，轮询 `r1/render/master.wav` 是否出现；不要因为它暂时没输出就重跑。
- 5min 渲染约 7 分钟；10min 约 15 分钟，超过 Bash 单次 10 分钟上限，必须后台运行。10min 只在 8GB+ 环境可用。
- `pipeline.py render` 会流式打印渲染进度；`--jobs 1` 是所有环境的强制值（传 >1 会直接报错）。
- 同一容器一次只跑一个 render：`pipeline.py` 用 `/tmp/ve-bgm-render.lock` 串行化；第二个会直接提示稍后重试，不要删锁文件硬跑。

## 硬规则（每一条都是踩过的坑）

- **用户不确认，不渲染。** 曲风和配乐表都要先确认。
- **曲风必须是音乐里真实存在的曲风**（Lo-fi Hip Hop、Bossa Nova、Synthwave……）。"悬疑""温馨"是情绪不是曲风；情绪类需求就落到 `genres/` 里的某个曲风上（比如悬疑 → 暗黑氛围）。
- **配器只用 `genres/` 里写的真实采样**，不要用纯代码合成的正弦波、方波去冒充真实乐器。合成器音色只在本来就是电子乐的曲风里用（合成器浪潮、芯片音乐）。纯代码算出来的乐器，正是"AI 味"的来源。
- **剪辑点对拍**：误差 ≤ 50 ms。宁可重剪画面也不要让重音落在空处。
- **峰值**：master 不高于 -1 dBFS；任何分轨出现硬削波就重渲。
- **口播**：底乐在说话时压低约 10 dB，乐器留在 C4 以下，不要有旋律和人声抢。说话区间用 `voice_segments.py` 或平台 ASR，不要猜。
- **Lo-fi 要干净**：不用比特压缩、不用重度磁带抖动，黑胶底噪压到 -40 dB 左右；脏音色听起来就是坏了。
- **铜管低音小心**：低音长号容易爆，低音用大号；同时注意各声部不要出现持续的小二度或小九度。
- **不要写技能目录**：项目、`an/`、`r1/`、`voice.json`、成片都放工作区；`pipeline.py` 也会拒绝在技能目录/共享缓存里工作。
- **云端不装引擎**：不要在会话里 `git clone`、`pip install`、升级 music-skill；版本已锁 0.12.1，`doctor.py` 会检查。
- **不超预算渲染**：`doctor.py` 的 `Budget` 是硬上限（4GB FC 单次 5min，舒适 3min；10min 需 8GB+）。超长素材先剪短/分段/提内存，不要改 `pipeline.py` 或绕过检查。
- **同一容器不并发**：一次只跑一个 render，`--jobs 1`；第二个 render 会被锁拒绝，等前一个结束再重试。
- **宽高比**：`mux.py` / `cut.py` 默认保持源比例；交付前用 ffprobe 确认竖屏没有被拉成 16:9。
- 素材版权：只用公有领域（NASA 等）或明确可商用的素材（Pexels 授权等）。

## 文件

- `genres/`：11 种曲风配方（配器、速度、和声、鼓、混音、对点手法、适合和不适合的画面）。
- `examples/`：每种曲风一份完整、验证过的 `compose.py`。
- `scripts/`：`doctor.py` 自检 · `resources.py` 环境/时长预算 · `analyze.py` 看素材 · `tempo_fit.py` 找速度 · `cut.py` 按小节剪镜头 · `score.py`/`band.py` 写谱辅助 · `pipeline.py` 审阅和渲染 · `sync_check.py` 对拍和峰值体检 · `voice_segments.py` 找说话区间 · `voice_duck.py` 口播压低 · `mux.py` 合成。`_env.py`/`_bootstrap.py`/`_resources.py` 负责找运行时、venv 和资源预算，不要手动改。
- `references/setup.md`：本地安装 music-skill 和音色库。`references/cloud-runtime.md`：云端运行时/NAS 约定（管理员看）。`references/writing-scores.md`：写谱速查。
- `CREDITS.md`：引擎和每个音色库的出处与授权。
