"""List the renderers of the prefabs in a .unitypackage: GameObject name, mesh reference and material names
per submesh. Used to recover per-triangle materials when an Optimized FBX merged them into atlases.

usage: python upk_renderers.py <package.unitypackage> <out renderers.json>
renderers.json: [{prefab, go, kind (smr|mr), mesh: {guid, fileID, path, name}, materials: [names]}]
mesh.name: for FBX meshes resolved through the FBX .meta (internalIDToNameTable / fileIDToRecycleName);
for binary .asset meshes the name is left empty (match on fileID = UnityPy path_id).
"""
import json
import re
import sys
import tarfile


def docs(text):
    """split Unity YAML into (classID, fileID, body)"""
    out = []
    for m in re.finditer(r"^--- !u!(\d+) &(-?\d+)[^\n]*\n(.*?)(?=^--- !u!|\Z)", text, re.M | re.S):
        out.append((int(m.group(1)), m.group(2), m.group(3)))
    return out


def ref(s):
    m = re.search(r"fileID:\s*(-?\d+)(?:,\s*guid:\s*([0-9a-f]+))?", s)
    return (m.group(1), m.group(2)) if m else (None, None)


def main():
    pkg, out = sys.argv[1], sys.argv[2]
    t = tarfile.open(pkg, "r:gz")
    paths, assets, metas = {}, {}, {}
    for m in t.getmembers():
        g, _, leaf = m.name.partition("/")
        if leaf == "pathname":
            paths[g] = t.extractfile(m).read().decode("utf-8").splitlines()[0]
        elif leaf == "asset":
            assets[g] = m
        elif leaf == "asset.meta":
            metas[g] = m
    mat_name = {}
    for g, p in paths.items():
        if p.lower().endswith(".mat") and g in assets:
            txt = t.extractfile(assets[g]).read().decode("utf-8", "replace")
            mm = re.search(r"^\s*m_Name:\s*(.*)$", txt, re.M)
            mat_name[g] = mm.group(1).strip() if mm else p.rsplit("/", 1)[-1][:-4]
    fbx_names = {}
    for g, p in paths.items():
        if p.lower().endswith(".fbx") and g in metas:
            meta = t.extractfile(metas[g]).read().decode("utf-8", "replace")
            names = {}
            # Unity 2019+: internalIDToNameTable: - first: {43: <id>} second: <name>
            for mm in re.finditer(r"-\s*first:\s*\n\s*43:\s*(-?\d+)\s*\n\s*second:\s*(.+)", meta):
                names[mm.group(1)] = mm.group(2).strip()
            # older: fileIDToRecycleName: 4300000: name
            for mm in re.finditer(r"^\s*(43\d{5}):\s*(.+)$", meta, re.M):
                names[mm.group(1)] = mm.group(2).strip()
            fbx_names[g] = names
    rows = []
    for g, p in paths.items():
        if not p.lower().endswith(".prefab") or g not in assets:
            continue
        txt = t.extractfile(assets[g]).read().decode("utf-8", "replace")
        ds = docs(txt)
        go_name = {}
        for cid, fid, body in ds:
            if cid == 1:
                mm = re.search(r"^\s*m_Name:\s*(.*)$", body, re.M)
                go_name[fid] = mm.group(1).strip() if mm else ""
        meshfilter = {}
        for cid, fid, body in ds:
            if cid == 33:                     # MeshFilter
                go = ref(re.search(r"m_GameObject:.*", body).group(0))[0]
                meshfilter[go] = ref(re.search(r"m_Mesh:.*", body).group(0))
        for cid, fid, body in ds:
            if cid not in (137, 23):          # SkinnedMeshRenderer, MeshRenderer
                continue
            go = ref(re.search(r"m_GameObject:.*", body).group(0))[0]
            if cid == 137:
                mesh = ref(re.search(r"m_Mesh:.*", body).group(0))
            else:
                mesh = meshfilter.get(go, (None, None))
            mats = []
            mb = re.search(r"m_Materials:\s*\n((?:\s*-\s*\{[^}]*\}\s*\n)*)", body)
            if mb:
                for line in mb.group(1).strip().splitlines():
                    _, mg = ref(line)
                    mats.append(mat_name.get(mg, mg))
            mpath = paths.get(mesh[1], "")
            mname = fbx_names.get(mesh[1], {}).get(mesh[0], "")
            rows.append(dict(prefab=p, go=go_name.get(go, ""), kind="smr" if cid == 137 else "mr",
                             mesh=dict(guid=mesh[1], fileID=mesh[0], path=mpath, name=mname), materials=mats))
    json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in rows:
        print(f"{r['go'][:28]:28s} {r['mesh']['path'][-40:]:40s} {r['mesh']['fileID']:>22s} {r['mesh']['name'][:20]:20s} {r['materials']}")


if __name__ == "__main__":
    main()
