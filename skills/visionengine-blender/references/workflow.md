# 工作流与成本控制

## 1. 标准会话流程

1. `doctor`：确认 Key、上下文、服务可达；`capabilities` 看当前预设、限额、价格。
2. `estimate`：把预计使用分钟数与渲染档位换算成积分，用户明确要用高清/动画前先告知预算。
3. `session ensure`：创建或复用当前用户/工作区的唯一活动会话（预扣会话积分）。重复执行是安全的：同 `(user, sid)` 已有活动会话时直接复用，不重复预扣。
4. 分步 `exec`：每一步只做一件清晰的事（地形/建筑/材质/灯光/相机/细节），脚本执行后用 `print` 输出关键状态（对象、包围盒、面数），通过 `scene` 核对。
5. `look`：渲染低清预览并落盘，用图片工具查看（见 `look-qa.md`）；根据问题回到第 4 步。
6. `checkpoint`：每个稳定里程碑保存一个命名 checkpoint，作为回滚点。
7. `save`：导出 `.blend`（最终渲染的前置条件）。
8. `render`：用户需要成图时提交 1080p/4K 渲染（见 `pricing-limits.md` 估价）。
9. `session close`：交付前必须关闭，服务端按实际时长结算并退回未用预扣。

## 2. 写 step 脚本的建议

- 一个 step 脚本只改一个方面，尽量**幂等**：先按名字查找并复用/删除旧对象，再创建新对象，避免重复执行导致对象重叠。
- 命名对象（`Ground`、`Castle_Keep`、`Water`、`Cam_Main`、`Sun_Key`），方便后续步骤按名修改、`look --target` 取景。
- 开头可 `import bpy, bmesh, math`；`bpy`、`bmesh`、`mathutils`、`Vector`、`Matrix`、`Euler` 已预置在命名空间。
- 场景尺度统一：建议以米为单位、主体高度 1–10 左右；避免把物体建在 ±1000 之外导致相机裁剪或精度问题。
- 脚本末尾打印摘要（对象数量、关键尺寸、材质名），便于从 `exec` 的 `stdout` 判断是否成功。
- 脚本里**不要**调用 `bpy.ops.wm.quit_blender()`、`os._exit`、`sys.exit` 等退出操作；退出会被捕获但本步剩余代码不会执行。
- 单个脚本预计超过 30 秒时，拆成多个步骤，避免触发 `EXEC_TIMEOUT`（默认 45 秒）。

## 3. 迭代节奏（避免无效循环）

- 每一步改完立刻 `look` 一张（`--mode camera` 或 `--mode angles`）；对比上一张预览，确认有改善再继续。
- 同一问题连续 2–3 次预览无改善：停下来分析原因（尺度？材质输入名？灯光方向？相机裁剪？），必要时 `restore` 回滚到上一个稳定 checkpoint 再换方案。
- 早期迭代用更快参数：`--max-size 480 --samples 8 --mode camera`；构图确认后切 `--mode angles` 检查全貌或提高 `--max-size 768`。
- 只有材质/灯光需要精修时才提高 `--samples`；预览不需要追求最终画质。
- 每步 `exec`/`look` 都会刷新会话活跃时间；空闲超时（默认 300 秒）会自动关闭并结算，所以不要长时间停在半途，思考/组织大段代码前先 `checkpoint`/`save`。

## 4. 回滚、保存与会话超时

- `checkpoint` 默认名 `rev_<revision>.blend`；建议用语义名（`layout_ok`、`before_roof`）。
- `restore` 不传 `--name` 时恢复最近一个 checkpoint；恢复会丢弃 checkpoint 之后的所有修改。
- 服务端遇到 `exec` 超时或 Blender 子进程崩溃时，会在同实例内重启 Blender 并自动恢复到**最近 checkpoint**；没有 checkpoint 则会话失效（`SESSION_EXPIRED`）。
- 会话有 TTL 上限（`capabilities.session.max_ttl_seconds`，默认 1800 秒）。长时间项目分阶段：`save`（必要时 `--download`）→ `session close` → 再次 `session ensure` 继续。
- 如果用户只要 `.blend` 文件：`save --download` → 告诉用户文件路径 → `session close`。
- 如果用户要成图：`save` → `render --wait --download` → 检查预览/成图 → `session close`。
- 任务失败或被用户取消时也要 `session close`，释放会话与剩余预扣。

## 5. 预算说明模板

开始前可简短告知用户：

> 本任务预计需要约 N 分钟云端 Blender 会话（约 X 积分，会话启动时预扣 Y 积分，关闭时按实际时长多退少补）；如需要 1080p 成图，每张约 Z 积分。

渲染前：

> 将提交 P 张 1080p 成图，预计约 Q 积分（提交时预扣，未交付/失败自动退回）。是否继续？

`estimate` 输出的 `session.estimated_credits`、`render.estimated_credits`、`total_estimated_credits` 可直接引用；实际价格以 `capabilities` 当前返回为准。
