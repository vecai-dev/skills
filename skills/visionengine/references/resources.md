# 公共资源库（`resources`）

平台自建的公开素材库：字体、图片素材、视频素材、3D 模型、音效（`sfx`）、背景音乐（`music`）、
开源 Remotion 模板（`template`，MIT/Apache 许可证的 GitHub 仓库 ZIP），以及管理员整包上传的
**资源包**（不按 kind 分类，用标识符 + 包内相对路径定位）。
所有资源都在平台 CDN 上，有明确的授权字段（`license` / `licenseUrl` / `attribution` / `sourceUrl`）。

当前库存（2026-11-30）：字体 162、图片 499、视频 155、3D 22、音效 99、背景音乐 46、模板 21；
音效/BGM 来自 Mixkit（Mixkit License，免费商用、无需署名），模板为 MIT/Apache 开源 Remotion 仓库。

**为什么要用它**：生成的 Remotion 工程如果走 `@remotion/google-fonts` 或外网图库，
渲染集群访问慢、经常 404；落到工作区 `public/` 下再 `staticFile()` 引用，渲染快且可复现。

## 鉴权

所有 `resources` 命令都需要 `VEC_AI_API_KEY`（平台授权后自动注入；缺 Key 返回
`MISSING_API_KEY`）。接口**不扣积分**，只按用户限流。

## 命令

### `resources search`

```bash
python ve.py resources search [--kind font|image|video|model3d|sfx|music|template] \
  [--query 关键词] [--tags 标签1,标签2] [--category 分类] [--limit 20]
```

- `--query`：中英文均可，后端按 `pg_bigm` 做两字以上匹配，命中名称/描述/标签/署名。
- `--tags`：命中**任一**即可。
- 音效用 `--kind sfx`（短视频转场 / 爆点 / 提示音 / 搞笑 / 掌声 / 游戏 / 魔法 / 故障等）；
  背景音乐用 `--kind music`（嘻哈 / Trap / 电音 / 流行舞曲 / Lo-Fi / 放松 / 电影感等）。
- 返回 `{ total, nextCursor, items[] }`；字体条目额外有 `cssUrl`。

### `resources get`

```bash
python ve.py resources get --id-or-slug noto-sans-sc
```

返回完整元数据与 `files[]`（`role` / `format` / `url` / `bytes` / 尺寸 / 字体 `meta`）。

### `resources download`

```bash
python ve.py resources download --id-or-slug <id或slug> \
  [--file <role|format|file id>] [--target-dir <目录>] [--file-name <文件名>]
```

- 缺省下载主文件（`isPrimary`）；`--file` 可按角色选，如 `font-700-normal-latin`、`main`、`poster`。
- 默认落点按资源类型：`public/fonts/`、`public/images/`、`public/videos/`、`public/models/`、
  `public/sfx/`、`public/music/`、`public/templates/`。
- 返回 `localPath`（相对 WORKDIR）与公网 `url`；文件已带内容哈希，可长期缓存。

### `resources font-css`

```bash
python ve.py resources font-css --slug noto-sans-sc [--weights 400,700] [--subsets latin] [--raw]
```

- 默认输出 JSON（含 `css` 与 `cssUrl`）。
- `--raw` 直接打印 CSS 文本，便于 `> public/fonts/xxx.css` 或粘进样式文件。
- HTML 里也可以直接 `<link rel="stylesheet" href="{cssUrl}">`。

### `resources packs`

```bash
python ve.py resources packs
```

列出已发布资源包（`identifier` / `name` / `fileCount` / `totalBytes`）。

### `resources pack-files`

```bash
python ve.py resources pack-files --identifier video-shotcraft \
  [--prefix assets/audio/] [--limit 100] [--cursor <nextCursor>]
```

返回包内文件 `{ total, nextCursor, items[] }`，每项含 `path`（包内逻辑路径）与 `url`（公开 CDN 直链）。

### `resources pack-download`

```bash
python ve.py resources pack-download --identifier video-shotcraft \
  --path assets/audio/bgm/bgm-tech-house.mp3 [--target-dir <目录>] [--file-name <文件名>]
```

- 默认落点 `public/resource-packs/{identifier}/{path}`，保留包内多级目录。
- 返回 `localPath`（相对 WORKDIR）、`absolutePath`、`bytes`、`url`，并提示
  `staticFile('resource-packs/{identifier}/{path}')`。
- 资源包是管理员整包上传的素材，**不要**用 `search` 按 kind 查找；先 `packs` 看标识符。

## 使用约定

- 字体：下载 `.woff2` 到 `public/fonts/`，在 CSS 里写 `@font-face` 或用 `font-css` 生成的 CSS；
  Remotion 里用 `staticFile('fonts/xxx.woff2')`。
- 图片/视频：下载到 `public/images` / `public/videos`，再用 `staticFile(...)`。
- 3D：`.glb` 放 `public/models/`，交给 three.js / `@remotion/three` 加载。
- 音效/BGM：下载到 `public/sfx` / `public/music`，Remotion 里用
  `<Audio src={staticFile('sfx/xxx.wav')} />`；BGM 通常加 `volume` 压低到 0.2–0.4。
- 模板：`--kind template` 下载的是 ZIP（GitHub 仓库打包），先解压到工作区再
  `pnpm install` / `npx remotion`；授权为 MIT/Apache，需保留原仓库 LICENSE。
- 资源包：按标识符 + 包内路径下载到 `public/resource-packs/{identifier}/…`，用
  `staticFile('resource-packs/{identifier}/…')` 引用；同路径再次上传会换 URL（内容哈希）。
- 授权：商业项目也要看 `license`；需要署名时用 `attribution` 生成片尾或说明。

## 示例

```bash
# 音效：转场 / 爆点 / 提示音
python ve.py resources search --kind sfx --query 转场 --limit 10
python ve.py resources download --id-or-slug mixkit-sfx-1492      # → public/sfx/

# 背景音乐：卡点电音 / 嘻哈 / Vlog
python ve.py resources search --kind music --tags 卡点,电音
python ve.py resources download --id-or-slug mixkit-music-738     # → public/music/

# Remotion 模板：MIT 许可的开源模板 ZIP
python ve.py resources search --kind template --query 模板
python ve.py resources download --id-or-slug github-template-remotion-dev-template-three # → public/templates/

# 管理员整包上传的资源包：标识符 + 包内相对路径
python ve.py resources packs
python ve.py resources pack-files --identifier video-shotcraft --prefix assets/audio/
python ve.py resources pack-download --identifier video-shotcraft \
  --path assets/audio/bgm/bgm-tech-house.mp3  # → public/resource-packs/video-shotcraft/…
```
