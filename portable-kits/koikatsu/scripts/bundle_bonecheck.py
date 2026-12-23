"""Check that every skinned bone of the clothes prefabs in a KK bundle survives KK's runtime rebind on any body.

KK rebinds clothes renderers to the body by bone name and deletes the prefab's cf_j_root copy; ModBoneImplantor first
moves each BoneImplantProcess.trfSrc subtree under the body. A bone that is neither a vanilla body bone
(kkfit/kk_vanilla_bones.txt) nor inside an implanted subtree is null at runtime on a body that lacks it, and its vertices
are dragged to the world origin. Accessories (N_move prefabs) keep their own bones and are not checked.
usage: bundle_bonecheck.py <bundle.unity3d>   (exit 1 when a clothes renderer uses an unsafe bone)"""
import sys
from pathlib import Path

import UnityPy

HERE = Path(__file__).resolve().parent
VANILLA = {l.strip() for l in open(HERE / "kkfit" / "kk_vanilla_bones.txt", encoding="utf-8")
           if l.strip() and not l.startswith("#")}


def components(go):
    for c in go.m_Components:
        yield c.component if hasattr(c, "component") else c


def subtree(t):
    stack = [t]
    while stack:
        x = stack.pop()
        yield x
        stack.extend(ch.read() for ch in x.m_Children)


def name_of(t):
    return t.m_GameObject.read().m_Name


def main():
    env = UnityPy.load(sys.argv[1])
    by_id = {o.path_id: o for o in env.objects}
    roots = [t for t in (o.read() for o in env.objects if o.type.name == "Transform")
             if t.m_Father is None or t.m_Father.path_id == 0]
    unsafe = 0
    for rt in roots:
        go = rt.m_GameObject.read()
        if "cf_o_root" not in [name_of(ch.read()) for ch in rt.m_Children]:
            continue
        implanted = set()
        for cp in components(go):
            if cp.type.name != "MonoBehaviour":
                continue
            tt = cp.read_typetree()
            src = tt.get("trfSrc")
            if src and src.get("m_PathID"):
                implanted.update(name_of(t) for t in subtree(by_id[src["m_PathID"]].read()))
        bad, nsmr = {}, 0
        for t in subtree(rt):
            g = t.m_GameObject.read()
            for cp in components(g):
                if cp.type.name != "SkinnedMeshRenderer":
                    continue
                nsmr += 1
                for b in cp.read().m_Bones:
                    bn = name_of(b.read()) if b.path_id else None
                    if bn is None or (bn not in VANILLA and bn not in implanted):
                        bad.setdefault(g.m_Name, set()).add(str(bn))
        print(f"{go.m_Name}: {nsmr} renderers, {len(implanted)} implanted bones -> {'ok' if not bad else 'UNSAFE'}")
        for n, s in bad.items():
            print(f"   {n}: {sorted(s)}")
        unsafe += len(bad)
    sys.exit(1 if unsafe else 0)


if __name__ == "__main__":
    main()
