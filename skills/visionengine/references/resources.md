# 公共资源库（`resources`）

平台自建的公开素材库：字体、图片素材、视频素材、3D 模型。所有资源都在平台 CDN 上，
有明确的授权字段（`license` / `licenseUrl` / `attribution` / `sourceUrl`）。

**为什么要用它**：生成的 Remotion 工程如果走 `@remotion/google-fonts` 或外网图库，
渲染集群访问慢、经常 404；落到工作区 `public/` 下再 `staticFile()` 引用，渲染快且可复现。

## 鉴权

所有 `resources` 命令都需要 `VEC_AI_API_KEY`（平台授权后自动注入；缺 Key 返回
`MISSING_API_KEY`）。接口**不扣积分**，只按用户限流。

## 命令

### `resources search`

```bash
python ve.py resources search [--kind font|image|video|model3d] \
  [--query 关键词] [--tags 标签1,标签2] [--category 分类] [--limit 20]
```

- `--query`：中英文均可，后端按 `pg_bigm` 做两字以上匹配，命中名称/描述/标签/署名。
- `--tags`：命中**任一**即可。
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
- 默认落点按资源类型：`public/fonts/`、`public/images/`、`public/videos/`、`public/models/`。
- 返回 `localPath`（相对 WORKDIR）与公网 `url`；文件已带内容哈希，可长期缓存。

### `resources font-css`

```bash
python ve.py resources font-css --slug noto-sans-sc [--weights 400,700] [--subsets latin] [--raw]
```

- 默认输出 JSON（含 `css` 与 `cssUrl`）。
- `--raw` 直接打印 CSS 文本，便于 `> public/fonts/xxx.css` 或粘进样式文件。
- HTML 里也可以直接 `<link rel="stylesheet" href="{cssUrl}">`。

## 使用约定

- 字体：下载 `.woff2` 到 `public/fonts/`，在 CSS 里写 `@font-face` 或用 `font-css` 生成的 CSS；
  Remotion 里用 `staticFile('fonts/xxx.woff2')`。
- 图片/视频：下载到 `public/images` / `public/videos`，再用 `staticFile(...)`。
- 3D：`.glb` 放 `public/models/`，交给 three.js / `@remotion/three` 加载。
- 授权：商业项目也要看 `license`；需要署名时用 `attribution` 生成片尾或说明。
