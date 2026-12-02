# 图片 / 视频抠像（matting）

目录
- [命令](#命令)
- [参数](#参数)
- [产物](#产物)
- [限制](#限制)

## 命令

```bash
python <skill>/scripts/ve.py matting submit --image photo.png
python <skill>/scripts/ve.py matting submit --video clip.mp4 --alpha-format png_zip --preview
python <skill>/scripts/ve.py matting query --task-id <id> [--wait] [--no-download]
```

- `submit` 立即返回 `task_id` 并预扣积分；`query` 默认只查一次，`--wait` 轮询到终态。
- 图片与视频二选一；同时给会报 `MEDIA_REQUIRED`。
- 本地路径在 VECONLINE / VECSKILL 下由 MCP 转成当前工作区的 `/shared` URL 提交，
  不需要先上传 Supabase；standalone 的本地文件按 MCP `FILE_MODE` 处理（默认经 `/save` 上传）。
- 也支持直接传公开 http(s) URL。

## 参数

| 参数 | 取值 | 说明 |
|---|---|---|
| `--image` | 本地路径/URL | 图片；输出 `matte.png` |
| `--video` | 本地路径/URL | 视频；≤180 秒、≤60fps |
| `--alpha-format` | `png \| ffv1 \| png_zip \| prores4444` | 图片仅 `png`；视频默认 `ffv1`（无损单通道 .mkv） |
| `--preview` | 开关 | 视频额外生成预览 MP4（深色背景，仅预览） |
| `--duration` | 秒 | 视频时长，仅用于预扣；worker 以 ffprobe 为准 |
| `--model` | preset id | 可选；不传按图片/视频自动选 |

## 产物

- 图片：无损 RGBA PNG `matte.png`。
- 视频：默认无损单通道 FFV1 alpha `.mkv`；`png_zip` 输出单通道 alpha PNG 序列 zip；
  `prores4444` 输出带 alpha 的 `.mov`。
- 预览：`preview.mp4`（H.264，无 alpha，仅用于 UI）。
- VECONLINE / VECSKILL：worker 直接写入当前 NAS 工作区
  `public/images/matting_<taskId>.png` 或 `public/videos/matting_<taskId>.{mkv,zip,mov}`；
  `query` 返回 `workspacePath`，CLI 不重复下载。
- standalone：结果上传 Supabase，`query` 返回 1 小时签名 `result_url`；CLI 默认下载到
  `--out` 或 `./ve-output`。

## 限制

- 模型固定 MODNet v1 fp32；不降分辨率、不隔帧、不量化。
- 视频上限 180 秒；VFR / HDR / 10-bit 暂不支持。
- PNG 序列 zip 体积较大（3 分钟可达数 GB），生产需配 bucket TTL 清理。
- 进度通过 `progress.frames_done/frames_total` 返回；前端可订阅
  `service_async_tasks.progress_payload`。
