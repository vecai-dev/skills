---
name: visionengine-happywan
description: "调用 HappyWan 全能参考视频模型：文生视频、首尾帧图生视频、多参考生视频（最多 50 图 / 10 视频 / 10 音频）、视频编辑与视频延长，单次最长 45 秒。当用户要求用 HappyWan、做长镜头/多参考/音频驱动视频、按参考视频改画面或续写视频，或需要白模预演后的正式成片时使用。提示词优化用 visionengine-happywan-pe，白模预演用 visionengine-happywan-clay-render。不适用于 Wan 2.6 普通图生/文生视频（用 visionengine 技能的 video 命令）或纯图片生成/编辑。"
license: "MIT"
compatibility: "Python 3.9+（仅标准库，零第三方依赖）；需要 VisionEngine API Key（环境变量 VEC_AI_API_KEY）；服务地址默认 https://api.visionengine-tech.com/api/v1/happywan，可用 VEC_AI_HAPPYWAN_URL 覆盖"
metadata:
  author: "VisionEngine 视擎科技"
  version: "0.1.0"
  homepage: "https://www.visionengine-tech.com"
---

# VisionEngine HappyWan

通过零依赖 CLI 调用 HappyWan：一个模型覆盖五种任务，按秒计费、先预扣后结算。

```bash
python <skill>/scripts/ve_happywan.py <command> [options]
```

`<skill>` 指本文件所在目录。

## 硬规则

1. **只走 `ve_happywan.py`**：不要直接 curl 上游或后端；上游密钥只在服务端。
2. **先试算再提交**：`estimate` 不扣费。凡是 `duration=-1`（默认，按 45 秒预扣）、`resolution=4K`、带了视频参考（再按最多 45 秒输入预扣），提交前先 `estimate` 并把预扣积分与上限口径告诉用户。
3. **余额不足不降档**：收到 `INSUFFICIENT_CREDITS` 就告知用户所需积分和充值入口，不要擅自改分辨率/时长重试，除非用户同意。
4. **提交一次，只轮询不重提**：`submit` 后拿到 `task_id`，用 `query` / `wait` 轮询。生成通常要几分钟，`wait` 超时也不代表失败，继续对同一个 `task_id` 查。
5. **失败自动退款**：`FAILED` / `CANCELED` / `UNKNOWN` 会全额退回预扣；成功后按上游实际输入/输出秒数多退少补。
6. **素材编号按顺序**：提示词里的 `@图1`、`@视频1`、`@音频1` 按 `--image`、`--video`、`--audio-input` 的传入顺序编号；首尾帧不参与参考编号。
7. **密钥只放环境变量**：不打印、不写入文件、不出现在回复里。

## 环境

- `VEC_AI_API_KEY`（必需）：`https://www.visionengine-tech.com/keys`
- `VEC_AI_HAPPYWAN_URL`：服务地址覆盖，默认 `https://api.visionengine-tech.com/api/v1/happywan`
- `VEC_AI_API_URL`：后端基地址，用于本地文件上传 `/save` 与 `/shared`，默认 `https://api.visionengine-tech.com`
- `VE_WORKSPACE_ID`：`FILE_MODE=remote`（默认）上传本地文件时必需；平台云端会自动注入
- `VEC_AI_FILE_MODE`：`remote`（上传 `/save`）或 `local`（映射到 `/shared`）
- `VEC_AI_HAPPYWAN_OUTPUT_DIR`：下载目录，默认 `ve-output`

先自检：

```bash
python <skill>/scripts/ve_happywan.py doctor
python <skill>/scripts/ve_happywan.py capabilities
```

## 流程

```bash
# 1. 试算（不扣费、不上传）
python <skill>/scripts/ve_happywan.py estimate --prompt "..." --resolution 720P --duration 5

# 2. 提交
python <skill>/scripts/ve_happywan.py submit --prompt "..." --resolution 720P --duration 5

# 3. 等待并下载（默认 15s 一次，最长 30 分钟）
python <skill>/scripts/ve_happywan.py wait --task-id <task_id>
```

`estimate` 返回 `precharge_credits`、`input_seconds`/`output_seconds`、余额 `balance` 和 `sufficient`。`submit` 返回 `task_id`、`precharge_credits`、`precharge_seconds`。`wait`/`query` 成功时返回 `result_url`、`last_frame_url`、`usage`、`credits`（最终结算积分）与 `local_path`。

## 五种模式

| 模式 | 用法 | 规则 |
|---|---|---|
| 文生视频 | `--prompt` | 不能带素材 |
| 首尾帧 | `--first-frame` / `--last-frame` | 自动推断为 `image_to_video`；`ratio` 必须 `adaptive`；不能带参考素材 |
| 参考生视频 | `--image` / `--video` / `--audio-input` | 不加 `--mode` 时自动推断为 `reference`；不能带首尾帧 |
| 视频编辑 | `--mode edit --prompt ... --video ...` | 必须带参考视频，`duration` 只能是 `-1`，`ratio=adaptive`，可再加图/音频 |
| 视频延长 | `--mode extend --video ...` | 只能带参考视频，`ratio=adaptive` |

详细组合与参数见 [references/modes.md](references/modes.md)，素材规格见 [references/media-specs.md](references/media-specs.md)，计费与预扣见 [references/pricing.md](references/pricing.md)。

常用参数：

- `--model standard|prime`：`prime` 更快且支持 4K/HDR；默认 `standard`
- `--resolution 480P|720P|1080P|4K`：默认 `1080P`；4K 只能配 `prime`
- `--ratio adaptive|21:9|16:9|4:3|1:1|3:4|9:16|UHD|DCI`：默认 `adaptive`；`UHD`/`DCI` 仅 4K
- `--duration 2..45 | -1`：默认 `-1` 智能时长
- `--no-audio`：不生成音轨（价格不变）
- `--dynamic-range hdr`：仅 4K + `prime`
- `--return-last-frame`、`--watermark`、`--output-format mp4|mov`
- `--input-video-duration-hint <秒>`：已知参考视频总时长时收紧预扣（结算仍按实际）
- `--prompt-file <path>`：长提示词（上限 25,000 字）从文件读取
- `--payload-json '<json>'`：直接传完整请求体（不做本地文件上传）

## 写提示词

- 先让 `visionengine-happywan-pe` 技能把创意/分镜改写成结构化提示词，再提交。
- 简单写法：`主体 + 场景 + 动作 + 素材引用`；复杂写法：`概要 + 参考素材绑定 + 整体设定 + 分镜设计`。
- 参考素材统一用 `@图1` / `@视频1` / `@音频1`，并说明“参考什么、改什么、保留什么”。
- 不要写“不要字幕”这类负向要求到单独字段——HappyWan 没有负向提示词参数，直接写进 prompt（如“不要字幕、无 BGM、不要切镜”）。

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

按输出分辨率与模型分档，输入视频秒数与输出视频秒数分别计价（标准版两者同价，优速版输出更贵）。预扣按上限：`duration=-1` 按 45 秒输出，带参考视频再按最多 45 秒输入。4K 45 秒成本可达约 150 元（约 15,000 积分，未计上浮），务必先告知用户。以 `capabilities` 返回的当前价目为准，不要背价格。
