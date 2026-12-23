import sys, UnityPy
env = UnityPy.load(sys.argv[1])
def name_of(pptr):
    try:
        if pptr is None or pptr.path_id == 0: return None
        o = pptr.read(); return getattr(o, 'm_Name', None) or o.m_GameObject.read().m_Name
    except Exception as e: return f"<{type(e).__name__}>"
for o in env.objects:
    if o.type.name != "MonoBehaviour": continue
    tree = o.read_typetree()
    d = o.read(); cls = d.m_Script.read().m_ClassName
    go = d.m_GameObject.read().m_Name
    if cls == "DynamicBone":
        keys = ["m_Damping","m_Elasticity","m_Stiffness","m_Inert","m_Radius","m_EndLength","m_Gravity","m_Force","m_FreezeAxis","m_UpdateRate"]
        print("DB on", go, "root=", name_of(d.m_Root), {k: tree.get(k) for k in keys if k in tree}, "colliders", len(tree.get("m_Colliders", [])), "excl", len(tree.get("m_Exclusions", [])))
    elif cls == "BoneImplantProcess":
        print("Implant on", go, {k: v for k, v in tree.items() if not k.startswith("m_") or k in ("m_Name",)}, )
    elif cls in ("ChaAccessoryComponent","ChaAccessoryClothes","ChaClothesComponent"):
        small = {k: v for k, v in tree.items() if isinstance(v,(int,float,bool,str)) and not k.startswith("m_")}
        lists = {k: len(v) for k, v in tree.items() if isinstance(v, list)}
        print(cls, "on", go, small, lists)
for o in env.objects:
    if o.type.name == "Texture2D":
        t = o.read(); print("tex", t.m_Name, t.m_Width, t.m_Height, t.m_TextureFormat)
