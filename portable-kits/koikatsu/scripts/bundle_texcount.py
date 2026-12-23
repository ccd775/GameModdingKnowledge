"""Count texture parameters per shader program in a KK bundle (Unity 5.6 player limit: 32 per program).
usage: python bundle_texcount.py <bundle.unity3d> [limit]   -> exit 1 if any program is over the limit"""
import sys
import UnityPy

limit = int(sys.argv[2]) if len(sys.argv) > 2 else 32
over = 0
for o in UnityPy.load(sys.argv[1]).objects:
    if o.type.name != "Shader":
        continue
    pf = o.read_typetree().get("m_ParsedForm", {})
    for ss in pf.get("m_SubShaders", []):
        for p in ss["m_Passes"]:
            subs = p.get("progFragment", {}).get("m_SubPrograms", [])
            if not subs:
                continue
            counts = sorted({len(s.get("m_TextureParams", [])) for s in subs})
            bad = counts[-1] > limit
            over += bad
            print(f"{'OVER' if bad else 'ok  '} {pf.get('m_Name')}/{p['m_State']['m_Name'] if 'm_State' in p else ''} tex={counts}")
sys.exit(1 if over else 0)
