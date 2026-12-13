# 图片转可编辑 SVG（svg）

目录
- [命令](#命令)
- [参数](#参数)
- [产物](#产物)
- [限制](#限制)

## 命令

```bash
python <skill>/scripts/ve.py svg generate --image logo.png
python <skill>/scripts/ve.py svg generate --image photo.jpg --temperature 0.6
python <skill>/scripts/ve.py svg generate --image logo.png --out public/images
```

- 一次同步调用，后端代理百度千帆托管的 `unlimited-svg`，返回时 SVG 已生成。
- 本地路径在 VECONLINE / VECSKILL 下由 MCP 转成当前工作区的 `/shared` URL 提交，
  不需要先上传 Supabase；standalone 的本地文件按 MCP `FILE_MODE` 处理（默认经 `/save` 上传，
  需要 `VE_WORKSPACE_ID`）。
- 也支持直接传公开 http(s) URL。

## 参数

| 参数 | 取值 | 说明 |
|---|---|---|
| `--image` | 本地路径/URL | 输入位图；**JPG/JPEG/PNG/BMP**，≤10MB，最长边 ≤8192px |
| `--temperature` | 0-1 | CAD/图表/线稿用 0-0.3（默认 0）；自然照片/场景用 0.5-0.8 |
| `--max-new-tokens` | 4096-32768 | 生成预算，默认 30000；顶满会被截断失败并退款 |
| `--model` | preset id | 可选；默认 `@preset/vec-1-0-image-to-svg` |
| `--out` | 目录 | 产物目录；技能 CLI 默认 `./ve-output`，MCP 直接调用默认 `public/images`；文件名为 `image_to_svg_<requestId>.svg` |

## 产物

- 一个结构化、可编辑的 `.svg` 文件（文本），已消毒（无 script / 事件处理器）。
- CLI 输出 `svg_path`、`bytes`、`svg_chars`、`width`、`height`、`credits`、
  `precharge_credits`、`usage`、`request_id`。
- 默认写入 `--out` / `./ve-output`（MCP 直接调用时默认 `public/images`），
  文件名为 `image_to_svg_<requestId>.svg`。
- 落在 `public/images` 时可在 Remotion 里用
  `<Img src={staticFile('images/image_to_svg_<id>.svg')} />` 引用。

## 限制

- **按实际 token 计费**：输入 2 元/百万 tokens、输出 8 元/百万 tokens，×1.3 上浮，
  **最低 10 积分**（0.10 元）；调用前预扣 40 积分，成功后多退少补。
- 官方示例 1036 输入 + 18742 输出 ≈ 19.76 积分；简单图触底 10 积分。
- 同步调用最长约 570s（后端上游超时 480s）；复杂图可能接近上限，超时会自动退款。
- 输出截断（`finish_reason=length`）按失败处理并退款，换简单图或提高 `--max-new-tokens`。
- 输入图由上游重绘/矢量化，不保证逐像素还原。
