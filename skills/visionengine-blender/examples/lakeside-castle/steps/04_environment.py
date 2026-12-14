"""Example step 04: forest hillside, boulders and a winding path."""
import bpy
import bmesh
import math
import random

scene = bpy.context.scene
SIZE = 34.0
N = 54
PLATEAU_Z = 3.55


def terrain_height(x, y):
    u = x / SIZE
    v = y / SIZE
    r = math.sqrt((u * 1.15) ** 2 + (v * 1.08 - 0.005) ** 2)
    hill = max(0.0, 1.0 - (r / 0.36) ** 2) ** 1.35 * 4.6
    ridge = 0.22 * math.sin(x * 0.55) * math.cos(y * 0.47) * min(1.0, hill)
    z = hill + ridge - 0.35
    tx = 1.0 - min(1.0, abs(x) / 5.6)
    ty = 1.0 - min(1.0, abs(y - 0.1) / 4.9)
    t = max(0.0, min(tx, ty))
    t = min(1.0, t * 2.6)
    t = t * t * (3 - 2 * t)
    z = z * (1 - t) + (PLATEAU_Z - 0.02) * t
    back = max(0.0, (y - 3.2) / 8.0)
    z += 0.35 * back * max(0.0, min(1.0, 1.0 - (abs(x) / 11.0)))
    return z


PREFIXES = ("LC_Tree", "LC_Rock", "LC_Path")
MATS = ("LC_FoliageA", "LC_FoliageB", "LC_FoliageC", "LC_Trunk", "LC_RockMat", "LC_PathStone")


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


def pbr(name, color, roughness=0.85):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def ico(name, radius, location, mat, subdiv=1, scale=(1, 1, 1), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def cylinder(name, r1, r2, depth, location, mat, segments=10):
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


purge()
foliage = [
    pbr("LC_FoliageA", (0.10, 0.24, 0.08)),
    pbr("LC_FoliageB", (0.13, 0.29, 0.09)),
    pbr("LC_FoliageC", (0.07, 0.19, 0.07)),
]
trunk = pbr("LC_Trunk", (0.22, 0.14, 0.08), 0.9)
rock_mat = pbr("LC_RockMat", (0.33, 0.32, 0.3), 0.9)
path_mat = pbr("LC_PathStone", (0.55, 0.5, 0.4), 0.9)

random.seed(21)


def add_broadleaf(name, x, y, z, scale=1.0):
    cylinder(name + "_Trunk", 0.12 * scale, 0.09 * scale, 1.1 * scale, (x, y, z + 0.55 * scale), trunk, segments=8)
    m = foliage[random.randrange(len(foliage))]
    ico(name + "_CrownA", 0.78 * scale, (x, y, z + 1.45 * scale), m, subdiv=1, scale=(1.0, 1.0, 0.85))
    ico(name + "_CrownB", 0.55 * scale, (x + 0.35 * scale, y - 0.2 * scale, z + 1.25 * scale), m, subdiv=1, scale=(1.0, 1.0, 0.8))
    ico(name + "_CrownC", 0.5 * scale, (x - 0.32 * scale, y + 0.22 * scale, z + 1.8 * scale), m, subdiv=1, scale=(1.0, 1.0, 0.85))


def add_conifer(name, x, y, z, scale=1.0):
    cylinder(name + "_Trunk", 0.1 * scale, 0.06 * scale, 0.9 * scale, (x, y, z + 0.45 * scale), trunk, segments=8)
    m = foliage[1] if random.random() < 0.5 else foliage[2]
    for i, (r, h, dz) in enumerate(((0.78, 1.3, 1.1), (0.6, 1.1, 1.85), (0.42, 0.95, 2.5))):
        cylinder(f"{name}_Tier{i}", r * scale, 0.03, h * scale, (x, y, z + dz * scale), m, segments=10)


placed = []
tries = 0
while len(placed) < 78 and tries < 900:
    tries += 1
    x = random.uniform(-13.5, 13.5)
    y = random.uniform(-9.5, 13.0)
    z = terrain_height(x, y)
    if z < 0.22 or z > 3.15:
        continue
    # keep clear of castle footprint + beach + front view corridor
    if abs(x) < 6.6 and -5.0 < y < 5.0:
        continue
    if abs(x + 2.6) < 4.6 and -9.6 < y < -5.2:
        continue
    if abs(x - 0.5) < 3.0 and y < -2.0:
        continue
    if any((x - px) ** 2 + (y - py) ** 2 < 1.55 ** 2 for px, py in placed):
        continue
    placed.append((x, y))
    name = f"LC_Tree_{len(placed):03d}"
    scale = random.uniform(0.85, 1.35) * (0.8 if z > 2.5 else 1.0)
    if random.random() < 0.42:
        add_conifer(name, x, y, z - 0.05, scale)
    else:
        add_broadleaf(name, x, y, z - 0.05, scale)

# boulders on the slopes
for i in range(16):
    for _ in range(20):
        x = random.uniform(-9, 9)
        y = random.uniform(-7.5, 9)
        z = terrain_height(x, y)
        if 0.15 < z < 3.4 and not (abs(x) < 5.0 and -4.5 < y < 4.5):
            ico(f"LC_Rock_{i}", random.uniform(0.28, 0.62), (x, y, z + 0.12), rock_mat, subdiv=1,
                scale=(1.0, random.uniform(0.7, 1.2), random.uniform(0.55, 0.85)), smooth=False)
            break

# stepping-stone path from the gate down the slope toward the beach
path_pts = []
for i in range(12):
    t = i / 11
    x = -2.9 - 0.6 * math.sin(t * 3.0)
    y = -5.4 - t * 4.2
    path_pts.append((x, y, max(0.06, terrain_height(x, y) + 0.02)))
for i, (x, y, z) in enumerate(path_pts):
    ico(f"LC_Path_{i}", 0.42, (x, y, z), path_mat, subdiv=1,
        scale=(random.uniform(0.9, 1.2), random.uniform(0.7, 0.95), 0.12), smooth=False)

print("step04 environment ready:", len(scene.objects), "objects;", len(placed), "trees")
