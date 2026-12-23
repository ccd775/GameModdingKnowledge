"""Load a KKChara canonical (T-pose) capture: body mesh + weights, every transform's root-space matrix,
and the baked renderers (.obj). All coordinates are Unity ChaControl-root space (metres, Y up, face +Z)."""
import json
import os

import numpy as np


def _arr(d, f, dtype, comps):
    return np.fromfile(os.path.join(d, f), dtype=dtype).reshape(-1, comps)


def _m(v):
    return np.array(v, np.float64).reshape(4, 4)


class Capture:
    def __init__(self, d):
        self.dir = d
        s = json.load(open(os.path.join(d, "body-native-snapshot.json"), encoding="utf-8"))
        files = {f["role"]: f for f in s["dataFiles"]}
        g = lambda role, dt: _arr(d, files[role]["file"], dt, files[role]["components"])
        self.V = g("runtimePositions", "<f4").astype(np.float64)
        self.N = g("runtimeNormals", "<f4").astype(np.float64)
        self.F = g("triangles:0", "<i4")
        self.uv0 = g("uv0", "<f4"); self.uv1 = g("uv1", "<f4")
        self.W = g("weights", "<f4"); self.BI = g("boneIndices", "<i4")
        self.bindposes = g("bindPoses", "<f4").reshape(-1, 4, 4).astype(np.float64)
        bones = s["bones"]
        nskin = s["skinBoneCount"]
        self.skin_names = [None] * nskin
        self.snap_parent = {b["name"]: b["parentPath"].split("/")[-1] if b.get("parentPath") else None for b in bones}
        for b in bones:
            if b["skinIndex"] >= 0:
                self.skin_names[b["skinIndex"]] = b["name"]
        r = json.load(open(os.path.join(d, "runtime-structure.json"), encoding="utf-8"))
        self.xf = {}      # name -> root-space matrix (first = shortest path wins)
        self.xf_path = {}
        self.parent = {}
        for t in r["transforms"]:
            n, p = t["identity"]["name"], t["identity"]["canonicalPath"]
            if n in self.xf and len(p) >= len(self.xf_path[n]):
                continue
            self.xf[n] = _m(t["worldMatrix"]); self.xf_path[n] = p
            self.parent[n] = t["parentCanonicalPath"].split("/")[-1] if t["parentCanonicalPath"] else None
        self.dynamic_bones = r.get("dynamicBones", [])
        self.vanilla_weights()

    def vanilla_weights(self):
        """Fold skin weights on bones the vanilla body lacks (uncensor extras: cf_j_toes0_L.., cf_J_Vagina_*) into
        the nearest vanilla ancestor. Clothes are rebound by bone name; an extra bone is null on any other body and
        drags its vertices to the world origin (long streaks wherever the character is not at the origin)."""
        lst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kk_vanilla_bones.txt")
        van = {l.strip() for l in open(lst, encoding="utf-8") if l.strip() and not l.startswith("#")}
        self.skin_remap = {}
        for i, n in enumerate(list(self.skin_names)):
            if n in van:
                continue
            a = n
            while a is not None and a not in van:
                a = self.snap_parent.get(a) or self.parent.get(a)
            if a is None:
                raise ValueError(f"skin bone {n} has no vanilla ancestor")
            if a not in self.skin_names:
                self.skin_names.append(a)
            self.skin_remap[n] = a
            self.BI[self.BI == i] = self.skin_names.index(a)
        # merge duplicate indices produced by the fold (same bone twice in one vertex)
        for v in np.nonzero([len(set(r[w > 0])) < (w > 0).sum() for r, w in zip(self.BI, self.W)])[0]:
            acc = {}
            for b, w in zip(self.BI[v], self.W[v]):
                if w > 0:
                    acc[int(b)] = acc.get(int(b), 0.0) + float(w)
            items = sorted(acc.items(), key=lambda x: -x[1])
            self.BI[v] = [b for b, _ in items] + [0] * (4 - len(items))
            self.W[v] = [w for _, w in items] + [0.0] * (4 - len(items))

    def pos(self, name):
        return self.xf[name][:3, 3].copy()

    def obj(self, stem):
        f = next(x for x in os.listdir(self.dir) if x.endswith(".obj") and x[4:-4] == stem)
        V, F = [], []
        for line in open(os.path.join(self.dir, f), encoding="utf-8"):
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                F.append([int(x.split("/")[0]) - 1 for x in line.split()[1:4]])
        V = np.array(V)
        # the bridge multiplies BakeMesh output (Unity 5.6 bakes the renderer's lossy scale in) by localToWorld
        # again, so renderers under scaled transforms (cf_O_face 0.905, hair / accessories under a_n_* 0.86-0.89)
        # come out scaled twice about their origin. Undo it with the renderer's own transform.
        M = self.xf.get(stem)
        if M is not None:
            sc = np.linalg.norm(M[:3, :3], axis=0)
            if np.abs(sc - 1).max() > 1e-5:
                C = M @ np.diag(list(1.0 / sc) + [1.0]) @ np.linalg.inv(M)
                V = V @ C[:3, :3].T + C[:3, 3]
        return V, np.array(F, np.int64)
