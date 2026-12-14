"""Example step 03: keep, tall tower, gable hall, roofs and glowing windows."""
import bpy
import bmesh
import math

scene = bpy.context.scene
BASE_Z = 3.53
PREFIXES = ("LC_Keep", "LC_Tower", "LC_Hall", "LC_Roof", "LC_Win")
MATS = ("LC_KeepStone", "LC_KeepStoneDark", "LC_KeepRoof", "LC_KeepRoofRed", "LC_WindowGlow", "LC_Trim")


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


def pbr(name, color, roughness=0.8, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        for k in ("Emission Color", "Emission"):
            if k in bsdf.inputs:
                bsdf.inputs[k].default_value = (*emission, 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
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


def cylinder(name, r1, r2, depth, location, mat, segments=40):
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


def gable_roof(name, length, depth, height, location, mat):
    """Triangular prism roof with ridge running along X."""
    hl, hd = length / 2, depth / 2
    verts = [(-hl, -hd, 0), (hl, -hd, 0), (hl, hd, 0), (-hl, hd, 0), (-hl, 0, height), (hl, 0, height)]
    faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def window(name, location, rot_z=0.0, w=0.42, h=0.82):
    return box(name, (w, 0.16, h), location, mat_window, rot_z=rot_z)


purge()
stone = pbr("LC_KeepStone", (0.6, 0.55, 0.47), 0.82)
stone_dark = pbr("LC_KeepStoneDark", (0.35, 0.32, 0.3), 0.86)
roof_slate = pbr("LC_KeepRoof", (0.11, 0.13, 0.21), 0.5)
roof_red = pbr("LC_KeepRoofRed", (0.3, 0.09, 0.07), 0.55)
mat_window = pbr("LC_WindowGlow", (1.0, 0.78, 0.4), 0.3, emission=(1.0, 0.62, 0.24), emission_strength=5.0)
trim = pbr("LC_Trim", (0.34, 0.22, 0.12), 0.75)

# ---- main keep (center)
keep_x, keep_y = 0.3, 0.9
keep_w, keep_d, keep_h = 5.4, 4.4, 7.2
box("LC_KeepBody", (keep_w, keep_d, keep_h), (keep_x, keep_y, BASE_Z + keep_h / 2), stone, bevel=0.05)
box("LC_KeepPlinth", (keep_w + 0.24, keep_d + 0.24, 0.7), (keep_x, keep_y, BASE_Z + 0.35), stone_dark)
box("LC_KeepBand", (keep_w + 0.12, keep_d + 0.12, 0.22), (keep_x, keep_y, BASE_Z + 4.4), stone_dark)
# half-timbered upper floor hint: dark beams on the front face
for i in range(5):
    x = keep_x - keep_w / 2 + 0.35 + i * (keep_w - 0.7) / 4
    box(f"LC_KeepBeam_{i}", (0.16, 0.1, 2.4), (x, keep_y - keep_d / 2 - 0.04, BASE_Z + 5.6), trim)
box("LC_KeepBeamMid", (keep_w - 0.2, 0.1, 0.16), (keep_x, keep_y - keep_d / 2 - 0.04, BASE_Z + 6.0), trim)
# corner towers on keep
for sx in (-1, 1):
    for sy in (-1, 1):
        tx, ty = keep_x + sx * (keep_w / 2 - 0.15), keep_y + sy * (keep_d / 2 - 0.15)
        cylinder(f"LC_KeepCornerTower_{sx}_{sy}", 0.55, 0.5, keep_h + 1.2, (tx, ty, BASE_Z + (keep_h + 1.2) / 2), stone_dark, segments=24)
        cylinder(f"LC_KeepCornerRoof_{sx}_{sy}", 0.78, 0.04, 1.8, (tx, ty, BASE_Z + keep_h + 1.2 + 0.9), roof_slate, segments=24)
# battlements on keep top
for i in range(6):
    x = keep_x - keep_w / 2 + 0.45 + i * (keep_w - 0.9) / 5
    for sy in (-1, 1):
        box(f"LC_KeepMerlonF_{i}_{sy}", (0.44, 0.3, 0.52), (x, keep_y + sy * (keep_d / 2 - 0.15), BASE_Z + keep_h + 0.26), stone)
for i in range(4):
    y = keep_y - keep_d / 2 + 0.55 + i * (keep_d - 1.1) / 3
    for sx in (-1, 1):
        box(f"LC_KeepMerlonS_{i}_{sx}", (0.3, 0.44, 0.52), (keep_x + sx * (keep_w / 2 - 0.15), y, BASE_Z + keep_h + 0.26), stone)
pyramid("LC_RoofKeep", keep_w + 0.7, keep_d + 0.7, 3.4, (keep_x, keep_y, BASE_Z + keep_h + 0.5), roof_slate)

# ---- tall main tower (right)
tx, ty = 3.75, 0.85
tower_r, tower_h = 1.55, 11.6
cylinder("LC_TowerMain", tower_r, tower_r * 0.94, tower_h, (tx, ty, BASE_Z + tower_h / 2), stone, segments=44)
cylinder("LC_TowerMainPlinth", tower_r + 0.18, tower_r + 0.18, 1.0, (tx, ty, BASE_Z + 0.5), stone_dark, segments=44)
cylinder("LC_TowerMainBand1", tower_r + 0.1, tower_r + 0.1, 0.28, (tx, ty, BASE_Z + 4.6), stone_dark, segments=44)
cylinder("LC_TowerMainBand2", tower_r + 0.1, tower_r + 0.1, 0.28, (tx, ty, BASE_Z + 9.0), stone_dark, segments=44)
for i in range(10):
    ang = i / 10 * math.tau
    mx = tx + math.cos(ang) * (tower_r - 0.16)
    my = ty + math.sin(ang) * (tower_r - 0.16)
    box(f"LC_TowerMainMerlon_{i}", (0.4, 0.4, 0.56), (mx, my, BASE_Z + tower_h + 0.28), stone, rot_z=ang)
cylinder("LC_TowerMainRoof", tower_r + 0.34, 0.04, 3.9, (tx, ty, BASE_Z + tower_h + 0.4 + 1.95), roof_slate, segments=44)
# small turret next to the tower
cylinder("LC_TowerSide", 0.62, 0.58, 6.2, (tx + 1.3, ty + 1.2, BASE_Z + 3.1), stone_dark, segments=24)
cylinder("LC_TowerSideRoof", 0.86, 0.03, 1.9, (tx + 1.3, ty + 1.2, BASE_Z + 6.2 + 0.95), roof_red, segments=24)

# ---- gable hall (left)
hall_x, hall_y = -4.7, 1.0
hall_w, hall_d, hall_h = 5.6, 3.9, 4.1
box("LC_HallBody", (hall_w, hall_d, hall_h), (hall_x, hall_y, BASE_Z + hall_h / 2), stone, bevel=0.04)
box("LC_HallPlinth", (hall_w + 0.18, hall_d + 0.18, 0.6), (hall_x, hall_y, BASE_Z + 0.3), stone_dark)
gable_roof("LC_RoofHall", hall_w + 0.8, hall_d + 0.7, 2.7, (hall_x, hall_y, BASE_Z + hall_h), roof_red)
# dormer / chimney
box("LC_HallChimney", (0.5, 0.5, 2.2), (hall_x + 1.8, hall_y + 0.5, BASE_Z + hall_h + 1.4), stone_dark, bevel=0.02)
# timber framing on hall front
for i in range(4):
    x = hall_x - hall_w / 2 + 0.55 + i * (hall_w - 1.1) / 3
    box(f"LC_HallBeam_{i}", (0.15, 0.1, hall_h - 0.7), (x, hall_y - hall_d / 2 - 0.04, BASE_Z + hall_h / 2 + 0.2), trim)

# ---- attached small house (front-left of keep)
house_x, house_y = -2.2, -0.7
house_w, house_d, house_h = 2.9, 2.6, 3.0
box("LC_HallAnnex", (house_w, house_d, house_h), (house_x, house_y, BASE_Z + house_h / 2), stone, bevel=0.03)
gable_roof("LC_RoofAnnex", house_w + 0.5, house_d + 0.5, 1.8, (house_x, house_y, BASE_Z + house_h), roof_slate)

# ---- windows: keep front (south), hall front, tower front, annex
for row, z in enumerate((2.4, 4.8, 6.4)):
    yoff = keep_d / 2 + 0.045 if row == 2 else keep_d / 2 + 0.045
    for i, dx in enumerate((-1.75, -0.6, 0.6, 1.75)):
        if row == 2 and i in (0, 3):
            continue
        window(f"LC_WinKeep_{row}_{i}", (keep_x + dx, keep_y - yoff, BASE_Z + z), w=0.46, h=0.86 if row < 2 else 0.66)
# keep side windows (right/east side visible from camera? add west/front-left)
for i, dy in enumerate((-1.1, 0.2)):
    window(f"LC_WinKeepSide_{i}", (keep_x - keep_w / 2 - 0.045, keep_y + dy, BASE_Z + 4.9), rot_z=math.radians(90), w=0.42, h=0.8)
for i, dx in enumerate((-1.6, 0.0, 1.6)):
    window(f"LC_WinHall_{i}", (hall_x + dx, hall_y - hall_d / 2 - 0.045, BASE_Z + 2.5), w=0.5, h=1.0)
for i, ang in enumerate((-1.15, -0.4, 0.4, 1.15, 2.2, 3.3)):
    z = BASE_Z + (4.2 if i % 2 == 0 else 7.2)
    wx = tx + math.sin(ang) * (tower_r + 0.02)
    wy = ty - math.cos(ang) * (tower_r + 0.02)
    window(f"LC_WinTower_{i}", (wx, wy, z), rot_z=ang, w=0.32, h=0.74)
window("LC_WinAnnex", (house_x, house_y - house_d / 2 - 0.04, BASE_Z + 1.8), w=0.6, h=0.7)

print("step03 keep ready:", len(scene.objects), "objects")
