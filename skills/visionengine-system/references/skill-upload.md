# 上传技能包：规则与错误处理

## 包结构

```
my-skill/
├── SKILL.md              # 必须，且在包根（子目录里的不算入口）
├── references/           # 按需
├── scripts/              # 按需
└── assets/               # 按需
```

- 两种形状都接受：`my-skill/SKILL.md`（带一层顶层目录）或扁平的 `SKILL.md`。入库时统一剥掉顶层目录，桶里始终是 `SKILL.md` 在包根。
- 顶层目录名与 `SKILL.md` 的 `name` 不一致只警告，按 `name` 入库。
- `SKILL.md` 文件名大小写不敏感，入库统一为 `SKILL.md`。
- Windows 压缩包里的反斜杠路径会自动转成 `/`；压缩包里的目录条目会被忽略。
- macOS 压缩噪音（`__MACOSX/`、`._*`、`.DS_Store`）会跳过并给出一条警告，不影响导入。

## 硬性限制

| 项 | 限制 |
|---|---|
| 压缩包（传输） | ≤ 55MB |
| 整包解压后 | ≤ 50MB |
| 单个文件 | ≤ 30MB |
| 文件数 | ≤ 2000 |
| 文件路径 | 相对路径；不能为空、以 `/` 或 `\` 开头、包含 `\`、包含 `..`、以 `/` 结尾；不能重复 |
| 排除项（任意层级） | `__pycache__/`、`node_modules/`、`*.pyc` |
| 加密压缩包 | 不接受 |

文件夹上传时，CLI 打包会自动跳过 `.git/`、`__pycache__/`、`node_modules/`、`*.pyc`、`.DS_Store`、`._*`、`__MACOSX/`。直接上传 `.zip` / `.skill` 时不做改写，包里的 `__pycache__` 等会按规则被拒绝。

## SKILL.md 规则

- 必须能解析出 frontmatter（首行 `---`，并以 `---` 闭合）。
- `name`：必填，小写字母、数字、连字符，`^[a-z0-9-]+$`，≤ 64 字符，不能含 `--`，不能以 `-` 开头或结尾。它同时是技能的包标识；同一账号下不能重名。
- `description`：必填，非空，≤ 1024 字符。导入时允许 `<`、`>`。
- `compatibility`：可选，≤ 500 字符。
- 支持折叠写法（`description: >-` 后接缩进行）和引号包裹的值。
- 允许额外 frontmatter 字段（如 `version`、`tools`），会原样保留并提示平台未使用。
- 包根建议只放 `SKILL.md` 与 `references/ scripts/ assets/ evals/`；`README.md`、`CHANGELOG.md`、`icon.png` 只会警告，不会拒绝导入。
- 超过 500 行只会警告，建议拆到 `references/`。

## 三轴分类

平台给每个技能包打三轴分类（使用场景 / 行业领域 / 产物形态）。可以在 `metadata` 里预先写好，格式为中文目录标签，二级用 `> ` 连接：

```yaml
metadata:
  scene: "音视频制作 > 字幕"
  industry: "科技互联网 > 软件/互联网"
  artifact_form: "文本 > 报告"
  human_review: "不需要"
  api_key: "不需要"
  data_dependency: "需要"
```

- `scene` 与 `artifact_form` 必填（一级必须在平台目录内）；`industry` 可省略。
- 每轴最多一个一级 + 一个二级；二级必须属于对应一级；不认识的标签会被忽略并给出警告。
- 三项风控 `human_review` / `api_key` / `data_dependency` 取值只能是 `需要` 或 `不需要`。
- 文件里没有完整三轴时，服务端会先调平台分类模型补全，再写回包内 `SKILL.md` 的 `metadata`。这一步按模型用量扣用户积分；拿不到完整分类就拒绝导入，不会留下未分类的包。
- 分类目录以平台当前版本为准；写错标签不会导致整包被拒，但可能触发自动分类。

## 上传后的结果

- 新建一个状态为 `ready`、可见性为 `private` 的包，来源标记为上传；**不会自动发布** 到技能广场。
- 展示名先使用 `name`，简介取 `SKILL.md` 的 `description`；之后可在技能工坊改名称、简介、定价并发布。
- 同名包默认被拒绝，返回 `SKILL_NAME_CONFLICT`（409）。
- 写入存储失败时会删除包行和已上传对象，不留下残缺包。

## 覆盖更新（`--replace`）

`skill upload <path> --replace` 对应接口 `POST /api/v1/skills/import?replace=true`：

- 按 `SKILL.md` 的 `name` 查找当前账号的同名包：存在则**原位覆盖更新**，保留包 ID、展示名、价格、可见性、发布状态、产物示例等设置；不存在则按新包创建。
- 只更新内容派生字段：`current/` 下的文件、简介（取新 `SKILL.md` 的 `description`）、三轴分类与风控标签、`updated_at`。
- 旧包中存在但新包里没有的文件会被删除；同名文件整文件替换。
- 新 `SKILL.md` 没有完整三轴分类时会重新自动分类（消耗分类积分）。
- 已发布的包也可以覆盖更新，更新后仍是已发布状态；如需改价或改展示信息请到技能工坊操作。
- 已归档的包不能覆盖，返回 `SKILL_ARCHIVED`（409），需先在技能工坊恢复。
- 更新的 `name` 若与旧包不同，会按新名字新建一个包，旧包保留。
- 写入前会快照旧文件；上传、清理旧文件或写库任一步失败都会恢复旧文件并返回 `IMPORT_ABORTED`，旧包保持原样。

## 错误码

错误响应固定包含 `detail`、`error_code`、`retryable`，校验失败时带 `problems`，限流时带 `retry_after`。

| 错误码 | HTTP | 说明 |
|---|---|---|
| `MISSING_API_KEY` | — | CLI 本地检查：未设置 `VEC_AI_API_KEY` |
| `UNAUTHORIZED` | 401 | Key 缺失、无效或过期 |
| `AUTH_UNAVAILABLE` | 503 | 鉴权服务暂时不可用，可稍后重试 |
| `EMPTY_BODY` | 400 | 请求体为空 |
| `NOT_ZIP` | 400 | 不是有效的 zip / `.skill` |
| `EMPTY_PACKAGE` | 400 | 压缩包里没有文件 |
| `ENCRYPTED_ARCHIVE` | 400 | 压缩包加密 |
| `UNREADABLE_ARCHIVE` | 400 | 压缩包损坏或条目读不出来 |
| `ARCHIVE_TOO_LARGE` | 413 | 压缩包超过 55MB |
| `PACKAGE_TOO_LARGE` | 413 | 解压后整包超过 50MB |
| `FILE_TOO_LARGE` | 413 | 单个文件超过 30MB |
| `TOO_MANY_FILES` | 413 | 文件数超过 2000 |
| `INVALID_PACKAGE` | 400 | 整包校验未通过，`problems` 列出全部原因 |
| `TAXONOMY_REQUIRED` | 400 | 自动分类未给出完整三轴，导入取消 |
| `SKILL_NAME_CONFLICT` | 409 | 已有同名技能包，且未使用 `--replace` |
| `SKILL_ARCHIVED` | 409 | 同名技能包已归档，不能覆盖更新 |
| `IMPORT_ABORTED` | 500 | 上传 / 更新中断，已回滚（覆盖更新会恢复旧文件），可重试 |
| `RATE_LIMITED` | 429 | 上传过于频繁，按 `retry_after` 等待 |
| `INSUFFICIENT_CREDITS` / `PROVIDER_BALANCE_INSUFFICIENT` | 402 | 分类所需积分 / 上游余额不足 |
| `CLASSIFY_TIMEOUT` / `CLASSIFY_RATE_LIMITED` / 其他分类错误 | 4xx/5xx | 分类服务失败，按 `retryable` 判断是否重试 |
| `INTERNAL_ERROR` | 500 | 服务内部错误，可稍后重试 |
| `NETWORK_ERROR` | — | CLI 连不上服务，检查网络和 `VEC_AI_API_URL` |

## `--json` 输出

成功：

```json
{
  "ok": true,
  "id": "…",
  "name": "my-skill",
  "display_name": "my-skill",
  "description": "…",
  "status": "ready",
  "visibility": "private",
  "origin_type": "upload",
  "taxonomy": {"scene": ["…"], "industry": [], "form": ["…"]},
  "risk_labels": {"api_key": "不需要"},
  "warnings": [],
  "classified": false,
  "updated": false,
  "action": "created",
  "url": "https://skills.visionengine-tech.com/skills/…",
  "created_at": "…",
  "updated_at": "…"
}
```

失败（写到 stderr，退出码 1）：

```json
{
  "ok": false,
  "error": {
    "code": "INVALID_PACKAGE",
    "message": "…",
    "hint": "…",
    "problems": ["…"],
    "retryable": false
  }
}
```
