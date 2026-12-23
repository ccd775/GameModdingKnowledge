# Remote helper: dump the ME controller inventory (shader names of every material) to a JSON file.
# usage: python me_inv.py <out.json>
# env KK_ME_MCP_SRC = OpenKK-AI-Port mcp/kk-maker-me-mcp/src (package kkchara, not bundled), KK_GAME_DIR = the game folder
import json, os, sys
if len(sys.argv) != 2:
    sys.exit("usage: python me_inv.py <out.json>")
for _k in ("KK_ME_MCP_SRC", "KK_GAME_DIR"):
    if not os.environ.get(_k):
        sys.exit(f"{_k} is not set (KK_ME_MCP_SRC = OpenKK-AI-Port mcp/kk-maker-me-mcp/src, KK_GAME_DIR = the game folder)")
sys.path.insert(0, os.environ["KK_ME_MCP_SRC"])
from kkchara.me_control import Session, control_root
r = Session(control_root(os.environ["KK_GAME_DIR"]), timeout=60).call("inventory")
json.dump(r, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", len(json.dumps(r)))
