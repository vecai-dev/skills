# 图片转可编辑 SVG（svg）

目录
- [命令](#命令)
- [参数](#参数)
- [产物](#产物)
- [限制](#限制)

## 命令

```bash
python <skill>/scripts/ve.py svg submit --image logo.png
python <skill>/scripts/ve.py svg submit --image photo.jpg --temperature 0.6
python <skill>/scripts/ve.py svg query --task-id <id> [--wait] [--no-download]
```

- `submit` 立即返回 `task_id` 并按张扣积分；`query` 默认只查一次，`--wait` 轮询到终态。
- 本地路径在 VECONLINE / VECSKILL 下由 MCP 转成当前工作区的 `/shared` URL 提交，
  不需要先上传 Supabase；standalone 的本地文件按 MCP `FILE_MODE` 处理（默认经 `/save` 上传，
  需要 `VE_WORKSPACE_ID`）。
- 也支持直接传公开 http(s) URL。

## 参数

| 参数 | 取值 | 说明 |
|---|---|---|
| `--image` | 本地路径/URL | 输入位图；JPG/PNG/WEBP 等 |
| `--temperature` | 0-0.9 | CAD/图表/线稿用 0-0.3（默认 0）；自然照片/场景用 0.5-0.8 |
| `--max-new-tokens` | 4096-30000 | 生成预算，默认 30000；复杂图不够会被截断失败 |
| `--model` | preset id | 可选；默认 `@preset/vec-1-0-image-to-svg` |

## 产物

- 一个结构化、可编辑的 `.svg` 文件（文本），已消毒（无 script / 事件处理器）。
- VECONLINE / VECSKILL：worker 直接写入当前 NAS 工作区
  `public/images/image_to_svg_<taskId>.svg`；`query` 返回 `workspace_path`，CLI 不重复下载。
- standalone：结果上传 Supabase，`query` 返回 6 小时签名 URL 的 `result_url`；
  CLI 默认下载到 `--out` 或 `./ve-output`（文件名 `image_to_svg_<taskId>.svg`）。
- 可在 Remotion 里用 `<Img src={staticFile('images/image_to_svg_<id>.svg')} />` 引用。

## 限制

- 按张计费：**390 积分/张**（3.9 元，`image_to_svg` `per_image`）。
- 输入图会 pad 到 2048×2048 灰色画布；输出是对原图的重绘/矢量化，不保证逐像素还原。
- 单张典型 2-8 分钟（A10 24GB），冷启动额外 1-3 分钟；`--wait` 默认预算 40 分钟。
- 复杂图可能超过 30000 token 预算 → `INVALID_SVG` 失败并退款，换简单图重试。
- 进度通过 `progress.stage` 返回（preprocessing / generating / encoding / uploading / done）。
