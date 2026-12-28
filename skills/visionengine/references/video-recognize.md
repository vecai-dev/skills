# 视频理解（video recognize）

目录
- [异步任务通用模式](#异步任务通用模式)
- [recognize（视频理解）](#recognize视频理解)
- [已知限制](#已知限制)

视频生成（全能视频生成、图生视频、文生视频、视频风格重绘）已统一迁移到
`visionengine-video-generate` 技能；本技能只保留视频理解能力。

## 异步任务通用模式

```bash
python <skill>/scripts/ve.py video recognize submit ...   # → task_id
python <skill>/scripts/ve.py video recognize query --task-id <id> [--wait] [--no-wait]
python <skill>/scripts/ve.py video recognize result --task-id <id>
```

- 状态枚举：`PENDING | RUNNING | SUCCEEDED | FAILED | CANCELED`（CLI 统一大写）。
- `video recognize cancel` 会明确报错（MCP 没有 cancel 工具）。

## recognize（视频理解）

```bash
python <skill>/scripts/ve.py video recognize submit --video clip.mp4 --task-type understand
python <skill>/scripts/ve.py video recognize query --task-id <id>
python <skill>/scripts/ve.py video recognize result --task-id <id>
```

- `--task-type`：`understand`（默认）| `cut_effect_points` | `emotion_analysis` | `script_generate` | `style_analyze`。
- `--prompt-mode template|auto`：`auto` 必须同时给 `--prompt`。
- `--start-sec` / `--end-sec` 限定分析区间（秒）。
- MCP `submit` 是异步的，但 CLI 默认轮询到终态以保持旧语义；`--no-wait` 只返回 `task_id`。
- 返回 `status`（`SUCCEEDED` / `PARTIAL_SUCCESS` / `FAILED`）与 `result` / `usage`。
- 预扣 20 积分，按 token 结算。

## 已知限制

- **视频理解有体积上限**：服务端会把 >1.5MB 的视频切片到 ≤1.5MB 再送模型；
  若源视频码率过高导致切片仍超限，会返回 **413**。处理：先用 ffmpeg 压码率再提交。
- **视频 MCP 没有 cancel 工具**；失败/超时后只能重新 submit 或等待。
