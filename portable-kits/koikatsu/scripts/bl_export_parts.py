"""Export every skinned mesh of an Optimized model (rest pose) plus its armature, for the KK fitting pipeline.

blender -b --factory-startup --disable-autoexec --python bl_export_parts.py -- <model.fbx|.blend> <out dir>

Writes <out>/parts/<name>.npz and <out>/model.json. Coordinates are Blender world space (metres, Z up).
Per part npz: co (V,3) rest-pose world positions (armature at rest, shape keys at their stored values),
vn (V,3) vertex normals, tri_v (T,3) vertex indices, tri_l (T,3) loop indices, tri_m (T,) material slot,
luv (L,2) loop UVs of the active UV layer, ln (L,3) loop (split) normals, w_idx (V,K) / w_val (V,K) weights
into model.json "bones" (K = max influences in that part, zero-padded), plus shape key names/values in json.
"""
import json
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
os.makedirs(os.path.join(out, "parts"), exist_ok=True)
if src.lower().endswith(".fbx"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=src)
else:
    bpy.ops.wm.open_mainfile(filepath=src)

arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
assert len(arms) == 1, [a.name for a in arms]
arm = arms[0]
arm.data.pose_position = "REST"
bpy.context.view_layer.update()
amw = arm.matrix_world
bones = list(arm.data.bones)
bidx = {b.name: i for i, b in enumerate(bones)}
bone_info = []
for b in bones:
    m = amw @ b.matrix_local
    bone_info.append(dict(name=b.name, parent=b.parent.name if b.parent else None,
                          head=list(amw @ b.head_local), tail=list(amw @ b.tail_local),
                          matrix=[list(r) for r in m]))

dg = bpy.context.evaluated_depsgraph_get()
parts = []


def basis_co(ob):
    """World positions with every shape key at 0 (for matching against the original meshes)."""
    keys = ob.data.shape_keys.key_blocks if ob.data.shape_keys else []
    saved = [k.value for k in keys]
    for k in keys:
        k.value = 0.0
    bpy.context.view_layer.update()
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = e.to_mesh()
    c = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", c)
    e.to_mesh_clear()
    for k, v in zip(keys, saved):
        k.value = v
    bpy.context.view_layer.update()
    M = np.array(ob.matrix_world, np.float64)
    return (c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]).astype(np.float32)


for pi, ob in enumerate([o for o in bpy.data.objects if o.type == "MESH"]):
    me0 = ob.data
    co_basis = basis_co(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    sk = []
    if me0.shape_keys:
        sk = [(k.name, k.value) for k in me0.shape_keys.key_blocks if k.value != 0.0 and k.name != "Basis"]
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    mw = ob.matrix_world
    nV, nL, nT = len(me.vertices), len(me.loops), len(me.loop_triangles)
    co = np.empty(nV * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vn = np.empty(nV * 3, np.float32); me.vertices.foreach_get("normal", vn); vn = vn.reshape(-1, 3)
    M = np.array(mw, np.float64)
    co = (co @ M[:3, :3].T + M[:3, 3]).astype(np.float32)
    N = np.linalg.inv(M[:3, :3]).T
    vn = vn @ N.T; vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    tri_v = np.empty(nT * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri_v)
    tri_l = np.empty(nT * 3, np.int32); me.loop_triangles.foreach_get("loops", tri_l)
    tri_m = np.empty(nT, np.int32); me.loop_triangles.foreach_get("material_index", tri_m)
    luv = np.zeros(nL * 2, np.float32)
    if me.uv_layers.active:
        me.uv_layers.active.data.foreach_get("uv", luv)
    ln = np.empty(nL * 3, np.float32)
    me.loops.foreach_get("normal", ln)
    ln = ln.reshape(-1, 3) @ N.T
    ln /= np.maximum(np.linalg.norm(ln, axis=1, keepdims=True), 1e-12)
    # weights (from the original mesh: evaluated meshes keep vertex groups when no topology modifiers apply)
    gname = {g.index: g.name for g in ob.vertex_groups}
    rows = []
    src_me = me if len(me.vertices) == len(me0.vertices) else me0
    for v in src_me.vertices:
        r = [(bidx[gname[g.group]], g.weight) for g in v.groups if g.weight > 0 and gname.get(g.group) in bidx]
        r.sort(key=lambda x: -x[1])
        rows.append(r)
    K = max(1, max(len(r) for r in rows))
    w_idx = np.zeros((nV, K), np.int32); w_val = np.zeros((nV, K), np.float32)
    for i, r in enumerate(rows):
        for j, (bi, wv) in enumerate(r):
            w_idx[i, j] = bi; w_val[i, j] = wv
    fname = f"{pi:02d}_{ob.name}.npz"
    np.savez_compressed(os.path.join(out, "parts", fname), co=co, co_basis=co_basis, vn=vn.astype(np.float32),
                        tri_v=tri_v.reshape(-1, 3), tri_l=tri_l.reshape(-1, 3), tri_m=tri_m, luv=luv.reshape(-1, 2),
                        ln=ln.astype(np.float32), w_idx=w_idx, w_val=w_val)
    parts.append(dict(name=ob.name, file=fname, verts=nV, tris=nT, loops=nL, materials=[m.name if m else None for m in me0.materials],
                      uv=me.uv_layers.active.name if me.uv_layers.active else None, shape_keys_nonzero=sk,
                      max_influences=K, unweighted=int(sum(1 for r in rows if not r))))
    ev.to_mesh_clear()
json.dump(dict(source=src, armature=arm.name, bones=bone_info, parts=parts), open(os.path.join(out, "model.json"), "w",
          encoding="utf-8"), ensure_ascii=False, indent=1)
print("EXPORTED", len(parts), "parts", len(bones), "bones ->", out)
