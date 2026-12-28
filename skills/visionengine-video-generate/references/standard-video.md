# 普通视频生成（img2video / text2video / style-transfer）

本页覆盖三个普通视频生成能力；它们与全能视频生成不同，**通过平台 MCP 包调用**
（`@visionengine/img2video`、`@visionengine/text2video`、`@visionengine/video-style-transfer`），
首次运行可能由 `npx -y @visionengine/<pkg>@latest` 下载，或直接使用 PATH 上已有的
`ve-img2video` / `ve-text2video` / `ve-video-style-transfer` 命令。

目录
- [异步任务通用模式](#异步任务通用模式)
- [img2video](#img2video)
- [text2video](#text2video)
- [style-transfer](#style-transfer)
- [环境变量与上下文](#环境变量与上下文)
- [已知限制](#已知限制)

## 异步任务通用模式

```bash
python <skill>/scripts/ve_video_generate.py img2video submit ...
python <skill>/scripts/ve_video_generate.py img2video query --task-id <id> [--wait] [--no-download] [--out <dir>]
```

`text2video` / `style-transfer` 用法相同：

```bash
python <skill>/scripts/ve_video_generate.py <能力> submit ...
python <skill>/scripts/ve_video_generate.py <能力> query --task-id <id> [--wait]
```

- `submit` 立即返回 `task_id`；`query` 默认只查一次，`--wait` 轮询到终态（默认间隔 15 秒；`--wait-timeout` 控制轮询预算，默认 600 秒）。
- 超时不丢任务，用同一 `task_id` 继续 `query`；`submit` 不要重复提交。
- `query` 成功后由 MCP 下载产物到默认目录（`--out` / `VEC_AI_OUTPUT_DIR`，默认 `./ve-output`），返回 `local_path`；`--no-download` 只返回 URL。
- 返回字段：`success`、`task_id`、`status`、`local_path`、`result_url`、`result`、`usage`、`error`。
- 计费按实际输出秒数/用量结算，失败自动退款；预扣与结算积分以 `submit` / `query` 返回为准，不固定背诵数值。
- 上下文开关（与 `visionengine` 主技能一致）：`--usage-type`、`--system`、`--workspace-id`、`--artifact-identifier`、`--round-timestamp`、`--workspace-root`、`--timeout`。

## img2video

```bash
python <skill>/scripts/ve_video_generate.py img2video submit --image first-frame.png --prompt "镜头缓慢推近" --duration 5 --resolution 720P
python <skill>/scripts/ve_video_generate.py img2video query --task-id <id> --wait
```

| 参数 | 取值 | 说明 |
|---|---|---|
| `--image` | 必填 | 本地图片、URL 或 data URL；本地图片会转 base64 data URL（JPEG/PNG/BMP/WEBP，≤10MB） |
| `--prompt` | ≤1500 字符 | 动作/镜头描述 |
| `--negative-prompt` | ≤500 字符 | 负向提示词 |
| `--duration` | 2–15 秒 | 默认 5 |
| `--resolution` | `720P \| 1080P` | 默认 720P |
| `--audio` | 开关 | 让模型生成音频 |
| `--audio-input` | 文件/URL | 驱动音频（mp3/wav，3–30 秒，≤15MB）；本地文件由 MCP 上传 |
| `--shot-type` | `single \| multi` | `multi` 要求 prompt 扩写开启 |
| `--no-prompt-extend` | 开关 | 关闭 prompt 自动扩写 |
| `--watermark` | 开关 | 添加水印 |
| `--seed` | 整数 | 可选 |
| `--model` | 可选 | 平台 preset model_id 覆盖 |

## text2video

```bash
python <skill>/scripts/ve_video_generate.py text2video submit --prompt "无人机掠过雪山日出，电影感" --duration 5 --size 1280*720
python <skill>/scripts/ve_video_generate.py text2video query --task-id <id> --wait
```

- `--prompt` 必填（≤1500 字符）；`--negative-prompt` ≤500 字符。
- `--size` 默认 `1280*720`，可选 `720*1280 960*960 1088*832 832*1088 1920*1080 1080*1920 1440*1440 1632*1248 1248*1632`。
- 其余参数同 img2video（无 `--audio` 开关，但有 `--audio-input`；支持 `--duration`、`--shot-type`、`--no-prompt-extend`、`--watermark`、`--seed`、`--model`）。

## style-transfer

```bash
python <skill>/scripts/ve_video_generate.py style-transfer submit --video clip.mp4 --style 3 --fps 20
python <skill>/scripts/ve_video_generate.py style-transfer query --task-id <id> --wait
```

- `--video` 必填：≤30 秒、≤100MB、边长 256–4096px、长宽比 ≤1.8（MP4/AVI/MKV/MOV/FLV/TS/MPG/MXF）；本地文件由 MCP 上传。
- `--style`：`0` 日式漫画 `1` 美式漫画 `2` 清新漫画 `3` 3D卡通 `4` 国风卡通 `5` 纸艺 `6` 简易插画 `7` 国风水墨（默认 0）。
- `--fps` 15–25（默认 15）；`--min-len` `540 | 720`（默认 720）；`--use-sr` 启用超分；`--no-animate-emotion` 关闭表情驱动（默认开启）。

## 环境变量与上下文

与 `visionengine` 主技能共用同一套 MCP 子进程契约：

- `VEC_AI_API_KEY`（必需）：平台用户 API Key。
- `VEC_AI_API_URL`：平台地址，默认 `https://api.visionengine-tech.com`。
- `VEC_AI_OUTPUT_DIR`：产物落盘目录，默认 `./ve-output`；`--out` 可覆盖。
- `VEC_AI_FILE_MODE`：`remote`（默认，本地文件经 `/save` 上传）或 `local`（映射 `/shared`）。
- `VE_WORKSPACE_ID`：`remote` 模式上传本地文件所需工作区（`conv-<uuid>`，平台云端自动注入）。
- `VE_MCP_BIN_IMG2VIDEO` / `VE_MCP_BIN_TEXT2VIDEO` / `VE_MCP_BIN_VIDEO_STYLE_TRANSFER`：覆盖对应 MCP 启动命令（开发调试用）。

## 已知限制

- **style-transfer 上游会自己拉取视频 URL**：若上游拉不到（返回
  `the size of input video is out of valid range: (0,100MB]`），积分会回滚；
  换更常规的 mp4（H.264 + AAC、有真实画面）重试。
- **img2video / text2video 的驱动音频**要求公网可达 URL；本地文件由 MCP 上传，
  需要可用的 VECONLINE 工作区（`VE_WORKSPACE_ID`）。
- **视频 MCP 没有 cancel 工具**；失败/超时后只能重新 submit 或等待。
