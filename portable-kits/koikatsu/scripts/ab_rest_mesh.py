"""Rest-pose geometry of a prefab's skinned meshes in a KK bundle, in the prefab root's space; prints the transform
tree (local position / scale), per-mesh bounding box and PCA extents, optionally saves the points (.npy).

usage: python ab_rest_mesh.py <bundle.unity3d> <prefab root name> [out.npy]
  e.g. a third-party tail accessory: ab_rest_mesh.py <extracted zipmod>/abdata/chara/<author>/Karin.unity3d acc tail.npy

Put the points into KK root space with the parent's captured world matrix (kkcap.Capture.xf["a_n_waist"]) to compare
a part with ours (2026-12-28: our tail vs Ashu's PicodraTech tail). UnityPy's OBJ export mirrors X; undone here.
"""
import sys

import numpy as np
import UnityPy


def trs(t):
    p, q, s = t.m_LocalPosition, t.m_LocalRotation, t.m_LocalScale
    x, y, z, w = q.x, q.y, q.z, q.w
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4)
    M[:3, :3] = R @ np.diag([s.x, s.y, s.z])
    M[:3, 3] = [p.x, p.y, p.z]
    return M


def bindpose(b):
    if hasattr(b, "e"):
        return np.array(b.e).reshape(4, 4)
    return np.array([[getattr(b, f"e{r}{c}") for c in range(4)] for r in range(4)])


def main():
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 2)
    np.set_printoptions(precision=4, suppress=True)
    env = UnityPy.load(sys.argv[1])
    want = sys.argv[2]
    root = None
    for o in env.objects:
        if o.type.name == "GameObject":
            g = o.read()
            if g.m_Name == want:
                t = g.m_Transform.read()
                if t.m_Father is None or t.m_Father.path_id == 0:
                    root = t
                    break
    if root is None:
        raise SystemExit(f"no root GameObject {want}")
    W = {}

    def walk(t, Mp, depth):
        M = Mp @ trs(t)
        g = t.m_GameObject.read()
        W[t.object_reader.path_id] = (g.m_Name, M)
        p, s = t.m_LocalPosition, t.m_LocalScale
        print("  " * depth + f"{g.m_Name} pos {np.round([p.x, p.y, p.z], 4)} scale {np.round([s.x, s.y, s.z], 4)}")
        for ch in t.m_Children:
            walk(ch.read(), M, depth + 1)

    walk(root, np.eye(4), 0)
    allP = []
    for o in env.objects:
        if o.type.name != "SkinnedMeshRenderer":
            continue
        r = o.read()
        go = r.m_GameObject.read()
        tr = go.m_Transform.read()
        if tr.object_reader.path_id not in W:
            continue
        m = r.m_Mesh.read()
        V = np.array([[float(x) for x in ln.split()[1:4]] for ln in m.export().splitlines() if ln.startswith("v ")])
        V[:, 0] *= -1
        S = [W[b.path_id][1] @ bindpose(bp) for b, bp in zip(r.m_Bones, m.m_BindPose)]
        spread = max(float(np.abs(S[i] - S[0]).max()) for i in range(len(S)))
        P = V @ S[0][:3, :3].T + S[0][:3, 3]
        Q = P - P.mean(0)
        w, _ = np.linalg.eigh(Q.T @ Q / len(Q))
        print(f"{go.m_Name}: mesh {m.m_Name} verts {len(V)} bone*bind spread {spread:.5f} (0 = rest pose)")
        print("  bbox", P.max(0) - P.min(0), "min", P.min(0), "max", P.max(0))
        print("  pca std", np.sqrt(w[::-1]))
        allP.append(P)
    if len(sys.argv) > 3 and allP:
        np.save(sys.argv[3], np.concatenate(allP))


if __name__ == "__main__":
    main()
