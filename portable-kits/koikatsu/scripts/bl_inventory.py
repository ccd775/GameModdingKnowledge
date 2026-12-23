"""Blender inventory of an Optimized model (.blend/.fbx): meshes, materials, UV layers, shape keys, bones.

blender -b <file.blend> --factory-startup --disable-autoexec --python bl_inventory.py -- <out.json>
(for an .fbx: blender -b --factory-startup --python bl_inventory.py -- <out.json> <file.fbx>)
Bones are grouped into the humanoid core vs. extra chains (hair, tail, coat, ...) by walking from each
non-humanoid bone up to its nearest humanoid ancestor.
"""
import json
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]
if len(argv) > 1:
    bpy.ops.import_scene.fbx(filepath=argv[1])

HUMANOID = {"hips", "spine", "chest", "upperchest", "neck", "head", "shoulder", "upperarm", "lowerarm", "hand",
            "upperleg", "lowerleg", "foot", "toes", "eye", "jaw", "thumb", "index", "middle", "ring", "little"}


def is_core(name):
    n = name.lower().replace("_", "").replace(".", "").replace(" ", "")
    for side in ("left", "right", "l", "r"):
        for core in HUMANOID:
            if n in (core, core + side, side + core) or n.startswith(core) and n[len(core):] in ("", "l", "r", "left", "right"):
                return True
    return n in ("armature", "root") or any(n == c for c in HUMANOID)


res = {"meshes": [], "armatures": []}
for ob in bpy.data.objects:
    if ob.type == "MESH":
        me = ob.data
        res["meshes"].append(dict(
            name=ob.name, verts=len(me.vertices), tris=sum(len(p.vertices) - 2 for p in me.polygons),
            materials=[m.name if m else None for m in me.materials], uv=[u.name for u in me.uv_layers],
            shapekeys=[k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
            groups=len(ob.vertex_groups), parent=ob.parent.name if ob.parent else None,
            armature=next((m.object.name for m in ob.modifiers if m.type == "ARMATURE" and m.object), None)))
    elif ob.type == "ARMATURE":
        bones = ob.data.bones
        chains = {}
        for b in bones:
            if is_core(b.name):
                continue
            p = b.parent
            while p is not None and not is_core(p.name):
                p = p.parent
            root = b
            while root.parent is not None and not is_core(root.parent.name):
                root = root.parent
            key = f"{p.name if p else '-'} > {root.name}"
            chains.setdefault(key, []).append(b.name)
        res["armatures"].append(dict(name=ob.name, bones=len(bones),
                                     core=[b.name for b in bones if is_core(b.name)],
                                     chains={k: len(v) for k, v in sorted(chains.items())},
                                     chain_bones=chains))
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("INVENTORY", out, len(res["meshes"]), "meshes")
