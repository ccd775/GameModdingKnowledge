r"""Runtime null-bone check (runs on the test machine): reads the newest KKChara capture and lists "null ordered bone"
blockers, i.e. clothes bones the current body does not have (they drag vertices to the world origin in game).
Make a capture first: with the game in Maker, touch <game>\UserData\KKChara\capture.request.
usage: python nullcheck.py <game dir>
"""
import glob
import json
import os
import sys

if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if len(sys.argv) > 1 else 2)
caps = sorted(glob.glob(os.path.join(sys.argv[1], "UserData", "KKChara", "captures", "*")), key=os.path.getmtime)
if not caps:
    sys.exit("no capture under UserData/KKChara/captures")
d = caps[-1]
r = json.load(open(os.path.join(d, "runtime-structure.json"), encoding="utf-8"))
names = {t["identity"]["name"] for t in r["transforms"]}
print("capture", os.path.basename(d), "transforms", len(names))
print("body has toes0:", "cf_j_toes0_L" in names, " vagina bones:", "cf_J_Vagina_F" in names)
nb = [b for b in r.get("blockers", []) if "null ordered bone" in b]
print("null ordered bones:", len(nb))
for b in nb[:15]:
    print("  ", b[-160:])
print("renderers:", len(r["renderers"]))
