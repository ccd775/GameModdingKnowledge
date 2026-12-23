"""Dump every lilToon material of a .unitypackage, with the textures it uses and their import settings.

usage: python upk_liltoon_dump.py <package.unitypackage> <out dir>
Writes <out>/mats.json and extracts each referenced texture to <out>/tex/<asset path> (original bytes).

mats.json: {material name: {path, shader, renderQueue, keywords, floats{}, colors{name: [r,g,b,a]},
            tex{prop: {path, scale[2], offset[2]}}}}, plus "_textures": {path: importer settings}.
Importer settings come from the asset's .meta (TextureImporter): textureType (0 default, 1 normal map),
sRGB, wrapU/V (0 repeat, 1 clamp), filterMode (0 point, 1 bilinear, 2 trilinear), mipmaps, alphaIsTransparency,
textureShape (1 2D, 2 cube), maxTextureSize.
"""
import json
import re
import sys
import tarfile
from pathlib import Path

PKG, OUT = Path(sys.argv[1]), Path(sys.argv[2])


def num(s):
    return float(s) if re.match(r"^-?[\d.]+(e[-+]?\d+)?$", s, re.I) else s


def section(text, name):
    m = re.search(r"\n    %s:\n(.*?)(?=\n    m_\w+:|\Z)" % name, text, re.S)
    return m.group(1) if m else ""


def main():
    t = tarfile.open(PKG, "r:gz")
    paths, assets, metas = {}, {}, {}
    for m in t.getmembers():
        g, _, leaf = m.name.partition("/")
        if leaf == "pathname":
            paths[g] = t.extractfile(m).read().decode("utf-8").splitlines()[0]
        elif leaf == "asset":
            assets[g] = m
        elif leaf == "asset.meta":
            metas[g] = m
    shaders = {g: p for g, p in paths.items() if p.endswith(".shader")}
    # materials the package's prefabs actually reference: on a name clash (two "Hair.mat" from different bases)
    # the referenced one keeps the plain name, so renderer material names resolve to the right material
    referenced = set()
    for g, p in paths.items():
        if p.endswith(".prefab") and g in assets:
            pt = t.extractfile(assets[g]).read().decode("utf-8", "replace")
            for sec in re.findall(r"m_Materials:\n((?:\s+- \{[^}]*\}\n)+)", pt):
                referenced.update(re.findall(r"guid: (\w{32})", sec))
    out, used, owner = {}, set(), {}
    for g, p in sorted(paths.items(), key=lambda x: x[1]):
        if not p.endswith(".mat") or g not in assets:
            continue
        s = t.extractfile(assets[g]).read().decode("utf-8", "replace").replace("\r\n", "\n")
        sh = re.search(r"m_Shader: \{fileID: \d+, guid: (\w+)", s)
        shader = shaders.get(sh.group(1), "") if sh else ""
        if "/lilToon/" not in shader:
            continue
        name = re.search(r"\n  m_Name: (.*)", s).group(1).strip()
        rq = int(re.search(r"m_CustomRenderQueue: (-?\d+)", s).group(1))
        kw = []
        for key in ("m_ShaderKeywords", "m_ValidKeywords"):
            mm = re.search(r"\n  %s:(.*?)(?=\n  m_\w+:)" % key, s, re.S)
            if mm:
                kw += re.findall(r"[A-Z_][A-Z0-9_]{2,}", mm.group(1))
        tex = {}
        for prop, guid, sx, sy, ox, oy in re.findall(
                r"\n    - (_\w+):\n        m_Texture: \{fileID: -?\d+(?:, guid: (\w+), type: \d+)?\}\n"
                r"        m_Scale: \{x: ([-\d.e]+), y: ([-\d.e]+)\}\n        m_Offset: \{x: ([-\d.e]+), y: ([-\d.e]+)\}", s):
            if guid and guid in paths:
                tex[prop] = dict(path=paths[guid], scale=[float(sx), float(sy)], offset=[float(ox), float(oy)])
                used.add(guid)
        floats = {k: float(v) for k, v in re.findall(r"\n    - (_\w+): (-?[\d.]+(?:e[-+]?\d+)?)(?=\n)", section(s, "m_Floats") + "\n")}
        floats.update({k: float(v) for k, v in re.findall(r"\n    - (_\w+): (-?[\d.]+(?:e[-+]?\d+)?)(?=\n)", section(s, "m_Ints") + "\n")})
        colors = {k: [float(r), float(gg), float(b), float(a)] for k, r, gg, b, a in re.findall(
            r"\n    - (_\w+): \{r: ([-\d.e]+), g: ([-\d.e]+), b: ([-\d.e]+), a: ([-\d.e]+)\}", section(s, "m_Colors"))}
        entry = dict(path=p, guid=g, shader=shader.rsplit("/", 1)[-1], renderQueue=rq, keywords=sorted(set(kw)),
                     floats=floats, colors=colors, tex=tex)
        if name in out:
            prev = out[name]
            keep_new = g in referenced and prev["guid"] not in referenced
            loser = prev if keep_new else entry
            out[name + "__" + loser["guid"][:6]] = loser
            if keep_new:
                out[name] = entry
            print(f"name clash {name!r}: kept {out[name]['path']} (prefab-referenced: {out[name]['guid'] in referenced}), "
                  f"other -> {name}__{loser['guid'][:6]}")
        else:
            out[name] = entry
    texinfo = {}
    for g in sorted(used):
        p = paths[g]
        dst = OUT / "tex" / p
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(t.extractfile(assets[g]).read())
        meta = t.extractfile(metas[g]).read().decode("utf-8", "replace").replace("\r\n", "\n") if g in metas else ""

        def iv(key, default=None):
            mm = re.search(r"\n\s+%s: (-?\d+)" % key, meta)
            return int(mm.group(1)) if mm else default
        texinfo[p] = dict(textureType=iv("textureType", 0), sRGB=iv("sRGBTexture", 1), wrapU=iv("wrapU", 0),
                          wrapV=iv("wrapV", 0), filterMode=iv("filterMode", 1), mipmaps=iv("enableMipMap", 1),
                          alphaIsTransparency=iv("alphaIsTransparency", 0), textureShape=iv("textureShape", 1),
                          maxTextureSize=iv("maxTextureSize", 2048), guid=g)
    out["_textures"] = texinfo
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(out) - 1} lilToon materials, {len(texinfo)} textures -> {OUT}")


if __name__ == "__main__":
    main()
