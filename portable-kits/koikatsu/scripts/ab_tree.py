"""Print prefab hierarchies of a KK bundle: GameObject tree with layer, components,
SkinnedMeshRenderer bone info, and full typetrees of KK/ModBoneImplantor MonoBehaviours.
usage: ab_tree.py <bundle> [rootName ...]   (no names = list roots)"""
import sys, json, UnityPy
env = UnityPy.load(sys.argv[1])
want = set(sys.argv[2:])
gos = {}
for o in env.objects:
    if o.type.name == "GameObject":
        gos[o.path_id] = o
def pname(pp):
    try:
        if pp is None or pp.path_id == 0: return None
        x = pp.read()
        n = getattr(x, "m_Name", None)
        if n: return n
        return x.m_GameObject.read().m_Name
    except Exception as e:
        return f"<{type(e).__name__}>"
def walk(tr, depth):
    g = tr.m_GameObject.read()
    comps = []
    for c in g.m_Components:
        cp = c.component if hasattr(c, "component") else c
        co = cp.deref() if hasattr(cp, "deref") else None
        tn = cp.type.name if hasattr(cp, "type") else "?"
        try:
            ob = cp.read()
        except Exception:
            ob = None
        tname = type(ob).__name__ if ob is not None else tn
        if tname == "MonoBehaviour":
            try: tname = "MB:" + ob.m_Script.read().m_ClassName
            except Exception: pass
        comps.append((tname, cp, ob))
    cn = [c[0] for c in comps if c[0] != "Transform"]
    print("  " * depth + f"{g.m_Name} [L{g.m_Layer}{'' if g.m_IsActive else ' inactive'}] {cn}")
    for tname, cp, ob in comps:
        if tname == "SkinnedMeshRenderer":
            m = ob.m_Mesh.read() if ob.m_Mesh.path_id else None
            print("  " * depth + f"   SMR mesh={m.m_Name if m else None} verts={(m.m_VertexData.m_VertexCount if hasattr(m,"m_VertexData") else "?") if m else 0} bones={len(ob.m_Bones)} root={pname(ob.m_RootBone)} mats={[pname(x) for x in ob.m_Materials]}")
            print("  " * depth + "   bones: " + ",".join(str(pname(b)) for b in ob.m_Bones[:400]))
        elif tname == "MeshRenderer":
            print("  " * depth + f"   MR mats={[pname(x) for x in ob.m_Materials]}")
        elif tname.startswith("MB:") and tname[3:] in ("ChaClothesComponent", "ChaAccessoryComponent", "ChaAccessoryClothes", "BoneImplantProcess", "DynamicBone", "DynamicBoneCollider", "ChaCustomHairComponent"):
            tt = cp.read_typetree()
            def fix(v):
                if isinstance(v, dict) and "m_PathID" in v:
                    return f"->{v['m_PathID']}" if v["m_PathID"] else None
                if isinstance(v, list): return [fix(x) for x in v]
                if isinstance(v, dict): return {k: fix(x) for k, x in v.items()}
                return v
            tt = {k: fix(v) for k, v in tt.items() if k not in ("m_GameObject", "m_Script", "m_Enabled", "m_EditorHideFlags", "m_EditorClassIdentifier", "m_Name")}
            s = json.dumps(tt, ensure_ascii=False)
            print("  " * depth + f"   {tname}: {s[:3000]}")
    for ch in tr.m_Children:
        walk(ch.read(), depth + 1)
roots = []
for pid, o in gos.items():
    g = o.read()
    t = g.m_Transform.read() if hasattr(g, "m_Transform") else None
    if t is None:
        for c in g.m_Components:
            cp = c.component if hasattr(c, "component") else c
            if cp.type.name == "Transform": t = cp.read(); break
    if t is not None and (t.m_Father is None or t.m_Father.path_id == 0):
        roots.append((g.m_Name, t))
if not want:
    print([r[0] for r in roots]); sys.exit()
for n, t in roots:
    if n in want:
        print("=" * 20, n); walk(t, 0)
