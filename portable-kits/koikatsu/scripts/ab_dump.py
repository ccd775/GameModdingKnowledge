import sys, collections, UnityPy
env = UnityPy.load(sys.argv[1])
cnt = collections.Counter(o.type.name for o in env.objects)
print("types:", dict(cnt))
scripts = collections.Counter()
roots = []
for o in env.objects:
    if o.type.name == "MonoBehaviour":
        try:
            d = o.read(); s = d.m_Script.read(); scripts[s.m_ClassName] += 1
        except Exception as e: scripts["?"+type(e).__name__] += 1
    if o.type.name == "GameObject":
        g = o.read(); t = g.m_Transform.read() if hasattr(g,'m_Transform') else None
        try:
            tr = [c for c in g.m_Components]
        except Exception: tr=[]
        if t is not None and (t.m_Father is None or t.m_Father.path_id == 0): roots.append(g.m_Name)
print("MonoBehaviour scripts:", dict(scripts))
print("root GameObjects:", roots)
shaders = collections.Counter()
for o in env.objects:
    if o.type.name == "Material":
        m = o.read()
        try: sh = m.m_Shader.read().m_ParsedForm.m_Name
        except Exception:
            try: sh = m.m_Shader.read().m_Name
            except Exception: sh = "?"
        shaders[sh] += 1
print("material shaders:", dict(shaders))
for o in env.objects:
    if o.type.name == "SkinnedMeshRenderer":
        r = o.read()
        try:
            mesh = r.m_Mesh.read(); go = r.m_GameObject.read().m_Name
            print(f"  SMR {go}: mesh={mesh.m_Name} v={(mesh.m_VertexData.m_VertexCount if hasattr(mesh,'m_VertexData') and mesh.m_VertexData else '?')} bones={len(r.m_Bones)} shapes={len(mesh.m_Shapes.channels) if getattr(mesh,'m_Shapes',None) else 0} sub={len(mesh.m_SubMeshes)} mats={len(r.m_Materials)}")
        except Exception as e: print("  SMR ?", e)
