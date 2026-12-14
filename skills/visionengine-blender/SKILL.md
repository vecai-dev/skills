---
name: visionengine-blender
description: "在云端 Blender 中做 3D 建模、场景搭建与渲染：通过 VisionEngine Blender 3D 服务（有状态 Blender 3D 会话 + GPU Cycles 渲染）多轮执行 bpy 代码、看低清预览图自检、checkpoint/restore、保存 .blend，并按需提交 1080p/4K 多机位或动画帧的最终渲染。当用户要求用 Blender 建模、复刻/搭建 3D 场景、做 3D 产品图或渲染、修改 .blend 场景、写 bpy 脚本生成模型/场景/动画帧时使用本技能——即使用户没有点名 Blender，只要任务落在云端 3D 建模与渲染范围内也应使用。不适用于纯 2D 图像生成/编辑（用 visionengine 技能的 image 命令）或本地音乐制作。"
license: "MIT"
compatibility: "Python 3.9+（仅标准库，零第三方依赖）；不需要本地安装 Blender 或 Node.js；需要 VisionEngine API Key（环境变量 VEC_AI_API_KEY）；服务地址默认 https://blender.visionengine-tech.com，可用 VEC_AI_BLENDER_URL 覆盖"
metadata:
  author: "VisionEngine 视擎科技"
  version: "0.1.0"
  homepage: "https://www.visionengine-tech.com"
---

# VisionEngine Blender 3D

把云端无头 Blender 当作一个**可对话的建模工作台**：Agent 小步执行 `bpy` 代码 → `look` 取低清 Cycles 预览图用图片工具查看 → 根据画面修改代码 → `checkpoint` 保存可回滚快照 → `save` 导出 `.blend` → 需要成图时再提交 1080p/4K 的 Cycles GPU 最终渲染 → `session close` 结算并退回未用预扣。

`<skill>` 指本文件所在目录。所有命令都是零依赖 Python CLI：

```bash
python <skill>/scripts/ve_blender.py <command> [options]
```

云端 Blender 会话是一个**有状态**的远程进程（`exec` 写入的场景、对象、材质在后续 `exec`/`look`/`save` 中持续存在），Skill 通过 `ve_studio_sid` 请求头做会话亲和，自动落到同一会话实例。

## 硬规则（必须遵守）

1. **只通过 `ve_blender.py` 访问服务**：禁止绕过脚本直接 `curl` 后端，也不要假设/尝试在本地安装或调用 Blender。云端 Blender 在服务侧，本机只需要 Python 3.9+。
2. **会话亲和由脚本自动处理**：不要手动伪造、覆盖或指定他人的 `workspaceId` / `ve_studio_sid`；上下文中的 `conv-<uuid>` 会由脚本自动注入 `ve_studio_sid` 请求头。standalone 没有 workspace 时由服务端回退到你的默认亲和键。
3. **标准流程**：`doctor` → `capabilities`（看价格/限额）→ `session ensure` → 小步 `exec` → `look` 看图修正 → `checkpoint` → `save` → 按需 `render` → **`session close`**。
4. **成本透明**：
   - 会话按**实际存续秒数**计费（启动即预扣，关闭时多退少补）；`look` 预览不单独计费，但会占用会话时间。
   - 开长会话或提交最终渲染前，先运行 `estimate --minutes <预计分钟> --preset <1080p|4k>`（或查看 `capabilities`），把预计积分告知用户。
   - 用户没有明确要求高清图或动画时，只做 `look` 预览 + `save`，不要擅自提交 `render`。
5. **会话过期/丢失恢复**：遇到 `SESSION_EXPIRED` / `SESSION_NOT_FOUND` 时，在同上下文重新 `session ensure`，并优先从最近 `checkpoint` 或已 `save` 的 `.blend` 恢复；遇到 `SESSION_ACTIVE`（其他工作区有活动会话）先看 `session info` 决定是否关闭；遇到 `BUSY`/可重试错误退避重试；遇到 `INSUFFICIENT_CREDITS`（402）提示用户充值，**不要自动重试**。
6. **安全操作**：会清空/大规模改动场景前先 `checkpoint`；不要执行破坏性 shell/文件操作（`exec` 里只能操作 Blender 场景与临时文件）；不要把服务端内部路径写进给用户的回复。
7. **交付前关闭会话**：任务结束（无论成功失败）必须 `session close`；如果还想保留一个可继续的 `.blend`，先 `save` 再 `close`。不要覆盖用户已有文件；默认预览图 `preview.png` 会覆盖上一次生成的预览。

## API Key 与运行环境

只使用一个环境变量 `VEC_AI_API_KEY`（不写文件、不打印、不出现在最终回复）。

- **VECSKILL 云端工作区（`usage_type=skills`）**：不要向用户索要密钥原文。缺 Key 时按平台既有授权卡流程请求授权（`header` 为 `VEC_API_KEY_AUTH`）；用户同意后 `VEC_AI_API_KEY` 写入当前项目 `.env`，本轮在同一条 Bash 调用里先 `set -a; . ./.env; set +a` 再执行命令，下一轮起平台自动注入。
- **本地 / VECONLINE**：缺 Key 时向用户询问，并告知获取地址 `https://www.visionengine-tech.com/keys`；拿到后在该命令前设置环境变量重试。
- 服务地址默认 `https://blender.visionengine-tech.com`，可用 `VEC_AI_BLENDER_URL` 覆盖（本地联调时使用）。

## 先做环境自检

```bash
python <skill>/scripts/ve_blender.py doctor
```

`doctor` 检查 Python、Key 是否存在（只显示是否存在）、服务 URL、上下文（`usage_type=standalone|veconline|skills`、`workspace_id`）、亲和头策略，并探测 `GET /capabilities` 返回当前价格与限额。`ok=false` 时读 `checks` 里的失败项与 `error_code`：

| 情况 | 处理 |
|---|---|
| `MISSING_API_KEY` | 按上一节获取/授权 Key，不要继续 |
| `SERVICE_NOT_CONFIGURED` / 5xx | 提示用户服务暂不可用并稍后重试；不要绕过脚本 |
| `NETWORK_ERROR` / `TIMEOUT` | 检查网络或代理后重试，重试前先 `session ensure` 确认会话仍在 |
| 服务可达 | 继续 `capabilities` 或 `estimate`，然后 `session ensure` |

`env` 命令只显示本地上下文/路径/已保存会话，不发网络请求（加 `--probe` 才探测服务）。

## 命令地图

所有命令支持 `--help`。通用开关：`--base-url`、`--usage-type`、`--system`、`--workspace-id`、`--project`、`--workspace-root`、`--output-dir`、`--session-id`。

| 命令 | 作用 |
|---|---|
| `env [--probe]` / `doctor [--no-probe]` | 本地上下文/路径自检；`doctor` 探测服务与价格 |
| `capabilities` | 预设、分辨率/采样/机位/帧数上限、会话与渲染的当前积分价格（来自服务端 DB 配置） |
| `estimate --minutes 5 --preset 1080p [--cameras 1] [--frames 0]` | 本地估算会话 + 渲染预计积分和预扣额（调用 `/capabilities`） |
| `session ensure [--ttl 秒]` | 创建或复用当前 `(user, ve_studio_sid)` 的会话；保存状态到 `.ve-blender/session.json` |
| `session info` / `reset` / `close [--save]` | 查询会话（状态、到期时间、revision、预扣）/ 清空场景 / 关闭并结算退款 |
| `exec --file step.py` / `exec --code "..." [--timeout 秒]` | 在常驻 Blender 会话里执行 `bpy` 代码，返回 `stdout`、`stderr`、异常 `traceback`、`revision`、`elapsed_ms` |
| `scene` | 场景摘要：对象清单、类型计数、顶点/面数、包围盒、材质、相机、revision |
| `look --mode camera\|angles\|frames [--out preview.png]` | 用当前相机或自动取景/帧条渲染低采样 Cycles 预览并**立即落盘 PNG**；返回路径与尺寸（不含 base64） |
| `checkpoint [--name 名字]` | 保存可回滚快照（含最近 checkpoint 指针，供崩溃自动恢复） |
| `restore [--name 名字]` | 恢复到指定 checkpoint（不传 `--name` 用最近一个） |
| `save [--filename scene.blend] [--download [--out 目录]]` | 导出 `.blend` 快照（渲染必需先 `save`）；`--download` 用签名 URL 下载到本地 |
| `render --preset 1080p\|4k [--cameras A,B] [--frames 1,12] [--samples N] [--device auto\|gpu\|cpu] [--wait] [--download [--out 目录]]` | 提交最终 Cycles GPU 渲染（异步、单独预扣）；`--wait` 轮询到终态，`--download` 下载全部产物 |
| `render-status [--render-id ID]` | 查询渲染状态/交付单元/签名下载 URL（默认最近一次提交的渲染） |
| `render-cancel [--render-id ID]` | 取消 PENDING 渲染并全额退回预扣 |
| `render-download [--render-id ID] [--out 目录]` | 下载已完成渲染的全部产物 |

### `look` 参数

- `--mode camera`：用场景当前相机（没有相机时自动取景）；`--mode angles`：自动取景围绕主体的多视角拼图；`--mode frames`：沿动画帧生成帧条拼图（默认取 `frame_start..frame_end` 的 6 帧）。
- `--max-size`（200–768，默认 768）、`--samples`（1–64）控制预览清晰度与耗时；迭代早期用 `--max-size 480 --samples 8` 更快。
- `--mode angles` 可配 `--views front,three_quarter,top,right`（可用：`front/back/left/right/top/three_quarter`，最多 6 个）或 `--target Obj1,Obj2` 限定取景对象、`--distance` 指定距离。
- `--mode frames` 可配 `--frames 1,24,48` 或 `--frame-count 6`、`--view camera|three_quarter|[x,y,z]`。
- 仅支持 Cycles（`--shading rendered`，默认）；无头会话不支持 EEVEE/视口截图，传其他值会返回 `UNSUPPORTED_SHADING`。
- 预览不会改变场景相机、帧或渲染设置；临时相机/灯光/world 渲染后自动清理。

### `exec` 约定

- 代码在持久命名空间中执行，预置 `bpy`、`bmesh`、`mathutils`、`Vector`、`Matrix`、`Euler`，可直接 `print(...)` 输出调试信息（`stdout` 最多约 24k 字符）。
- 用户代码抛异常（含 `sys.exit()`）不会终止会话：命令仍返回 JSON，`ok=false` 且带 `error.{exception_type,message,traceback}`，CLI 退出码为 1；修正代码后继续即可。
- 单次默认最长 45 秒（上限由 `capabilities.session.exec_timeout_seconds` 给出）；超时返回 `EXEC_TIMEOUT`，会话自动按最近 checkpoint 恢复（没有 checkpoint 时会话失效）。耗时建模请拆成多个小步骤脚本。
- 不要在 `exec` 里写死本机路径或依赖外部资源；需要贴图/纹理时优先生成程序化材质，或用 `bpy.data.images.new` 在内存中生成。

### `render` 与 `save`

- 最终渲染**必须**先从会话 `save` 出 `.blend`（否则 `BLEND_NOT_SAVED`）；渲染在独立 GPU 实例上跑，不占用会话。
- 预设：`1080p`（1920×1080，默认 96 采样，去噪）与 `4k`（3840×2160）。`--cameras` 最多 4 个机位；`--frames` 最多 120 帧（动画按帧计费）；`--samples` 8–256。
- 不带 `--frames` 是静帧（unit `1080p` / `4k`）；带 `--frames` 是动画帧（unit `frame_1080p` / `frame_4k`），输出命名 `<相机>_fNNNN_<preset>.png`。
- 提交时按请求单元预扣积分；完成回调按**实际交付单元**结算（失败/取消/超时全额退回）。`--wait` 返回 `status=SUCCEEDED|FAILED`；`FAILED` 时 CLI 退出码 1，但预扣已自动退回。
- 下载文件名与产物名一致；同名不覆盖（自动加 `-1` 后缀）。

## 核心工作流

```bash
SK="<skill>/scripts/ve_blender.py"

# 1) 自检与估价
python $SK doctor
python $SK capabilities
python $SK estimate --minutes 5 --preset 1080p

# 2) 开/复用会话（一个用户同一时刻只有一个活动会话）
python $SK session ensure
python $SK session info

# 3) 小步建模 + 看图迭代
python $SK exec --file steps/01_base.py
python $SK look --mode camera --max-size 640
#   → 用图片工具读取返回的 path（默认 <work_dir>/preview.png），按 references/look-qa.md 检查
python $SK exec --file steps/02_details.py
python $SK look --mode angles --views front,three_quarter,top,right --max-size 640

# 4) 可回滚点与保存
python $SK checkpoint --name good_v1
python $SK exec --file steps/03_risky.py
#   不满意：python $SK restore --name good_v1
python $SK scene                 # 核对对象/包围盒/rev
python $SK save                  # 或 save --download 取回 .blend

# 5) 最终渲染（用户明确需要成图时；先告知预计积分）
python $SK render --preset 1080p --wait --download
python $SK render --preset 1080p --cameras Main,Close --wait --download
python $SK render --preset 1080p --cameras Main --frames 1,12,24 --wait

# 6) 结算收尾（必须）
python $SK session close
```

### 迭代节奏建议

- **先搭骨架（场景/尺度/相机），再调材质/灯光，最后补细节**；每一步脚本保持幂等或可被 `checkpoint/restore` 回滚。
- 一个步骤改完立刻 `look` 一张看效果；不要让未验证的大段代码一次性堆上去。**每步最多连续看 2–3 张预览**，没改善就回滚换思路。
- 每次 `exec`/`look` 都会刷新会话活跃时间；空闲超过 `idle_timeout_seconds`（默认 300s）会自动关闭并结算，长时间思考前可先 `checkpoint`/`save`。
- 会话 TTL 上限默认 1800s（`capabilities.session.max_ttl_seconds`）。需要超长制作时，规划好阶段：`save`（必要时 `--download`）后 `close`，再 `session ensure` 新会话继续。
- 交付前：`session close`。如果用户只要一个模型/场景文件，`save --download` 后再 `close`。

## 产物目录与环境

| usage_type | 工作目录（脚本/状态/预览） | 最终产物目录（下载的 `.blend`/渲染图） |
|---|---|---|
| `standalone` | `<cwd>/blender3d/<项目名>/` | `<cwd>/blender3d/<项目名>/out/` |
| `veconline` | `<workspace>/out/<项目名>/` | 同工作目录 |
| `skills` | `<workspace>/artifact/visionengine-blender/<项目名>/` | 同工作目录 |

- 项目名默认取 cwd 目录名，可用 `--project <名字>` 指定；`--output-dir` 可覆盖最终产物目录。
- 会话状态保存在 `<工作目录>/.ve-blender/session.json`（只存 `session_id`、上下文、最近 checkpoint/渲染 id，**绝不保存 API Key**）。
- 默认预览图：`<工作目录>/preview.png`（每次 `look` 覆盖）；`look --out <路径>` 写到指定位置且不覆盖已有文件（自动重命名）。
- 最终渲染图默认下载到 `<产物目录>/renders/<render_id>/`（或 `--out` 指定目录）。
- 不要把项目/产物写进技能目录；不要写 `/tmp`。

## 错误处理速查

| error_code | HTTP | 含义与处理 |
|---|---|---|
| `MISSING_API_KEY` / `INVALID_API_KEY` / `API_KEY_EXPIRED` | 401 | 按环境说明获取/更新 Key；不要重试同一个坏 Key |
| `INSUFFICIENT_CREDITS` | 402 | 余额不足以覆盖预扣（错误里带 `required_credits`）；提示用户充值，**不自动重试** |
| `SESSION_ACTIVE` | 409 | 另一工作区有活动会话（带 `active_session_id`）；`session info` 查看后决定是否 `session close` |
| `SESSION_STARTING` / `SESSION_CLOSING` | 409 | 会话正在启动/关闭结算，退避重试 `session ensure` 或 `session info` |
| `SESSION_EXPIRED` / `SESSION_NOT_FOUND` | 410 / 404 | 会话已到 TTL、空闲超时、worker 丢失或被关闭；重新 `session ensure`，从最近 checkpoint/已 save 的 `.blend` 恢复 |
| `EXEC_TIMEOUT` | 504 | 单次代码超过超时；服务端已按最近 checkpoint 重建会话，拆小脚本重试（无 checkpoint 时会话失效） |
| `WORKER_START_FAILED` / `WORKER_CRASHED` | 503 / 502 | 可重试（退避后 `session ensure`）；持续失败告知用户服务异常 |
| `UNSUPPORTED_SHADING` | 422 | 预览只支持 Cycles rendered；不要传 viewport/material/solid/wireframe |
| `CHECKPOINT_NOT_FOUND` / `NO_CHECKPOINT` | 422 / 400 | 检查名字或先 `checkpoint` |
| `BLEND_NOT_SAVED` | 400 | 提交渲染前先 `session save` |
| `INVALID_PRESET` / `INVALID_CAMERAS` / `INVALID_FRAMES` / `INVALID_SAMPLES` | 400 | 对照 `capabilities` 修正参数（预设、机位数、帧数、采样范围） |
| `RENDER_SUBMIT_FAILED` | 502 | 渲染任务提交失败，预扣已自动退回；退避后重试 |
| `RENDER_NOT_READY` | —（本地） | 渲染未完成/失败，等 `SUCCEEDED` 再下载 |
| `NO_SESSION` / `NO_RENDER` / `NO_CHECKPOINT`（CLI 本地） | — | 缺少状态，先运行对应创建命令 |

CLI 错误以 JSON 写到 stderr（退出码 1）：`{success:false, error_code, message, retryable, ...}`；成功结果写到 stdout（JSON）。`exec` 用户代码报错时 JSON 写到 stdout 且退出码为 1。详细排查见 `references/troubleshooting.md`。

## 参考文件

1. [工作流与成本控制](references/workflow.md)
2. [bpy 速查与版本兼容](references/bpy-cookbook.md)
3. [相机与灯光](references/camera-lighting.md)
4. [预览图自检清单（look-qa）](references/look-qa.md)
5. [错误排查与亲和/会话恢复](references/troubleshooting.md)
6. [计费与限额](references/pricing-limits.md)

起步模板在 `templates/`（`product_studio.py`、`procedural_building.py`、`landscape_base.py`，均可直接 `exec --file`）。完整示例见 `examples/lakeside-castle/`（分步脚本 + `run.py` + 已验证预览图）。

```non-md
- [CLI 入口](scripts/ve_blender.py)
- [HTTP 客户端](scripts/_client.py)
- [上下文解析](scripts/_context.py)
- [项目目录与会话状态](scripts/_project.py)
- [env/doctor/capabilities/estimate](scripts/_cmd_env.py)
- [session/exec 命令](scripts/_cmd_session.py)
- [scene/look/checkpoint/restore/save](scripts/_cmd_scene.py)
- [render 命令](scripts/_cmd_render.py)
- [工具函数](scripts/_util.py)
```

## 已知限制

- 会话是 CPU 上的无头 Blender：`look` 仅支持 Cycles 低采样预览，不支持 EEVEE、视口截图、实时交互视口；大场景预览请控制 `--max-size`/`--samples`。
- 最终渲染 v1 支持 1080p / 4K 静帧、多机位（≤4）与 PNG 帧序列（≤120 帧/请求），不直接合成 MP4；需要动画视频时下载帧序列后另行处理。
- 同一用户同一时刻只允许 1 个活动会话（`max_concurrent_sessions=1`）；超长制作请分段 `save` → `close` → 重新 `ensure`。
- 价格/限额以服务端 `/capabilities` 返回为准（当前版本价格为上线校准前的占位值）。
- 本技能为原创实现（MIT），不包含也不依赖任何第三方 GPL 代码。
