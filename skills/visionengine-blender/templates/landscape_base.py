"""Landscape base starter (visionengine-blender template).

Terrain hill with vertex-colored-ish materials, lake plane, gradient sky world, sun and
camera. Idempotent: removes objects/materials named "Land_*" first. Run with:
    exec --file <skill>/templates/landscape_base.py
"""
import bpy
import math
from mathutils import Vector

scene = bpy.context.scene


def purge_prefix(prefix):
    for obj in list(bpy.data.objects):
        if obj.name.startswith(prefix):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data is not None and getattr(data, "users", 0) == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
    for mat in list(bpy.data.materials):
        if mat.name.startswith(prefix):
            bpy.data.materials.remove(mat)


def pbr(name, color, roughness=0.6, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


purge_prefix("Land_")

mat_grass = pbr("Land_GrassMat", (0.14, 0.28, 0.10), roughness=0.9)
mat_sand = pbr("Land_SandMat", (0.66, 0.58, 0.42), roughness=0.85)
mat_water = pbr("Land_WaterMat", (0.03, 0.2, 0.26), roughness=0.07, metallic=0.0)
mat_rock = pbr("Land_RockMat", (0.28, 0.27, 0.25), roughness=0.85)

# --- terrain island: radial height field
n = 46
size = 34.0
verts, faces = [], []
for iy in range(n + 1):
    for ix in range(n + 1):
        u = ix / n - 0.5
        v = iy / n - 0.5
        x, y = u * size, v * size
        r = math.sqrt((u * 1.15) ** 2 + (v * 1.05 + 0.02) ** 2)
        hill = max(0.0, 1.0 - (r / 0.36) ** 2) ** 1.35 * 4.6
        ridge = 0.25 * math.sin(ix * 0.5) * math.cos(iy * 0.42) * min(1.0, hill)
        z = hill + ridge - 0.35
        # flatten a plateau for placing a castle near the top
        if hill > 3.2 and abs(u) < 0.1 and abs(v) < 0.09:
            z = 3.45 + (hill - 3.2) * 0.08
        verts.append((x, y, z))
for iy in range(n):
    for ix in range(n):
        a = iy * (n + 1) + ix
        faces.append((a, a + 1, a + n + 2, a + n + 1))
mesh = bpy.data.meshes.new("Land_TerrainMesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
for p in mesh.polygons:
    p.use_smooth = True
terrain = bpy.data.objects.new("Land_Terrain", mesh)
terrain.data.materials.append(mat_grass)
scene.collection.objects.link(terrain)

# --- lake
bpy.ops.mesh.primitive_plane_add(size=90, location=(0, 0, 0))
water = bpy.context.active_object
water.name = "Land_Water"
water.data.materials.clear()
water.data.materials.append(mat_water)

# --- sand beach strip at the water edge
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(0.5, -5.6, 0.02))
beach = bpy.context.active_object
beach.name = "Land_Beach"
beach.scale = (4.2, 2.0, 0.12)
beach.data.materials.clear()
beach.data.materials.append(mat_sand)

# --- a few rocks
import random
random.seed(3)
for i in range(9):
    ang = random.uniform(0, math.tau)
    rad = random.uniform(2.0, 5.0)
    x, y = math.cos(ang) * rad, -3.2 + math.sin(ang) * rad * 0.5
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.25, 0.65), location=(x, y, 0.15))
    rock = bpy.context.active_object
    rock.name = f"Land_Rock_{i}"
    rock.scale = (1.0, random.uniform(0.7, 1.3), random.uniform(0.5, 0.9))
    rock.data.materials.clear()
    rock.data.materials.append(mat_rock)

# --- sky world: vertical gradient
world = bpy.data.worlds.get("Land_World") or bpy.data.worlds.new("Land_World")
world.use_nodes = True
nt = world.node_tree
for node in list(nt.nodes):
    nt.nodes.remove(node)
out = nt.nodes.new("ShaderNodeOutputWorld")
bg = nt.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 0.7
bg.inputs["Color"].default_value = (0.3, 0.5, 0.85, 1.0)
coord = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.02
ramp.color_ramp.elements[0].color = (0.82, 0.9, 1.0, 1.0)
ramp.color_ramp.elements[1].position = 0.55
ramp.color_ramp.elements[1].color = (0.11, 0.32, 0.78, 1.0)
nt.links.new(coord.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
scene.world = world

# --- sun + camera
sun_data = bpy.data.lights.new("Land_Sun", type="SUN")
sun_data.energy = 3.4
sun_data.angle = math.radians(2.0)
sun_data.color = (1.0, 0.95, 0.86)
sun = bpy.data.objects.new("Land_Sun", sun_data)
sun.rotation_euler = (math.radians(52), 0, math.radians(32))
scene.collection.objects.link(sun)

cam_data = bpy.data.cameras.new("Land_Cam")
cam_data.lens = 28
cam_data.clip_start = 0.1
cam_data.clip_end = 400
cam = bpy.data.objects.new("Land_Cam", cam_data)
cam.location = (11.0, -22.0, 9.0)
look_at(cam, (0, 0.5, 1.6))
scene.collection.objects.link(cam)
scene.camera = cam
print("Landscape template ready:", len(scene.objects), "objects; bbox z hint 3.45 for castle plateau")
