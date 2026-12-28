r"""Side-by-side Workbench renders of kkfit\export_cmp.py output: old_* on the KK body at x = 0, new_* shifted +X.

usage: blender -b --factory-startup --disable-autoexec --python bl_render_cmp.py -- <obj dir> <out prefix> <ymin> <ymax>
  ymin / ymax: KK root-space height band to frame (0.55 1.15 = waist and thighs)
Writes <prefix>_front.png (old left, new right), <prefix>_back.png (seen from behind: new LEFT, old right) and
<prefix>_side_old.png / _side_new.png (character's right side). Each part gets one colour in both versions.
"""
import glob
import math
import os
import sys

import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
d, out, ymin, ymax = a[0], a[1], float(a[2]), float(a[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
SHIFT = 0.75
COLS = [(0.95, 0.55, 0.2, 1), (0.3, 0.6, 0.95, 1), (0.4, 0.85, 0.4, 1), (0.85, 0.4, 0.8, 1), (0.9, 0.85, 0.3, 1)]


def imp(path, dx, col):
    bpy.ops.wm.obj_import(filepath=path, forward_axis="NEGATIVE_Z", up_axis="Y")   # Unity (x, y, z) -> (x, -z, y)
    o = bpy.context.selected_objects[0]
    o.location.x += dx
    m = bpy.data.materials.new(os.path.basename(path))
    m.diffuse_color = col
    o.data.materials.clear()
    o.data.materials.append(m)


names = sorted({os.path.basename(p)[4:] for p in glob.glob(os.path.join(d, "old_*.obj"))})
for dx in (0, SHIFT):
    imp(os.path.join(d, "body.obj"), dx, (0.93, 0.82, 0.76, 1))
for i, n in enumerate(names):
    imp(os.path.join(d, "old_" + n), 0, COLS[i % len(COLS)])
    imp(os.path.join(d, "new_" + n), SHIFT, COLS[i % len(COLS)])
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "MATERIAL"
sc.display.shading.show_backface_culling = False
sc.display.shading.show_cavity = True
sc.render.resolution_x, sc.render.resolution_y = 1800, 1000
zc, h = (ymin + ymax) / 2, ymax - ymin
cd = bpy.data.cameras.new("c")
cd.type = "ORTHO"
cd.ortho_scale = max(h * 1.8, SHIFT + 0.9)
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam
for name, loc, rot in (("back", (SHIFT / 2, 5, zc), (math.pi / 2, 0, math.pi)),
                       ("front", (SHIFT / 2, -5, zc), (math.pi / 2, 0, 0))):
    cam.location, cam.rotation_euler = Vector(loc), rot
    sc.render.filepath = f"{out}_{name}.png"
    bpy.ops.render.render(write_still=True)
cd.ortho_scale = max(h * 1.25, 0.9)
sc.render.resolution_x = 1000
for tag, dx in (("old", 0), ("new", SHIFT)):
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = abs(o.location.x - dx) > 1e-6
    cam.location, cam.rotation_euler = Vector((dx - 5, -0.15, zc)), (math.pi / 2, 0, -math.pi / 2)
    sc.render.filepath = f"{out}_side_{tag}.png"
    bpy.ops.render.render(write_still=True)
print("RENDERED", out)
