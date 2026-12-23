"""Surface fit: displacement field from the retargeted Karin body to the captured KK body, applied to clothes,
then a push-out so clothes stay above the KK skin, and KK skin-weight transfer."""
import re

import numpy as np
from scipy.spatial import cKDTree

from geom import MeshQuery, smooth_field, vertex_normals

_SIDE = re.compile(r"_([LR])(\d|$|_|\.)")


def bone_sides(names):
    """+1 for left bones (cf_j_foot_L, UpperLeg_L, Breast_L_001), -1 for right, 0 for centre"""
    out = np.zeros(len(names))
    for i, n in enumerate(names):
        m = _SIDE.search(n or "")
        if m:
            out[i] = 1.0 if m.group(1) == "L" else -1.0
    return out


def weight_side(sides, idx, val):
    """per-vertex side of a weighting: weight-averaged bone side in [-1, 1]"""
    idx, val = np.asarray(idx), np.asarray(val, np.float64)
    return (val * sides[idx]).sum(1) / np.maximum(val.sum(1), 1e-12)


def cross_side_tris(side, T, th=0.5):
    """triangles with one corner bound mostly left and another mostly right: they stretch between the legs"""
    T = np.asarray(T)
    return int(((side[T] > th).any(1) & (side[T] < -th).any(1)).sum())


class BodyFit:
    def __init__(self, cap, K, Fk, head_share_k, max_dist=0.08):
        """cap: Capture; K: retargeted Karin body vertices; Fk: its triangles; head_share_k: per-vertex share of
        Karin weights that ride the head map (these get no body displacement)."""
        self.cap = cap
        self.mq = MeshQuery(cap.V, cap.F)
        self.K, self.Fk = K, Fk
        Q, t, b, d = self.mq.closest(K)
        nK = -vertex_normals(K, Fk)        # Unity (left-handed) winding: right-hand cross points inward
        NB = cap.N[cap.F[t]]
        nB = (NB * b[:, :, None]).sum(1)
        nB /= np.maximum(np.linalg.norm(nB, axis=1, keepdims=True), 1e-12)
        valid = (d < max_dist) & ((nK * nB).sum(1) > 0.3) & (head_share_k < 0.5)
        D = Q - K
        self.D = smooth_field(D, Fk, valid, iters=40, keep=0.6)
        self.D = smooth_field(self.D, Fk, np.ones(len(K), bool), iters=6, keep=0.0)
        self.D[head_share_k >= 0.5] = 0.0
        self.valid = valid
        self.tree = cKDTree(K)

    def displace(self, X, head_share, k=8):
        d, j = self.tree.query(X, k=k)
        w = 1.0 / (d + 0.005) ** 2
        w /= w.sum(1, keepdims=True)
        disp = (self.D[j] * w[:, :, None]).sum(1)
        return X + disp * (1.0 - np.clip(head_share, 0, 1))[:, None]

    def signed(self, X):
        """signed distance to the KK body (positive = outside) and the outward normal at the closest point"""
        Q, t, b, d = self.mq.closest(X)
        NB = self.cap.N[self.cap.F[t]]
        n = (NB * b[:, :, None]).sum(1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        s = np.sign(((X - Q) * n).sum(1))
        s[s == 0] = 1
        return s * d, n, Q, t, b

    def push_out(self, X, F, margin=0.003, reach=0.03, iters=3):
        """move vertices that are inside or closer than margin out along the body normal; smooth the correction
        over the clothes mesh so the surface stays even. Only vertices within `reach` of the skin are touched."""
        X = X.copy()
        for _ in range(iters):
            sd, n, Q, t, b = self.signed(X)
            need = (sd < margin) & (sd > -reach)
            corr = np.zeros_like(X)
            corr[need] = n[need] * (margin - sd[need])[:, None]
            corr = smooth_field(corr, F, need, iters=4, keep=1.0)
            X += corr
        return X

    def side_query(self, s):
        """closest-point query over the body triangles with no corner leaning to the other side (s = +1 left,
        -1 right); returns (MeshQuery, indices of its triangles in cap.F). "Leaning" = weight side beyond 0.25: the
        buttock next to the cleft is waist02 0.53 + siri_L 0.42, a 0.5 cut let a right vertex take the left buttock"""
        if not hasattr(self, "_sq"):
            bs = weight_side(bone_sides(self.cap.skin_names), self.cap.BI, self.cap.W)
            self._sq = {}
            for side in (1, -1):
                keep = np.nonzero(~((bs[self.cap.F] * side) < -0.25).any(1))[0]
                self._sq[side] = (MeshQuery(self.cap.V, self.cap.F[keep]), keep)
        return self._sq[s]

    def _weights_at(self, t, b):
        """KK skin weights at points on body triangles t with barycentrics b: one {bone index: weight} per point"""
        F = self.cap.F[t]
        rows = []
        for i in range(len(t)):
            acc = {}
            for c in range(3):
                vi = F[i, c]
                for k in range(4):
                    w = self.cap.W[vi, k] * b[i, c]
                    if w > 0:
                        bi = int(self.cap.BI[vi, k])
                        acc[bi] = acc.get(bi, 0.0) + w
            rows.append(acc)
        return rows

    def transfer_weights(self, X, side=None, lr=None, nmax=4, band=0.01):
        """KK skin weights at the closest body point (barycentric blend of the three corners).
        side (n,): +1 / -1 = the vertex belongs to the left / right limb (from its Karin weights), 0 = free.
        lr (n,): for free vertices that Karin binds to both legs, her left share wL / (wL + wR); NaN otherwise.
        - A sided vertex only takes weights from body triangles that are not on the other side: the inner faces of
          shoes sit within a centimetre of the midline, and the nearest KK skin there is often the other leg
          (2026-12-23: 363 / 863 shoe triangles of WatchCat / UnendingFlame joined the two feet into a bar).
        - A free vertex blends the closest left-allowed and right-allowed points: by `lr` where Karin splits it
          between the legs (Sakura's skirt slits hang 6-9 cm off the body, "nearer leg" means nothing there),
          else by their distance difference (equal = half each; band = max(`band`, half the distance) apart or more =
          the nearer one only, i.e. plain closest point). Hips-bound crotch seams and skirt slits otherwise zigzag
          between the two thighs (UF Shorts 18, Sakura Skirt 20 triangles).
        Returns (idx (n,nmax) into cap.skin_names, val (n,nmax), distance)."""
        Q, t, b, d = self.mq.closest(X)
        rows = self._weights_at(t, b)
        if side is not None:
            side = np.asarray(side)
            res = {}
            for s in (1, -1):
                mq, keep = self.side_query(s)
                _, ts, bs, ds = mq.closest(X)
                res[s] = (keep[ts], bs, ds)
            for s in (1, -1):
                sel = np.nonzero(side == s)[0]
                for i, r in zip(sel, self._weights_at(res[s][0][sel], res[s][1][sel])):
                    rows[i] = r
            free = side == 0
            dl, dr = res[1][2], res[-1][2]
            bw = np.maximum(band, 0.5 * np.minimum(dl, dr))
            beta = np.clip(0.5 + (dr - dl) / (2 * bw), 0, 1)                      # share of the left point
            if lr is not None:
                lr = np.asarray(lr, np.float64)
                beta = np.where(np.isfinite(lr), lr, beta)
            for s, sel in ((1, np.nonzero(free & (beta >= 1))[0]), (-1, np.nonzero(free & (beta <= 0))[0])):
                for i, r in zip(sel, self._weights_at(res[s][0][sel], res[s][1][sel])):
                    rows[i] = r
            mix = np.nonzero(free & (beta > 0) & (beta < 1))[0]
            wl = self._weights_at(res[1][0][mix], res[1][1][mix])
            wr = self._weights_at(res[-1][0][mix], res[-1][1][mix])
            for i, a, c in zip(mix, wl, wr):
                r = {k: beta[i] * w for k, w in a.items()}
                for k, w in c.items():
                    r[k] = r.get(k, 0.0) + (1 - beta[i]) * w
                rows[i] = r
        rows = [sorted(r.items(), key=lambda x: -x[1])[:nmax] for r in rows]
        idx = np.zeros((len(X), nmax), np.int32)
        val = np.zeros((len(X), nmax), np.float32)
        for i, r in enumerate(rows):
            s = sum(w for _, w in r) or 1.0
            for k, (bi, w) in enumerate(r):
                idx[i, k] = bi
                val[i, k] = w / s
        return idx, val, d
