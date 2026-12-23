"""Offline check: skinned clothes triangles bound to both legs (or both arms) - they stretch into a bar between the
limbs when the pose parts them (v1.0.2 WatchCat / UnendingFlame shoes: 363 / 863 triangles, from the KK weight
transfer picking the other leg's skin near the midline; fixed in v1.0.3 by kkfit/fit.py transfer_weights).

usage: python bundle_crossside.py <zipmod | .unity3d> [renderer-name-substring ...]
A bone's side is that of the nearest ancestor-or-self named like a KK limb bone (cf_*_L / cf_*_R), so physics chains
implanted under a KK bone take its side whatever they are called (UF's Sleeve_L_* hangs from the right forearm).
A vertex is left / right when its weighted side is beyond +-0.5; a triangle crosses when it has both.
Exit code 1 when any renderer has a crossing triangle (Karin's own meshes have none for the three 2026-12 cards;
a future garment that legitimately spans the legs would show up here and needs a look, not an automatic pass)."""
import io
import re
import sys
import zipfile

import UnityPy
from UnityPy.helpers.MeshHelper import MeshHandler

SIDE = re.compile(r"^cf_.*_([LR])$")


def bundles(path):
    if path.endswith(".unity3d"):
        yield path, open(path, "rb").read()
        return
    z = zipfile.ZipFile(path)
    for n in z.namelist():
        if n.endswith(".unity3d") and "thumb" not in n:
            yield n, z.read(n)


def bone_side(ptr, cache):
    """+1 / -1 / 0 from the transform (PPtr) up"""
    key = ptr.path_id
    if key in cache:
        return cache[key]
    p, s = ptr, 0
    while p is not None and p.path_id:
        t = p.read()
        m = SIDE.match(t.m_GameObject.read().m_Name)
        if m:
            s = 1 if m.group(1) == "L" else -1
            break
        p = t.m_Father
    cache[key] = s
    return s


def main():
    path, pats = sys.argv[1], [p.lower() for p in sys.argv[2:]]
    bad_total = 0
    for name, data in bundles(path):
        env = UnityPy.load(io.BytesIO(data))
        cache = {}
        for o in env.objects:
            if o.type.name != "SkinnedMeshRenderer":
                continue
            smr = o.read()
            go = smr.m_GameObject.read().m_Name
            if pats and not any(p in go.lower() for p in pats):
                continue
            mesh = smr.m_Mesh.read()
            sides = [bone_side(b, cache) for b in smr.m_Bones]
            if not any(sides):
                continue                                   # accessory on its own root: no limb sides
            h = MeshHandler(mesh)
            h.process()
            vs = []
            for bw in mesh.m_Skin:
                s = tot = 0.0
                for k in range(4):
                    w = getattr(bw, f"weight_{k}_")
                    s += w * sides[getattr(bw, f"boneIndex_{k}_")]
                    tot += w
                vs.append(s / tot if tot > 0 else 0.0)
            ntri = cross = 0
            for sub in h.get_triangles():
                for tri in sub:
                    ntri += 1
                    c = [vs[i] for i in tri]
                    if max(c) > 0.5 and min(c) < -0.5:
                        cross += 1
            bad_total += cross
            print(f"{'BAD ' if cross else 'ok  '} {go}: {cross} cross-side of {ntri} triangles")
    print("CROSS-SIDE TRIANGLES FOUND" if bad_total else "no cross-side triangles")
    sys.exit(1 if bad_total else 0)


if __name__ == "__main__":
    main()
