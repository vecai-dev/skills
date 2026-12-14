"""Product studio starter (visionengine-blender template).

Executes on the live session scene. Idempotent: removes objects/materials it previously
created (names starting with "Studio_") before rebuilding. Run with:
    exec --file <skill>/templates/product_studio.py
"""
import bpy
import bmesh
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


def pbr(name, color, roughness=0.5, metallic=0.0, transmission=0.0, ior=1.45,
        alpha=1.0, emission=None, emission_strength=0.0):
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
    set_in(["Transmission Weight", "Transmission"], transmission)
    set_in(["IOR"], ior)
    set_in(["Alpha"], alpha)
    if emission is not None:
        set_in(["Emission Color", "Emission"], (*emission, 1.0))
        set_in(["Emission Strength"], emission_strength)
    return mat


def link(obj, mat=None):
    scene.collection.objects.link(obj)
    if mat is not None and obj.type == "MESH":
        obj.data.materials.append(mat)
    return obj


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_cylinder(name, radius, depth, location, mat, vertices=48, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=vertices,
                          radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    return link(obj, mat)


def add_box(name, size, location, mat, bevel=0.0):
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


purge_prefix("Studio_")

# --- materials
mat_floor = pbr("Studio_FloorMat", (0.78, 0.77, 0.74), roughness=0.55)
mat_stand = pbr("Studio_StandMat", (0.12, 0.12, 0.13), roughness=0.3, metallic=0.1)
mat_bottle = pbr("Studio_GlassMat", (0.75, 0.88, 0.92), roughness=0.06, transmission=0.92, ior=1.47)
mat_cap = pbr("Studio_CapMat", (0.72, 0.52, 0.22), roughness=0.25, metallic=1.0)
mat_label = pbr("Studio_LabelMat", (0.92, 0.9, 0.84), roughness=0.6)
mat_wall = pbr("Studio_BackdropMat", (0.68, 0.7, 0.74), roughness=0.9)

# --- cyclorama: floor + softly curved backdrop
floor = add_box("Studio_Floor", (16, 12, 0.1), (0, 0, -0.05), mat_floor)
backdrop = add_box("Studio_Backdrop", (16, 0.2, 8), (0, 4.2, 3.9), mat_wall)
for i in range(8):
    t = (i + 0.5) / 8
    ang = t * math.pi / 2
    y = 4.2 - math.cos(ang) * 0.9 + 0.9
    z = 2.9 + math.sin(ang) * 0.9
    strip = add_box(f"Studio_Curve_{i}", (16, 0.14, 0.14), (0, y - 0.9, z - 0.9), mat_wall)
    strip.rotation_euler = (ang, 0, 0)

# --- pedestal
add_cylinder("Studio_Pedestal", 1.05, 0.28, (0, 0, 0.14), mat_stand)
add_cylinder("Studio_PedestalTop", 1.12, 0.05, (0, 0, 0.3), mat_stand, smooth=False)

# --- bottle: body, shoulder, neck, cap, label
add_cylinder("Studio_BottleBody", 0.42, 1.25, (0, 0, 0.95), mat_bottle, vertices=48)
# shoulder: tapered cone from body radius to neck radius
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=0.42, radius2=0.16, depth=0.34)
mesh = bpy.data.meshes.new("Studio_ShoulderMesh")
bm.to_mesh(mesh)
bm.free()
for p in mesh.polygons:
    p.use_smooth = True
shoulder = bpy.data.objects.new("Studio_BottleShoulder", mesh)
shoulder.location = (0, 0, 1.745)
link(shoulder, mat_bottle)
add_cylinder("Studio_BottleNeck", 0.16, 0.3, (0, 0, 2.06), mat_bottle)
add_cylinder("Studio_BottleCap", 0.19, 0.24, (0, 0, 2.33), mat_cap)
add_cylinder("Studio_BottleLabel", 0.426, 0.42, (0, 0, 0.92), mat_label)

# --- lights (soft studio)
def add_area(name, location, target, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    look_at(obj, target)
    scene.collection.objects.link(obj)
    return obj

add_area("Studio_Key", (3.2, -3.4, 4.2), (0, 0, 1.3), 520, 3.0, (1.0, 0.96, 0.9))
add_area("Studio_Fill", (-4.0, -2.6, 2.4), (0, 0, 1.2), 180, 4.0, (0.82, 0.9, 1.0))
add_area("Studio_Rim", (-1.2, 3.2, 3.6), (0, 0, 1.5), 380, 2.4, (1.0, 0.98, 0.95))

# --- world
if scene.world is None:
    scene.world = bpy.data.worlds.new("Studio_World")
scene.world.name = "Studio_World"
scene.world.use_nodes = True
bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.045, 0.05, 0.06, 1.0)
bg.inputs["Strength"].default_value = 0.35

# --- camera
cam_data = bpy.data.cameras.new("Studio_Cam")
cam_data.lens = 62
cam_data.clip_start = 0.1
cam_data.clip_end = 100
cam = bpy.data.objects.new("Studio_Cam", cam_data)
cam.location = (3.4, -5.2, 2.2)
look_at(cam, (0, 0, 1.25))
scene.collection.objects.link(cam)
scene.camera = cam

# --- render settings hint (look/render override as needed)
scene.render.resolution_x = 1080
scene.render.resolution_y = 1350
print("Studio template ready:", len(scene.objects), "objects; active camera:", scene.camera.name)
