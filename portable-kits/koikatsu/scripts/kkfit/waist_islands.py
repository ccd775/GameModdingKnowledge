"""Size check for clothes islands that ride the Hips map (2026-12-28, v1.0.4): per mesh island near the waist, the
fitted size divided by (Karin size x Retarget.body_scale). Ratios well under 1 on a part that hangs off the body
(pouch, bow, disc) mean it took the KK waist shape (Hips map 0.84 / 1.46 / 0.99) - give its chain a segOverride
with scale "body". Body-hugging belts are expected around 0.7 wide (KK's waist is as wide as Karin's).

usage: python waist_islands.py <char.json> [--band 0.55 0.85] [--min-verts 12] [--min-share 0.6]
  columns: part, island, vertices, Karin centre, Karin size x body scale, fitted size, ratio, median signed distance
  to the KK body (mm; negative = inside)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import build_char as bc            # noqa: E402
from retarget import to_unity      # noqa: E402


def islands(T, n):
    T = np.asarray(T)
    A = coo_matrix((np.ones(len(T) * 3), (np.r_[T[:, 0], T[:, 1], T[:, 2]], np.r_[T[:, 1], T[:, 2], T[:, 0]])),
                   shape=(n, n))
    return connected_components(A, directed=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cfg")
    ap.add_argument("--band", nargs=2, type=float, default=[0.55, 0.85], help="Karin y range of island centres")
    ap.add_argument("--min-verts", type=int, default=12)
    ap.add_argument("--min-share", type=float, default=0.6, help="weight share on Hips-riding bones")
    a = ap.parse_args()
    bc.log = lambda *x: None
    c = bc.Char(a.cfg)
    sb = c.rt.body_scale
    hips = np.array([c.rt.seg_of[n].split("#")[0] == "Hips" for n in c.names])
    print(f"body scale {sb:.4f}")
    for it in c.cfg["items"]:
        if it["kind"] != "clothes":
            continue
        for pn in it["parts"]:
            p = c.parts[pn]
            co = to_unity(p["co"])
            k, lab = islands(p["tri_v"], len(co))
            share = (p["w_val"] * hips[p["w_idx"]]).sum(1) / np.maximum(p["w_val"].sum(1), 1e-9)
            cand = [i for i in range(k) if (lab == i).sum() >= a.min_verts
                    and a.band[0] < co[lab == i, 1].mean() < a.band[1] and share[lab == i].mean() > a.min_share]
            if not cand:
                continue
            X = c.part_geometry(pn, it)["X"]
            sd = c.bf.signed(X)[0]
            for i in cand:
                m = lab == i
                ek = (co[m].max(0) - co[m].min(0)) * sb
                ex = X[m].max(0) - X[m].min(0)
                print(f"{pn:22s} isl {i:3d} v {m.sum():5d} c {np.round(co[m].mean(0), 3)} karin*sb {np.round(ek, 3)} "
                      f"kk {np.round(ex, 3)} ratio {np.round(ex / np.maximum(ek, 1e-6), 2)} "
                      f"sd {np.median(sd[m]) * 1000:.1f} mm")


if __name__ == "__main__":
    main()
