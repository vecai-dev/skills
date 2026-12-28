# visionengine-video-generate

VisionEngine（视擎科技）的视频生成技能包：既包含全能视频生成（零依赖 Python CLI，支持主力版 / 专业版 / 专业优速版：文生视频、首尾帧、多参考、视频编辑与延长，单次最长 45 秒），也包含普通视频生成（`img2video` 图生视频、`text2video` 文生视频、`style-transfer` 视频风格重绘，通过平台 MCP 调用）。

- **全能视频生成零第三方依赖**：Python 3.9+ 标准库即可；普通视频生成需要 Node.js 18+ 与 npx（或 PATH 上已有的 `ve-*` MCP 命令）。
- **成本透明**：`capabilities` 看当前价目，`estimate` 不扣费试算预扣与余额；`duration=-1`、4K、带参考视频按上限预扣，成功后多退少补，失败全额退款。
- **产物不丢**：全能视频生成由平台把结果转存用户桶，每次查询返回新签名链接，默认下载到本地。

## 安装

```bash
npx skills add vecai-dev/skills --skill visionengine-video-generate --agent claude-code --copy -y
# 或手动复制
cp -r skills/visionengine-video-generate ~/.claude/skills/visionengine-video-generate
```

也可以直接运行：

```bash
python scripts/ve_video_generate.py --help
```

## 配置

只必需一个环境变量（服务地址有默认值）：

```bash
export VEC_AI_API_KEY=<在 https://www.visionengine-tech.com/keys 获取的密钥>
```

| 变量 | 默认 | 说明 |
|---|---|---|
| `VEC_AI_API_KEY` | 无（必填） | 用户 API Key；不会写入文件、日志或输出 |
| `VEC_AI_VIDEO_GENERATE_URL` | `https://api.visionengine-tech.com/api/v1/video-generate` | 全能视频生成 服务地址覆盖 |
| `VEC_AI_API_URL` | `https://api.visionengine-tech.com` | 后端基地址，用于 `/save` 上传与 `/shared` 链接 |
| `VEC_AI_FILE_MODE` | `remote` | `remote` 经 `/save` 上传本地文件；`local` 映射 `/shared` |
| `VE_WORKSPACE_ID` | 自动注入 | `remote` 上传本地文件所需工作区（`conv-<uuid>`） |
| `VEC_AI_REMOTION_WORK_DIR` | `/vec` | `local` 模式的共享挂载根目录 |
| `VEC_AI_VIDEO_GENERATE_OUTPUT_DIR` | `ve-output` | 全能视频生成下载目录 |
| `VEC_AI_OUTPUT_DIR` | `ve-output` | 普通视频生成下载目录（`--out` 可覆盖） |

## 快速开始

```bash
SK="skills/visionengine-video-generate/scripts/ve_video_generate.py"

python $SK doctor
python $SK capabilities
python $SK estimate --prompt "一只橘猫在月光下的屋顶上奔跑" --resolution 768P --duration 5
python $SK submit   --prompt "一只橘猫在月光下的屋顶上奔跑" --resolution 768P --duration 5
python $SK wait --task-id <task_id>
```

## 命令

| 命令 | 作用 |
|---|---|
| `doctor` | 检查 Key、服务地址与连通性 |
| `capabilities` | 模型档位、限制与当前价目 |
| `estimate` | 参数校验 + 试算预扣积分与余额（不扣费、不上传） |
| `submit` | 提交异步任务，返回 `task_id` 与预扣积分 |
| `query --task-id` | 查一次状态，成功后默认下载 |
| `wait --task-id` | 每 15 秒轮询到终态，成功后下载 |
| `download --url` | 单独下载结果 URL |
| `img2video submit/query --wait` | 普通图生视频（MCP） |
| `text2video submit/query --wait` | 普通文生视频（MCP） |
| `style-transfer submit/query --wait` | 视频风格重绘（MCP） |

素材参数：`--first-frame`、`--last-frame`、`--image`（可重复）、`--video`（可重复）、`--audio-input`（可重复），支持 URL 或本地路径。其余参数见 `SKILL.md` 与 `references/`（普通视频生成见 `references/standard-video.md`）。

## 相关技能

- `visionengine-video-generate-pe`：把创意/分镜改写成结构化提示词。
- `visionengine-video-generate-clay-render`：白模预演，再把预演视频作为参考生成正式成片。
- `visionengine`：图片、音频、字幕、视频理解、数字人、抠像等其他平台能力。
