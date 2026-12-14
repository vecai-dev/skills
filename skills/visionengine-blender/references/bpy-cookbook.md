# bpy 速查与版本兼容（云端无头 Blender）

服务端在容器镜像中固定无头 Blender 版本（当前为 5.3.1，与开发验证的 5.3 系列一致）。`exec` 返回的 `scene.blender_version` / 会话 `blender_version` 可查看当前实例版本。以下写法在 5.3+ 均可用；不确定的属性先 `hasattr` 或 `try/except` 保护。

## 1. 起步：空场景与基础检查

```python
import bpy, bmesh, math

scene = bpy.context.scene
print("objects:", [(o.name, o.type) for o in scene.objects])
print("version:", bpy.app.version_string)
```

会话启动/`reset` 后是**空场景**（`use_empty=True`）：没有默认立方体、相机、灯光和 world，需要自己创建。

## 2. 创建对象：优先数据 API

用 `bpy.ops.mesh.primitive_*` 在无头模式也可用，但数据 API 更可控、不依赖上下文：

```python
def add_mesh(name, verts, faces, material=None, location=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if material:
        obj.data.materials.append(material)
    return obj

# 正方体
s = 0.5
verts = [(x, y, z) for x in (-s, s) for y in (-s, s) for z in (-s, s)]
faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
cube = add_mesh("Box", verts, faces, location=(0, 0, 0.5))
```

常用 `bpy.ops`（后台可用，需在正确上下文）：

```python
bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
obj = bpy.context.active_object
obj.name = "MyCube"
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=2, location=(2, 0, 1))
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.2, radius2=0.0, depth=1.5, location=(0, 0, 3))
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(0, 2, 1))
```

修改几何体后调用 `bpy.context.view_layer.update()`（服务端 `scene` 与 `look` 会自动更新，但脚本里需要读取 `matrix_world`/`bound_box` 时手动更新）。

删除旧对象（幂等脚本）：

```python
for name in ["Roof", "Tower"]:
    obj = bpy.data.objects.get(name)
    if obj:
        bpy.data.objects.remove(obj, do_unlink=True)
```

## 3. bmesh 建模（倒角、挤出、细分）

```python
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=2.0)
bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=0.08, segments=2, affect='EDGES')
# 选中顶面挤出
top = [f for f in bm.faces if f.normal.z > 0.9]
res = bmesh.ops.extrude_face_region(bm, geom=top)
verts = [v for v in res["geom"] if isinstance(v, bmesh.types.BMVert)]
bmesh.ops.translate(bm, verts=verts, vec=(0, 0, 0.6))
mesh = bpy.data.meshes.new("BeveledMesh")
bm.to_mesh(mesh); bm.free()
obj = bpy.data.objects.new("Beveled", mesh)
bpy.context.scene.collection.objects.link(obj)
```

修改器也可用（渲染时自动生效，无需应用）：

```python
mod = obj.modifiers.new("Bevel", "BEVEL")
mod.width = 0.05
mod.segments = 2
```

## 4. 材质（Principled BSDF）

不同版本 Principled BSDF 的输入名有变化（如 4.x 的 `Specular IOR Level`、`Emission Color`、`Emission Strength`）。写一个安全查找函数：

```python
def make_material(name, color=(0.8, 0.8, 0.8), roughness=0.5, metallic=0.0,
                  emission=None, emission_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs[0], out.inputs[0])

    def set_in(names, value):
        for key in names:
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = value
                return True
        return False

    set_in(["Base Color"], (*color, 1.0))
    set_in(["Roughness"], roughness)
    set_in(["Metallic"], metallic)
    set_in(["Alpha"], alpha)
    if emission is not None:
        set_in(["Emission Color", "Emission"], (*emission, 1.0))
        set_in(["Emission Strength"], emission_strength)
    if alpha < 1.0:
        try:
            mat.blend_method = 'BLEND'
        except Exception:
            pass
    return mat

mat_red = make_material("RedPaint", color=(0.6, 0.05, 0.03), roughness=0.35)
obj.data.materials.append(mat_red)
```

程序化纹理节点（无需外部贴图文件）：

```python
mat = make_material("NoiseGlass", color=(0.7, 0.8, 0.9), roughness=0.15)
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 8.0
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.05, 0.1, 0.2, 1)
ramp.color_ramp.elements[1].color = (0.7, 0.8, 0.9, 1)
nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
```

注意：`ShaderNodeTexNoise` 的 `Fac`/`Fac` 输出名在 4.x 仍为 `Fac`（部分版本为 `Fac` 与 `Color`）；若报错可打印 `[o.name for o in noise.outputs]` 确认。

## 5. 相机与跟踪（look-at）

```python
def look_at(obj, target):
    from mathutils import Vector
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

cam_data = bpy.data.cameras.new("Cam_Main")
cam_data.lens = 35
cam_data.clip_start = 0.1
cam_data.clip_end = 1000
cam = bpy.data.objects.new("Cam_Main", cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.location = (8, -10, 6)
look_at(cam, (0, 0, 2))
bpy.context.scene.camera = cam
```

## 6. 灯光

```python
sun_data = bpy.data.lights.new("Sun_Key", type='SUN')
sun_data.energy = 3.5
sun_data.angle = math.radians(2.0)
sun = bpy.data.objects.new("Sun_Key", sun_data)
bpy.context.scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(35))

area_data = bpy.data.lights.new("Area_Fill", type='AREA')
area_data.energy = 300
area_data.size = 4
area = bpy.data.objects.new("Area_Fill", area_data)
bpy.context.scene.collection.objects.link(area)
area.location = (-4, -4, 5)
look_at(area, (0, 0, 1))
```

世界背景与天空（程序化渐变/纯色）：

```python
world = bpy.data.worlds.new("SkyWorld")
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.35, 0.55, 0.85, 1.0)
bg.inputs["Strength"].default_value = 0.8
scene.world = world
```

如需更丰富的天空渐变，可用 `ShaderNodeTexCoord → ShaderNodeSeparateXYZ → ColorRamp → Background` 按 Z 高度混合地平线与天顶色。

## 7. 水体 / 地面 / 地形（程序化）

```python
# 水面：细分平面 + 轻微噪声凹凸（材质里用 Noise → Bump）
mesh = bpy.data.meshes.new("WaterMesh")
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
water = bpy.context.active_object
water.name = "Water"
water.data.materials.append(make_material("Water", color=(0.05, 0.22, 0.28), roughness=0.08, metallic=0.0))

# 地形：网格 + 顶点 Z 噪声
import random
random.seed(7)
mesh = bpy.data.meshes.new("TerrainMesh")
verts, faces = [], []
n = 40
for iy in range(n + 1):
    for ix in range(n + 1):
        x = (ix / n - 0.5) * 30
        y = (iy / n - 0.5) * 30
        z = 0.6 * math.sin(ix * 0.4) * math.cos(iy * 0.35) + 0.25 * math.sin((ix + iy) * 0.9)
        verts.append((x, y, z))
for iy in range(n):
    for ix in range(n):
        a = iy * (n + 1) + ix
        faces.append((a, a + 1, a + n + 2, a + n + 1))
mesh.from_pydata(verts, [], faces)
mesh.update()
terrain = bpy.data.objects.new("Terrain", mesh)
bpy.context.scene.collection.objects.link(terrain)
```

平滑着色：`for p in mesh.polygons: p.use_smooth = True`。

## 8. 动画（关键帧）

```python
obj.location = (0, 0, 1)
obj.keyframe_insert("location", frame=1)
obj.location = (0, 0, 4)
obj.keyframe_insert("location", frame=48)
scene.frame_start = 1
scene.frame_end = 48
```

帧条预览：`look --mode frames --frames 1,24,48`；最终动画渲染：`render --preset 1080p --frames 1,12,24,...`。

## 9. 渲染设置（最终渲染由服务端统一配置）

服务端 `render` 会强制设置 Cycles、分辨率、采样、去噪与 PNG 输出；会话里的渲染设置不会影响最终渲染结果。`look` 渲染后会恢复你原来的引擎/分辨率/相机/帧。不要把精力花在 `scene.render` 设置上（EEVEE 在无头环境不可用）。

## 10. 常见坑

- **`bpy.ops` 依赖上下文**：后台模式下 `bpy.context.active_object` 可能为 `None`；更稳的是用 `bpy.data.objects.new` + `scene.collection.objects.link`，或 `bpy.context.view_layer.objects.active = obj`。
- **对象命名冲突**：`bpy.data.meshes.new("Cube")` 重名会自动加 `.001`；按对象名查找时用 `bpy.data.objects.get("Cube")` 看实际名字（`scene` 输出可核对）。
- **材质节点输入名随版本变化**：用第 4 节的 `set_in([...])` 兼容写法。
- **数值单位**：`location`/`size` 为 Blender 单位（米）；灯光 `energy`：太阳光 2–5 合适，面光按距离 100–1000 调整。
- **大网格**：`from_pydata` 生成 200×200 以上网格可能超出单次 `exec` 时限；降低分辨率或用较少面数 + 平滑着色。
- **不要读写外部文件/网络**：会话容器默认隔离；所有资源用程序化生成或内嵌常量。
