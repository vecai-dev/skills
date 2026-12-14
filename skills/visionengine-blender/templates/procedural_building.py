"""Procedural building starter (visionengine-blender template).

Builds a small fantasy keep with a tower, gable hall, curtain wall and lit windows.
Idempotent: removes objects/materials named "Bld_*" first. Run with:
    exec --file <skill>/templates/procedural_building.py
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector

scene = bpy.context.scene
random.seed(11)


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


def pbr(name, color, roughness=0.6, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    def set_in(keys, value):
        for k in keys:
            if k in bsdf.inputs:
                bsdf.inputs[k].default_value = value
                return

    set_in(["Base Color"], (*color, 1.0))
    set_in(["Roughness"], roughness)
    set_in(["Metallic"], metallic)
    if emission is not None:
        set_in(["Emission Color", "Emission"], (*emission, 1.0))
        set_in(["Emission Strength"], emission_strength)
    return mat


def link(obj, mat=None):
    scene.collection.objects.link(obj)
    if mat is not None and obj.type == "MESH":
        obj.data.materials.append(mat)
    return obj


def box(name, size, location, mat, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=2, affect="EDGES")
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    return link(obj, mat)


def cylinder(name, radius1, radius2, depth, location, mat, segments=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius1, radius2=radius2, depth=depth)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    return link(obj, mat)


def roof_pyramid(name, base_x, base_y, height, location, mat):
    hx, hy = base_x / 2, base_y / 2
    verts = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0), (0, 0, height)]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    return link(obj, mat)


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_sun(name, energy, rot_deg, color=(1.0, 0.95, 0.85)):
    data = bpy.data.lights.new(name, type="SUN")
    data.energy = energy
    data.color = color
    data.angle = math.radians(2.5)
    obj = bpy.data.objects.new(name, data)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    scene.collection.objects.link(obj)
    return obj


purge_prefix("Bld_")

mat_ground = pbr("Bld_GroundMat", (0.16, 0.25, 0.11), roughness=0.9)
mat_stone = pbr("Bld_StoneMat", (0.58, 0.54, 0.47), roughness=0.85)
mat_stone_dark = pbr("Bld_DarkStoneMat", (0.36, 0.34, 0.32), roughness=0.85)
mat_roof = pbr("Bld_RoofMat", (0.22, 0.18, 0.25), roughness=0.55)
mat_wood = pbr("Bld_WoodMat", (0.3, 0.18, 0.09), roughness=0.75)
mat_window = pbr("Bld_WindowMat", (1.0, 0.75, 0.35), roughness=0.3,
                 emission=(1.0, 0.62, 0.22), emission_strength=6.0)
mat_banner = pbr("Bld_BannerMat", (0.55, 0.06, 0.05), roughness=0.7)

# ground
box("Bld_Ground", (26, 26, 0.2), (0, 0, -0.1), mat_ground)

# main keep
keep_w, keep_d, keep_h = 5.0, 4.2, 6.5
box("Bld_Keep", (keep_w, keep_d, keep_h), (0, 0, keep_h / 2), mat_stone)
box("Bld_KeepBand", (keep_w + 0.12, keep_d + 0.12, 0.25), (0, 0, keep_h * 0.55), mat_stone_dark)
# corner buttresses
for sx in (-1, 1):
    for sy in (-1, 1):
        box(f"Bld_KeepButtress_{sx}_{sy}", (0.55, 0.55, keep_h + 0.3),
            (sx * (keep_w / 2 - 0.1), sy * (keep_d / 2 - 0.1), (keep_h + 0.3) / 2), mat_stone_dark)
# battlements around keep top
for i in range(7):
    x = -keep_w / 2 + 0.35 + i * (keep_w - 0.7) / 6
    for sy in (-1, 1):
        box(f"Bld_KeepMerlonF_{i}_{sy}", (0.42, 0.3, 0.5), (x, sy * (keep_d / 2 - 0.15), keep_h + 0.25), mat_stone)
for i in range(5):
    y = -keep_d / 2 + 0.45 + i * (keep_d - 0.9) / 4
    for sx in (-1, 1):
        box(f"Bld_KeepMerlonS_{i}_{sx}", (0.3, 0.42, 0.5), (sx * (keep_w / 2 - 0.15), y, keep_h + 0.25), mat_stone)
roof_pyramid("Bld_KeepRoof", 5.8, 5.0, 3.2, (0, 0, keep_h + 0.5), mat_roof)

# tall tower
tower_r, tower_h = 1.65, 10.5
cylinder("Bld_Tower", tower_r, tower_r * 0.95, tower_h, (3.7, 1.1, tower_h / 2), mat_stone, segments=40)
cylinder("Bld_TowerBand", tower_r + 0.1, tower_r + 0.1, 0.3, (3.7, 1.1, tower_h * 0.72), mat_stone_dark, segments=40)
for i in range(10):
    ang = i / 10 * math.tau
    x = 3.7 + math.cos(ang) * (tower_r - 0.15)
    y = 1.1 + math.sin(ang) * (tower_r - 0.15)
    merlon = box(f"Bld_TowerMerlon_{i}", (0.42, 0.42, 0.55), (x, y, tower_h + 0.27), mat_stone)
    merlon.rotation_euler = (0, 0, ang)
cylinder("Bld_TowerRoof", tower_r + 0.3, 0.02, 3.6, (3.7, 1.1, tower_h + 0.4 + 1.8), mat_roof, segments=40)

# gable hall on the left
hall_w, hall_d, hall_h = 5.2, 3.8, 3.9
box("Bld_Hall", (hall_w, hall_d, hall_h), (-4.6, 0.4, hall_h / 2), mat_stone)
# gable roof as a triangular prism
hx, hy, hz = hall_w / 2 + 0.35, hall_d / 2 + 0.35, 2.4
verts = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0), (-hx, 0, hz), (hx, 0, hz)]
faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
mesh = bpy.data.meshes.new("Bld_HallRoofMesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
hall_roof = bpy.data.objects.new("Bld_HallRoof", mesh)
hall_roof.location = (-4.6, 0.4, hall_h)
link(hall_roof, mat_roof)

# curtain wall + gatehouse in front
wall_x0, wall_x1 = -8.2, 2.2
wall_y = -3.6
wall_h = 2.6
wall_len = wall_x1 - wall_x0
box("Bld_CurtainWall", (wall_len, 0.6, wall_h), ((wall_x0 + wall_x1) / 2, wall_y, wall_h / 2), mat_stone_dark)
for i in range(int(wall_len / 0.95)):
    x = wall_x0 + 0.45 + i * 0.95
    box(f"Bld_WallMerlon_{i}", (0.46, 0.72, 0.5), (x, wall_y, wall_h + 0.25), mat_stone)
# gatehouse
box("Bld_Gatehouse", (2.4, 1.3, 4.0), (-2.9, wall_y - 0.1, 2.0), mat_stone)
box("Bld_GateDoor", (1.05, 0.16, 1.9), (-2.9, wall_y - 0.78, 0.95), mat_wood)
roof_pyramid("Bld_GateRoof", 2.9, 1.8, 1.5, (-2.9, wall_y - 0.1, 4.0), mat_roof)
box("Bld_Banner", (0.5, 0.06, 1.2), (-2.9, wall_y - 0.82, 2.75), mat_banner)

# small round tower on the wall's left end
cylinder("Bld_WallTower", 1.15, 1.1, 6.2, (wall_x0 + 0.3, wall_y + 0.1, 3.1), mat_stone, segments=32)
cylinder("Bld_WallTowerRoof", 1.4, 0.02, 2.4, (wall_x0 + 0.3, wall_y + 0.1, 6.2 + 1.2), mat_roof, segments=32)

# windows (emissive) on keep, hall and tower
def add_window(name, location, rot_z=0.0, w=0.42, h=0.78):
    win = box(name, (w, 0.14, h), location, mat_window)
    win.rotation_euler = (0, 0, rot_z)
    return win

for row, z in enumerate((2.2, 4.4)):
    for i, x in enumerate((-1.5, -0.5, 0.5, 1.5)):
        add_window(f"Bld_KeepWin_{row}_{i}", (x, -keep_d / 2 - 0.035, z))
for i, x in enumerate((-6.2, -4.6, -3.0)):
    add_window(f"Bld_HallWin_{i}", (x, 0.4 - hall_d / 2 - 0.035, 2.3), w=0.5, h=1.0)
for i, ang in enumerate((-0.9, 0.0, 0.9, 1.7, 2.6, 3.6)):
    x = 3.7 + math.sin(ang) * (tower_r + 0.02)
    y = 1.1 - math.cos(ang) * (tower_r + 0.02)
    add_window(f"Bld_TowerWin_{i}", (x, y, 7.6 + (i % 2) * 1.8), rot_z=ang, w=0.3, h=0.7)

# lighting + camera + world
add_sun("Bld_Sun", 3.0, (56, 0, -32))
if scene.world is None:
    scene.world = bpy.data.worlds.new("Bld_World")
scene.world.use_nodes = True
bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.36, 0.52, 0.78, 1.0)
bg.inputs["Strength"].default_value = 0.45

cam_data = bpy.data.cameras.new("Bld_Cam")
cam_data.lens = 32
cam_data.clip_start = 0.1
cam_data.clip_end = 300
cam = bpy.data.objects.new("Bld_Cam", cam_data)
cam.location = (12.5, -21.0, 9.8)
look_at(cam, (0.5, 0.2, 5.8))
scene.collection.objects.link(cam)
scene.camera = cam
print("Building template ready:", len(scene.objects), "objects; camera:", scene.camera.name)
