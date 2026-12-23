"""List / extract the model files (.fbx) of a .unitypackage.

usage: python upk_fbx_extract.py <package.unitypackage> [<out dir>]   (no out dir = list only)
Extracts to <out>/<asset path>.
"""
import sys
import tarfile
from pathlib import Path

pkg = sys.argv[1]
out = Path(sys.argv[2]) if len(sys.argv) > 2 else None
t = tarfile.open(pkg, "r:gz")
paths, assets = {}, {}
for m in t.getmembers():
    g, _, leaf = m.name.partition("/")
    if leaf == "pathname":
        paths[g] = t.extractfile(m).read().decode("utf-8").splitlines()[0]
    elif leaf == "asset":
        assets[g] = m
for g, p in sorted(paths.items(), key=lambda x: x[1]):
    if p.lower().endswith(".fbx") and g in assets:
        print(f"{assets[g].size:>12d}  {p}")
        if out:
            dst = out / p
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(t.extractfile(assets[g]).read())
