"""Blender side of upk_meshes.py: import one FBX, write every mesh (armature rest pose, shape keys off) as npz.

blender -b --factory-startup --disable-autoexec --python bl_fbx_meshes.py -- <file.fbx> <out dir> <start index> <list.json>
npz: V (n,3) world positions in metres (Blender world, Z up), uv (n,2) per-corner -> stored per unique corner,
T (m,3), S (m,) material slot. Vertices are split per corner so each corner has its own UV.
"""
import json
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
src, out, start, lst = argv[0], argv[1], int(argv[2]), argv[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
for a in bpy.data.objects:
    if a.type == "ARMATURE":
        a.data.pose_position = "REST"
for o in bpy.data.objects:
    if o.type == "MESH" and o.data.shape_keys:
        for k in o.data.shape_keys.key_blocks:
            k.value = 0.0
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
res = []
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    nV, nT = len(me.vertices), len(me.loop_triangles)
    if nT == 0:
        ev.to_mesh_clear()
        continue
    co = np.empty(nV * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world, np.float64)
    co = co @ M[:3, :3].T + M[:3, 3]
    tv = np.empty(nT * 3, np.int64); me.loop_triangles.foreach_get("vertices", tv)
    tl = np.empty(nT * 3, np.int64); me.loop_triangles.foreach_get("loops", tl)
    tm = np.empty(nT, np.int64); me.loop_triangles.foreach_get("material_index", tm)
    luv = np.zeros(len(me.loops) * 2, np.float32)
    if me.uv_layers:
        me.uv_layers[0].data.foreach_get("uv", luv)
    luv = luv.reshape(-1, 2)
    V = co[tv]                      # per corner
    uv = luv[tl]
    T = np.arange(nT * 3).reshape(-1, 3)
    n = start + len(res)
    f = os.path.join(out, f"{n:03d}_{o.name}.npz")
    np.savez_compressed(f, V=V, uv=uv, T=T, S=tm)
    res.append(dict(file=os.path.basename(f), name=o.name, kind="fbx-mesh", verts=int(len(V)), tris=int(nT),
                    materials=[m.name if m else None for m in o.data.materials]))
    ev.to_mesh_clear()
json.dump(res, open(lst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("FBXMESHES", len(res))
