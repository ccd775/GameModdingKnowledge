"""Turn upk_liltoon_dump.py output into a JsonUtility-friendly build spec for the Unity 5.6 builder (KKLilBuild.cs).

usage: python kk_liltoon_spec.py <dump dir> <unity project> <work folder under Assets> <spec.json> <material> [<material> ...]

Copies each texture the listed materials use into <project>/Assets/<work>/Tex/ (unique file names) and writes
spec.json with materials (shader asset path, render queue, keywords, floats, colors, textures + scale/offset) and
textures (original import settings). Items (prefabs) are added by the caller, see liltest_machineear.py.
"""
import json
import re
import shutil
import sys
from pathlib import Path

SHADER_DIR = "Assets/lilToon/Shader/"


def tex_name(path: str) -> str:
    p = Path(path)
    stem = re.sub(r"[^\w.-]+", "_", p.parent.name + "__" + p.stem)
    return stem + p.suffix.lower()


def build(dump: Path, project: Path, work: str, names: list[str]) -> dict:
    mats = json.loads((dump / "mats.json").read_text(encoding="utf-8"))
    texinfo = mats.pop("_textures")
    texdir = project / "Assets" / work / "Tex"
    texdir.mkdir(parents=True, exist_ok=True)
    spec_mats, spec_tex = [], {}
    for n in names:
        m = mats[n]
        texs = []
        for prop, t in sorted(m["tex"].items()):
            dst = f"Assets/{work}/Tex/{tex_name(t['path'])}"
            if dst not in spec_tex:
                shutil.copyfile(dump / "tex" / t["path"], project / dst)
                spec_tex[dst] = dict(path=dst, **{k: v for k, v in texinfo[t["path"]].items() if k != "guid"})
            texs.append(dict(name=prop, path=dst, sx=t["scale"][0], sy=t["scale"][1], ox=t["offset"][0], oy=t["offset"][1]))
        spec_mats.append(dict(
            name=n, shader=SHADER_DIR + m["shader"], renderQueue=m["renderQueue"], keywords=m["keywords"],
            floats=[dict(name=k, value=v) for k, v in sorted(m["floats"].items())],
            colors=[dict(name=k, r=c[0], g=c[1], b=c[2], a=c[3]) for k, c in sorted(m["colors"].items())],
            textures=texs))
    return dict(materials=spec_mats, textures=list(spec_tex.values()))


if __name__ == "__main__":
    dump, project, work, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
    spec = build(dump, project, work, sys.argv[5:])
    out.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(spec['materials'])} materials, {len(spec['textures'])} textures -> {out}")
