# 素材规格（全能视频生成）

| 类型 | 数量上限 | 格式 | 时长 | 大小 | 其他 |
|---|---|---|---|---|---|
| `first_frame` / `last_frame` | 各 1 | JPEG/JPG/PNG/BMP/WEBP/HEIC/HEIF/TIFF/GIF（GIF 取首帧） | — | ≤30 MB | 边长 240–8000 px，宽高比 ≤8:1，不建议透明图 |
| `reference_image` | 50 | 同上 | — | ≤30 MB | 同上 |
| `reference_video` | 10 | MP4（H.264/H.265 + AAC/MP3）、MOV（另支持 PCM） | 单段 2–45 秒，总长 ≤45 秒 | ≤200 MB | 帧率 24–60，边长 240–4096 px，宽高比 ≤8:1；不支持 Base64 |
| `reference_audio` | 10 | WAV、MP3 | 单段 2–45 秒，总长 ≤45 秒 | ≤15 MB | — |

## 本地文件怎么传

`submit` 接受本地路径：默认 `FILE_MODE=remote` 会经后端 `/save` 上传（需要 `VE_WORKSPACE_ID`），再把 `/shared/...` 链接交给上游；`FILE_MODE=local` 把 `REMOTION_WORK_DIR` 下的路径直接映射为 `/shared` 链接。`estimate` 不会上传本地文件。

如果环境没有工作区 ID，先把素材放到任意公网可访问的 https 地址再传入。上游会主动抓取 URL，内网/需要登录的地址不可用。

## 常见拒绝原因

- 首帧/尾帧与参考图/视频/音频混用（互斥）。
- `edit` 没带参考视频、`ratio` 不是 `adaptive`、`duration` 不是 `-1`。
- `extend` 带了图片或音频，或用了非 `adaptive` 比例。
- 4K 未使用 `pro_fast`、`hdr` 配了非 4K、4K 配了 `mov`（专业版限制）。
- 素材数量、时长或大小超限；提示词超过 25,000 字。
- 视频总时长超过 45 秒（参考视频相加，或参考音频相加）。
