# visionengine-blender

VisionEngine（视擎科技）的云端 Blender 3D 技能：用一个零依赖 Python CLI，在云端有状态 Blender 会话里多轮执行 `bpy` 代码、看低清 Cycles 预览自检、checkpoint/restore、保存 `.blend`，再按需提交 1080p/4K 的 Cycles GPU 最终渲染。

- **零第三方依赖**：只需要 Python 3.9+ 标准库；不需要本机安装 Blender、Node.js 或 `npx`。
- **会话有状态**：`exec` 修改的场景会保留在远程 Blender 会话中；Skill 会自动携带 `ve_studio_sid` 做服务端会话亲和。
- **看图迭代**：`look` 用低采样 Cycles 渲染当前相机 / 多角度拼图 / 帧条并落盘为 PNG，Agent 用图片工具查看后继续改代码。
- **成本透明**：`estimate` 和 `capabilities` 展示当前积分价格；会话关闭时未使用的预扣自动退回；渲染按实际交付图片/帧结算，失败自动退款。

## 安装

```bash
# 方式一：skills CLI
npx skills add vecai-dev/skills --skill visionengine-blender --agent claude-code --copy -y

# 方式二：手动复制到技能目录
cp -r skills/visionengine-blender ~/.claude/skills/visionengine-blender
cp -r skills/visionengine-blender <项目根>/.claude/skills/visionengine-blender
```

也可以直接从本目录运行：

```bash
python scripts/ve_blender.py --help
```

## 配置

只需要一个环境变量（服务地址有默认值）：

```bash
export VEC_AI_API_KEY=<在 https://www.visionengine-tech.com/keys 获取的密钥>
```

| 变量 | 默认 | 说明 |
|---|---|---|
| `VEC_AI_API_KEY` | 无（必填） | 你的 VisionEngine API Key；绝不会被写入文件、日志或输出 |
| `VEC_AI_BLENDER_URL` | `https://blender.visionengine-tech.com` | 服务地址覆盖（本地联调/私有环境） |
| `VE_USAGE_TYPE` / `VE_WORKSPACE_ID` | 自动识别 | 与 `visionengine` 技能相同的上下文规则（`standalone` / `veconline` / `skills`、`conv-<uuid>` 工作区） |
| `VE_BLENDER_PROJECT` | cwd 目录名 | 项目名（等价于 `--project`） |
| `VEC_AI_BLENDER_OUTPUT_DIR` | 按环境 | 最终产物目录覆盖（等价于 `--output-dir`） |

云端（VECONLINE / VECSKILL）会在工作区上下文里自动注入 `VE_WORKSPACE_ID`（`conv-<uuid>`），仅用于工作区/文件上下文；`ve_studio_sid` 会话亲和键由服务端按登录用户（API Key）派生，同一用户所有工作区/产品命中同一会话实例（若环境变量显式提供 `VE_STUDIO_SID` 则透传该值）。

## 快速开始

```bash
SK="skills/visionengine-blender/scripts/ve_blender.py"

python $SK doctor                     # 检查 Key、URL、上下文并探测服务与价格
python $SK capabilities               # 预设 / 限额 / 当前价格
python $SK estimate --minutes 5 --preset 1080p
python $SK session ensure             # 开/复用会话
python $SK exec --file my_step.py     # 执行 bpy 代码（场景保留）
python $SK look --mode angles --max-size 640   # 预览图落盘到 <work_dir>/preview.png
python $SK checkpoint --name v1
python $SK save                       # 保存 .blend 供渲染/下载
python $SK render --preset 1080p --wait --download
python $SK session close              # 关闭会话并结算退款
```

运行 `python $SK <command> --help` 查看每个命令的全部参数与默认值。

## 命令一览

| 命令 | 说明 |
|---|---|
| `env` / `doctor` | 运行环境、路径、上下文与会话状态自检；`doctor` 探测服务连通性与价格 |
| `capabilities` | 预设（1080p/4k）、限额（机位/帧数/采样/会话 TTL）与当前积分价格 |
| `estimate` | 本地估算会话 + 渲染的预计积分与预扣额 |
| `session ensure/info/reset/close` | 创建或复用会话 / 查询 / 清空场景 / 关闭并结算退款 |
| `exec --file/--code` | 在会话中执行 `bpy` 代码，返回 stdout、异常 traceback、revision、耗时 |
| `scene` | 场景摘要（对象、计数、包围盒、材质、相机） |
| `look` | 低采样 Cycles 预览（camera / angles / frames），PNG 立即落盘 |
| `checkpoint` / `restore` | 场景快照与回滚（自动恢复也依赖最近 checkpoint） |
| `save [--download]` | 保存 `.blend`；有对象存储时返回签名下载 URL |
| `render` / `render-status` / `render-cancel` / `render-download` | 提交 1080p/4K 静帧或动画帧的 Cycles GPU 最终渲染、查询、取消、下载 |

## 产物目录

| 运行环境 | 工作文件（step 脚本、`.ve-blender/session.json`、`preview.png`） | 最终产物（下载的 `.blend` / 渲染图） |
|---|---|---|
| 本地（standalone） | `blender3d/<项目名>/` | `blender3d/<项目名>/out/` |
| VECONLINE | `out/<项目名>/` | 同左 |
| VECSKILL | `artifact/visionengine-blender/<项目名>/` | 同左 |

默认渲染下载目录：`<产物目录>/renders/<render_id>/`；可用 `--out` 指定。

## 示例提示词

- 在云端 Blender 里搭一个湖边城堡 3D 场景：城堡、森林山坡、沙滩、湖水、蓝天彩虹，先给我看预览图
- 用 Blender 做一张 3D 产品静物图：一个磨砂玻璃香水瓶放在圆形展台上，柔光棚拍风，先预览再出 1080p 成图
- 把这个低多边形小房子场景的屋顶改成红色，并加一盏暖色夕阳灯，看看效果
- 帮我写一段 bpy 脚本生成一套程序化城市街区，保存成 .blend 文件
- 渲染这个场景的四个机位 4K 静帧；预算大概多少积分？

## 目录结构

```
visionengine-blender/
├── SKILL.md                  # 触发描述、硬规则、工作流、命令地图、错误速查
├── README.md                 # 本文件
├── CHANGELOG.md
├── icon.png
├── scripts/                  # 零依赖 CLI（ve_blender.py + 内部模块）
├── references/               # workflow / bpy-cookbook / camera-lighting / look-qa / troubleshooting / pricing-limits
├── templates/                # 可直接 exec 的场景起步模板
└── examples/lakeside-castle/ # 验证过的完整示例（分步脚本 + run.py + 预览图）
```

## 计费说明（占位价，以服务端为准）

- **会话 `blender_session`**：按会话存续秒数计费（向上取整到秒，最低 30 秒 / 最低消费），启动时预扣 234 积分（覆盖最长 1800 秒），关闭或到期时按实际时长多退少补；空闲超过 300 秒自动关闭；`look` 预览包含在会话时长内。
- **最终渲染 `blender_render`**：按实际交付单元计费（1080p / 4K 静帧或动画帧），提交时按请求单元预扣，完成回调按实际交付结算，失败/取消/超时全额退回。
- 价格与限额全部由服务端 DB 配置并随时可调；CLI 的 `capabilities` / `estimate` 始终读取服务端当前值。详见 `references/pricing-limits.md`。

## 许可

MIT（原创实现，不包含第三方 GPL 代码或文本）。
