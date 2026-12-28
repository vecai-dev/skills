# 图片能力（image）

目录
- [命令总览](#命令总览)
- [generate / edit / generate-from-images](#generate--edit--generate-from-images)
- [edit-advanced](#edit-advanced)
- [layers](#layers)
- [recognize](#recognize)
- [prompt-reverse](#prompt-reverse)
- [输入图片怎么传](#输入图片怎么传)
- [常见错误](#常见错误)

## 命令总览

| 命令 | MCP 包/工具 | 返回形态 |
|---|---|---|
| `image generate` | `image-generate/generate` | 落盘图片，返回 `local_paths` |
| `image edit` | `image-generate/edit` | 落盘图片，返回 `local_paths` |
| `image generate-from-images` | `image-generate/generateFromImages` | 落盘图片，返回 `local_paths` |
| `image edit-advanced` | `image-edit/edit` | 落盘图片，返回 `local_paths` |
| `image layers` | `image-layers/decompose` | 落盘底图 + 图层 + `manifest.json`，返回 `local_paths` / `manifest_path` |
| `image recognize` | `image-recognize/visual` 或 `text` | 文本 `content` |
| `image prompt-reverse` | `image-recognize/prompt_reverse` | 提示词文本 `prompt` |

产物默认落 `./ve-output`（`--out` 可覆盖）。不要解析原始 MCP 响应，使用 CLI 的
`local_paths` / `content` / `prompt` 字段。

## generate / edit / generate-from-images

```bash
python <skill>/scripts/ve.py image generate --prompt "一只橘猫在窗台晒太阳" --aspect-ratio 9:16
python <skill>/scripts/ve.py image edit --image cat.png --prompt "把背景换成雨天"
python <skill>/scripts/ve.py image generate-from-images --image ref.png --prompt "保持风格，换成夜景"
```

- `--aspect-ratio`：`1:1 2:3 3:2 3:4 4:3 4:5 5:4 9:16 16:9 21:9`（默认 `9:16`）。
- `--image-size`：`1K | 2K | 4K`（默认 `1K`）。
- `image edit` 只接受单张 `--image`；`generate-from-images` 可重复 `--image`；`generate` 不要给。
- 竖版偶尔被上游旋转 90°；提示词显式写“竖版竖向构图、地平线保持水平”可降低概率。

## edit-advanced

```bash
python <skill>/scripts/ve.py image edit-advanced \
  --image a.png --image b.png --prompt "把两张图合成一张海报" --n 2 --size 1024*1024
```

- `--image` 1–10 张；`--n` 1–6；`--size` 形如 `1024*1024`（建议每边 512–2048）。
- `--no-prompt-extend` 关闭提示词扩写；`--watermark` 加水印；`--seed` 随机种子。
- `--negative-prompt` ≤500 字符，但**当前默认编辑模型不支持该参数**，传入会被忽略（结果里不带报错）。
- **透明背景**：结果按 PNG 原样保存，可保留 alpha 通道。没有独立的透明开关，需要在
  `--prompt` 中明确写（如“把背景换成透明背景，输出带透明通道的 PNG”），并加
  `--no-prompt-extend` 避免提示词被改写而丢掉透明要求。
- 输出目录固定为 CLI 的 `--out`（默认 `./ve-output`）。

## layers

```bash
python <skill>/scripts/ve.py image layers --image poster.png --max-layers 12 --text-recognition
```

- 把一张参考图拆成 1 张底图（元素已移除并补全背景）+ N 张透明 PNG 图层（底图 + 图层共 2–100 张，`--max-layers` 默认 12）。
- `--image` 单张；`--prompt` 可选拆分指令；`--text-recognition` 为规整文字图层返回文字内容、行位置、旋转角、近似字体样式。
- `--size`：`auto | 1K | 1.5K | 2K`（默认 `auto`）；`--output-format`：`png | jpeg` 仅影响底图，图层恒为 PNG。
- 产物写入输出目录下 `layers_<时间戳>_<随机>/`：`base.<ext>`、`layer_<z_index>_<slug>.png`、`manifest.json`
  （每个图层的 `z_index` / `name` / `description` / `bounding_box` / `text_recognition` 与本地文件路径、sha256）。
- 计费按实际返回张数（底图 + 每个图层）分档，另收输入图费用；用 `--max-layers` 控制成本，未用完的预扣自动退回。
- 图层分离是模型重绘生成，不是像素级无损抠出；需要精确排版时，文字层用 `manifest.json` 里的 `text_recognition` 重新排版。
- 结果中的图层按 `z_index` 升序排列；`base` 为底图。常见错误：上游失败 / 超时返回 502 且自动退款；`--max-layers` 超出 2–100 会被拒绝。

## recognize

```bash
python <skill>/scripts/ve.py image recognize --image photo.jpg --tool visual
python <skill>/scripts/ve.py image recognize --image chart.png --tool text
```

- `--tool` 必填：`visual`（设计元素/构图/配色）| `text`（OCR/结构化数据）。
- `--prompt` 可选；不传时用 MCP 内置默认提示词。
- 返回纯文本 `content`。

## prompt-reverse

```bash
python <skill>/scripts/ve.py image prompt-reverse --image photo.jpg --output-language zh
```

- `--output-language`：`zh | en`（默认 `en`）。
- `--user-prompt` 可选，追加自定义约束。
- 返回 `prompt` 文本。

## 输入图片怎么传

`--image` 接受：

1. `http(s)://` / `data:` URL → 原样透传；
2. 本地文件路径 → 图片生成/编辑 MCP 自行读取；CLI 对需要 URL 的图像输入会转 base64；
3. 其它字符串 → 视为用户桶内存储路径（服务端校验属主）。

图片类默认内联 base64 或直接由 MCP 读取本地文件，**不会**写入 Remotion 工作区。

## 常见错误

| 现象 | 原因与处理 |
|---|---|
| `MISSING_API_KEY` | VECSKILL 走平台授权卡；本地 / VECONLINE 先向用户询问 Key，再以 `VEC_AI_API_KEY=...` 重试 |
| `image edit` 多图报错 | 只接受单图；多图改用 `edit-advanced` |
| 400 prompt 长度错误 | `edit-advanced` 的 prompt 限 1–800 字符 |
| 502 图层分离失败 | 上游失败 / 超时，积分已自动退回；降低 `--max-layers` 后重试 |
| 402 `INSUFFICIENT_CREDITS` | 账户积分不足，先充值 |
| 413 | 输入图片过大，压缩后再传 |
| 产物方向不对 | 上游偶发旋转；重生成一次，或用提示词强调竖向构图 |
