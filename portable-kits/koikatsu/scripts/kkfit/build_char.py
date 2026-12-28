"""Build a whole Karin-family character for KK from an Optimized model + a KK T-pose capture.

usage: python build_char.py <char.json> [--unity] [--pack]
  (no flags)  geometry, weights, UVs, mesh JSON, Unity spec, list CSVs, manifest, card items json
  --unity     also run Unity (KKCharBuild) and bundle_texcount
  --pack      also pack the zipmod
See chars/watchcat.json for the config format. Everything lands in <outDir>; Unity inputs in Assets/<work>/.
Relative paths in the config (outDir, model, upk, dump, capture, thumbImage, extraSources) are relative to the
current directory.

environment:
  KK_KMT_PROJECT  the Unity 5.6.2f1 KoikatsuModdingTools work project (gets Assets/<work>/, required)
  KK_UNITY        Unity 5.6.2f1 Editor/Unity.exe (required with --unity)
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from kkcap import Capture                                    # noqa: E402
from retarget import Retarget, to_unity, apply              # noqa: E402
from fit import BodyFit, bone_sides, weight_side, cross_side_tris   # noqa: E402
from uvrestore import index_map, restore_part, register    # noqa: E402

UNITY = os.environ.get("KK_UNITY")                          # Unity 5.6.2f1 Editor/Unity.exe (checked in main)
KK_SKIN_QUEUE = 2350          # Shader Forge/main_skin: Queue AlphaTest-100 (mm_base.unity3d cf_m_body)
PROJECT = Path(os.environ["KK_KMT_PROJECT"]).resolve() if os.environ.get("KK_KMT_PROJECT") else None   # KMT work project
SLOTS = {"top": (0, 105), "bot": (1, 106), "bra": (2, 107), "shorts": (3, 108), "gloves": (4, 109),
         "panst": (5, 110), "socks": (6, 111), "shoes": (7, 112)}
# Karin humanoid bone -> KK joint used as the implant parent of chains hanging from it
IMPLANT_PARENT = {"Hips": "cf_j_waist01", "Spine": "cf_j_spine01", "Chest": "cf_j_spine03", "Neck": "cf_j_neck",
                  "Head": "cf_j_head", "UpperLeg_L": "cf_j_thigh00_L", "UpperLeg_R": "cf_j_thigh00_R",
                  "LowerLeg_L": "cf_j_leg01_L", "LowerLeg_R": "cf_j_leg01_R", "UpperArm_L": "cf_j_arm00_L",
                  "UpperArm_R": "cf_j_arm00_R", "LowerArm_L": "cf_j_forearm01_L", "LowerArm_R": "cf_j_forearm01_R"}


def log(*a):
    print(*a, flush=True)


class Char:
    def __init__(self, cfg_path):
        self.cfgp = Path(cfg_path)
        self.cfg = json.loads(self.cfgp.read_text(encoding="utf-8"))
        c = self.cfg
        self.out = Path(c["outDir"]).resolve(); self.out.mkdir(parents=True, exist_ok=True)
        self.model = json.loads((Path(c["model"]) / "model.json").read_text(encoding="utf-8"))
        self.parts = {p["name"]: dict(np.load(Path(c["model"]) / "parts" / p["file"])) | {"meta": p}
                      for p in self.model["parts"]}
        self.names = [b["name"] for b in self.model["bones"]]
        self.bidx = {n: i for i, n in enumerate(self.names)}
        self.parent = {b["name"]: b["parent"] for b in self.model["bones"]}
        self.cap = Capture(c["capture"])
        face = self.parts[c.get("faceMesh", "Body")]
        body = self.parts[c.get("bodyMesh", "Body_base")]
        self.rt = Retarget(self.model, self.cap, to_unity(face["co"]), to_unity(body["co"]))
        self.seg_overrides()
        log(f"retarget: head scale {self.rt.head_scale:.4f} resid {self.rt.head_resid*1000:.1f} mm")
        self.headbones = np.array([self.rt.seg_of[n] == "Head" for n in self.names])
        K = self.rt.deform(to_unity(body["co"]), body["w_idx"], body["w_val"])
        self.bf = BodyFit(self.cap, K, body["tri_v"], self.hshare(body))
        log(f"bodyfit: valid {self.bf.valid.mean():.2f}")
        for key, tj in getattr(self, "_fit_pivots", []):   # segOverride fitPivot: needs the body fit
            d = self.bf.displace(tj[None], np.zeros(1))[0] - tj
            self.rt.A[key][:3, 3] += d
            log(f"segOverride {key}: pivot moved by the body fit {np.round(d * 1000, 1).tolist()} mm")
        self.sources = self.load_sources()
        self.mats = json.loads((Path(c["dump"]) / "mats.json").read_text(encoding="utf-8"))
        self.report = {"parts": {}}

    # ---------- helpers ----------
    def hshare(self, p):
        return (p["w_val"] * self.headbones[p["w_idx"]]).sum(1) / np.maximum(p["w_val"].sum(1), 1e-9)

    def load_sources(self):
        idx = json.loads((Path(self.cfg["upk"]) / "src" / "index.json").read_text(encoding="utf-8"))
        alias = self.cfg.get("srcAlias", {})
        rp = Path(self.cfg["upk"]) / "renderers.json"
        rends = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else []
        src = {}
        for e in idx:
            n = e["name"].replace("RETARGETED__", "")
            n = alias.get(n, n)
            d = np.load(Path(self.cfg["upk"]) / "src" / e["file"])
            mats = None                       # material per submesh, from the prefab renderer using this mesh
            for r in rends:
                m = r["mesh"]
                if m.get("guid") and m["guid"] == e.get("guid") and (
                        (e.get("fileID") and m["fileID"] == e["fileID"]) or
                        (not e.get("fileID") and (m.get("name") or r["go"]) == e["name"])):
                    mats = r["materials"]
                    break
            src.setdefault(n, []).append(dict(V=d["V"], uv=d["uv"], T=d["T"], S=d["S"], file=e["file"], mats=mats))
        for n, files in self.cfg.get("extraSources", {}).items():   # e.g. the same Karin mesh from another package
            for f in files:
                d = np.load(f)
                src.setdefault(n, []).insert(0, dict(V=d["V"], uv=d["uv"], T=d["T"], S=d["S"], file=f,
                                                     mats=self.cfg.get("extraSourceMats", {}).get(n)))
        if self.cfg.get("materialsFromSource"):      # sources used by a renderer first
            for n in src:
                src[n].sort(key=lambda x: x["mats"] is None)
        return src

    def seg_overrides(self):
        """segOverride: [{root, seg, ...}] - a bone subtree rides its own map built from segment `seg`, so it keeps
        its own proportions instead of taking the segment's axial / cross-section scales.
          place: re-pose a prop (a katana): pivot bone -> KK point plus an extra rotation, uniform scale
          rigid (default): the segment's rotation with a uniform scale
            scale: a number, "body" (Retarget.body_scale) or, by default, the cube root of the segment map's
              determinant. Use "body" for what hangs off the waist (tails, pouches, bows, dangling straps): the
              Hips map is the KK waist's shape (0.84 wide, 1.46 tall, 0.99 deep), its determinant only 1.07
            pivot: bone (name or prefix) that stays where the segment map puts it; default for scale "body" the
              subtree's shallowest weighted bone (constraint refs sit at the Hips joint, the pouch / bow / tail
              root bone sits on the part), otherwise the segment joint
            frame: KK transform whose body-slider stretch the part takes on, like a native accessory parented
              under it (tail under a_n_waist <- cf_s_waist01 0.80 / 0.89 / 0.99, volume kept)
            fitPivot: also move the pivot by the body-fit displacement there (accessories get no per-vertex fit)
            subtree: false = only the root bone itself (the bow knot of a ribbon whose long train should keep
              following the body)
        root matches a bone name exactly, else as a prefix of the bone or one of its ancestors (like chains)."""
        par = {b["name"]: b.get("parent") for b in self.model["bones"]}
        weighted = set()
        for p in self.parts.values():
            if "w_idx" in p:
                weighted.update(self.names[i] for i in np.unique(p["w_idx"][p["w_val"] > 0]))

        def depth(b):
            d = 0
            while par.get(b) is not None:
                b = par[b]; d += 1
            return d

        def members(o):
            r = o["root"]
            if o.get("subtree", True) is False:
                return [b for b in par if b == r] or [b for b in par if b.startswith(r)][:1]
            exact = r in par
            out = []
            for b in par:
                x = b
                while x is not None and not (x == r if exact else x.startswith(r)):
                    x = par.get(x)
                if x is not None:
                    out.append(b)
            return out

        self._fit_pivots = []
        for o in self.cfg.get("segOverride", []):
            seg = o["seg"]
            key = seg
            mem = members(o)
            if not mem:
                raise SystemExit(f"segOverride root {o['root']} matches no bone")
            if "place" in o:                  # re-pose the prop: pivot bone -> KK point, extra rotation (KK world, deg)
                pl = o["place"]
                M = np.array(self.rt.A[seg], float)[:3, :3]
                sc = float(np.cbrt(abs(np.linalg.det(M))))
                ax, ay, az = np.radians(pl.get("euler", [0, 0, 0]))
                Rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
                Ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
                Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
                R = Ry @ Rx @ Rz
                piv = np.asarray(self.rt.KJ[pl["pivot"]], float)
                to = np.asarray(pl["to"], float)
                B = np.eye(4); B[:3, :3] = sc * R; B[:3, 3] = to - sc * R @ piv
                key = o["root"] + "#place"
                self.rt.A[key] = B
            elif o.get("rigid", True):
                A = np.array(self.rt.A[seg], float)
                M = A[:3, :3]
                U, S, Vt = np.linalg.svd(M)
                R = U @ Vt
                scale = o.get("scale")
                if scale == "body":
                    sc = self.rt.body_scale
                elif scale is not None:
                    sc = float(scale)
                else:
                    sc = float(np.cbrt(abs(np.linalg.det(M))))
                L = sc * R
                if o.get("frame"):
                    F = self.cap.xf[o["frame"]][:3, :3]
                    sf = np.linalg.norm(F, axis=0)
                    Rf = F / sf
                    L = Rf @ np.diag(sf / np.cbrt(sf.prod())) @ Rf.T @ L
                pv = o.get("pivot")
                if pv:
                    pb = pv if pv in self.rt.KJ else next(b for b in mem if b.startswith(pv))
                elif scale == "body":
                    pb = min((b for b in mem if b in weighted), key=depth, default=mem[0])
                else:
                    pb = seg
                j = np.asarray(self.rt.KJ[pb], float)
                tj = M @ j + A[:3, 3]
                B = np.eye(4); B[:3, :3] = L; B[:3, 3] = tj - L @ j
                key = f"{seg}#{o['root']}"         # one map per override (several ride Hips)
                self.rt.A[key] = B
                if o.get("fitPivot"):
                    self._fit_pivots.append((key, tj))
                log(f"segOverride {o['root']}: scale {sc:.4f} pivot {pb[:40]} sv {np.round(np.linalg.svd(L)[1], 3)}"
                    f" (segment {np.round(S, 3)})")
            for b in mem:
                self.rt.seg_of[b] = key
            log(f"segOverride {o['root']} -> {key} ({len(mem)} bones)")

    def chain_root_of(self, bone, roots):
        """the kept chain root this bone belongs to (bone itself or an ancestor), else None"""
        b = bone
        while b is not None:
            if any(b.startswith(r) for r in roots):
                return b
            b = self.parent.get(b)
        return None

    def humanoid_ancestor(self, bone):
        b = self.parent.get(bone)
        while b is not None and b not in IMPLANT_PARENT and b not in self.rt.A:
            b = self.parent.get(b)
        return b

    def lin_blend(self, w_idx, w_val):
        """per-vertex blended linear part of the segment maps (for normals)"""
        L = np.zeros((len(w_idx), 3, 3))
        segs = {}
        for i, n in enumerate(self.names):
            segs.setdefault(self.rt.seg_of[n], []).append(i)
        for k in range(w_idx.shape[1]):
            for seg, ids in segs.items():
                sel = np.isin(w_idx[:, k], ids) & (w_val[:, k] > 0)
                if sel.any():
                    L[sel] += w_val[sel, k, None, None] * self.rt.A[seg][:3, :3]
        tot = w_val.sum(1)
        L[tot <= 0] = self.rt.A["Hips"][:3, :3]
        return L

    # ---------- UVs ----------
    def restore_uv(self, name, p, co_u):
        srcs = self.sources.get(name, [])
        tri_v = p["tri_v"]
        self._tri_mat = None
        for s in srcs:
            r = index_map(co_u, tri_v, s["V"], s["T"], s["uv"])
            if r is not None and r[1].mean() > 0.97:
                if s.get("mats"):
                    self._tri_mat = self.fill_tri_mat(tri_v, [s["mats"][k] if k < len(s["mats"]) else None
                                                              for k in s["S"]], r[1])
                return r[0], dict(method="index", ok=float(r[1].mean()))
        if not srcs:
            return None, dict(method="none")
        cands = [to_unity(p["co_basis"]), to_unity(p["co"])]
        uv, ok, rep, tag = restore_part(cands, tri_v, [dict(V=s["V"], uv=s["uv"], T=s["T"], S=s["S"]) for s in srcs],
                                        with_tag=True)
        if any(s.get("mats") for s in srcs):
            names = []
            for t in tag:
                j, k = (int(t) // 100000, int(t) % 100000) if t >= 0 else (None, None)
                ms = srcs[j].get("mats") if j is not None else None
                names.append(ms[k] if ms and k < len(ms) else None)
            self._tri_mat = self.fill_tri_mat(tri_v, names, ok)
        if not ok.all():                          # fill leftovers from matched corners sharing the vertex
            vuv = {}
            for t in np.nonzero(ok)[0]:
                for c in range(3):
                    vuv.setdefault(int(tri_v[t, c]), uv[t, c])
            miss = 0
            from scipy.spatial import cKDTree
            kv = np.array(sorted(vuv))
            tree = cKDTree(co_u[kv]) if len(kv) else None
            for t in np.nonzero(~ok)[0]:
                for c in range(3):
                    v = int(tri_v[t, c])
                    if v in vuv:
                        uv[t, c] = vuv[v]
                    elif tree is not None:              # nearest matched vertex in 3D (local hair colour)
                        uv[t, c] = vuv[int(kv[tree.query(co_u[v])[1]])]
                        miss += 1
            rep["fill_nearest_vertex_corners"] = miss
        rep.update(method="register", ok=float(ok.mean()))
        return uv, rep

    def fill_tri_mat(self, tri_v, names, ok):
        """per-triangle material names; unmatched triangles take the majority of matched triangles sharing a vertex
        (repeated), the rest the part's most common material"""
        names = [n if (o and n) else None for n, o in zip(names, ok)]
        vt = {}
        for t, tri in enumerate(tri_v):
            for v in tri:
                vt.setdefault(int(v), []).append(t)
        for _ in range(20):
            todo = [t for t, n in enumerate(names) if n is None]
            if not todo:
                break
            upd = {}
            for t in todo:
                c = {}
                for v in tri_v[t]:
                    for u in vt[int(v)]:
                        if names[u]:
                            c[names[u]] = c.get(names[u], 0) + 1
                if c:
                    upd[t] = max(c, key=c.get)
            if not upd:
                break
            for t, n in upd.items():
                names[t] = n
        known = [n for n in names if n]
        common = max(set(known), key=known.count) if known else None
        return [n or common for n in names]

    # ---------- per part geometry ----------
    def part_geometry(self, name, item):
        """returns dict(X (V,3) Unity root space, tri_v, tri_uv (T,3,2), tri_n (T,3,3), tri_m, w_idx, w_val (Karin))"""
        c = self.cfg
        if name in c.get("useOriginalGeometry", []):
            return self.original_geometry(name, item)
        p = self.parts[name]
        co = to_unity(p["co"])
        X = self.rt.deform(co, p["w_idx"], p["w_val"])
        if item["kind"] == "clothes" and name not in item.get("noFit", []):
            # noFit: rigid gear (closed shoes) keeps its retargeted shape; fitting it to the KK skin crumples it
            # (KK's flat foot vs Karin's), and a bodyMask hides the skin under it instead
            X0 = X
            X = self.bf.displace(X, self.hshare(p))
            if name in item.get("push", []):
                X = self.bf.push_out(X, p["tri_v"], margin=item.get("margins", {}).get(name, 0.003))
            fb = item.get("fitBlend", {}).get(name)
            if fb:
                # [y0, y1, inset]: below y0 the part keeps its retargeted shape, pulled `inset` inward (socks inside
                # an unfitted shoe: Karin's sock nests in Karin's shoe, the KK-fitted one pokes through it);
                # fitted above y1, linear in between
                y0, y1, inset = fb
                w = np.clip((X0[:, 1] - y0) / (y1 - y0), 0, 1)[:, None]
                X = X0 + w * (X - X0) + (1 - w) * inset * self.inward_normals(X0, np.asarray(p["tri_v"]))
        tri_uv, rep = self.restore_uv(name, p, to_unity(p["co_basis"]))
        materials, tri_m = p["meta"]["materials"], p["tri_m"]
        if c.get("materialsFromSource") and self._tri_mat and all(self._tri_mat):
            materials = list(dict.fromkeys(self._tri_mat))
            mi = {m: i for i, m in enumerate(materials)}
            tri_m = np.array([mi[m] for m in self._tri_mat])
            rep["materials"] = materials
        if tri_uv is None:
            tri_uv = p["luv"][p["tri_l"]]
            rep["fallback"] = "atlas uv"
        L = self.lin_blend(p["w_idx"], p["w_val"])
        n = to_unity(p["ln"])[p["tri_l"]]                          # (T,3,3) corner normals
        Linv_t = np.transpose(np.linalg.inv(L), (0, 2, 1))
        tn = np.einsum("tcij,tcj->tci", Linv_t[p["tri_v"]], n)
        tn /= np.maximum(np.linalg.norm(tn, axis=2, keepdims=True), 1e-12)
        self.report["parts"][name] = rep
        log(f"  {name:24s} verts {len(X):6d} tris {len(p['tri_v']):6d} uv {rep}")
        # flip: Blender -> Unity is a mirror, so winding must be reversed (else outline shells cover the mesh)
        return dict(X=X, tri_v=p["tri_v"], tri_uv=tri_uv, tri_n=tn, tri_m=tri_m, w_idx=p["w_idx"], flip=True,
                    w_val=p["w_val"], materials=materials, recalc=0)

    @staticmethod
    def inward_normals(X, T):
        """area-weighted vertex normals of a part in Unity space; Blender -> Unity mirrors, so the cross product of the
        Blender winding points into the surface"""
        fn = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
        n = np.zeros_like(X)
        for k in range(3):
            np.add.at(n, T[:, k], fn)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    # ---------- hair vs the KK skull ----------
    def foot_push(self, geo, spec, margin=0.003, ymax=0.12):
        """shoes built for Karin's high-heel foot are too low over KK's flat toes: same two-way push as the hair,
        against the captured KK body below ymax"""
        from geom import MeshQuery
        V, F, N = self.cap.V, self.cap.F, self.cap.N
        keep = (V[F][:, :, 1] < ymax).all(1)
        Fk = F[keep]
        used = np.unique(Fk)
        remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
        Vs, Ns = V[used], N[used] / np.maximum(np.linalg.norm(N[used], axis=1, keepdims=True), 1e-12)
        saved = getattr(self, "_hq", None)
        self._hq = (MeshQuery(Vs, remap[Fk]), Ns, remap[Fk])
        try:
            self.head_push(geo, spec, margin=margin, reach=0.03, radius=0.012, iters=8)
        finally:
            if saved is None:
                del self._hq
            else:
                self._hq = saved

    def head_push(self, geo, spec, margin=0.004, reach=0.02, radius=0.02, iters=6):
        """KK skulls are taller than Karin's: push 'soft' parts (hair shells) out of the captured cf_O_face along its
        normals, spreading the correction spatially (gaussian, `radius`) so neighbouring strands move together;
        'ride' parts (ears, headphones, clips) move as rigid islands with the hair displacement around them."""
        from scipy.spatial import cKDTree
        from geom import MeshQuery, vertex_normals
        if not hasattr(self, "_hq"):
            V, F = self.cap.obj("cf_O_face")
            nV = vertex_normals(V, F)
            if ((V - V.mean(0)) * nV).sum(1).mean() < 0:
                nV = -nV
            # the skull dome is a few huge triangles: split until edges < 8 mm so the centroid-KD closest query is exact
            for _ in range(8):
                e = np.linalg.norm(V[F] - V[F[:, [1, 2, 0]]], axis=2).max(1)
                big = e > 0.008
                if not big.any():
                    break
                Fb = F[big]
                a, b, c = Fb[:, 0], Fb[:, 1], Fb[:, 2]
                n0 = len(V)
                mids = np.concatenate([(V[a] + V[b]) / 2, (V[b] + V[c]) / 2, (V[c] + V[a]) / 2])
                nm = np.concatenate([nV[a] + nV[b], nV[b] + nV[c], nV[c] + nV[a]])
                nm /= np.maximum(np.linalg.norm(nm, axis=1, keepdims=True), 1e-12)
                k = len(Fb)
                ab, bc, ca = n0 + np.arange(k), n0 + k + np.arange(k), n0 + 2 * k + np.arange(k)
                V = np.concatenate([V, mids]); nV = np.concatenate([nV, nm])
                F = np.concatenate([F[~big], np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1),
                                    np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)])
            self._hq = (MeshQuery(V, F), nV, F)
        mq, nV, Fh = self._hq

        def signed(X):
            """signed distance; points whose closest point is on the open boundary of the face mask (offset not
            along the normal) are reported as far outside: the mask has no skull back, nothing to push against"""
            Q, t, b, d = mq.closest(X)
            n = (nV[Fh[t]] * b[:, :, None]).sum(1)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            dot = ((X - Q) * n).sum(1)
            sg = np.sign(dot)
            sg[sg == 0] = 1
            sd = sg * d
            sd[(np.abs(dot) < 0.85 * d) & (d > 1e-4)] = 1.0
            return sd, n

        soft = [k for k, m in spec.items() if m == "soft" and k in geo]
        if not soft:
            return
        X0 = np.concatenate([geo[k]["X"] for k in soft])
        X = X0.copy()
        sd0, _ = signed(X)
        for _ in range(iters):
            sd, n = signed(X)
            need = (sd < margin) & (sd > -reach)
            if not need.any():
                break
            Pn, Cn = X[need], n[need] * (margin - sd[need])[:, None]
            tree = cKDTree(Pn)
            corr = np.zeros_like(X)
            for i, js in enumerate(tree.query_ball_point(X, r=radius * 2.5)):
                if js:
                    w = np.exp(-(np.linalg.norm(Pn[js] - X[i], axis=1) / radius) ** 2)
                    corr[i] = (w[:, None] * Cn[js]).sum(0) / w.sum() * min(1.0, w.sum())
            X += corr
        # reverse pass: KK head vertices that the hair surface (triangle interiors) still cuts or nearly touches
        # push the covering hair triangle's corners outward; corrections spread like above
        Ts, o = [], 0
        for k in soft:
            Ts.append(geo[k]["tri_v"] + o)
            o += len(geo[k]["X"])
        Ts = np.concatenate(Ts)
        HV = mq.V if hasattr(mq, "V") else None
        if HV is not None:
            HN = nV
            for _ in range(iters):
                hq = MeshQuery(X, Ts)
                Q, t, b, d = hq.closest(HV)
                off = ((Q - HV) * HN).sum(1)
                bad = (d < 0.015) & (off < margin) & (np.abs(off) > 0.85 * d - 1e-4)
                if not bad.any():
                    break
                corr = np.zeros_like(X)
                cnt = np.zeros(len(X))
                for i in np.nonzero(bad)[0]:
                    for c in range(3):
                        vi = Ts[t[i], c]
                        delta = HN[i] * (margin - off[i]) * min(1.0, 1.5 * b[i, c] + 0.34)
                        if np.dot(delta, delta) > np.dot(corr[vi], corr[vi]):
                            corr[vi] = delta
                        cnt[vi] += 1
                need = cnt > 0
                Pn, Cn = X[need], corr[need]
                tree = cKDTree(Pn)
                spread = np.zeros_like(X)
                for i, js in enumerate(tree.query_ball_point(X, r=radius * 2.5)):
                    if js:
                        w = np.exp(-(np.linalg.norm(Pn[js] - X[i], axis=1) / radius) ** 2)
                        spread[i] = (w[:, None] * Cn[js]).sum(0) / w.sum() * min(1.0, w.sum())
                X += np.where(need[:, None], corr, spread)
            hq = MeshQuery(X, Ts)
            Q, t, b, d = hq.closest(HV)
            off = ((Q - HV) * HN).sum(1)
            near = d < 0.015
            log(f"    headPush reverse: KK head verts under hair {near.sum()}, closer than margin {np.sum(near & (off < margin * 0.9))}")
        sd1, _ = signed(X)
        D = X - X0
        o = 0
        for k in soft:
            nk = len(geo[k]["X"])
            geo[k]["X"] = X[o:o + nk]
            dk, s0, s1 = np.linalg.norm(D[o:o + nk], axis=1), sd0[o:o + nk], sd1[o:o + nk]
            log(f"    headPush {k:18s} inside {np.mean(s0 < 0):.3f} -> {np.mean(s1 < 0):.3f}, <margin {np.mean(s0 < margin):.3f} -> {np.mean(s1 < margin * 0.9):.3f}  moved max {dk.max()*1000:.1f} mm, "
                f"median(moved) {np.median(dk[dk > 1e-5])*1000 if (dk > 1e-5).any() else 0:.1f} mm")
            o += nk
        tree = cKDTree(X0)
        for k, m in spec.items():
            if m != "ride" or k not in geo:
                continue
            g = geo[k]
            F = g["tri_v"]
            # islands by triangle connectivity
            par = np.arange(len(g["X"]))

            def find(a):
                while par[a] != a:
                    par[a] = par[par[a]]
                    a = par[a]
                return a
            for a, b, c in F:
                for u, v in ((a, b), (b, c)):
                    ru, rv = find(u), find(v)
                    if ru != rv:
                        par[ru] = rv
            lab = np.array([find(i) for i in range(len(g["X"]))])
            shifts = []
            for L in np.unique(lab):
                sel = lab == L
                d, j = tree.query(g["X"][sel], k=16, distance_upper_bound=radius * 2.5)
                ok = np.isfinite(d)
                if not ok.any():
                    continue
                w = np.where(ok, np.exp(-(np.where(ok, d, 0) / radius) ** 2), 0.0)
                jj = np.where(ok, j, 0)
                t = (w[:, :, None] * D[jj]).sum((0, 1)) / max(w.sum(), 1e-9)
                g["X"][sel] = g["X"][sel] + t
                shifts.append(np.linalg.norm(t))
            log(f"    headPush {k:18s} ride {len(shifts)} islands, shift max {max(shifts or [0])*1000:.1f} mm")

    def scalp_cap(self, geo, sc):
        """KK foreheads reach higher than Karin's hairline: add a hair-textured copy of the hair-covered part of
        cf_O_face (above the brows), offset outward, so gaps between hair strands show hair, not skin.
        sc: {from: [hair parts], slots: [material slots to sample UVs from], material, offset, browPad}"""
        from geom import MeshQuery
        if not hasattr(self, "_hq"):
            self.head_push({}, {"_": "soft"})              # builds the refined head query only
        mq, nV, Fh = self._hq
        V, F = mq.V, Fh
        brow, _ = self.cap.obj("cf_O_mayuge")
        miny = brow[:, 1].max() + sc.get("browPad", 0.012)
        Xs, Ts, UVs, o = [], [], [], 0
        for k in sc["from"]:
            g = geo[k]
            m = np.isin(g["tri_m"], sc.get("slots", [0]))
            Xs.append(g["X"]); Ts.append(g["tri_v"][m] + o); UVs.append(g["tri_uv"][m]); o += len(g["X"])
        HX, HT, HUV = np.concatenate(Xs), np.concatenate(Ts), np.concatenate(UVs)
        hq = MeshQuery(HX, HT)
        Q, t, b, d = hq.closest(V)
        off = ((Q - V) * nV).sum(1)
        okv = (V[:, 1] > miny) & (d < 0.02) & (off > -0.006)
        keep = okv[F].all(1)
        if not keep.any():
            log("    scalpCap: nothing covered")
            return
        Fk = F[keep]
        used = np.unique(Fk)
        remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
        X = V[used] + nV[used] * sc.get("offset", 0.002)
        uvv = (HUV[t[used]] * b[used][:, :, None]).sum(1)          # UV of the closest opaque hair point
        T = remap[Fk]
        n = len(X)
        geo["scalp_cap"] = dict(X=X, tri_v=T, tri_uv=uvv[T], tri_n=nV[used][T], tri_m=np.zeros(len(T), int),
                                w_idx=np.zeros((n, 4), int), w_val=np.zeros((n, 4)), flip=False,
                                materials=[sc.get("material", "Karin_Hair")], recalc=0)
        log(f"    scalpCap: {len(T)} tris, {n} verts above y {miny:.3f}, offset {sc.get('offset', 0.002)*1000:.1f} mm")

    def original_geometry(self, name, item):
        """decimated parts: take the original unitypackage mesh, registered onto the Optimized part"""
        p = self.parts[name]
        s = self.sources[name][0]
        tgt = to_unity(p["co_basis"])
        fn, frac, info = register(s["V"], s["T"], tgt, p["tri_v"])
        V = fn(s["V"])
        from scipy.spatial import cKDTree
        d, j = cKDTree(tgt).query(V)
        w_idx, w_val = p["w_idx"][j], p["w_val"][j]                 # nearest Optimized vertex's weights
        X = self.rt.deform(V, w_idx, w_val)
        T = s["T"]
        log(f"  {name:24s} ORIGINAL mesh verts {len(V)} tris {len(T)} (register inliers {frac:.2f}, nn median {np.median(d)*1000:.2f} mm)")
        self.report["parts"][name] = dict(method="original-geometry", nn_median_mm=float(np.median(d) * 1000))
        mats_slot = s["S"] if "S" in s else np.zeros(len(T), int)
        return dict(X=X, tri_v=T, tri_uv=s["uv"][T], tri_n=None, tri_m=np.asarray(mats_slot), w_idx=w_idx, w_val=w_val,
                    materials=p["meta"]["materials"], recalc=1)

    # ---------- mesh export ----------
    def export_mesh(self, path, g, bones, wi, wv, space=None, mat_names=None):
        """split vertices by (vertex, uv, normal); write JSON for KKCharBuild. wi/wv: per original vertex weights
        into `bones` (n,4)."""
        X = g["X"] if space is None else apply(np.linalg.inv(space), g["X"])
        R = None if space is None else np.linalg.inv(space[:3, :3])
        tri_v, tri_uv, tri_n = g["tri_v"], g["tri_uv"], g["tri_n"]
        keys = {}
        verts, norms, uvs, bi, bw = [], [], [], [], []
        T = np.zeros_like(tri_v)
        for t in range(len(tri_v)):
            for c in range(3):
                v = int(tri_v[t, c])
                u = tri_uv[t, c]
                nn = None if tri_n is None else tri_n[t, c]
                key = (v, round(float(u[0]), 6), round(float(u[1]), 6)) + (() if nn is None else tuple(np.round(nn, 3)))
                k = keys.get(key)
                if k is None:
                    k = keys[key] = len(verts)
                    verts.append(X[v]); uvs.append(u)
                    if nn is not None:
                        n2 = nn if R is None else R @ nn
                        norms.append(n2 / max(np.linalg.norm(n2), 1e-12))
                    bi.append(wi[v]); bw.append(wv[v])
                T[t, c] = k
        # submeshes by material slot, in slot order
        if g.get("flip"):
            T = T[:, [0, 2, 1]]
        slots = sorted(set(int(m) for m in g["tri_m"]))
        tris, starts, mats = [], [], []
        for sl in slots:
            starts.append(sum(len(x) for x in tris))
            tris.append(T[g["tri_m"] == sl].ravel())
            mats.append(mat_names[sl])
        md = dict(vertices=np.asarray(verts, np.float32).ravel().tolist(),
                  normals=np.asarray(norms, np.float32).ravel().tolist() if norms else [],
                  uv=np.asarray(uvs, np.float32).ravel().tolist(),
                  triangles=np.concatenate(tris).astype(int).tolist(), submeshStarts=starts, bones=bones,
                  bwIdx=np.asarray(bi, int).ravel().tolist(), bwVal=np.asarray(bw, np.float32).ravel().tolist())
        Path(path).write_text(json.dumps(md), encoding="utf-8")
        return mats, len(verts)

    def mat_name(self, n):
        a = self.cfg.get("matAlias", {})
        n = a.get(n, n)
        if n not in self.mats:
            n2 = n.replace("_", " ")
            if n2 in self.mats:
                return n2
            raise KeyError(f"material {n} not in mats.json")
        return n

    # ---------- items ----------
    def top4(self, rows):
        idx = np.zeros((len(rows), 4), np.int32); val = np.zeros((len(rows), 4), np.float32)
        for i, r in enumerate(rows):
            r = sorted(r.items(), key=lambda x: -x[1])[:4]
            s = sum(w for _, w in r) or 1.0
            for k, (b, w) in enumerate(r):
                idx[i, k] = b; val[i, k] = w / s
        return idx, val

    def make_body_mask(self, it, geo, wdir):
        """hide the KK body under the listed parts (see bodymask.py). Both kinds of mask are named textures in the
        bundle: a top's is the native OverBodyMask (R = visible); other slots get a KK_ChaAlphaMask entry in
        manifest.xml with abPath + abBodyMaskName (white = hidden), the form Ashu's mod uses; checked in game with
        the plugin's "Mask Texture Debug" view (the pngBodyMaskPath form was never confirmed either way)."""
        import bodymask
        parts = [(geo[n]["X"], np.asarray(geo[n]["tri_v"])) for n in it["bodyMask"]]
        img, st = bodymask.body_mask(self.cap, parts, outer=it.get("bodyMaskOuter", 0.03),
                                     inner=it.get("bodyMaskInner", 0.015), below=it.get("bodyMaskBelow"))
        prefab = it["prefab"]
        if it["slot"] == "top":
            p = wdir.parent / f"mask_{prefab}.png"            # Assets/<work>/
            bodymask.save_native_top(img, p)
            self.mask_assets.append(dict(path=f"Assets/{self.cfg['work']}/{p.name}", sRGB=0, mipmaps=1,
                                         maxTextureSize=1024, textureType=0, wrapU=1, wrapV=1))
            it["_overBodyMask"] = p.stem
        else:
            p = wdir.parent / f"amask_{prefab}.png"           # Assets/<work>/
            bodymask.save_alphamask_plugin(img, p)
            self.mask_assets.append(dict(path=f"Assets/{self.cfg['work']}/{p.name}", sRGB=0, mipmaps=1,
                                         maxTextureSize=1024, textureType=0, wrapU=1, wrapV=1))
            self.plugin_masks.append(dict(category=SLOTS[it["slot"]][1], id=it["id"], name=p.stem))
        log(f"    bodyMask {prefab} <- {it['bodyMask']}: {st['vertices']} body verts, {st['triangles']} tris, "
            f"{100 * st['texels']:.1f}% texels hidden -> {p.name}")

    def chain_bones(self, roots):
        return [n for n in self.names if self.chain_root_of(n, roots) is not None]

    def build_item(self, it, wdir):
        kind, prefab = it["kind"], it["prefab"]
        roots = it.get("chains", [])
        keep = self.chain_bones(roots)
        pre = it.get("bonePrefix", self.cfg["bonePrefix"])
        bname = {n: pre + n for n in keep}
        meshes, bones_spec, implants, dyn = [], [], [], []
        geo = {n: self.part_geometry(n, it) for n in it["parts"]}
        if it.get("headPush"):
            self.head_push(geo, it["headPush"], margin=it.get("headMargin", 0.004))
        if it.get("footPush"):
            self.foot_push(geo, it["footPush"], margin=it.get("footMargin", 0.003))
        if it.get("scalpCap"):
            self.scalp_cap(geo, it["scalpCap"])
        if kind == "clothes" and it.get("bodyMask"):
            self.make_body_mask(it, geo, wdir)
        # bone positions (Unity root space)
        bpos = {}
        for n in keep:
            p = self.rt.bone_pos(n)
            if kind == "clothes":
                p = self.bf.displace(p[None], np.array([1.0 if self.rt.seg_of[n] == "Head" else 0.0]))[0]
            bpos[n] = p
        if kind == "clothes":
            skin = self.cap.skin_names
            used_kk = set()
            # side of the limb each Karin bone rides (its retarget segment), not of its name: UF's "Sleeve_L_*"
            # chain hangs from the right forearm
            ksides = bone_sides([self.rt.seg_of[n].split("#")[0] for n in self.names])   # "Hips#<root>" = Hips
            for name, g in geo.items():
                ks = weight_side(ksides, g["w_idx"], g["w_val"])          # Karin limb side of each vertex
                g["ks"] = ks
                side = np.where(np.abs(ks) > 0.5, np.sign(ks), 0)
                wv = np.asarray(g["w_val"], np.float64)
                wl = (wv * (ksides[g["w_idx"]] > 0)).sum(1)
                wr = (wv * (ksides[g["w_idx"]] < 0)).sum(1)
                lr = np.where(np.minimum(wl, wr) >= 0.1, wl / np.maximum(wl + wr, 1e-12), np.nan)
                kidx, kval, dist = self.bf.transfer_weights(g["X"], side=side, lr=lr)
                g["kk"] = (kidx, kval)
            # chain bones: parent = previous kept bone or KK implant parent
            for n in keep:
                par = self.parent[n]
                if par in keep:
                    P = self.cap.xf[IMPLANT_PARENT.get(self.humanoid_ancestor(n), "cf_j_spine03")]
                    loc = np.linalg.inv(P[:3, :3]) @ (bpos[n] - bpos[par])
                    bones_spec.append(dict(name=bname[n], parent=bname[par], p=loc.tolist(), r=[0, 0, 0, 1], s=[1, 1, 1]))
                else:
                    hum = par if (par in IMPLANT_PARENT or par in self.rt.A) else self.humanoid_ancestor(n)
                    kkp = IMPLANT_PARENT[hum]
                    P = self.cap.xf[kkp]
                    loc = apply(np.linalg.inv(P), bpos[n][None])[0]
                    bones_spec.append(dict(name=bname[n], parent=kkp, p=loc.tolist(), r=[0, 0, 0, 1], s=[1, 1, 1]))
                    implants.append(dict(src=bname[n], dst=kkp))
            cbone = {v: k for k, v in bname.items()}          # prefixed chain bone -> Karin bone
            for gi, (name, g) in enumerate(geo.items()):
                kidx, kval = g["kk"]
                rows = []
                for v in range(len(g["X"])):
                    r = {}
                    chain_w = 0.0
                    for b, w in zip(g["w_idx"][v], g["w_val"][v]):
                        if w <= 0:
                            continue
                        bn = self.names[b]
                        if bn in bname:
                            r["C:" + bname[bn]] = r.get("C:" + bname[bn], 0) + float(w); chain_w += float(w)
                    tot = float(g["w_val"][v].sum()) or 1.0
                    body = max(0.0, 1.0 - chain_w / tot)
                    for k in range(4):
                        if kval[v, k] > 0:
                            key = "K:" + skin[kidx[v, k]]
                            r[key] = r.get(key, 0) + body * float(kval[v, k])
                    if chain_w > 0:
                        for key in list(r):
                            if key.startswith("C:"):
                                r[key] /= tot
                    rows.append(r)
                names = sorted({k for r in rows for k in r})
                ix = {k: i for i, k in enumerate(names)}
                wi, wv = self.top4([{ix[k]: w for k, w in r.items()} for r in rows])
                bones = [k[2:] for k in names]
                # a triangle bound to both legs stretches into a bar when they part: the final weights must not
                # join left and right more often than Karin's own weights do
                nk = cross_side_tris(g["ks"], g["tri_v"])
                fsd = np.array([ksides[self.bidx[cbone[k[2:]]]] if k.startswith("C:") else bone_sides([k[2:]])[0]
                                for k in names])
                fs = weight_side(fsd, wi, wv)
                nf = cross_side_tris(fs, g["tri_v"])
                self.report["parts"].setdefault(name, {})["crossSideTris"] = dict(karin=nk, kk=nf)
                log(f"    crossSide {name}: karin {nk}, kk {nf}")
                if nf > nk:
                    self.cross_bad.append(f"{prefab}/{name}: {nf} > {nk}")
                    T = np.asarray(g["tri_v"])
                    for t in np.nonzero((fs[T] > 0.5).any(1) & (fs[T] < -0.5).any(1))[0][:3]:
                        for v in T[t]:
                            log(f"      tri {t} v{v} karin {np.round(g['ks'][v], 2)} -> "
                                f"{[(bones[a], round(float(b), 2)) for a, b in zip(wi[v], wv[v]) if b > 0]}")
                f = wdir / f"{prefab}__{gi:02d}_{name}.json"     # index: Windows names are case-insensitive
                mats, nv = self.export_mesh(f, g, bones, wi, wv, None, [self.mat_name(m) for m in g["materials"]])
                meshes.append(dict(name=f"o_{prefab}_{gi:02d}_{name}", file=str(f).replace("\\", "/"), materials=mats,
                                   recalcNormals=g["recalc"]))
                log(f"    -> {f.name}: {nv} unity verts, {len(bones)} bones")
        else:
            P = self.cap.xf[it["parent"]]
            Pinv = np.linalg.inv(P)
            rootname = prefab + "_root"
            bones_spec.append(dict(name=rootname, parent="", p=[0, 0, 0], r=[0, 0, 0, 1], s=[1, 1, 1]))
            acc = {n: apply(Pinv, bpos[n][None])[0] for n in keep}
            for n in keep:
                par = self.parent[n]
                if par in keep:
                    loc = acc[n] - acc[par]; pn = bname[par]
                else:
                    loc = acc[n]; pn = rootname
                bones_spec.append(dict(name=bname[n], parent=pn, p=loc.tolist(), r=[0, 0, 0, 1], s=[1, 1, 1]))
            for gi, (name, g) in enumerate(geo.items()):
                rows = []
                for v in range(len(g["X"])):
                    r = {}
                    for b, w in zip(g["w_idx"][v], g["w_val"][v]):
                        if w <= 0:
                            continue
                        bn = self.names[b]
                        key = bname.get(bn, rootname)
                        r[key] = r.get(key, 0) + float(w)
                    if not r:
                        r[rootname] = 1.0
                    rows.append(r)
                names = sorted({k for r in rows for k in r})
                ix = {k: i for i, k in enumerate(names)}
                wi, wv = self.top4([{ix[k]: w for k, w in r.items()} for r in rows])
                f = wdir / f"{prefab}__{gi:02d}_{name}.json"     # index: Windows names are case-insensitive
                mats, nv = self.export_mesh(f, g, names, wi, wv, P, [self.mat_name(m) for m in g["materials"]])
                meshes.append(dict(name=f"o_{prefab}_{gi:02d}_{name}", file=str(f).replace("\\", "/"), materials=mats,
                                   recalcNormals=g["recalc"]))
                log(f"    -> {f.name}: {nv} unity verts, {len(names)} bones")
        for r in roots:
            rb = next((n for n in keep if n.startswith(r) and self.parent[n] not in keep), None)
            if rb is None:
                continue
            ph = self.physics(r)
            if ph is None:
                continue
            dyn.append(dict(root=bname[rb], **ph))
        return dict(kind=kind, prefab=prefab, thumb=it.get("thumbAsset"), meshes=meshes, bones=bones_spec,
                    implants=implants, dynamicBones=dyn)

    def physics(self, root):
        for ph in self.cfg.get("physics", []):
            if root.startswith(ph["match"]):
                if ph.get("off"):
                    return None
                g = ph.get("gravity", [0, 0, 0])
                return dict(damping=ph["damping"], elasticity=ph["elasticity"], stiffness=ph["stiffness"],
                            inert=ph.get("inert", 0.0), radius=ph.get("radius", 0.0), gx=g[0], gy=g[1], gz=g[2],
                            exclusions=[])
        d = self.cfg.get("physicsDefault")
        return None if d is None else dict(d, gx=0, gy=0, gz=0, exclusions=[])

    # ---------- whole build ----------
    def skeleton(self):
        """KK bones under cf_j_root with their captured local TRS (snapshot = structural bones + ancestors)"""
        s = json.loads((Path(self.cfg["capture"]) / "body-native-snapshot.json").read_text(encoding="utf-8"))
        out, seen = [], set()
        for b in s["bones"]:
            path = b["path"]
            if "/cf_j_root" not in path and not path.endswith("cf_j_root"):
                continue
            if b["name"] in seen:
                continue
            seen.add(b["name"])
            par = b["parentPath"].split("/")[-1]
            out.append(dict(name=b["name"], parent="" if b["name"] == "cf_j_root" else par,
                            p=b["localPosition"], r=b["localRotation"], s=b["localScale"]))
        return out

    def build(self):
        c = self.cfg
        work = c["work"]
        wdir = PROJECT / "Assets" / work
        (wdir / "MeshJson").mkdir(parents=True, exist_ok=True)
        items_spec = []
        used_mats = []
        self.mask_assets, self.plugin_masks = [], []
        self.cross_bad = []
        self.make_thumbs(wdir)
        for it in c["items"]:
            log(f"item {it['prefab']} ({it['kind']})")
            spec = self.build_item(it, wdir / "MeshJson")
            items_spec.append(spec)
            for m in spec["meshes"]:
                for mn in m["materials"]:
                    if mn not in used_mats:
                        used_mats.append(mn)
        if self.cross_bad:
            raise SystemExit("clothes triangles joined across the legs: " + "; ".join(self.cross_bad))
        from kk_liltoon_spec import build as lilspec
        ls = lilspec(Path(c["dump"]), PROJECT, work, used_mats)
        for m in ls["materials"]:                      # shaders KMT does not have (e.g. lts_gem) -> nearest variant
            for a, b in c.get("shaderAlias", {}).items():
                if m["shader"].endswith("/" + a):
                    m["shader"] = m["shader"][: -len(a)] + b
                    if b in ("lts.shader", "lts_o.shader", "lts_cutout.shader"):
                        m["renderQueue"] = -1                    # opaque variant: shader default queue
        for m in ls["materials"]:
            # KK body skin (Shader Forge/main_skin) draws at AlphaTest-100 = 2350, VRChat bodies at 2000. A blended,
            # depth-writing material queued at or below the skin (WatchCat's sheer sock: lts_trans at 2100) draws
            # first and its depth hides the skin: the scene shows through instead. Move it after the skin, keeping
            # the order among such materials.
            fl = {x["name"]: x["value"] for x in m.get("floats", [])}
            if fl.get("_DstBlend", 0) != 0 and fl.get("_ZWrite", 1) != 0 and 0 <= m["renderQueue"] <= KK_SKIN_QUEUE:
                log(f"renderQueue {m['name']}: {m['renderQueue']} -> {m['renderQueue'] + 400} (after the KK skin)")
                m["renderQueue"] += 400
        spec = dict(workDir=f"Assets/{work}", outDir=str(self.out / "bundles").replace("\\", "/"),
                    buildTarget="StandaloneWindows", bundle=c["bundle"], thumbBundle=c["thumbBundle"],
                    materials=ls["materials"], textures=ls["textures"] + self.mask_assets, skeleton=self.skeleton(),
                    items=items_spec, extraAssets=[m["path"] for m in self.mask_assets])
        sp = wdir / "spec.json"
        sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        (self.out / "used_materials.json").write_text(json.dumps(used_mats, ensure_ascii=False, indent=1), encoding="utf-8")
        (self.out / "report.json").write_text(json.dumps(self.report, ensure_ascii=False, indent=1), encoding="utf-8")
        self.write_lists()
        log(f"spec -> {sp} ({len(used_mats)} materials)")
        return sp, used_mats

    def make_thumbs(self, wdir):
        from PIL import Image
        img = Image.open(self.cfg["thumbImage"]).convert("RGB")
        w, h = img.size
        for it in self.cfg["items"]:
            box = it.get("thumbBox", [0.25, 0.0, 0.75, 1.0])
            crop = img.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
            side = max(crop.size)
            sq = Image.new("RGB", (side, side), (40, 48, 60))
            sq.paste(crop, ((side - crop.size[0]) // 2, (side - crop.size[1]) // 2))
            p = wdir / f"thumb_{it['prefab']}.png"
            sq.resize((128, 128), Image.LANCZOS).save(p)
            it["thumbAsset"] = f"Assets/{self.cfg['work']}/thumb_{it['prefab']}.png"

    def alphamask_xml(self):
        """KK_ChaAlphaMask declarations (non-top body masks); the plugin reads them at game start"""
        if not getattr(self, "plugin_masks", None):
            return ""
        rows = "".join(f'\t\t<mask>\n\t\t\t<category>{m["category"]}</category>\n\t\t\t<id>{m["id"]}</id>\n'
                       f'\t\t\t<abPath>{self.cfg["bundle"]}</abPath>\n\t\t\t<abBodyMaskName>{m["name"]}</abBodyMaskName>\n'
                       f'\t\t</mask>\n' for m in self.plugin_masks)
        return f"\t<ChaAlphaMask>\n{rows}\t</ChaAlphaMask>\n"

    def write_lists(self):
        c = self.cfg
        L = self.out / "lists"
        L.mkdir(exist_ok=True)
        thumb_ab = c["thumbBundle"]
        rows = {}
        for it in c["items"]:
            tn = Path(it["thumbAsset"]).stem
            if it["kind"] == "clothes":
                slot = it["slot"]
                cat = SLOTS[slot][1]
                if slot == "top":
                    hdr = "ID,Kind,Possess,Name,MainManifest,MainAB,MainData,NormalData,StateType,Coordinate,Sex,OverBodyMaskAB,OverBodyMask,OverBraMaskAB,OverBraMask,MainTexAB,MainTex,ColorMaskAB,ColorMaskTex,MainTex02AB,MainTex02,ColorMask02AB,ColorMask02Tex,KokanHide,ThumbAB,ThumbTex"
                    mask = [c["bundle"], it["_overBodyMask"]] if it.get("_overBodyMask") else [0, 0]
                    row = [it["id"], 0, 1, it["name"], "abdata", c["bundle"], it["prefab"], 0, 1, 0, 0] + mask + [0] * 10 + [it.get("kokanHide", 1), thumb_ab, tn]
                else:
                    hdr = "ID,Kind,Possess,Name,MainManifest,MainAB,MainData,StateType,MainTexAB,MainTex,ColorMaskAB,ColorMaskTex,MainTex02AB,MainTex02,ColorMask02AB,ColorMask02Tex,ThumbAB,ThumbTex"
                    row = [it["id"], 0, 1, it["name"], "abdata", c["bundle"], it["prefab"], 1] + [0] * 8 + [thumb_ab, tn]
            else:
                cat = it.get("category", 122)
                hdr = "ID,Kind,Possess,Name,MainManifest,MainAB,MainData,Parent,ThumbAB,ThumbTex"
                row = [it["id"], 0, 1, it["name"], "abdata", c["bundle"], it["prefab"], it["parent"], thumb_ab, tn]
            rows.setdefault(cat, [hdr]).append(",".join(str(x) for x in row))
        files = []
        for cat, r in rows.items():
            ncol = len(r[0].split(","))
            pad = "," * (ncol - 1)
            txt = f"{cat}{pad}\n0{pad}\n0{pad}\n" + "\n".join(r) + "\n"
            f = L / f"{c['listPrefix']}_{cat}.csv"
            f.write_text(txt, encoding="utf-8-sig")
            files.append(str(f))
        (self.out / "manifest.xml").write_text(
            '<?xml version="1.0" encoding="utf-8"?>\n<manifest schema-ver="1">\n'
            f'\t<guid>{c["guid"]}</guid>\n\t<name>{c["modName"]}</name>\n\t<version>{c["version"]}</version>\n'
            f'\t<author>{c.get("author", "ccd775")}</author>\n\t<description>{c.get("description", "")}</description>\n'
            + self.alphamask_xml() + '</manifest>\n',
            encoding="utf-8")
        card = dict(guid=c["guid"], author=c.get("author", "ccd775"), name=c["modName"], firstname=c.get("firstname"), clothes=[], accessories=[])
        for it in c["items"]:
            if it["kind"] == "clothes":
                k = SLOTS[it["slot"]][0]
                card["clothes"].append(dict(kind=k, id=it["id"]))
                if it["slot"] == "shoes":
                    card["clothes"].append(dict(kind=8, id=it["id"]))
            else:
                card["accessories"].append(dict(slot=it["accSlot"], category=it.get("category", 122), id=it["id"],
                                                parent=it["parent"]))
        if c.get("hairColor"):
            card["hairColor"] = c["hairColor"]
        (self.out / "card_items.json").write_text(json.dumps(card, ensure_ascii=False, indent=1), encoding="utf-8")
        self.list_files = files


def run_unity(spec_path, log_path):
    cmd = [UNITY, "-batchmode", "-nographics", "-quit", "-projectPath", str(PROJECT), "-executeMethod",
           "KKCharBuild.Build", "-kkspec", str(spec_path), "-logFile", str(log_path)]
    r = subprocess.run(cmd)
    txt = Path(log_path).read_text(encoding="utf-8", errors="replace")
    if r.returncode != 0 and "IsValidHandle(renderer.m_Handle)" in txt:
        # Unity 5.6 sometimes crashes on the first SkinnedMeshRenderer of a fresh work folder (asset import churn);
        # the second run, with the assets already imported, goes through
        log("unity: renderer-handle crash on fresh import, retrying once")
        r = subprocess.run(cmd)
        txt = Path(log_path).read_text(encoding="utf-8", errors="replace")
    ok = "KKCHAR bundle build ok" in txt
    errs = [l for l in txt.splitlines() if "error" in l.lower() and "Default texture must have" not in l][:30]
    return ok, errs, r.returncode


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 2)
    missing = [k for k in ["KK_KMT_PROJECT"] + (["KK_UNITY"] if "--unity" in sys.argv else []) if not os.environ.get(k)]
    if missing:
        sys.exit(f"set {', '.join(missing)} (see --help); nothing was written")
    ch = Char(sys.argv[1])
    sp, used = ch.build()
    if "--unity" in sys.argv:
        if ch.cfg.get("lilNs"):          # KMT's lilToon pass shaders are shared: strip them for this material set
            r = subprocess.run([sys.executable, str(Path(__file__).parent.parent / "liltoon_kk_features.py"), "apply",
                                str(Path(ch.cfg["dump"]) / "mats.json"), str(PROJECT / "Assets/lilToon/Shader"),
                                "--ns", ch.cfg["lilNs"]] + used, capture_output=True, text=True)
            log("lilToon strip:", (r.stdout.strip().splitlines() or ["?"])[0], r.stderr.strip()[-200:])
            if r.returncode != 0 or "unknown materials" in r.stdout:
                raise SystemExit("lilToon strip failed")
        logp = ch.out / "unity_build.log"
        ok, errs, rc = run_unity(sp, logp)
        log("unity:", "ok" if ok else "FAILED", "rc", rc)
        for e in errs:
            log("  ", e)
        if not ok:
            sys.exit(1)
        bundle = ch.out / "bundles" / ch.cfg["bundle"]
        r = subprocess.run([sys.executable, str(HERE.parent / "bundle_texcount.py"), str(bundle)], capture_output=True, text=True)
        log(r.stdout[-2000:])
        if r.returncode != 0:
            log("TEXCOUNT OVER LIMIT"); sys.exit(1)
        r = subprocess.run([sys.executable, str(HERE.parent / "bundle_bonecheck.py"), str(bundle)], capture_output=True, text=True)
        log(r.stdout[-2000:], r.stderr[-500:])
        if r.returncode != 0:
            log("CLOTHES USE BONES THAT ARE NULL ON OTHER BODIES"); sys.exit(1)
        r = subprocess.run([sys.executable, str(HERE.parent / "bundle_crossside.py"), str(bundle)], capture_output=True, text=True)
        log(r.stdout[-2000:], r.stderr[-500:])
        if r.returncode != 0:
            log("CLOTHES TRIANGLES JOIN THE LEFT AND RIGHT LIMBS"); sys.exit(1)
    if "--pack" in sys.argv:
        z = ch.out / f"{ch.cfg['listPrefix']}.zipmod"
        r = subprocess.run([sys.executable, str(HERE.parent / "pack_zipmod.py"), str(z), str(ch.out / "manifest.xml"),
                            str(ch.out / "bundles")] + ch.list_files, capture_output=True, text=True)
        log(r.stdout[-1500:], r.stderr[-1500:])


if __name__ == "__main__":
    main()
