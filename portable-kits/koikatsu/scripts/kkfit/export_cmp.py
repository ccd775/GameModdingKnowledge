"""Before/after geometry of selected parts for two configs of the same character, as OBJ in KK root (Unity) space,
plus the captured KK body - input for ..\\bl_render_cmp.py. No Unity, no build output is touched.

usage: python export_cmp.py <new char.json> <old char.json> <out dir> <part,part,...>
  e.g. export_cmp.py chars\\watchcat.json old\\watchcat.json out\\wc tail,Harness,BodySuit
Writes body.obj, old_<part>.obj, new_<part>.obj. Clothes parts are fitted (displace + push) as in the build;
accessory parts are the plain retarget.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import build_char as bc            # noqa: E402


def write_obj(path, V, T):
    with open(path, "w") as f:
        f.writelines(f"v {v[0]:.5f} {v[1]:.5f} {v[2]:.5f}\n" for v in V)
        f.writelines(f"f {t[0] + 1} {t[1] + 1} {t[2] + 1}\n" for t in T)


def main():
    if len(sys.argv) < 5 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 2)
    new, old, out, parts = sys.argv[1], sys.argv[2], Path(sys.argv[3]), sys.argv[4].split(",")
    out.mkdir(parents=True, exist_ok=True)
    bc.log = lambda *a: None
    for tag, cfg in (("old", old), ("new", new)):
        c = bc.Char(cfg)
        if tag == "old":
            write_obj(out / "body.obj", c.cap.V, c.cap.F)
        items = {p: it for it in c.cfg["items"] for p in it["parts"]}
        for pn in parts:
            g = c.part_geometry(pn, items[pn])
            write_obj(out / f"{tag}_{pn}.obj", g["X"], np.asarray(g["tri_v"]))
        print(tag, "->", out)


if __name__ == "__main__":
    main()
