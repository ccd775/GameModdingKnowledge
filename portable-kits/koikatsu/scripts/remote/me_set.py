# Remote helper: set one ME float/color on materials matching a name pattern, or revert-last.
# env ME_OBJ = Accessory (default) | Clothing | Character | Hair
# env KK_ME_MCP_SRC = OpenKK-AI-Port mcp/kk-maker-me-mcp/src (package kkchara, not bundled), KK_GAME_DIR = the game folder
# usage: me_set.py renderer <rendererPattern> <Enabled|ShadowCastingMode|...> <int> | renderers
#        me_set.py float <matPattern> <Prop> <value> | color <matPattern> <Prop> r g b [a] | revert | props <matPattern> <Prop,...>
import json, os, sys
for _k in ("KK_ME_MCP_SRC", "KK_GAME_DIR"):
    if not os.environ.get(_k):
        sys.exit(f"{_k} is not set (KK_ME_MCP_SRC = OpenKK-AI-Port mcp/kk-maker-me-mcp/src, KK_GAME_DIR = the game folder)")
sys.path.insert(0, os.environ["KK_ME_MCP_SRC"])
from kkchara.me_control import Session, control_root, validate_selection
s = Session(control_root(os.environ["KK_GAME_DIR"]), timeout=60)
cmd = sys.argv[1]
if cmd == "revert":
    r = s.call("revert-last"); print("revert", r.get("success")); sys.exit()
if cmd == "props":
    inv = s.call("inventory"); want = sys.argv[3].split(",")
    def walk(o):
        if isinstance(o, dict):
            if o.get("name", "").startswith(sys.argv[2]) and "materialId" in o:
                props = o.get("properties") or o.get("runtimeProperties") or []
                print(o["name"], [p for p in props if isinstance(p, dict) and p.get("name", "").lstrip("_") in want] or list(o.keys()))
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(inv); sys.exit()
if cmd == "renderers":
    inv = s.call("inventory")
    def walk(o, path=""):
        if isinstance(o, dict):
            if "rendererId" in o and "materialId" not in o:
                print(o.get("objectType", ""), o.get("slot", ""), o.get("name"), o.get("rendererId"))
            for k, v in o.items(): walk(v, path + "/" + str(k))
        elif isinstance(o, list):
            for v in o: walk(v, path)
    walk(inv); sys.exit()
if cmd == "queue":
    sel = dict(objectType=os.environ.get("ME_OBJ", "Character"), slot=-1, materialNamePattern=sys.argv[2])
    res = s.call("resolve", dict(sel, plannedAction="set-render-queue"))
    guards = validate_selection(res, "set-render-queue", sel)
    r = s.call("set-render-queue", dict(sel, intValue=int(sys.argv[3]), **guards))
    print("set-render-queue", sys.argv[2:], "targets", guards["expectedTargetCount"], r.get("success")); sys.exit()
if cmd == "renderer":
    sel = dict(objectType=os.environ.get("ME_OBJ", "Character"), slot=-1, rendererNamePattern=sys.argv[2], propertyName=sys.argv[3])
    res = s.call("resolve", dict(sel, plannedAction="set-renderer"))
    guards = validate_selection(res, "set-renderer", sel)
    r = s.call("set-renderer", dict(sel, intValue=int(sys.argv[4]), **guards))
    print("set-renderer", sys.argv[2:], "targets", guards["expectedTargetCount"], r.get("success")); sys.exit()
action = "set-float" if cmd == "float" else "set-color"
sel = dict(objectType=os.environ.get("ME_OBJ", "Accessory"), slot=-1, materialNamePattern=sys.argv[2], propertyName=sys.argv[3],
           propertyType="Float" if cmd == "float" else "Color")
res = s.call("resolve", dict(sel, plannedAction=action))
guards = validate_selection(res, action, sel)
if cmd == "float":
    r = s.call(action, dict(sel, floatValue=float(sys.argv[4]), **guards))
else:
    v = [float(x) for x in sys.argv[4:]] + [1.0]
    r = s.call(action, dict(sel, colorR=v[0], colorG=v[1], colorB=v[2], colorA=v[3], **guards))
print(action, sys.argv[2:], "targets", guards["expectedTargetCount"], r.get("success"))
