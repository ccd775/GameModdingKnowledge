"""Front (and back) preview render of a model .blend/.fbx with Workbench textured shading.

usage: blender -b --factory-startup --disable-autoexec <file.blend> --python bl_preview.py -- <out_prefix> [height_px]
       (for .fbx: blender -b ... --python bl_preview.py -- <out_prefix> [height_px] --fbx <file.fbx>)
Writes <out_prefix>_front.png and <out_prefix>_back.png (orthographic, framed on all visible meshes).
"""
import os
import sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
hpx = int(argv[1]) if len(argv) > 1 and not argv[1].startswith("--") else 1600
if "--fbx" in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=argv[argv.index("--fbx") + 1])

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get()]
dg = bpy.context.evaluated_depsgraph_get()
lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
for o in meshes:
    e = o.evaluated_get(dg)
    for c in e.bound_box:
        w = e.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
ctr = (lo + hi) / 2
size = hi - lo
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = os.environ.get("PV_COLOR", "TEXTURE")
sc.display.shading.show_backface_culling = False
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new("w")
sc.display.shading.background_type = "VIEWPORT" if hasattr(sc.display.shading, "background_type") else None
aspect = max(size.x, 0.3) / size.z * 1.08
sc.render.resolution_y = hpx
sc.render.resolution_x = int(hpx * min(max(aspect, 0.5), 1.2))
cam_d = bpy.data.cameras.new("pv")
cam_d.type = "ORTHO"
cam_d.ortho_scale = max(size.z, size.x / min(max(aspect, 0.5), 1.2)) * 1.06
cam = bpy.data.objects.new("pv", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
for name, sign in (("front", -1), ("back", 1)):
    # Blender VRM/Unity exports face -Y: front camera sits on -Y looking +Y
    cam.location = Vector((ctr.x, ctr.y + sign * (size.y + 5), ctr.z))
    cam.rotation_euler = (1.5707963, 0, 0 if sign < 0 else 3.14159265)
    sc.render.filepath = f"{out}_{name}.png"
    bpy.ops.render.render(write_still=True)
print("PREVIEW", out, tuple(round(v, 3) for v in size))
