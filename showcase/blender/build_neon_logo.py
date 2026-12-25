import math
import os
import bpy

OUT_DIR = "/home/antigravity/creator_showcase/01_blender_3d"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Clean empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = False  # Ubuntu apt Blender lacks OpenImageDenoiser
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 4

scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(OUT_DIR, "neon_creator_logo.png")

# Color management for rich neon contrast
scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
scene.view_settings.exposure = 0.1

# 2. Dark studio world
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.010, 0.014, 0.028, 1.0)
bg.inputs[1].default_value = 0.55


def make_pbr_material(name, base_color, metallic=0.0, roughness=0.3, emission_color=None, emission_strength=0.0, coat=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission_color and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


mat_titanium = make_pbr_material("DarkTitanium", (0.035, 0.045, 0.075), metallic=0.92, roughness=0.22, coat=0.45)
mat_floor = make_pbr_material("StudioFloor", (0.012, 0.015, 0.026), metallic=0.35, roughness=0.14)
mat_neon_cyan = make_pbr_material("NeonCyan", (0.0, 0.9, 1.0), metallic=0.1, roughness=0.1, emission_color=(0.0, 0.88, 1.0), emission_strength=10.0)
mat_neon_magenta = make_pbr_material("NeonMagenta", (1.0, 0.06, 0.42), metallic=0.1, roughness=0.1, emission_color=(1.0, 0.06, 0.45), emission_strength=9.0)
mat_play_core = make_pbr_material("PlayCoreRed", (0.92, 0.03, 0.12), metallic=0.25, roughness=0.12, emission_color=(1.0, 0.04, 0.12), emission_strength=2.2, coat=0.9)
mat_gold_node = make_pbr_material("GoldNode", (1.0, 0.72, 0.18), metallic=0.95, roughness=0.16, emission_color=(1.0, 0.65, 0.10), emission_strength=2.0)

# 3. Studio reflective floor
bpy.ops.mesh.primitive_plane_add(size=35.0, location=(0, 0, -2.15))
floor = bpy.context.active_object
floor.name = "StudioFloor"
floor.data.materials.append(mat_floor)

# 4. Outer Hexagonal Brushed-Titanium Emblem Badge
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=1.55, depth=0.36, location=(0, 0, 0.1))
hex_badge = bpy.context.active_object
hex_badge.name = "HexBadge"
hex_badge.rotation_euler = (math.radians(90), 0, 0)
bev = hex_badge.modifiers.new(name="Bevel", type="BEVEL")
bev.width = 0.08
bev.segments = 4
bpy.ops.object.shade_smooth()
hex_badge.data.materials.append(mat_titanium)

# 5. Glowing Cyan Outer Hex Rim aligned tightly with the HexBadge
bpy.ops.mesh.primitive_torus_add(
    major_radius=1.60,
    minor_radius=0.042,
    major_segments=6,
    minor_segments=24,
    location=(0, -0.02, 0.1),
)
hex_rim = bpy.context.active_object
hex_rim.name = "NeonHexRim"
hex_rim.rotation_euler = (math.radians(90), math.radians(30), 0)
bpy.ops.object.shade_smooth()
hex_rim.data.materials.append(mat_neon_cyan)

# 6. 3D YouTube Play Triangle (extruded + beveled)
curve_data = bpy.data.curves.new(name="PlayTriCurve", type="CURVE")
curve_data.dimensions = "2D"
curve_data.fill_mode = "BOTH"
curve_data.extrude = 0.18
curve_data.bevel_depth = 0.045
curve_data.bevel_resolution = 5

spline = curve_data.splines.new("POLY")
pts = [(-0.46, 0.56, 0.0, 1.0), (-0.46, -0.56, 0.0, 1.0), (0.64, 0.0, 0.0, 1.0)]
spline.points.add(len(pts) - 1)
for idx, pt in enumerate(pts):
    spline.points[idx].co = pt
spline.use_cyclic_u = True

play_obj = bpy.data.objects.new("PlayTriangle", curve_data)
bpy.context.collection.objects.link(play_obj)
play_obj.location = (0.04, -0.22, 0.1)
play_obj.rotation_euler = (math.radians(90), 0, 0)
play_obj.data.materials.append(mat_play_core)

# 7. Dual Tilted AI Orbit Rings (Neon Cyan + Magenta)
bpy.ops.mesh.primitive_torus_add(
    major_radius=2.12,
    minor_radius=0.030,
    major_segments=96,
    minor_segments=20,
    location=(0, 0, 0.1),
)
ring_1 = bpy.context.active_object
ring_1.name = "OrbitRingCyan"
ring_1.rotation_euler = (math.radians(68), math.radians(22), math.radians(15))
bpy.ops.object.shade_smooth()
ring_1.data.materials.append(mat_neon_cyan)

bpy.ops.mesh.primitive_torus_add(
    major_radius=2.28,
    minor_radius=0.026,
    major_segments=96,
    minor_segments=20,
    location=(0, 0, 0.1),
)
ring_2 = bpy.context.active_object
ring_2.name = "OrbitRingMagenta"
ring_2.rotation_euler = (math.radians(-62), math.radians(-28), math.radians(-18))
bpy.ops.object.shade_smooth()
ring_2.data.materials.append(mat_neon_magenta)

# 8. Floating AI / Data Nodes around the emblem
node_positions = [
    (-2.05, -0.35, 0.85, 0.12, mat_neon_cyan),
    (2.12, -0.45, -0.45, 0.14, mat_neon_magenta),
    (1.75, 0.25, 1.35, 0.11, mat_gold_node),
    (-1.65, 0.20, -1.05, 0.11, mat_gold_node),
    (0.15, -0.75, 1.95, 0.09, mat_neon_cyan),
]
for i, (x, y, z, r, mat) in enumerate(node_positions):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=(x, y, z))
    sp = bpy.context.active_object
    sp.name = f"DataNode_{i+1}"
    bpy.ops.object.shade_smooth()
    sp.data.materials.append(mat)

# 9. Glowing 3D Pedestal Ring on the floor for cinematic reflection
bpy.ops.mesh.primitive_torus_add(
    major_radius=1.95,
    minor_radius=0.025,
    major_segments=96,
    minor_segments=16,
    location=(0, 0, -2.12),
)
pedestal_ring = bpy.context.active_object
pedestal_ring.name = "FloorNeonRing"
bpy.ops.object.shade_smooth()
pedestal_ring.data.materials.append(mat_neon_cyan)

# 10. 3-Point Studio Lighting
def add_area_light(name, loc, rot_deg, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lgt = bpy.context.active_object
    lgt.name = name
    lgt.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    lgt.data.energy = energy
    lgt.data.size = size
    lgt.data.color = color
    return lgt

add_area_light("KeyLight", (4.5, -5.5, 4.2), (55, 0, 38), 320.0, 3.2, (0.95, 0.97, 1.0))
add_area_light("FillLightCyan", (-5.0, -4.0, 2.2), (70, 0, -52), 180.0, 4.0, (0.25, 0.85, 1.0))
add_area_light("RimLightMagenta", (0.5, 4.8, 3.6), (125, 0, 180), 260.0, 3.8, (1.0, 0.25, 0.65))

# 11. Camera with TRACK_TO constraint on center target — full-frame shot
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, -0.05))
target = bpy.context.active_object
target.name = "CameraTarget"

bpy.ops.object.camera_add(location=(0.85, -9.8, 1.15))
cam = bpy.context.active_object
cam.name = "MainCamera"
cam.data.lens = 42.0
track = cam.constraints.new(type="TRACK_TO")
track.target = target
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"
scene.camera = cam

# 12. Save editable .blend, export .glb & .obj, and render PNG
blend_path = os.path.join(OUT_DIR, "neon_creator_logo.blend")
glb_path = os.path.join(OUT_DIR, "neon_creator_logo.glb")
obj_path = os.path.join(OUT_DIR, "neon_creator_logo.obj")

bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB")
bpy.ops.wm.obj_export(filepath=obj_path)
bpy.ops.render.render(write_still=True)

print("DONE:", blend_path, glb_path, obj_path, scene.render.filepath)
