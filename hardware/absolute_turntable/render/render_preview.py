"""Render the README preview.

    blender -b -noaudio -P render_preview.py -- model.glb preview.png
"""
import bpy
import sys
from mathutils import Vector

model, out = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=model)

bpy.ops.object.light_add(type="SUN", location=(0.15, -0.1, 0.25))
sun = bpy.context.object
sun.data.energy = 3.0
sun.data.angle = 0.3
sun.rotation_euler = (0.55, 0.15, 0.55)

bpy.ops.object.light_add(type="AREA", location=(-0.15, 0.1, 0.2))
fill = bpy.context.object
fill.data.energy = 0.5
fill.data.size = 0.4

bpy.ops.object.camera_add(location=(0.15, -0.15, 0.22))
camera = bpy.context.object
camera.rotation_euler = (Vector((0, 0, 0.001)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 55
bpy.context.scene.camera = camera

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.render.resolution_x = 1400
scene.render.resolution_y = 1050
scene.world.color = (0.02, 0.022, 0.026)
scene.view_settings.view_transform = "Standard"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
