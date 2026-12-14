"""Example step 02: curtain wall, gatehouse and wall towers."""
import bpy
import bmesh
import math

scene = bpy.context.scene
BASE_Z = 3.53
PREFIXES = ("LC_Wall", "LC_Gate", "LC_Banner")
MATS = ("LC_WallStone", "LC_WallStoneDark", "LC_WallRoof", "LC_GateWood", "LC_BannerRed")


def purge():
    for obj in list(bpy.data.objects):
        if obj.name.startswith(PREFIXES):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data is not None and getattr(data, "users", 0) == 0 and isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
    for mat in list(bpy.data.materials):
        if mat.name in MATS:
            bpy.data.materials.remove(mat)


def pbr(name, color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def box(name, size, location, mat, bevel=0.0, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=1, affect="EDGES")
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = (0, 0, rot_z)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def cylinder(name, r1, r2, depth, location, mat, segments=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=r1, radius2=r2, depth=depth)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def pyramid(name, base_x, base_y, height, location, mat):
    hx, hy = base_x / 2, base_y / 2
    verts = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0), (0, 0, height)]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 3, 2, 1)]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


purge()
stone = pbr("LC_WallStone", (0.47, 0.44, 0.39), 0.86)
stone_dark = pbr("LC_WallStoneDark", (0.3, 0.28, 0.26), 0.88)
roof_mat = pbr("LC_WallRoof", (0.12, 0.14, 0.22), 0.55)
wood = pbr("LC_GateWood", (0.27, 0.15, 0.07), 0.78)
banner = pbr("LC_BannerRed", (0.52, 0.05, 0.04), 0.72)

# front curtain wall from x=-8.6 to x=5.4 at y=-3.6
wall_y = -3.6
wall_h = 2.7
wall_t = 0.62
front_x0, front_x1 = -8.6, 5.4
front_len = front_x1 - front_x0
front_cx = (front_x0 + front_x1) / 2
box("LC_WallFront", (front_len, wall_t, wall_h), (front_cx, wall_y, BASE_Z + wall_h / 2), stone_dark, bevel=0.03)
# front wall walkway band + merlons
box("LC_WallFrontWalk", (front_len, wall_t + 0.16, 0.2), (front_cx, wall_y, BASE_Z + wall_h + 0.1), stone)
merlon_count = 14
for i in range(merlon_count):
    x = front_x0 + 0.45 + i * (front_len - 0.9) / (merlon_count - 1)
    box(f"LC_WallFrontMerlon_{i}", (0.52, wall_t + 0.1, 0.5), (x, wall_y, BASE_Z + wall_h + 0.45), stone, bevel=0.02)

# side walls (left and right) going back
side_len = 7.4
side_y = wall_y + side_len / 2
for sx, x in ((-1, front_x0 + 0.31), (1, front_x1 - 0.31)):
    box(f"LC_WallSide_{sx}", (wall_t, side_len, wall_h), (x, side_y, BASE_Z + wall_h / 2), stone_dark, bevel=0.03)
    box(f"LC_WallSideWalk_{sx}", (wall_t + 0.16, side_len, 0.2), (x, side_y, BASE_Z + wall_h + 0.1), stone)
    n_m = 7
    for i in range(n_m):
        y = wall_y + 0.5 + i * (side_len - 1.0) / (n_m - 1)
        box(f"LC_WallSideMerlon_{sx}_{i}", (wall_t + 0.1, 0.52, 0.5), (x, y, BASE_Z + wall_h + 0.45), stone, bevel=0.02)

# gatehouse centered at x=-2.9 in the front wall
gate_x = -2.9
gate_w, gate_d, gate_h = 2.9, 1.7, 4.4
box("LC_Gatehouse", (gate_w, gate_d, gate_h), (gate_x, wall_y - 0.1, BASE_Z + gate_h / 2), stone, bevel=0.04)
box("LC_GatehouseBand", (gate_w + 0.14, gate_d + 0.14, 0.26), (gate_x, wall_y - 0.1, BASE_Z + 3.5), stone_dark)
# arched-ish doorway: dark recess + wooden door
box("LC_GateRecess", (1.5, 0.2, 2.5), (gate_x, wall_y - gate_d / 2 - 0.02, BASE_Z + 1.25), stone_dark)
box("LC_GateDoorLeft", (0.62, 0.14, 2.2), (gate_x - 0.33, wall_y - gate_d / 2 - 0.12, BASE_Z + 1.1), wood)
box("LC_GateDoorRight", (0.62, 0.14, 2.2), (gate_x + 0.33, wall_y - gate_d / 2 - 0.12, BASE_Z + 1.1), wood)
pyramid("LC_GateRoof", gate_w + 0.7, gate_d + 0.7, 1.7, (gate_x, wall_y - 0.1, BASE_Z + gate_h), roof_mat)
box("LC_Banner", (0.52, 0.08, 1.3), (gate_x, wall_y - gate_d / 2 - 0.22, BASE_Z + 2.95), banner)
# two small crenel turrets flanking the gatehouse
for sx in (-1, 1):
    tx = gate_x + sx * (gate_w / 2 - 0.25)
    box(f"LC_GateTurret_{sx}", (0.85, 0.85, gate_h + 1.1), (tx, wall_y - gate_d / 2 + 0.1, BASE_Z + (gate_h + 1.1) / 2), stone, bevel=0.03)
    box(f"LC_GateTurretCap_{sx}", (1.0, 1.0, 0.24), (tx, wall_y - gate_d / 2 + 0.1, BASE_Z + gate_h + 1.2), stone_dark)

# corner towers on the front wall
def round_tower(name, x, y, radius, height, roof_h):
    cylinder(name, radius, radius * 0.96, height, (x, y, BASE_Z + height / 2), stone, segments=36)
    cylinder(name + "Band", radius + 0.08, radius + 0.08, 0.24, (x, y, BASE_Z + height * 0.68), stone_dark, segments=36)
    cylinder(name + "Roof", radius + 0.32, 0.03, roof_h, (x, y, BASE_Z + height + roof_h / 2), roof_mat, segments=36)
    for i in range(8):
        ang = i / 8 * math.tau
        mx = x + math.cos(ang) * (radius - 0.12)
        my = y + math.sin(ang) * (radius - 0.12)
        box(f"{name}Merlon_{i}", (0.34, 0.34, 0.42), (mx, my, BASE_Z + height + 0.2), stone, rot_z=ang)


round_tower("LC_WallTowerLeft", front_x0 + 0.1, wall_y, 1.35, 6.4, 2.9)
round_tower("LC_WallTowerRight", front_x1 - 0.1, wall_y, 1.2, 5.6, 2.5)

print("step02 walls ready:", len(scene.objects), "objects")
