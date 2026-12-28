---
name: visionengine-video-generate
description: "VisionEngine 视频生成统一入口：全能视频生成（主力版 / 专业版 / 专业优速版，支持文生、首尾帧、多参考、编辑、延长，最长 45 秒）与普通视频生成（img2video 图生视频、text2video 文生视频、style-transfer 视频风格重绘）。当用户要求生成视频、做长镜头/多参考/音频驱动视频、按参考视频改画面或续写视频、图生视频、文生视频、视频风格重绘，或需要白模预演后的正式成片时使用。主力版便宜适合 B-roll/常用视频/动画；专业版/专业优速版适合 3D 人物转场、卡点等复杂镜头，专业优速版支持 4K/HDR。提示词优化用 visionengine-video-generate-pe，白模预演用 visionengine-video-generate-clay-render。不适用于视频理解（用 visionengine 技能的 video recognize）或纯图片生成/编辑。"
license: "MIT"
compatibility: "Python 3.9+；全能视频生成零第三方依赖（仅标准库）；普通视频生成（img2video / text2video / style-transfer）通过平台 MCP 调用，需要 Node.js 18+ 与 npx，或 PATH 上已有的 ve-* MCP 命令；需要 VisionEngine API Key（环境变量 VEC_AI_API_KEY）；全能服务地址默认 https://api.visionengine-tech.com/api/v1/video-generate，可用 VEC_AI_VIDEO_GENERATE_URL 覆盖"
metadata:
  author: "VisionEngine 视擎科技"
  version: "0.2.0"
  homepage: "https://www.visionengine-tech.com"
---

# VisionEngine 视频生成

通过 CLI 统一提供视频生成能力：
- **全能视频生成**（零依赖直连 `/api/v1/video-generate`）：三档模型（`main` 主力版 / `pro` 专业版 / `pro_fast` 专业优速版），按用量计费、先预扣后结算；
- **普通视频生成**（平台 MCP）：`img2video` 图生视频、`text2video` 文生视频、`style-transfer` 视频风格重绘，调用方式与 `visionengine` 主技能原先一致。

```bash
python <skill>/scripts/ve_video_generate.py <command> [options]
```

`<skill>` 指本文件所在目录。

## 硬规则

1. **只走 `ve_video_generate.py`**：不要直接 curl 上游或后端；上游密钥只在服务端。
2. **先试算再提交**：`estimate` 不扣费。main 默认 768P/5s；pro/pro_fast 在 `duration=-1`（按 45 秒预扣）、`resolution=4K`、带参考视频（最多 45 秒输入预扣）时，提交前先 `estimate` 并把预扣积分与上限口径告诉用户。
3. **余额不足不降档**：收到 `INSUFFICIENT_CREDITS` 就告知用户所需积分和充值入口，不要擅自改分辨率/时长重试，除非用户同意。
4. **提交一次，只轮询不重提**：`submit` 后拿到 `task_id`，用 `query` / `wait` 轮询。生成通常要几十秒到几分钟，`wait` 超时也不代表失败，继续对同一个 `task_id` 查。
5. **失败自动退款**：`FAILED` / `CANCELED` / `UNKNOWN` 会全额退回预扣；成功后按上游实际用量多退少补。
6. **素材编号按顺序**：提示词里的 `@图1`、`@视频1`、`@音频1` 按 `--image`、`--video`、`--audio-input` 的传入顺序编号；首尾帧不参与参考编号。
7. **密钥只放环境变量**：不打印、不写入文件、不出现在回复里。

## 环境

- `VEC_AI_API_KEY`（必需）：`https://www.visionengine-tech.com/keys`
- `VEC_AI_VIDEO_GENERATE_URL`：服务地址覆盖，默认 `https://api.visionengine-tech.com/api/v1/video-generate`
- `VEC_AI_API_URL`：后端基地址，用于本地文件上传 `/save` 与 `/shared`，默认 `https://api.visionengine-tech.com`
- `VE_WORKSPACE_ID`：`FILE_MODE=remote`（默认）上传本地文件时必需；平台云端会自动注入
- `VEC_AI_FILE_MODE`：`remote`（上传 `/save`）或 `local`（映射到 `/shared`）
- `VEC_AI_VIDEO_GENERATE_OUTPUT_DIR`：全能视频生成下载目录，默认 `ve-output`
- `VEC_AI_OUTPUT_DIR`：普通视频生成产物目录（默认 `ve-output`，`--out` 可覆盖）

先自检：

```bash
python <skill>/scripts/ve_video_generate.py doctor
python <skill>/scripts/ve_video_generate.py capabilities
```

## 流程

```bash
# 1. 试算（不扣费、不上传）——默认主力版 768P / 5 秒
python <skill>/scripts/ve_video_generate.py estimate --prompt "..." --resolution 768P --duration 5

# 2. 提交
python <skill>/scripts/ve_video_generate.py submit --prompt "..." --resolution 768P --duration 5

# 3. 等待并下载（默认 15s 一次，最长 30 分钟）
python <skill>/scripts/ve_video_generate.py wait --task-id <task_id>
```

`estimate` 返回 `precharge_credits`、`input_seconds`/`output_seconds`、余额 `balance` 和 `sufficient`。`submit` 返回 `task_id`、`precharge_credits`、`precharge_seconds`。`wait`/`query` 成功时返回 `result_url`、`last_frame_url`、`usage`、`credits`（最终结算积分）与 `local_path`。

## 档位与模式

| 档位 | 能力 | 适用场景 |
|---|---|---|
| `main`（主力版，默认） | 文生、首尾帧、参考图（含首尾帧总数 ≤9）/ 参考视频（≤3，各 ≤15s）/ 参考音频（≤3，各 ≤15s）；480P/768P/1080P/2K；4–30s（1080P/2K 为 4–15s）；可选 `--fast-mode`（2x 计费） | B-roll、常用视频、动画画面等高性价比主力 |
| `pro`（专业版） | 文生/首尾帧/多参考（50 图 / 10 视频 / 10 音频）、`edit`、`extend`，2–45s，480P/720P/1080P | 复杂镜头、3D 人物转场特效、卡点等高质量需求 |
| `pro_fast`（专业优速版） | 同 `pro`，额外支持 4K / HDR，生成更快 | 高质量 + 需要 4K/HDR 或更快交付 |

主力版 `main` 不支持 `edit` / `extend` / HDR / mov；首尾帧不能与参考视频/音频混用（可与参考图混用）。专业版模式：

| 模式 | 用法 | 规则 |
|---|---|---|
| 文生视频 | `--prompt` | 不能带素材 |
| 首尾帧 | `--first-frame` / `--last-frame` | 自动推断为 `image_to_video`；专业版 `ratio` 必须 `adaptive`；不能带参考素材 |
| 参考生视频 | `--image` / `--video` / `--audio-input` | 不加 `--mode` 时自动推断为 `reference`；不能带首尾帧 |
| 视频编辑 | `--model pro --mode edit --prompt ... --video ...` | 必须带参考视频，`duration` 只能是 `-1`，`ratio=adaptive` |
| 视频延长 | `--model pro --mode extend --video ...` | 只能带参考视频，`ratio=adaptive` |

详细组合与参数见 [references/modes.md](references/modes.md)，素材规格见 [references/media-specs.md](references/media-specs.md)，计费与预扣见 [references/pricing.md](references/pricing.md)。

常用参数：

- `--model main|pro|pro_fast`：默认 `main`（主力版）；高质量/编辑/4K 选 `pro` / `pro_fast`
- `--resolution`：主力版 `480P|768P|1080P|2K`（默认 `768P`）；专业版 `480P|720P|1080P|4K`（默认 `1080P`，4K 仅 `pro_fast`）
- `--ratio adaptive|21:9|16:9|4:3|1:1|3:4|9:16|UHD|DCI`：默认 `adaptive`；`UHD`/`DCI` 仅专业版 4K
- `--duration`：主力版 4–30（480P/768P）或 4–15（1080P/2K），默认 5；专业版 2–45 或 `-1` 智能时长（默认 -1）
- `--fast-mode`：主力版优先通道（2x 计费）
- `--no-audio`：专业版不生成音轨（价格不变）
- `--dynamic-range hdr` / `--return-last-frame` / `--output-format mp4|mov`：仅专业版有效
- `--input-video-duration-hint <秒>`：已知参考视频总时长时收紧预扣（结算仍按实际）
- `--prompt-file <path>`：长提示词从文件读取（主力版上限 10,000 字，专业版 25,000 字）
- `--payload-json '<json>'`：直接传完整请求体（不做本地文件上传）

## 普通视频生成（MCP）

除全能视频生成外，本技能还提供三个普通视频生成命令；它们通过平台 MCP 包调用（`@visionengine/img2video`、`@visionengine/text2video`、`@visionengine/video-style-transfer`），与 `visionengine` 主技能原先的调用方式一致：

```bash
python <skill>/scripts/ve_video_generate.py img2video submit --image first.png --prompt "镜头推进" --duration 5 --resolution 720P
python <skill>/scripts/ve_video_generate.py img2video query --task-id <id> --wait
python <skill>/scripts/ve_video_generate.py text2video submit --prompt "海边日落，电影感"
python <skill>/scripts/ve_video_generate.py style-transfer submit --video clip.mp4 --style 3 --fps 20
```

- 普通视频生成使用 `img2video|text2video|style-transfer submit|query`；`query` 默认只查一次并下载产物，加 `--wait` 轮询到终态，支持 `--no-download` 与 `--out`。
- 全能视频生成使用顶层 `estimate/submit/query/wait`，两者不要混淆。
- 参数、限制、本地文件处理与 MCP 环境契约（`VEC_AI_OUTPUT_DIR`、`VEC_AI_FILE_MODE`、`VE_WORKSPACE_ID`、`VE_MCP_BIN_*`）见 [references/standard-video.md](references/standard-video.md)。
- 首次使用普通视频生成时，若 PATH 上没有 `ve-*` 命令，会由 `npx -y @visionengine/<pkg>@latest` 启动 MCP，可能比全能命令慢。

## 写提示词

- 先让 `visionengine-video-generate-pe` 技能把创意/分镜改写成结构化提示词，再提交。
- 简单写法：`主体 + 场景 + 动作 + 素材引用`；复杂写法：`概要 + 参考素材绑定 + 整体设定 + 分镜设计`。
- 参考素材统一用 `@图1` / `@视频1` / `@音频1`，并说明“参考什么、改什么、保留什么”。
- 不要写“不要字幕”这类负向要求到单独字段——全能视频生成 没有负向提示词参数，直接写进 prompt（如“不要字幕、无 BGM、不要切镜”）。

## 错误与恢复

| 错误码 | 含义 | 处理 |
|---|---|---|
| `MISSING_API_KEY` / `UNAUTHORIZED` | 缺 Key 或 Key 无效 | 让用户配置 `VEC_AI_API_KEY`，不要索要或打印 Key |
| `MISSING_WORKSPACE_ID` | 本地文件上传缺工作区 | 改传公网 URL，或在平台工作区/云端环境运行 |
| `INVALID_REQUEST` | 参数或素材组合不合法 | 对照 references/modes.md 修正后重新 `estimate` |
| `INSUFFICIENT_CREDITS` | 预扣额超过余额 | 把 `estimate` 的积分与原因告诉用户，等用户决定 |
| `RATE_LIMITED` | 上游限流 | 稍后重试，不要连续猛试 |
| `NETWORK_ERROR` / `SERVER_ERROR` | 网络或服务异常 | 确认任务未提交成功再重试；若已拿到 `task_id` 只轮询 |
| 任务 `FAILED` | 上游拒绝或生成失败 | 已自动退款；按 `error` 里的 message 改提示词/素材后重试 |

## 计费速览

- **主力版（main）**：按输出秒数 × 分辨率单价；>15s 全段 2x；`--fast-mode` 2x；前 5 张参考图免费、超出按张计费；参考视频按秒计费；音频参考免费。
- **专业版 / 专业优速版（pro / pro_fast）**：按输出分辨率与模型分档，输入视频秒数与输出视频秒数分别计价（专业优速版输出更贵）；4K 45 秒成本可达约 150 元（约 15,000 积分，未计上浮）。
- 以 `capabilities` 返回的当前价目为准，不要背价格。
