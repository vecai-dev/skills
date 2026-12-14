"""Example step 05: gradient sky world, sun + fill, and named cameras."""
import bpy
import math
from mathutils import Vector

scene = bpy.context.scene
PREFIXES = ("LC_Sun", "LC_Fill", "LC_Cam", "LC_Cloud")


def purge():
    for obj in list(bpy.data.objects):
        if obj.name.startswith(PREFIXES):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data is not None and getattr(data, "users", 0) == 0:
                if isinstance(data, bpy.types.Camera):
                    bpy.data.cameras.remove(data)
                elif isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
    for mat in list(bpy.data.materials):
        if mat.name.startswith("LC_Cloud"):
            bpy.data.materials.remove(mat)


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


purge()

# ---- world: sky gradient + warm horizon + soft clouds via noise color ramp
world = bpy.data.worlds.get("LC_World") or bpy.data.worlds.new("LC_World")
world.use_nodes = True
nt = world.node_tree
for node in list(nt.nodes):
    nt.nodes.remove(node)
out = nt.nodes.new("ShaderNodeOutputWorld")
bg = nt.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 0.45
coord = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
ramp = nt.nodes.new("ShaderNodeValToRGB")
els = ramp.color_ramp.elements
els[0].position = 0.0
els[0].color = (0.78, 0.86, 0.94, 1.0)
els[1].position = 0.42
els[1].color = (0.1, 0.3, 0.78, 1.0)
mid = ramp.color_ramp.elements.new(0.12)
mid.color = (0.42, 0.63, 0.9, 1.0)
nt.links.new(coord.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

# clouds: project noise on a virtual sky plane using generated coordinates
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 5.5
noise.inputs["Detail"].default_value = 5.0
noise.inputs["Roughness"].default_value = 0.55
cloud_ramp = nt.nodes.new("ShaderNodeValToRGB")
cloud_ramp.color_ramp.elements[0].position = 0.56
cloud_ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
cloud_ramp.color_ramp.elements[1].position = 0.72
cloud_ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
nt.links.new(coord.outputs["Generated"], noise.inputs["Vector"])
nt.links.new(noise.outputs["Fac"], cloud_ramp.inputs["Fac"])
# fade clouds near horizon using Z
horizon_fade = nt.nodes.new("ShaderNodeMapRange")
horizon_fade.inputs["From Min"].default_value = 0.03
horizon_fade.inputs["From Max"].default_value = 0.22
horizon_fade.inputs["To Min"].default_value = 0.0
horizon_fade.inputs["To Max"].default_value = 1.0
nt.links.new(sep.outputs["Z"], horizon_fade.inputs["Value"])
cloud_mask = nt.nodes.new("ShaderNodeMath")
cloud_mask.operation = "MULTIPLY"
nt.links.new(cloud_ramp.outputs["Color"], cloud_mask.inputs[0])
nt.links.new(horizon_fade.outputs["Result"], cloud_mask.inputs[1])
cloud_fac = nt.nodes.new("ShaderNodeMath")
cloud_fac.operation = "MULTIPLY"
cloud_fac.inputs[1].default_value = 0.85
nt.links.new(cloud_mask.outputs["Value"], cloud_fac.inputs[0])
mix = nt.nodes.new("ShaderNodeMixRGB")
mix.inputs["Color2"].default_value = (1.0, 0.99, 0.97, 1.0)
nt.links.new(cloud_fac.outputs["Value"], mix.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
nt.links.new(mix.outputs["Color"], bg.inputs["Color"])
nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
scene.world = world

# ---- sun
sun_data = bpy.data.lights.new("LC_Sun", type="SUN")
sun_data.energy = 4.0
sun_data.angle = math.radians(2.2)
sun_data.color = (1.0, 0.94, 0.84)
sun = bpy.data.objects.new("LC_Sun", sun_data)
sun.rotation_euler = (math.radians(56), 0, math.radians(-32))
scene.collection.objects.link(sun)

# ---- soft cool fill from the camera-left
fill_data = bpy.data.lights.new("LC_Fill", type="SUN")
fill_data.energy = 0.22
fill_data.angle = math.radians(25)
fill_data.color = (0.72, 0.82, 1.0)
fill = bpy.data.objects.new("LC_Fill", fill_data)
fill.rotation_euler = (math.radians(62), 0, math.radians(-110))
scene.collection.objects.link(fill)

# ---- cameras
def add_camera(name, location, target, lens, clip_start=0.2, clip_end=500):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = clip_start
    cam_data.clip_end = clip_end
    cam = bpy.data.objects.new(name, cam_data)
    cam.location = location
    look_at(cam, target)
    scene.collection.objects.link(cam)
    return cam


cam_main = add_camera("LC_Cam_Main", (9.0, -26.0, 10.8), (0.0, 0.5, 8.7), 30)
cam_close = add_camera("LC_Cam_Close", (6.8, -12.5, 10.0), (1.0, 0.6, 9.2), 40)
cam_wide = add_camera("LC_Cam_Wide", (-8.0, -29.0, 12.5), (-0.5, 0.5, 8.6), 26)
scene.camera = cam_main
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
print("step05 camera/light ready:", len(scene.objects), "objects; active camera:", scene.camera.name)
