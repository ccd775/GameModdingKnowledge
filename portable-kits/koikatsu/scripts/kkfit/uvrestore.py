"""Restore original UV0 onto Optimized-model triangles by matching them to the original (unitypackage) meshes.

Each Optimized triangle is looked up among the original triangles by centroid, then its three corners are
matched to an original triangle's corners by position (any corner order). Matched corners take the original
UV0. Unmatched triangles are reported; the caller decides the fallback.
"""
import numpy as np
from scipy.spatial import cKDTree


TAG = 100000


def restore(co, tri_v, sources, eps=2e-5):
    """co (V,3) Optimized vertex positions (same space as sources), tri_v (T,3).
    sources: list of dicts with V (n,3), uv (n,2), T (m,3). Returns (tri_uv (T,3,2), ok (T,) bool, src (T,) int)."""
    allV, allUV, allT, allS = [], [], [], []
    off = 0
    for si, s in enumerate(sources):
        allV.append(s["V"]); allUV.append(s["uv"]); allT.append(s["T"] + off)
        sub = np.asarray(s["S"]) if s.get("S") is not None else np.zeros(len(s["T"]), int)
        allS.append(si * TAG + sub)               # src = source index * TAG + submesh of the matched triangle
        off += len(s["V"])
    V = np.concatenate(allV); UV = np.concatenate(allUV); T = np.concatenate(allT); S = np.concatenate(allS)
    cen = V[T].mean(1)
    tree = cKDTree(cen)
    P = co[tri_v]                                    # (T,3,3)
    q = P.mean(1)
    cand = tree.query_ball_point(q, eps * 4)
    tri_uv = np.zeros((len(tri_v), 3, 2), np.float32)
    ok = np.zeros(len(tri_v), bool)
    src = np.full(len(tri_v), -1)
    for i, cs in enumerate(cand):
        best, bestd = None, eps * 3
        for c in cs:
            Q = V[T[c]]
            for rot in range(3):
                for flip in (False, True):
                    order = [(k + rot) % 3 for k in range(3)]
                    if flip:
                        order = order[::-1]
                    d = np.abs(Q[order] - P[i]).max()
                    if d < bestd:
                        best, bestd = (c, order), d
        if best is not None:
            c, order = best
            tri_uv[i] = UV[T[c][order]]
            ok[i] = True
            src[i] = S[c]
    return tri_uv, ok, src


def align_source(V, target_pts, sample=4000, seed=0):
    """Find perm/sign/scale/translation mapping raw source positions V onto target_pts (the matching part).
    Translation starts from the centroid difference and is refined on nearest pairs.
    Returns (fn, median_residual, info). fn(V) -> aligned positions."""
    import itertools
    from scipy.spatial import cKDTree
    tree = cKDTree(target_pts)
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(V), min(sample, len(V)), replace=False)
    sv = V[idx]
    tcen = target_pts.mean(0)
    best = None
    for perm in itertools.permutations(range(3)):
        for sign in itertools.product((-1.0, 1.0), repeat=3):
            P = sv[:, perm] * np.array(sign)
            for s in (1.0, 0.01, 100.0):
                t = tcen - (V[:, perm] * np.array(sign) * s).mean(0)
                d, _ = tree.query(P * s + t)
                m = float(np.median(d))
                if best is None or m < best[0]:
                    best = (m, list(perm), np.array(sign), s, t)
    m, perm, sign, s, t = best
    for _ in range(8):
        Q = sv[:, perm] * sign * s + t
        d, j = tree.query(Q)
        keep = d <= np.quantile(d, 0.5)
        t = t + np.median(target_pts[j[keep]] - Q[keep], axis=0)
    d, _ = tree.query(sv[:, perm] * sign * s + t)
    return (lambda X: X[:, perm] * sign * s + t), float(np.median(d)), dict(perm=perm, sign=sign.tolist(), scale=s, t=t.tolist())


def _sig(P):
    e = np.stack([np.linalg.norm(P[:, 1] - P[:, 2], axis=1), np.linalg.norm(P[:, 2] - P[:, 0], axis=1),
                  np.linalg.norm(P[:, 0] - P[:, 1], axis=1)], 1)       # e[k] = edge opposite corner k
    order = np.argsort(e, axis=1)
    es = np.take_along_axis(e, order, 1)
    return np.stack([es[:, 0] / es[:, 2], es[:, 1] / es[:, 2]], 1), order, es[:, 2]


def _umeyama(A, B):
    """similarity (allowing reflection) with s*R@A_i + t ~= B_i"""
    ca, cb = A.mean(0), B.mean(0)
    X, Y = A - ca, B - cb
    U_, S_, Vt = np.linalg.svd(Y.T @ X)
    R = U_ @ Vt
    s = S_.sum() / max((X ** 2).sum(), 1e-30)
    return s, R, cb - s * R @ ca


def register(srcV, srcT, dstV, dstT, iters=400, seed=0):
    """Similarity (+reflection) mapping source mesh onto destination mesh, from triangle-shape matches + RANSAC.
    Returns (fn, inlier_fraction, info)."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    Ps, Pd = srcV[srcT], dstV[dstT]
    ss, os_, ls = _sig(Ps)
    sd, od, ld = _sig(Pd)
    good_s = (ss[:, 0] > 0.15) & (ls > np.quantile(ls, 0.3))
    good_d = (sd[:, 0] > 0.15) & (ld > np.quantile(ld, 0.3))
    di = np.nonzero(good_d)[0]
    si = np.nonzero(good_s)[0]
    tree = cKDTree(ss[si])
    pick = rng.choice(di, min(len(di), 3000), replace=False)
    d, j = tree.query(sd[pick])
    pairs = [(si[jj], pp) for dd, jj, pp in zip(d, j, pick) if dd < 2e-3]
    if len(pairs) < 3:
        return None, 0.0, {}
    cs, cd = Ps.mean(1), Pd.mean(1)
    pa = np.array(pairs)
    best = (0, None)
    for _ in range(iters):
        a, b = pairs[rng.integers(len(pairs))]
        A = Ps[a][os_[a]]          # corners ordered by opposite-edge length
        B = Pd[b][od[b]]
        s, R, t = _umeyama(A, B)
        pred = (s * (R @ cs[pa[:, 0]].T)).T + t
        err = np.linalg.norm(pred - cd[pa[:, 1]], axis=1)
        tol = 1e-3 * max(ld.max(), 1e-9) * 0 + 2e-4
        n = int((err < tol).sum())
        if n > best[0]:
            best = (n, (s, R, t))
    s, R, t = best[1]
    # refine on inlier triangle centroids
    pred = (s * (R @ cs[pa[:, 0]].T)).T + t
    inl = np.linalg.norm(pred - cd[pa[:, 1]], axis=1) < 2e-4
    if inl.sum() >= 3:
        A = np.concatenate([Ps[pa[inl, 0]][np.arange(inl.sum())[:, None], os_[pa[inl, 0]]].reshape(-1, 3)])
        B = np.concatenate([Pd[pa[inl, 1]][np.arange(inl.sum())[:, None], od[pa[inl, 1]]].reshape(-1, 3)])
        s, R, t = _umeyama(A, B)
    return (lambda X: (s * (R @ X.T)).T + t), best[0] / len(pairs), dict(scale=float(s), det=float(np.linalg.det(R)))


def components(tri_v, nv):
    """connected components of triangles sharing vertices -> label per triangle"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    T = len(tri_v)
    rows = np.repeat(np.arange(T), 3)
    A = coo_matrix((np.ones(T * 3), (rows, tri_v.ravel())), shape=(T, nv)).tocsr()
    G = A @ A.T
    return connected_components(G, directed=False)[1]


def restore_part(dst_cands, tri_v, srcs, min_comp=4, with_tag=False):
    """dst_cands: list of candidate position arrays for the part (e.g. basis and shape-keyed).
    srcs: list of dicts V, uv, T (raw). Global registration per source/candidate, then per-island registration
    for what is left. Returns tri_uv, ok, report."""
    tri_uv = np.zeros((len(tri_v), 3, 2), np.float32)
    ok = np.zeros(len(tri_v), bool)
    tag = np.full(len(tri_v), -1)
    rep = {"global": 0, "island": 0}
    best = None                                    # (matched count, co, fn, source index): for the nearest fill
    for co in dst_cands:
        for j, s in enumerate(srcs):
            if ok.all():
                break
            fn, frac, info = register(s["V"], s["T"], co, tri_v)
            if fn is None:
                continue
            uv, k, sub = restore(co, tri_v, [dict(V=fn(s["V"]), uv=s["uv"], T=s["T"], S=s.get("S"))])
            if best is None or k.sum() > best[0]:
                best = (int(k.sum()), co, fn, j)
            new = k & ~ok
            tri_uv[new] = uv[new]; ok |= new; rep["global"] += int(new.sum())
            tag[new] = j * TAG + sub[new] % TAG
    if not ok.all():
        lab = components(tri_v, int(tri_v.max()) + 1)
        for c in np.unique(lab[~ok]):
            sel = np.nonzero((lab == c) & ~ok)[0]
            if len(sel) < min_comp:
                continue
            for co in dst_cands:
                done = False
                for j, s in enumerate(srcs):
                    fn, frac, info = register(s["V"], s["T"], co, tri_v[sel], iters=200)
                    if fn is None:
                        continue
                    uv, k, sub = restore(co, tri_v[sel], [dict(V=fn(s["V"]), uv=s["uv"], T=s["T"], S=s.get("S"))])
                    if k.mean() > 0.5:
                        tri_uv[sel[k]] = uv[k]; ok[sel[k]] = True; rep["island"] += int(k.sum()); done = True
                        tag[sel[k]] = j * TAG + sub[k] % TAG
                        break
                if done:
                    break
    rep["unmatched"] = int((~ok).sum())
    if (~ok).any() and best is not None and best[0] > 0.5 * len(tri_v):
        # leftovers (re-meshed by the optimizer): closest point on the registered source, barycentric UV
        from geom import MeshQuery
        _, co, fn, j = best
        s = srcs[j]
        SV = fn(s["V"])
        mq = MeshQuery(SV, s["T"])
        miss = np.nonzero(~ok)[0]
        P = co[tri_v[miss]].reshape(-1, 3)
        Q, t, b, d = mq.closest(P)
        uvq = (s["uv"][s["T"][t]] * b[:, :, None]).sum(1).reshape(-1, 3, 2)
        close = d.reshape(-1, 3).max(1) < 0.005          # only where the source surface is really there
        tt = t.reshape(-1, 3)[:, 0]
        sub = np.asarray(s["S"])[tt] if s.get("S") is not None else np.zeros(len(tt), int)
        mc = miss[close]
        tri_uv[mc] = uvq[close]
        tag[mc] = j * TAG + sub[close]
        ok[mc] = True
        rep["nearest"] = int(close.sum())
        rep["unmatched"] = int((~ok).sum())
    if with_tag:
        return tri_uv, ok, rep, tag
    return tri_uv, ok, rep


def index_map(co, tri_v, V, T, uv, tol=0.05):
    """If the part keeps the original triangle order, map tri i -> source tri i. Corner order is chosen per
    triangle by comparing the edge-length sequence (shape survives posing / shape keys). Returns
    (tri_uv, ok) with ok = per-triangle shape agreement, or None when counts differ."""
    if len(T) != len(tri_v):
        if 0 < len(T) - len(tri_v) <= 64:
            return _index_map_gapped(co, tri_v, V, T, uv, tol)
        return None
    A = co[tri_v]
    B = V[T]
    def edges(P):
        return np.stack([np.linalg.norm(P[:, 1] - P[:, 2], axis=1), np.linalg.norm(P[:, 2] - P[:, 0], axis=1),
                         np.linalg.norm(P[:, 0] - P[:, 1], axis=1)], 1)
    ea, eb = edges(A), edges(B)
    ea = ea / np.maximum(ea.sum(1, keepdims=True), 1e-30)
    eb = eb / np.maximum(eb.sum(1, keepdims=True), 1e-30)
    best_err, best_rot = None, None
    for rot in range(3):
        for flip in (False, True):
            order = [(k + rot) % 3 for k in range(3)]
            if flip:
                order = order[::-1]
            err = np.abs(ea - eb[:, order]).max(1)
            if best_err is None:
                best_err, best_rot = err, np.tile(order, (len(T), 1))
            else:
                better = err < best_err
                best_err = np.where(better, err, best_err)
                best_rot[better] = order
    src_corner = np.take_along_axis(T, best_rot, 1)
    return uv[src_corner], best_err < tol


def _tri_err(P, Q):
    """best corner order of source triangle Q for target triangle P by normalized edge lengths: (err, order)"""
    def e(X):
        v = np.array([np.linalg.norm(X[1] - X[2]), np.linalg.norm(X[2] - X[0]), np.linalg.norm(X[0] - X[1])])
        return v / max(v.sum(), 1e-30)
    ea, eb = e(P), e(Q)
    best = (9.0, None)
    for rot in range(3):
        for flip in (False, True):
            order = [(k + rot) % 3 for k in range(3)]
            if flip:
                order = order[::-1]
            err = np.abs(ea - eb[order]).max()
            if err < best[0]:
                best = (err, order)
    return best


def _index_map_gapped(co, tri_v, V, T, uv, tol):
    """the source has a few extra triangles (the optimizer dropped some): walk both lists in order, skipping
    source triangles that do not match; a short lookahead keeps one bad pair from derailing the walk."""
    n, m = len(tri_v), len(T)
    A, B = co[tri_v], V[T]
    src_corner = np.zeros((n, 3), np.int64)
    ok = np.zeros(n, bool)
    i = j = 0
    while i < n and j < m:
        err, order = _tri_err(A[i], B[j])
        if err < tol:
            src_corner[i] = T[j][order]; ok[i] = True; i += 1; j += 1
            continue
        skip = None
        for d in range(1, min(m - j, 66)):         # source has an extra triangle here?
            e2, _ = _tri_err(A[i], B[j + d])
            if e2 < tol and (i + 1 >= n or j + d + 1 >= m or _tri_err(A[i + 1], B[j + d + 1])[0] < tol):
                skip = d
                break
        if skip is not None:
            j += skip
        else:                                       # no match: leave this target triangle, keep both in step
            i += 1; j += 1
    if not ok.any():
        return None
    return uv[src_corner], ok
