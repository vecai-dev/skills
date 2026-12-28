---
name: visionengine-video-generate-clay-render
description: "为 全能视频生成 做白模预演（previz）：把创意、分镜或参考素材拆成空间布局、人物走位、关键动作与机位设计，先产出低清白模预演视频，用户确认后再把白模视频作为参考生成正式成片。默认用 全能视频生成 自生成白模；需要精确走位时可配合 visionengine-blender 云端搭简模渲染关键帧。当用户说“先出个白模/预演/走位参考”“怕抽卡先看构图”“用白模参考生成成片”时使用。"
license: "MIT"
compatibility: "Python 3.9+（仅标准库）；需要 VEC_AI_API_KEY；精确路径另需 visionengine-blender 技能。服务地址默认 https://api.visionengine-tech.com/api/v1/video-generate"
metadata:
  author: "VisionEngine 视擎科技"
  version: "0.1.0"
  homepage: "https://www.visionengine-tech.com"
---

# 全能视频生成 白模预演

先花小钱把**空间关系、走位、动作节拍和机位**定下来，再带着白模预演去生成正式成片，减少反复抽卡。

本技能自带 `scripts/ve_video_generate.py`（与 `visionengine-video-generate` 同一 CLI），单独安装也能调用模型。提示词写法可参考 `visionengine-video-generate-pe`。

## 硬规则

1. **先确认路径**：默认走 **路径 A（全能视频生成 自生成白模）**；用户要求精确走位/固定空间关系且环境里有 `visionengine-blender` 时走 **路径 B（云 Blender 搭简模）**。不要在本机安装 Blender。
2. **白模阶段只花小钱**：用 `480P` 或 `768P`、显式 `--duration`（主力版 4–30s，默认 5s；专业版不要 `-1`，避免按 45 秒冻结）、比例与最终成片一致。提交前先 `estimate` 并告知积分。
3. **白模只负责走位与机位**：白模提示词不要写材质、品牌、精细五官和台词；这些留给正式生成。
4. **确认后再生成正式成片**：把预演视频给用户确认（或按其反馈改一版）；正式生成把预演视频作为 `--video`（`reference_video`）并配角色/场景参考图。
5. **正式生成按 `visionengine-video-generate` 硬规则执行**：先 `estimate`、带参考视频按 45 秒输入上限预扣（已知时长传 `--input-video-duration-hint`）、余额不足不降档、只轮询不重提。

## 流程

### 第 1 步：拆白模脚本

把用户输入整理成一份**白模脚本**（写进提示词前自己先想清楚）：

- 画幅与总时长（与成片一致；默认先 5–10 秒）。
- 场景：地面、墙面、门/窗/桌/床等固定物件的相对位置。
- 角色：用几何体指代（“红色人偶”“蓝色人偶”“灰色圆柱”），写明身高差和起始位置。
- 走位与动作：每镜谁从哪里走到哪里、做了什么、结果是什么。
- 机位：景别、机位位置、运镜与落点。
- 剪辑：几个镜头、各自起止时间；一镜到底就明确写“不要切镜”。

### 第 2 步：产出白模预演

**路径 A · 全能视频生成 自生成（默认）**

直接写白模风格提示词，文生或用一张手绘/草图作为首帧：

```
3D 白模预演，灰白色哑光素模，无材质、无纹理、无文字。室内客厅，灰色地面上有一张长方体和两把椅子（画面右侧）。红色人偶从左侧门口走到桌前，蓝色人偶坐在桌子另一侧。镜头 1（00:00.0–00:03.0）：门边侧向中景，固定机位看着红色人偶推门进入；镜头 2（00:03.0–00:06.0）：镜头缓慢推到桌子侧面的双人中景，红色人偶停在桌边，蓝色人偶抬头看向它。不要切到特写，不要出现真实人脸，不要字幕。
```

```bash
SK="<skill>/scripts/ve_video_generate.py"
python $SK estimate --prompt-file previz.txt --resolution 768P --duration 6 --ratio 16:9
python $SK submit   --prompt-file previz.txt --resolution 768P --duration 6 --ratio 16:9
python $SK wait --task-id <task_id> --output previz.mp4
```

需要固定初始构图时，先画一张简单的站位草图（或让用户提供），用 `--first-frame sketch.png`。

**路径 B · 云 Blender 搭简模（精确走位）**

仅当环境已安装 `visionengine-blender` 技能时使用（它的 `scripts/ve_blender.py`）：

1. 用 Blender 的 `bpy` 搭建简单几何体场景：地面、墙、门、桌等用立方体/平面，角色用胶囊/圆柱/球体并上纯色（红/蓝/灰），标注清楚谁是谁。
2. 设置与成片一致的相机位置、焦段和每个关键节拍的机位；用 `look`（低清预览）确认，再按需渲染 3–6 张关键帧构图，或按机位渲染走位帧条。
3. 把 Blender 渲染的关键帧作为 `--image`（按镜头顺序 `@图1`…`@图N`）交给 全能视频生成，写“严格按 @图N 的构图和站位，在镜头之间补全连续动作”的白模提示词，用 `reference` 模式生成连续预演视频；也可以只用这些关键帧作为后续正式生成的构图参考。
4. 会话用完按 blender 技能要求 `session close`，节省积分。

没有安装 `visionengine-blender` 时明确告诉用户，并退回路径 A，不要在本地装 Blender 或写 `bpy` 文件。

### 第 3 步：让用户确认

把预演视频路径/链接给用户，说明这一版确定了哪些走位、机位和节拍，以及哪些还可以改。用户反馈后只改有问题的镜头（重新生成整段或换更短的时长，成本最低）。

### 第 4 步：白模 → 正式成片

用正式生成把几何人偶替换成角色、场景换成真实/风格化画面，**保留白模的走位、机位和节奏**：

```bash
python $SK estimate \
  --video previz.mp4 --input-video-duration-hint 6 \
  --image hero.png --image location.png \
  --resolution 1080P --duration 6 --ratio 16:9 \
  --prompt "参考 @视频1 的走位、动作路线、机位与剪辑节奏重拍成正式画面：把白模几何人偶替换为 @图1 的角色，场景替换为 @图2 的雨夜街口，材质与光影写实。镜头顺序与动作时机与 @视频1 保持一致，不照搬白模的灰色素模外观。只有雨声和脚步声，无配乐。"
python $SK submit ...（同上参数）
python $SK wait --task-id <task_id> --output final.mp4
```

提示词先让 `visionengine-video-generate-pe` 打磨更稳。注意：

- 带 `--video` 是 `reference` 模式，**不是** `edit`；要改预演里已经拍好的画面才用 `--mode edit`。
- 参考视频输入按最多 45 秒预扣，传 `--input-video-duration-hint <预演秒数>` 收紧冻结额。
- 成片比例、时长与白模保持一致；白模是 768P 不代表成片不能 1080P/2K/4K（4K 只能 `--model pro_fast`）。

## 错误与恢复

| 情况 | 处理 |
|---|---|
| `INSUFFICIENT_CREDITS` | 把 `estimate` 的预扣额和原因告诉用户；建议先做 480P/768P 短时长白模，不要擅自改参数重试 |
| 白模走位不对 | 缩短时长、减少镜头数、把几何体颜色和位置写得更具体；必要时换路径 B |
| 白模变成写实画面 | 在提示词开头强调“3D 白模预演、灰白色哑光素模、无材质无纹理”，并删除真实光影/材质描述 |
| 正式成片不跟走位 | 在提示词里明确“参考 @视频1 的走位、机位与节奏”，把白模放在 `--video` 第一个；必要时减少参考图数量 |
| 任务失败/取消 | 已自动退款；按返回的 `error.message` 修改提示词或素材后重试 |

## 成本

- 白模建议 480P/768P、5–10 秒、显式时长：成本个位数到十几元（以 `capabilities` 与 `estimate` 为准）。
- 正式成片按最终分辨率与时长计价；带白模视频会增加输入秒数。两次都先 `estimate` 并告知用户。
- 精确路径（Blender）还会产生云端 Blender 会话/渲染积分。
