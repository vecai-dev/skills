# 错误排查、会话亲和与恢复

## 输出与退出码

- 成功：JSON 写 stdout，退出码 0。
- CLI/服务错误：JSON 写 stderr，退出码 1：
  ```json
  {"success": false, "error_code": "SESSION_EXPIRED", "message": "...", "retryable": true, "http_status": 410}
  ```
- `exec` 用户代码报错：仍写 stdout（含 `ok:false`、`error.{exception_type,message,traceback}`、`stdout`、`stderr`、`revision`），退出码 1；会话保持存活。
- `doctor` 不自检通过时把报告写 stdout 并以 1 退出；`render --wait` 终态为 `FAILED` 时写 stdout 并以 1 退出。

## 错误码对照

| error_code | 退出/HTTP | 可重试 | 处理 |
|---|---|---|---|
| `MISSING_API_KEY` | 1 / 401 | 否 | 按 SKILL.md 获取/授权 Key；绝不打印或写文件 |
| `INVALID_API_KEY` / `API_KEY_EXPIRED` | 401 | 否 | 提示用户更换有效 Key |
| `INSUFFICIENT_CREDITS` | 402 | 否 | 错误含 `required_credits`；提示用户充值，**不要自动重试** |
| `SESSION_ACTIVE` | 409 | 否 | 同用户在其他工作区有活动会话（`active_session_id`）；`session info`（必要时 `--session-id`）确认，或 `session close` 旧会话后再 `ensure` |
| `SESSION_STARTING` / `SESSION_CLOSING` / `SESSION_NOT_READY` | 409 | 是 | 退避 2–5 秒后重试 `session ensure` 或 `session info` |
| `SESSION_EXPIRED` | 410 | 是 | TTL/空闲超时/worker 丢失/已关闭；重新 `session ensure`，从最近 checkpoint 或已保存的 `.blend` 恢复 |
| `SESSION_NOT_FOUND` | 404 | 否 | 本地 `session.json` 记录的会话在服务端不存在（或不属于当前 Key）；运行 `session ensure` 建新会话 |
| `EXEC_TIMEOUT` | 504 | 是 | 单次代码超时；服务端已按最近 checkpoint 自动重建（无 checkpoint 则后续调用会 `SESSION_EXPIRED`）；拆分脚本重试 |
| `WORKER_TIMEOUT` | 504 | 是 | `look` 等命令超时；降低 `--max-size`/`--samples`/视角数后重试 |
| `WORKER_CRASHED` | 502 | 是 | Blender 子进程崩溃；父进程已尝试按最近 checkpoint 恢复；重试当前步骤，若 `SESSION_EXPIRED` 则重新 `ensure` |
| `WORKER_START_FAILED` / `SESSION_WORKER_UNAVAILABLE` | 503 | 是 | 服务端暂时不可用（创建会话时已自动退回预扣）；退避重试；连续失败告知用户服务异常 |
| `SERVICE_NOT_CONFIGURED` | 503 | 否 | 服务/计费配置缺失；告知用户联系平台管理员 |
| `TTL_EXCEEDS_LIMIT` | 400 | 否 | `--ttl` 超过 `max_ttl_seconds`（错误含上限）；不传或调小 |
| `UNSUPPORTED_SHADING` | 422 | 否 | 无头会话只支持 Cycles `rendered`；不要传 viewport/material/solid/wireframe |
| `INVALID_MODE` / `INVALID_VIEW` / `TARGET_NOT_FOUND` / `INVALID_FRAMES` | 400/422 | 否 | 对照 `look --help` 与 `capabilities.look` 修正参数 |
| `CHECKPOINT_NOT_FOUND` / `INVALID_CHECKPOINT` / `NO_CHECKPOINT` | 422/400 | 否 | 检查 checkpoint 名字；先 `checkpoint` |
| `BLEND_NOT_SAVED` | 400 | 否 | 提交渲染前先 `session save` |
| `INVALID_PRESET` / `INVALID_CAMERAS` / `TOO_MANY_CAMERAS` / `INVALID_FRAMES` / `TOO_MANY_FRAMES` / `INVALID_SAMPLES` | 400 | 否 | 对照 `capabilities.render` 修正预设、机位数（≤4）、帧数（≤120）、采样（8–256） |
| `RENDER_SUBMIT_FAILED` / `RENDER_SUBMIT_TIMEOUT` | 502/504 | 是 | 提交失败时预扣已自动退回，可重试 `render` |
| `RENDER_NOT_READY` / `NO_OUTPUTS`（CLI 本地） | 1 | 视状态 | 用 `render-status` 查看；PENDING 可稍后再 `render-download` |
| `RENDER_NOT_FOUND` | 404 | 否 | 检查 `--render-id` 是否属于当前 Key |
| `CANCELLED` / `TASK_TIMEOUT` / `RENDER_FAILED` | 渲染终态 error | — | 预扣已全额退回；可修正场景后重新 `render` |
| `NO_SESSION` / `NO_RENDER`（CLI 本地） | 1 | 否 | 当前项目缺少保存的状态；先 `session ensure` / `render`，或显式传 `--session-id` / `--render-id` |
| `NETWORK_ERROR` / `TIMEOUT`（CLI 本地） | 1 | 是 | 检查网络、`VEC_AI_BLENDER_URL` 或代理；GET 自动重试一次，POST 不自动重试（避免重复执行/重复预扣） |
| `DOWNLOAD_FAILED`（CLI 本地） | 1 | 视情况 | 签名 URL 可能已过期（默认 1 小时）；重新 `render-status` 取新链接，或 `save` 重新生成 |

## 会话亲和（`ve_studio_sid`）如何工作

1. 云端上下文（VECONLINE/VECSKILL）中，工作区 id 是 `conv-<uuid>`；CLI 自动把它作为 `ve_studio_sid` 请求头发送，**不需要也不能手动指定他人的 id**。
2. 服务端校验该 id 格式与归属（必须属于当前 API Key 对应的用户）；校验通过则转发给有状态会话计算实例，使其落到同一实例；未通过则丢弃并回退到用户自己的默认工作区亲和键（确定性 uuid5 兜底），不会越权。
3. standalone 没有工作区时不发送该头，服务端同样回退到默认亲和键。
4. 不要尝试通过 `curl` 直连服务或手改 `ve_studio_sid` 来“换实例”：同一用户同一时刻只有一个活动会话，且服务端会拒绝非本人工作区。

## 常见场景排查

### `exec` 返回 `ok=false`（用户代码错误）

- 读 `error.traceback` 定位行；修正脚本后重跑。会话未受损，`revision` 已递增。
- `SystemExit`（调用了 `sys.exit`/`quit`）会被捕获为错误，不会杀进程；删掉退出语句即可。
- 常见原因：`AttributeError`（节点输入名/对象属性不存在）、`KeyError`/`TypeError`（版本 API 差异）、`RuntimeError: Operator bpy.ops...`（上下文不正确，改用数据 API）。

### `look` 图片不对

- 全黑/全白/纯背景：相机方向反了、相机在物体内部、没有灯光/世界过黑、渲染进程问题（查看 `scene` 确认对象与相机）。
- 主体太小/被裁：调 `cam.location`/焦距，或 `look --mode angles --target 主体`。
- 拼图部分空：`--views` 名拼写错误或主体在某个方向被遮挡；查看返回 JSON 中 `mode/width/height/tiles/cols`。

### 会话中途断开

- 先 `session info`：若已 `settled`/`closed`，重新 `session ensure`（新会话是空场景）。
- 恢复场景：新会话里无法直接 `restore` 旧实例的本地 checkpoint；若旧会话曾 `save --download`，请在本地拿到 `.blend` 后重新建模/导入（会话容器内不能上传本地文件）。因此**重要里程碑务必 `checkpoint` + `save`**。
- 若错误是 `SESSION_EXPIRED` 但旧会话已结算：`capacity`/预算足够时重新 `ensure`；提示用户本次会话实际计费见 `session close` 返回或账单记录。

### 本地状态文件问题

- 状态文件：`<work_dir>/.ve-blender/session.json`。它只保存 `session_id`、上下文、最近 checkpoint/渲染 id，不保存 API Key。
- 换目录/换 `--project` 后找不到会话：从旧状态文件读出 `session_id`，用 `--session-id bs_...` 指定，或重新 `session ensure`（同用户/工作区会复用已有活动会话）。
- 切换了 `VEC_AI_BLENDER_URL` 后旧状态会被忽略，避免把本地会话 id 发到其他服务。

### 渲染没有下载链接

- `render-status` 的 `outputs[].download_url` 为 `null` 表示服务端对象存储未配置（本地联调模式）；生产环境返回签名 URL（默认有效期见 `download_url_expires_in_seconds`，过期后重新 `render-status` 取新链接）。

## 环境变量速查

| 变量 | 说明 |
|---|---|
| `VEC_AI_API_KEY` | 必填，用户 API Key |
| `VEC_AI_BLENDER_URL` | 服务地址覆盖（默认 `https://blender.visionengine-tech.com`） |
| `VEC_AI_BLENDER_OUTPUT_DIR` / `--output-dir` | 最终产物目录覆盖 |
| `VE_USAGE_TYPE` | `standalone` / `veconline` / `skills` 覆盖 |
| `VE_WORKSPACE_ID` / `--workspace-id` | `conv-<uuid>` 工作区（仅本人的工作区） |
| `VE_BLENDER_PROJECT` / `--project` | 项目名（工作/输出子目录） |
| `VE_BLENDER_SESSION_ID` / `--session-id` | 显式指定已有会话 id |
| `VE_BLENDER_RENDER_ID` / `--render-id` | 显式指定渲染任务 id |
| `VE_BLENDER_DEBUG=1` | 本地调试时输出未预期异常 traceback（不改变错误信封） |
