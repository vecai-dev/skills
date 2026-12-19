---
name: visionengine-system
description: "与 VisionEngine（视擎）平台系统功能交互。当前支持把本地技能包（文件夹、.zip 或 .skill）上传到 VEC AI Skills 的「我的技能」，创建为未发布的私有技能包；同名包可用 --replace 覆盖更新，缺分类时自动补全三轴分类。当用户说「上传技能包」「把这个技能传到我的技能」「重新上传 / 更新技能包」「导入到技能工坊」「上传到 VEC AI Skills」时使用。不负责发布上架、改价、编辑已上传的技能包或运行技能；这些请到 https://skills.visionengine-tech.com 操作。"
license: "MIT"
compatibility: "Python 3.9+（仅标准库，零第三方依赖）；需要 VisionEngine API Key（环境变量 VEC_AI_API_KEY）；服务地址默认 https://api.visionengine-tech.com，可用 VEC_AI_API_URL 覆盖"
metadata:
  author: "VisionEngine 视擎科技"
  version: "0.2.0"
  homepage: "https://www.visionengine-tech.com"
---

# VisionEngine System

通过零依赖 CLI 调用 VisionEngine 平台系统接口。本期只有一项功能：把技能包上传到当前账号的「我的技能」。

```bash
python <skill>/scripts/ve_system.py <command> [options]
```

`<skill>` 指本文件所在目录。

## 硬规则

1. **只走 `ve_system.py`**：不要用 curl 或自己拼 Supabase 请求；接口在 ve-backend，用用户的 `VEC_AI_API_KEY` 鉴权。
2. **只上传 / 更新，不发布**：新上传的包是「未发布 / 私有」，不会出现在技能广场；更新已发布的包只替换内容，不改变其发布状态与价格。不要声称已经发布或上架。
3. **不擅自改用户的包**：校验失败、重名或分类失败时，把原因如实告诉用户，不要自行改 `name`、删文件或用别的包名重试；等用户确认要改什么。
4. **默认同名不覆盖**：不加 `--replace` 时同名包返回 409。只有用户明确要求覆盖 / 重新上传更新时才加 `--replace`；覆盖会删除旧包中不再存在的文件，但保留包 ID、展示名、价格、可见性与发布状态。已归档的包不能覆盖。
5. **分类会消耗积分**：SKILL.md 没有完整三轴分类（`scene` / `artifact_form`）时，平台会用用户账号调用模型分类并按量扣积分；上传前置的本地校验不扣费，缺分类的分类失败不建包。告知用户这一行为，但不要报具体积分数字（以平台账单为准）。
6. **密钥只放环境变量**：不打印、不写入文件、不出现在命令输出或最终回复里。
7. **失败不盲目重试**：网络中断或 `IMPORT_ABORTED` 会回滚，可以重试一次；`INVALID_PACKAGE` / `SKILL_NAME_CONFLICT` / `INSUFFICIENT_CREDITS` 重试也不会成功，必须先解决原因。

## 环境

- `VEC_AI_API_KEY`（必需）：在 https://www.visionengine-tech.com/keys 获取。
- `VEC_AI_API_URL`：服务地址覆盖，默认 `https://api.visionengine-tech.com`。

先自检：

```bash
python <skill>/scripts/ve_system.py doctor
```

## 上传技能包到「我的技能」

```bash
# 上传一个技能文件夹（文件夹里直接有 SKILL.md，或只含一个技能子目录）
python <skill>/scripts/ve_system.py skill upload ./my-skill

# 上传 .zip / .skill（平台导出或自己打的包）
python <skill>/scripts/ve_system.py skill upload ./my-skill.zip

# 同名技能包已存在时覆盖更新（保留包 ID、展示名、价格、发布状态等设置）
python <skill>/scripts/ve_system.py skill upload ./my-skill --replace

# 给 Agent 读取的结构化结果
python <skill>/scripts/ve_system.py skill upload ./my-skill --json
```

成功的文本输出包含包名、包 ID、三轴分类、需要留意的提示（如果有）和技能详情链接
`https://skills.visionengine-tech.com/skills/<id>`；`--json` 输出
`{"ok": true, "id", "name", "url", "taxonomy", "warnings", "classified", "updated", "action", ...}`。
`updated=false / action=created` 表示新建，`updated=true / action=updated` 表示覆盖更新。
把链接给用户，并说明包已进入「我的技能」；新建的包尚未发布，覆盖更新不会改变原包的发布状态。

### 支持的输入

- **文件夹**：CLI 会按 `{文件夹名}/…` 打成一个 `.skill`（zip）。自动跳过 `.git/`、`__pycache__/`、`node_modules/`、`*.pyc`、`.DS_Store`、`._*` 和 `__MACOSX/`。
- **`.zip` / `.skill`**：原样上传。保留顶层目录名；`SKILL.md` 大小写不敏感；支持 Windows 反斜杠路径。
- 包根必须有 `SKILL.md`；标识 `name` 必须是小写 kebab-case（`^[a-z0-9-]+$`，≤64 字符）；单文件 ≤30MB、整包 ≤50MB、最多 2000 个文件。

完整规则和分类说明见 [references/skill-upload.md](references/skill-upload.md)。

## 错误与恢复

| 错误码 | 含义 | 处理 |
|---|---|---|
| `MISSING_API_KEY` | 没设置 `VEC_AI_API_KEY` | 让用户配置环境变量后重试，不要索要 Key 明文 |
| `UNAUTHORIZED` | Key 无效或已过期 | 让用户到 https://www.visionengine-tech.com/keys 检查或重新生成 |
| `INVALID_PACKAGE` | 包结构或 SKILL.md 不合规 | 按输出里的 `problems` 逐条修改后重传；不要自行改包 |
| `SKILL_NAME_CONFLICT` | 已有同名技能包且未加 `--replace` | 用户确认要覆盖时加 `--replace` 重试；否则修改 `SKILL.md` 的 `name` |
| `SKILL_ARCHIVED` | 同名包已归档，不能覆盖 | 请用户先在技能工坊恢复该包 |
| `TAXONOMY_REQUIRED` | 自动分类没有给出完整三轴 | 请用户在 SKILL.md 的 `metadata` 补 `scene` / `artifact_form`（格式见参考文档），或稍后重试 |
| `INSUFFICIENT_CREDITS` | 分类所需积分不足 | 告知用户充值后再上传；不要绕过分类 |
| `RATE_LIMITED` | 上传过于频繁 | 按 `retry_after` 等待后再试 |
| `ARCHIVE_TOO_LARGE` / `PACKAGE_TOO_LARGE` / `FILE_TOO_LARGE` / `TOO_MANY_FILES` | 体积或文件数超限 | 删掉不需要的素材或拆分技能包 |
| `IMPORT_ABORTED` | 上传 / 更新中断，已自动回滚（覆盖更新会恢复旧文件） | 确认网络后重试一次；不会留下残缺包 |
| `NETWORK_ERROR` / `INTERNAL_ERROR` | 网络或服务异常 | 稍后重试；如仍失败，把错误码告诉用户 |

## 参考

- [references/skill-upload.md](references/skill-upload.md)：打包结构、校验规则、三轴分类写法、覆盖更新语义、全部错误码。
