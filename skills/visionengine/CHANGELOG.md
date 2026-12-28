# 更新记录

本文件记录 visionengine 技能包的用户可见变更。版本号遵循语义化版本（`major.minor.patch`）。

## 3.0.0 — 2026-12-29

视频生成能力整体迁移至 `visionengine-video-generate` 技能包：

- 移除 `video img2video`、`video text2video`、`video style-transfer` 命令及其 MCP 映射/文档；
- 图生视频、文生视频、视频风格重绘改由 `visionengine-video-generate` 的 `img2video`、`text2video`、`style-transfer` 子命令提供，仍通过原有 MCP 包调用；
- `video` 组仅保留 `video recognize`（视频理解）；视频生成参数文档迁移为 `visionengine-video-generate/references/standard-video.md`。

## 2.10.0 — 2026-12-28

新增 `image layers`（参考图图层分离，新 MCP `@visionengine/image-layers`）：

- 把一张参考图拆成 1 张底图 + N 张透明 PNG 图层（底图 + 图层共 2–100 张，`--max-layers` 默认 12，按 `z_index` 排序）
- 每个图层带 `z_index` / `name` / `description` / `bounding_box`；`--text-recognition` 为规整文字图层返回文字内容、行位置、旋转角与近似字体样式
- 产物落 `layers_<时间戳>_<随机>/`：`base.<ext>`、`layer_<z_index>_<slug>.png`、`manifest.json`
- `--size auto|1K|1.5K|2K`、`--output-format png|jpeg`（仅影响底图，图层恒为 PNG）
- 计费按实际返回张数分档，另收输入图费用；未用完的预扣自动退回
- 同步更新 `references/image.md`、`references/mcp-commands.md`、`SKILL.md` 与 CLI

## 2.9.5 — 2026-12-28

进阶图片编辑（`image edit-advanced`）能力更新：

- 输入图片上限从 1–3 张放宽到 **1–10 张**（CLI / MCP 同步）
- 支持**透明背景 PNG 输出**（保留 alpha 通道）：在 `--prompt` 中明确要求透明背景，并加 `--no-prompt-extend` 避免提示词被改写；无独立透明参数
- `--negative-prompt` 当前默认编辑模型不支持该参数，传入会被忽略（不再生效也不报错）
- 同步更新 `references/image.md` 与 `SKILL.md` 示例

## 2.9.4 — 2026-12-17

数字人对口型（`dh lipsync`）调价与预扣口径更新：

- 单价 0.3 → 0.15 元/秒（15 积分/秒），新增**最低计费 5 秒**（75 积分）
- 提交预扣改为服务端按输入音频时长预估：`ceil(音频秒数) × 15` 积分（下限 75），探测失败回退服务端静态预扣额；提交响应新增 `prechargeBasis`、`estimatedAudioSeconds`（CLI 结果顶层同步透出）
- 同步更新 `references/digital-human.md` 的计费、预扣与额度不足说明

## 2.9.3 — 2026-12-16

修正数字人对口型（`dh lipsync`）的预扣说明：

- 移除写死的「预扣 500 积分」，改为以服务端配置为准（成功提交后响应返回 `prechargeCredits`），避免与实际预扣额不一致
- 常见错误补充 `INSUFFICIENT_CREDITS`（余额低于预扣额）说明：预扣额不等于实际成片费用，失败不会建任务也不会扣费

## 2.9.2 — 2026-12-15

调整音频旁白选型建议：

- 旁白/口播听感与情绪优先时，建议使用 `audio generate`（纯口播用干声模板 + 参考音色）
- `audio tts` 定位为逐字准确、低成本、数字人驱动和频繁改稿场景
- 同步更新 `SKILL.md`、`references/audio-subtitle.md` 与提示词模板说明

## 2.9.1 — 2026-12-15

补充音频生成能力边界与提示词指引：

- 新增 `references/audio-prompt-templates.md`：完整声场、纯口播干声、音频分轨与 6 轨复杂拆分模板，以及台词时间窗、排他声明、音效描写等铁律
- `references/audio-subtitle.md` 明确 6 分钟上限、提示词驱动特性、纯口播建议用 TTS、视频翻配不自动对口型、分轨依赖提示词定义等边界
- `SKILL.md` 参考文件列表加入音频提示词模板

## 2.9.0 — 2026-12-15

新增音频生成能力（`@visionengine/audio-generate` MCP）：

- `audio generate`：文生音频 / 多模态参考生音频（参考音频 0-6、图片 0-1、视频 0-1；音色 ID 自动规范为 `speaker://`），支持字幕与参考视频成片输出。
- `audio separate`：音频分轨，最多 6 条音轨，逐轨落盘并返回类型与说明。
- `audio dub`：视频翻配（30 种目标语言；自动翻译或按 SRT 字幕；术语/热词与人声增强）。
- `audio tts` / `audio voices` 保持不变；语音合成与创意音频生成按场景并用。

## 2.8.1 — 2026-12-14

描述与文档清理：技能与 MCP 描述统一只描述平台能力，不再出现上游供应商、模型或存储服务名称；
`matting` standalone 配合新版 MCP 可在无工作区时直接处理本地图片/视频。

## 2.8.0 — 2026-12-13

`svg` 改为同步生成（平台后端直接完成图片矢量化，按实际 token 计费）：

- **Breaking**：`svg submit` / `svg query` 合并为
  `svg generate --image <路径|URL> [--temperature 0-1] [--max-new-tokens 4096-32768] [--out <path>]`；
- 按实际 token 结算：输入 2 元/百万、输出 8 元/百万，×1.3 上浮，最低 10 积分；
  预扣 40 积分，成功后多退少补，失败自动退款；
- 输入仅支持 JPG/JPEG/PNG/BMP；返回时 MCP 已把 SVG 写入
  `--out` / `ve-output`（MCP 直接调用为 `public/images`）；
- 描述补充适用场景（风景/场景照片、人物/角色插画、书法/文字图形、科研图表/论文插图、
  CAD 工程图、建筑户型图）与效果提示（写实人像、低对比度小字）；
- 底层 MCP `@visionengine/image-to-svg@1.0.0` 工具改为 `generate`；ve-backend 改为
  `/api/v1/image-to-svg/generate`（迁移 132）；自托管 GPU 镜像与 FC 函数已删除。

## 2.7.0 — 2026-12-13

新增 `svg` 图片转可编辑 SVG（矢量化）：

- `svg submit --image <路径|URL> [--temperature 0-0.9] [--max-new-tokens 4096-30000]`：
  提交异步任务；按张计费 390 积分/张；
- `svg query --task-id <id> [--wait] [--no-download]`：查询进度与结果；
- 环境路由：VECONLINE / VECSKILL 下结果由 worker 直接写入 NAS 工作区
  `public/images/image_to_svg_<id>.svg`，不经过平台对象存储；standalone 走平台签名 URL；
- 底层 MCP：`@visionengine/image-to-svg@1.0.0`（工具 `submit` / `query`），
  ve-backend 新增 `/api/v1/image-to-svg/{submit,query,notify}`（迁移 131），
  平台后端 GPU 镜像执行推理。

## 2.6.0 — 2026-12-03

`resources` 命令组支持管理员整包上传的资源包（不按 kind 分类，标识符 + 相对路径定位）：

- `resources packs`：列出已发布资源包（标识符 / 文件数 / 总大小）；
- `resources pack-files --identifier video-shotcraft [--prefix assets/audio/]`：浏览包内文件与公开直链；
- `resources pack-download --identifier … --path assets/audio/bgm/bgm-tech-house.mp3`：下载到
  `public/resource-packs/{identifier}/…`，保留包内多级目录；
- 底层 MCP：`@visionengine/resources@1.3.0`（新增 `list_resource_packs` /
  `list_resource_pack_files` / `download_resource_pack_file`），ve-backend 新增
  `/api/v1/resource-packs`（迁移 109），ve-admin 新增「公共资源包」页。

## 2.5.0 — 2026-12-02

新增 `matting` 图片 / 视频 AI 抠像（fp32，无需降质）：

- `matting submit --image|--video`：提交异步任务；图片输出无损 RGBA PNG，
  视频默认无损单通道 FFV1 alpha `.mkv`，可选 `png_zip` / `prores4444`；
- `matting query --task-id [--wait] [--no-download]`：查询进度（`frames_done/frames_total`）
  与结果；视频上限 180 秒；
- 环境路由：VECONLINE / VECSKILL 下 MCP 自动识别工作区，结果由 worker 直接写入 NAS
  `public/images/` 或 `public/videos/`，不经过平台对象存储；standalone 仍走平台签名 URL；
- 底层 MCP：`@visionengine/video-matting@1.0.0`（已发布 npm），ve-backend 新增
  `/api/v1/video-matting/{submit,query,notify}`，独立 FC GPU 函数执行推理。

## 2.4.0 — 2026-11-30

公共资源库库存扩充（命令与接口不变）：

- 音效 99 条、背景音乐 46 条；
- 视频 155 条（含空镜/叠加/绿幕）；
- 图片 499 条（新增 303 个表情贴纸，累计 314 个）；
- Remotion 模板 21 条（MIT/Apache 开源仓库 ZIP，新增 13 个模板/模板合集）；
- 合计 1004 条 / 1694 个文件 / 约 1.8GB。

## 2.3.0 — 2026-11-30

`resources` 命令组支持开源 Remotion 模板：

- `resources search --kind template`：检索 MIT/Apache 许可的 Remotion 模板；
- `resources download` 新增默认落点 `public/templates/`，下载 ZIP 后解压使用；
- 平台新增 `template` 类型（迁移 095），从 GitHub 导入 8 个开源模板/模板合集。

## 2.2.0 — 2026-11-30

`resources` 命令组支持音效与背景音乐：

- `resources search --kind sfx`：短视频常用音效（转场 / 爆点 / 提示音 / 搞笑 / 掌声 /
  游戏 / 魔法 / 故障 / 心跳 / 恐怖 / 伤感等，中文标签检索）；
- `resources search --kind music`：背景音乐（嘻哈 / Trap / 电音 / 流行舞曲 / Lo-Fi /
  放松 / 电影感 / 搞笑 / 史诗 / Vlog 等）；
- `resources download` 新增默认落点 `public/sfx/`、`public/music/`；
- `references/resources.md` 补充音频使用示例与 Remotion `<Audio>` 用法。

平台侧同步：公共资源库新增 `sfx` / `music` 两类（迁移 094），
已导入 99 条音效 + 46 条 BGM，并补充 4 条横屏空镜 B-roll；
`@visionengine/resources` 升到 1.1.0。

## 2.1.0 — 2026-11-29

新增 `resources` 命令组（公共资源库：字体 / 图片 / 视频 / 3D）：

- `resources search` 检索公开素材（kind / query / tags / category）；
- `resources get` 查看详情与全部文件变体；
- `resources download` 下载到工作区 `public/{fonts,images,videos,models}`；
- `resources font-css` 输出 `@font-face` CSS（`--raw` 直接打印）。

底层新增 MCP 包 `@visionengine/resources`：目录走 ve-backend `/api/v1/resources`
（用户 `VEC_AI_API_KEY`，**不扣积分**），文件从公开桶 / CDN 直链下载。
生成 Remotion 工程时优先用它取字体，替代外部字体来源（避免渲染时拉外网）。

## 2.0.0 — 2026-11-13

破坏性变更：

- 传输层从“CLI 直连 HTTP”改为 **CLI → 平台 MCP（stdio）**：
  - 优先使用 PATH 上的 `ve-*`（云端预装），本地回退
    `npx -y @visionengine/<pkg>@latest`；
  - 新增零依赖 Python MCP 客户端（initialize / tools/call / tools/list）。
- 配置变量统一为 **`VEC_AI_API_KEY`**；VECSKILL 云端缺 Key
  时走平台 AskUser 授权卡（header `VEC_API_KEY_AUTH`，平台写入项目 `.env`），
  本地 / VECONLINE 由 AI 向用户询问。
- 删除 `llm chat`（无对应 MCP 包）与 `api` 直连透传。
- `video recognize submit` 改为异步 MCP 调用；CLI 默认轮询到终态以保持旧用法，
  `--no-wait` 只返回 `task_id`。
- `image edit` 明确只接受单张图；多图改用 `edit-advanced`。
- `subtitle --no-wait` 保留参数，但 MCP 内部同步轮询，无法提前返回。

新增：

- `render context` / `detect` / `wait` / `run`；支持本地 standalone、VECONLINE、VECSKILL 三种环境。
- VECSKILL 渲染支持 `artifact/{identifier}/` 与 `_{timestamp}_artifact_` 前缀；
  `--round-timestamp` 来自用户消息末尾的 `Timestamp:10 位秒`。
- `files` 新增工作区生命周期命令：`workspaces` `quota` `create` `get` `rename`
  `install` `upload-project` `save`。
- `references/mcp-commands.md`：CLI→MCP 全量映射与子进程环境契约。
- 平台侧修复：媒体 MCP 的 `/save` 补 `workspace_id`、优先用 `root_path` 拼 `/shared`；
  渲染任务对外错误脱敏。

## 1.0.0 — 2026-09-09

首个版本。

- 覆盖平台已开放的媒体 AI 能力：图片生成 / 编辑 / 识别 / 提示词反推、语音合成与音色克隆、
  字幕生成与强制对齐、图生视频 / 文生视频 / 视频风格重绘 / 视频理解、数字人对口型、
  Remotion 工作区文件管理与远端渲染、LLM 文案生成。
- 纯标准库实现（Python 3.9+，零依赖），单入口 `scripts/ve.py`。
- 配置只需平台 API Key；服务地址、渲染服务地址均为内置默认值。
- 异步任务统一 `submit` / `query` 形态，`--wait` 轮询到终态，产物自动落盘。
- 随包分发离线音色目录 `assets/voices.json`，`audio voices` 不联网、不计费。
- 附带 `references/` 六篇分域文档：图片、语音与字幕、视频、数字人、工作区与渲染、故障排查。
- 采用 MIT 许可。
