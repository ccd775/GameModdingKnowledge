"""Extract the original meshes (positions + UV0 + triangles) of a .unitypackage, for UV0 restoration.

usage: python upk_meshes.py <package.unitypackage> <out dir> [blender.exe]
- Binary Unity .asset files (e.g. NDMF/Modular Avatar bakes) are read with UnityPy: every Mesh -> npz.
- .fbx files are extracted and exported through Blender (bl_fbx_meshes.py): every mesh object -> npz.
Writes <out>/src/<n>_<name>.npz with V (n,3) float64 raw positions, uv (n,2), T (m,3) int, S (m,) submesh, and
<out>/src/index.json. Positions stay in each file's own space; align with uvrestore.align_source().
"""
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


def main():
    pkg, out = sys.argv[1], Path(sys.argv[2])
    blender = sys.argv[3] if len(sys.argv) > 3 else None
    (out / "src").mkdir(parents=True, exist_ok=True)
    (out / "fbx").mkdir(parents=True, exist_ok=True)
    t = tarfile.open(pkg, "r:gz")
    paths, assets = {}, {}
    for m in t.getmembers():
        g, _, leaf = m.name.partition("/")
        if leaf == "pathname":
            paths[g] = t.extractfile(m).read().decode("utf-8").splitlines()[0]
        elif leaf == "asset":
            assets[g] = m
    index = []
    import UnityPy
    from UnityPy.helpers.MeshHelper import MeshHandler
    fbx = []
    guid_of = {}
    for g, p in sorted(paths.items(), key=lambda x: x[1]):
        if g not in assets:
            continue
        low = p.lower()
        if low.endswith(".fbx"):
            dst = out / "fbx" / (g[:8] + "_" + Path(p).name)
            dst.write_bytes(t.extractfile(assets[g]).read())
            fbx.append((p, dst))
            guid_of[p] = g
        elif low.endswith(".asset") or low.endswith(".mesh"):
            b = t.extractfile(assets[g]).read()
            if b[:5] == b"%YAML":
                continue
            try:
                env = UnityPy.load(b)
            except Exception:
                continue
            for o in env.objects:
                if o.type.name != "Mesh":
                    continue
                me = o.read()
                h = MeshHandler(me)
                h.process()
                if not h.m_Vertices:
                    continue
                V = np.array(h.m_Vertices, np.float64).reshape(-1, 3)
                uv = np.array(h.m_UV0, np.float32).reshape(-1, 2) if h.m_UV0 else np.zeros((len(V), 2), np.float32)
                tris = h.get_triangles()
                T = np.concatenate([np.array(x, np.int64).reshape(-1, 3) for x in tris])
                S = np.concatenate([np.full(len(x), i) for i, x in enumerate(tris)])
                n = len(index)
                f = out / "src" / f"{n:03d}_{me.m_Name or 'mesh'}.npz"
                np.savez_compressed(f, V=V, uv=uv, T=T, S=S)
                index.append(dict(file=f.name, name=me.m_Name, origin=p, kind="unity-mesh", verts=len(V), tris=len(T),
                                  guid=g, fileID=str(o.path_id), submeshes=len(tris)))
    if fbx and blender:
        for p, dst in fbx:
            lst = out / "fbx" / (dst.stem + ".json")
            env = dict(os.environ, BLENDER_USER_RESOURCES=str(out / ".blender_profile"))
            subprocess.run([blender, "-b", "--factory-startup", "--disable-autoexec", "--python",
                            str(HERE / "bl_fbx_meshes.py"), "--", str(dst), str(out / "src"), str(len(index)), str(lst)],
                           check=True, env=env, stdout=subprocess.DEVNULL)
            for e in json.load(open(lst, encoding="utf-8")):
                e["origin"] = p
                e["guid"] = guid_of[p]
                index.append(e)
    json.dump(index, open(out / "src" / "index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for e in index:
        print(f"{e['file']:50s} {e['verts']:7d} {e['tris']:7d}  {e['origin']}")


if __name__ == "__main__":
    main()
