# 相机与灯光

## 相机

### 基本参数

- 焦距（`cam.data.lens`，毫米，基于 36mm 传感器）：
  - 24–28mm：宽广场景、建筑外观、环境氛围；
  - 35–50mm：通用/接近人眼，产品与建筑都常用；
  - 85–135mm：产品特写、压缩背景、人像感。
- `cam.data.sensor_fit` 默认 `AUTO`；横图 16:9 与最终渲染分辨率匹配即可。
- `cam.data.clip_start`/`clip_end`：场景尺度大时注意 `clip_end` 默认 100 可能截断远景（设为 1000+）；特写小物体时 `clip_start` 调小（0.01–0.1）。
- 始终设置 `scene.camera = cam`，否则 `look --mode camera` 会自动创建临时相机（自动取景），最终 `render` 不带 `--cameras` 时必须有活动相机。

### look-at

```python
from mathutils import Vector

def aim(cam, target):
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

cam = bpy.data.objects.get("Cam_Main")
cam.location = (9, -11, 6)
aim(cam, (0, 0, 2.2))
```

### 构图

- 主体占画面 40%–70%；建筑/场景留出天空与前景层次。
- 用三分法放置视觉重心；相机稍高于主体中段（俯拍 10°–25°）通常比平视更立体。
- 机位命名语义化（`Cam_Main`、`Cam_Wide`、`Cam_Close`），最终渲染通过 `render --cameras Cam_Main,Cam_Close` 一次出多机位（最多 4 个）。
- `look --mode angles` 会自动围绕可见 mesh 的包围盒环绕拍摄（front/right/top/three_quarter），适合快速检查模型比例与结构；`--target` 可只框选主体，`--distance` 可拉远/拉近。

## 灯光

### 三点布光（通用）

| 灯 | 类型 | 位置（相对主体） | 作用 |
|---|---|---|---|
| Key 主光 | SUN 或大 AREA | 前侧上方 45° | 塑造体积与阴影方向；太阳光 `energy` 3–5、`angle` 1°–4°（角度越大阴影越软） |
| Fill 辅光 | AREA | 主光另一侧、较低 | 提亮暗部；能量约主光的 1/4–1/3（场景尺度大时面光用 200–800 W） |
| Rim 轮廓光 | AREA 或 SUN | 主体后方偏上 | 勾边、把主体从背景分离 |

```python
import bpy, math

def add_sun(name, energy, rotation_deg, color=(1, 0.96, 0.9), angle_deg=2.0):
    data = bpy.data.lights.new(name, type='SUN')
    data.energy = energy
    data.color = color
    data.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    return obj

add_sun("Sun_Key", 4.0, (52, 0, 35), color=(1.0, 0.95, 0.86))
add_sun("Sun_Rim", 1.2, (65, 0, -140), color=(0.8, 0.88, 1.0))
```

### 环境光 / 世界

- 世界背景既提供环境照明也决定可见天空/背景色；`Strength` 0.3–1.0 为宜。
- 纯色背景：`Background.Color` 设目标色、`Strength` 约 1；如背景需在相机里明亮可见，可再单独加一块背景平面并受光。
- 没有灯光时 `look` 会自动加临时三点太阳光并由自动相机取景，仅用于“先看结构”，不能替代正式布光。

### 阴影与曝光

- 最终渲染使用标准色彩管理（AgX/Filmic 视版本）；亮部发灰时先提高主光/压暗环境，而不是硬拉材质颜色。
- 玻璃/水面：Principled 的 `Roughness` 0.03–0.15 + 轻微透明度；大面积水面可加 Noise → Bump 做细微波纹。
- 夜景/室内：多用暖色小面光（`energy` 30–200）+ 低强度环境光；发光材质 `Emission Strength` 5–30 用于灯带/窗户。

## 预览与最终渲染的差异

- `look` 固定 Cycles CPU、低采样（默认 24/拼图 16，可设 1–64）、最长边 ≤768px；噪点会比最终渲染明显，属正常。
- 最终 `render` 使用 GPU Cycles（OptiX/CUDA，失败回退 CPU）、默认 96 采样 + 自适应采样 + 降噪；1080p/4K 分辨率固定。
- 预览只用于检查构图、比例、配色、明显穿插/缺失；细节噪点不要反复用预览迭代，必要时直接 `save` + 低预算渲染一张 1080p 验证。
