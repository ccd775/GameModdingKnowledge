"""Retarget a Karin-family VRChat model onto the captured KK body (T-pose, Unity root space).

Per humanoid segment: an affine map built from two anchor joints on each side (origin + axis), a stretch along
the axis (KK length / Karin length) and two cross-section scales measured from the bodies (Karin Body_base vs
KK o_body_a, vertices assigned to their nearest segment). The head is a similarity fitted to the captured KK
face (ICP with scale). Vertices move by linear blend of their own Karin weights over these maps; non-humanoid
bones follow their nearest humanoid ancestor.
"""
import numpy as np
from scipy.spatial import cKDTree

SIDES = ("L", "R")
FINGERS = [("Thumb", "thumb"), ("Index", "index"), ("Middle", "middle"), ("Ring", "ring"), ("Little", "little")]


def to_unity(p):
    p = np.asarray(p, np.float64)
    return np.stack([-p[..., 0], p[..., 2], -p[..., 1]], -1)


def segment_table(KJ, kk):
    """KJ: Karin joint name -> pos (Unity). kk: name -> pos. Returns {segment: (a0, a1, b0, b1, ref)}."""
    mid = lambda a, b: (a + b) / 2
    S = {}
    S["Hips"] = (mid(KJ["UpperLeg_L"], KJ["UpperLeg_R"]), KJ["Spine"],
                 mid(kk("cf_j_thigh00_L"), kk("cf_j_thigh00_R")), kk("cf_j_spine01"), "fwd")
    S["Spine"] = (KJ["Spine"], KJ["Chest"], kk("cf_j_spine01"), kk("cf_j_spine02"), "fwd")
    S["Chest"] = (KJ["Chest"], KJ["Neck"], kk("cf_j_spine02"), kk("cf_j_neck"), "fwd")
    S["Neck"] = (KJ["Neck"], KJ["Head"], kk("cf_j_neck"), kk("cf_j_head"), "fwd")
    for s in SIDES:
        S[f"Shoulder_{s}"] = (KJ[f"Shoulder_{s}"], KJ[f"UpperArm_{s}"], kk(f"cf_j_shoulder_{s}"), kk(f"cf_j_arm00_{s}"), "fwd")
        S[f"UpperArm_{s}"] = (KJ[f"UpperArm_{s}"], KJ[f"LowerArm_{s}"], kk(f"cf_j_arm00_{s}"), kk(f"cf_j_forearm01_{s}"), "fwd")
        S[f"LowerArm_{s}"] = (KJ[f"LowerArm_{s}"], KJ[f"Hand_{s}"], kk(f"cf_j_forearm01_{s}"), kk(f"cf_j_hand_{s}"), "fwd")
        S[f"Hand_{s}"] = (KJ[f"Hand_{s}"], KJ[f"MiddleProximal_{s}"], kk(f"cf_j_hand_{s}"), kk(f"cf_j_middle01_{s}"), "fwd")
        for F, f in FINGERS:
            ref = "up" if F == "Thumb" else "fwd"
            p, i, d = KJ[f"{F}Proximal_{s}"], KJ[f"{F}Intermediate_{s}"], KJ[f"{F}Distal_{s}"]
            tip = d + (d - i) * 0.85
            S[f"{F}Proximal_{s}"] = (p, i, kk(f"cf_j_{f}01_{s}"), kk(f"cf_j_{f}02_{s}"), ref)
            S[f"{F}Intermediate_{s}"] = (i, d, kk(f"cf_j_{f}02_{s}"), kk(f"cf_j_{f}03_{s}"), ref)
            S[f"{F}Distal_{s}"] = (d, tip, kk(f"cf_j_{f}03_{s}"), kk(f"cf_j_{f}04_{s}"), ref)
        S[f"UpperLeg_{s}"] = (KJ[f"UpperLeg_{s}"], KJ[f"LowerLeg_{s}"], kk(f"cf_j_thigh00_{s}"), kk(f"cf_j_leg01_{s}"), "fwd")
        S[f"LowerLeg_{s}"] = (KJ[f"LowerLeg_{s}"], KJ[f"Foot_{s}"], kk(f"cf_j_leg01_{s}"), kk(f"cf_j_leg03_{s}"), "fwd")
        S[f"Foot_{s}"] = (KJ[f"Foot_{s}"], KJ[f"Toe_{s}"], kk(f"cf_j_leg03_{s}"), kk(f"cf_j_toes_{s}"), "up")
    return S


def frame(a0, a1, ref):
    x = a1 - a0
    x = x / np.linalg.norm(x)
    r = np.array([0, 0, 1.0]) if ref == "fwd" else np.array([0, 1.0, 0])
    y = r - x * (r @ x)
    if np.linalg.norm(y) < 1e-6:
        r = np.array([0, 1.0, 0]) if ref == "fwd" else np.array([0, 0, 1.0])
        y = r - x * (r @ x)
    y = y / np.linalg.norm(y)
    z = np.cross(x, y)
    return np.stack([x, y, z], 1)          # columns = axis, ref-perp, third


def seg_dist(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t


def cross_scales(S, karin_pts, kk_pts, segs):
    """per segment (s_ref, s_third) = RMS lateral extent ratio KK/Karin of body points nearest to that segment"""
    names = list(segs)
    out = {}
    def assign(P, side):
        D = np.stack([seg_dist(P, S[n][0 if side == "k" else 2], S[n][1 if side == "k" else 3])[0] for n in names], 1)
        return np.argmin(D, 1)
    ak, ab = assign(karin_pts, "k"), assign(kk_pts, "b")
    for i, n in enumerate(names):
        a0, a1, b0, b1, ref = S[n]
        Fa, Fb = frame(a0, a1, ref), frame(b0, b1, ref)
        pk = karin_pts[ak == i]; pb = kk_pts[ab == i]
        if len(pk) < 20 or len(pb) < 20:
            out[n] = (1.0, 1.0)
            continue
        lk = (pk - a0) @ Fa; lb = (pb - b0) @ Fb
        sk = np.sqrt((lk[:, 1:] ** 2).mean(0)); sb = np.sqrt((lb[:, 1:] ** 2).mean(0))
        out[n] = tuple(np.clip(sb / np.maximum(sk, 1e-6), 0.5, 2.5))
    return out


def affine(a0, a1, b0, b1, ref, sperp=(1.0, 1.0)):
    Fa, Fb = frame(a0, a1, ref), frame(b0, b1, ref)
    sax = np.linalg.norm(b1 - b0) / np.linalg.norm(a1 - a0)
    L = Fb @ np.diag([sax, sperp[0], sperp[1]]) @ Fa.T
    M = np.eye(4)
    M[:3, :3] = L
    M[:3, 3] = b0 - L @ a0
    return M


def umeyama(A, B):
    ca, cb = A.mean(0), B.mean(0)
    X, Y = A - ca, B - cb
    U, S, Vt = np.linalg.svd(Y.T @ X)
    D = np.eye(3)
    if np.linalg.det(U @ Vt) < 0:
        D[2, 2] = -1
    R = U @ D @ Vt
    s = (S * np.diag(D)).sum() / (X ** 2).sum()
    return s, R, cb - s * R @ ca


def head_similarity(face_k, face_kk, head_k, head_kk, s0=1.36, iters=40, trim=0.8):
    """ICP with scale: Karin face points -> KK face points. Returns 4x4."""
    s, R, t = s0, np.eye(3), head_kk - s0 * head_k
    tree = cKDTree(face_kk)
    for _ in range(iters):
        P = (s * (R @ face_k.T)).T + t
        d, j = tree.query(P)
        keep = d <= np.quantile(d, trim)
        s, R, t = umeyama(face_k[keep], face_kk[j[keep]])
    M = np.eye(4)
    M[:3, :3] = s * R
    M[:3, 3] = t
    P = (s * (R @ face_k.T)).T + t
    d, _ = tree.query(P)
    return M, float(np.median(d)), float(s)


def apply(M, P):
    return P @ M[:3, :3].T + M[:3, 3]


class Retarget:
    def __init__(self, model, cap, face_k, body_k):
        """model: model.json dict; cap: kkcap.Capture; face_k: Karin face mesh points (Unity);
        body_k: Karin Body_base points (Unity)"""
        self.bones = model["bones"]
        self.KJ = {b["name"]: to_unity(b["head"]) for b in self.bones}
        self.parent = {b["name"]: b["parent"] for b in self.bones}
        kk = cap.pos
        self.S = segment_table(self.KJ, kk)
        sc = cross_scales(self.S, body_k, cap.V, [n for n in self.S if "Proximal" not in n and "Intermediate" not in n
                                                   and "Distal" not in n])
        self.cross = sc
        # whole-body scale for parts that hang off the body (tails, pouches, bows): neck height above the floor,
        # KK / Karin. The segment maps follow the body's local shape instead: KK's waist is about as wide as
        # Karin's while KK is 1.36x taller, so the Hips map is 0.84 / 1.46 / 0.99 and flattens anything riding it
        # that is not body (segOverride scale "body" in build_char)
        self.body_scale = float(kk("cf_j_neck")[1] / self.KJ["Neck"][1])
        self.A = {}
        for n, (a0, a1, b0, b1, ref) in self.S.items():
            sp = sc.get(n)
            if sp is None:                     # fingers: inherit the hand's cross scale
                sp = sc[f"Hand_{n[-1]}"]
            self.A[n] = affine(a0, a1, b0, b1, ref, sp)
        # head: uniform similarity from the bounding boxes of Karin's face mesh and the captured KK cf_O_face
        # (both are whole-head meshes; the KK eyes sit deeper and wider, so eye landmarks mislead)
        fv, _ = cap.obj("cf_O_face")
        sz = (fv.max(0) - fv.min(0)) / (face_k.max(0) - face_k.min(0))
        sc_h = float(np.exp(np.log(sz).mean()))
        M = np.eye(4)
        M[:3, :3] *= sc_h
        M[:3, 3] = (fv.max(0) + fv.min(0)) / 2 - sc_h * (face_k.max(0) + face_k.min(0)) / 2
        self.A["Head"], self.head_scale, self.head_aniso = M, sc_h, sz
        self.head_resid = float(np.median(cKDTree(apply(M, face_k)).query(fv)[0]))
        self.seg_of = {}
        for b in self.bones:
            n = b["name"]
            p = n
            while p is not None and p not in self.A:
                p = self.parent.get(p)
            self.seg_of[n] = p if p is not None else "Hips"
        for s in SIDES:                        # toes ride the foot map
            if f"Toe_{s}" in self.seg_of:
                self.seg_of[f"Toe_{s}"] = f"Foot_{s}"

    def deform(self, P, w_idx, w_val):
        """P (V,3) Unity rest positions, weights into model bones -> retargeted positions"""
        out = np.zeros_like(P)
        tot = np.zeros(len(P))
        names = [b["name"] for b in self.bones]
        for k in range(w_idx.shape[1]):
            w = w_val[:, k]
            for seg in set(self.seg_of[names[i]] for i in np.unique(w_idx[w > 0, k])):
                sel = (w > 0) & np.isin(w_idx[:, k], [i for i, n in enumerate(names) if self.seg_of[n] == seg])
                out[sel] += w[sel, None] * apply(self.A[seg], P[sel])
                tot[sel] += w[sel]
        none = tot <= 0
        out[none] = apply(self.A["Hips"], P[none])
        tot[none] = 1
        return out / tot[:, None]

    def bone_pos(self, name):
        return apply(self.A[self.seg_of[name]], self.KJ[name][None])[0]
