"""Example step 01: island terrain, lake and beach for the lakeside castle."""
import bpy
import math

scene = bpy.context.scene
PREFIXES = ("LC_Terrain", "LC_Water", "LC_Beach")
MATS = ("LC_Grass", "LC_GrassDark", "LC_Sand", "LC_Water")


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


def pbr(name, color, roughness=0.7, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


purge()
mat_grass = pbr("LC_Grass", (0.15, 0.29, 0.10), 0.92)
mat_grass_dark = pbr("LC_GrassDark", (0.09, 0.2, 0.07), 0.95)
mat_sand = pbr("LC_Sand", (0.68, 0.6, 0.43), 0.88)
mat_water = pbr("LC_Water", (0.025, 0.2, 0.26), 0.06, 0.0)

# subtle procedural water ripples via bump noise
nt = mat_water.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tex = nt.nodes.new("ShaderNodeTexNoise")
tex.inputs["Scale"].default_value = 28.0
tex.inputs["Detail"].default_value = 3.0
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.12
nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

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
    # smooth plateau for the castle footprint (roughly x in [-5.4, 5.4], y in [-4.7, 4.7])
    tx = 1.0 - min(1.0, abs(x) / 5.6)
    ty = 1.0 - min(1.0, abs(y - 0.1) / 4.9)
    t = max(0.0, min(tx, ty))
    t = min(1.0, t * 2.6)
    t = t * t * (3 - 2 * t)
    z = z * (1 - t) + (PLATEAU_Z - 0.02) * t
    # gentle rise behind the castle so the hill continues upward
    back = max(0.0, (y - 3.2) / 8.0)
    z += 0.35 * back * max(0.0, min(1.0, 1.0 - (abs(x) / 11.0)))
    return z


verts, faces = [], []
for iy in range(N + 1):
    for ix in range(N + 1):
        x = (ix / N - 0.5) * SIZE
        y = (iy / N - 0.5) * SIZE
        verts.append((x, y, terrain_height(x, y)))
for iy in range(N):
    for ix in range(N):
        a = iy * (N + 1) + ix
        faces.append((a, a + 1, a + N + 2, a + N + 1))
mesh = bpy.data.meshes.new("LC_TerrainMesh")
mesh.from_pydata(verts, [], faces)
mesh.update()
for p in mesh.polygons:
    p.use_smooth = True
terrain = bpy.data.objects.new("LC_Terrain", mesh)
terrain.data.materials.append(mat_grass)
# darker secondary material on lower slopes (by polygon center height)
terrain.data.materials.append(mat_grass_dark)
for p in mesh.polygons:
    if p.center.z < 0.9:
        p.material_index = 1
scene.collection.objects.link(terrain)

# lake plane
bpy.ops.mesh.primitive_plane_add(size=110, location=(0, 0, 0))
water = bpy.context.active_object
water.name = "LC_Water"
water.data.materials.clear()
water.data.materials.append(mat_water)

# sandy beach crescent at the front-left shore
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1.0, location=(-2.6, -7.3, 0.03))
beach = bpy.context.active_object
beach.name = "LC_Beach"
beach.scale = (4.8, 2.1, 0.16)
beach.rotation_euler = (0, 0, math.radians(-14))
beach.data.materials.clear()
beach.data.materials.append(mat_sand)
for p in beach.data.polygons:
    p.use_smooth = True

print("step01 terrain ready:", len(scene.objects), "objects; plateau z =", PLATEAU_Z)
