#!/usr/bin/env python3
"""Rebuild TEXCOORD1 (weathering / blood atlas) of visible submeshes from a vanilla unwrap, without collapsed triangles.

The source must be the SAME vanilla garment submesh the new geometry replaces: the runtime blood map of a material group is
only cleared where that garment's own UV1 lies, everything else is uninitialised memory that shows as flickering dark patches.
A closest-point copy per vertex collapses everything beyond the vanilla cloth onto its border and stretches triangles across
atlas seams. Here every triangle is assigned to one unwrap island (distance, facing, staying inside the island, same island as
its neighbours) and uses the affine position -> UV1 map of the closest triangle there; what leaves the island is mirrored at
its border. Corners of one vertex that agree within MERGE are averaged; at a seam the vertex is duplicated at the end of its
vertex buffer. Index counts, palettes and all other attributes stay the same.

--pose <g1m>:<sub>[,<sub>]  the same garment in another model whose bind pose fits the source (lookup positions only)

  uv1_rechart.py <source.g1m> <source submeshes, comma list or 'all'> <in.g1m> <out.g1m> [--pose g1m:a,b] <submesh> [...]
  uv1_rechart.py --coverage <vanilla.g1m> <submeshes> <mod.g1m> <submeshes>   share of the mod's UV1 outside the vanilla area
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g1m_tool as gt  # noqa: E402

MERGE = 0.03          # atlas units, about 6 cm on the body
RES = 1024
PAD = 0.006           # tolerated distance outside an island
OUTSIDE_COST = 200.0  # cm per atlas unit
SMOOTH = 3.0          # cm per neighbour on another island
NORMAL_PENALTY = 4.0  # cm added for a source triangle facing the other way
DT = {'f': '<f4', 'e': '<f2', 'B': 'u1', 'H': '<u2', 'I': '<u4'}


def attr_slot(m, sub, sem, layer):
    """(vertex buffer dict, attribute dict) of a submesh's attribute, or (None, None)."""
    a = m.attributes[sub['vertex_buffer']]
    for x in a['attrs']:
        if x['semantic'] == sem and x['layer'] == layer:
            return m.vertex_buffers[a['buffers'][x['buffer']]], x
    return None, None


def read_attr(m, sub, sem, layer, data=None):
    """Whole vertex buffer column as float (or int) array (count, n)."""
    vb, x = attr_slot(m, sub, sem, layer)
    if vb is None:
        return None
    _, fmt, n = gt.DATA_TYPES[x['type']]
    dt = np.dtype(DT[fmt])
    raw = np.frombuffer(data if data is not None else m.data, np.uint8, vb['count'] * vb['stride'], vb['offset'])
    raw = raw.reshape(vb['count'], vb['stride'])[:, x['offset']:x['offset'] + dt.itemsize * n]
    arr = raw.copy().view(dt).reshape(vb['count'], n)
    return arr.astype(float) if fmt in 'fe' else arr.astype(np.int64)


def closest_on_tris(p, a, b, c):
    """Closest points (and barycentrics) on triangles abc to points p; all (n,3). Ericson, RTCD 5.1.5."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    n = len(p); bary = np.zeros((n, 3))
    den = va + vb + vc
    with np.errstate(divide='ignore', invalid='ignore'):
        v = vb / den; w = vc / den
    bary[:] = np.c_[1 - v - w, v, w]
    # regions, later assignments win (vertex / edge cases override the interior)
    with np.errstate(divide='ignore', invalid='ignore'):
        m = (vc <= 0) & (d1 >= 0) & (d3 <= 0); t = d1 / (d1 - d3); bary[m] = np.c_[1 - t, t, 0 * t][m]
        m = (vb <= 0) & (d2 >= 0) & (d6 <= 0); t = d2 / (d2 - d6); bary[m] = np.c_[1 - t, 0 * t, t][m]
        m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0); t = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        bary[m] = np.c_[0 * t, 1 - t, t][m]
    m = (d1 <= 0) & (d2 <= 0); bary[m] = [1, 0, 0]
    m = (d3 >= 0) & (d4 <= d3); bary[m] = [0, 1, 0]
    m = (d6 >= 0) & (d5 <= d6); bary[m] = [0, 0, 1]
    bary = np.nan_to_num(bary, nan=1 / 3)
    q = bary[:, :1] * a + bary[:, 1:2] * b + bary[:, 2:] * c
    return q, bary


def tri_gradients(SP, SU, ST):
    """Per triangle 2x3 Jacobian d(uv1)/d(position) within the triangle's plane (minimum norm)."""
    e1 = SP[ST[:, 1]] - SP[ST[:, 0]]; e2 = SP[ST[:, 2]] - SP[ST[:, 0]]
    E = np.stack([e1, e2], 2)                                                    # (t,3,2)
    dU = np.stack([SU[ST[:, 1]] - SU[ST[:, 0]], SU[ST[:, 2]] - SU[ST[:, 0]]], 2)  # (t,2,2)
    G = np.linalg.pinv(E)                                                        # (t,2,3)
    return dU @ G

def tris_of(m, s):
    t = np.array(gt.submesh_indices(m, s)[2]).reshape(-1, 3)
    return t


def normals(P, T):
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], a / 2


def source(path, which):
    m = gt.parse(Path(path).read_bytes()); P, U, T, off = [], [], [], 0
    for s in m.submeshes:
        if (which != 'all' and s['id'] not in which) or gt.is_hidden(m, s):
            continue
        p = read_attr(m, s, 'POSITION', 0)[:, :3]; u = read_attr(m, s, 'TEXCOORD', 1)[:, :2]; t = tris_of(m, s)
        _, a = normals(p, t); e1, e2 = u[t[:, 1]] - u[t[:, 0]], u[t[:, 2]] - u[t[:, 0]]
        ua = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
        ok = (a > 1e-4) & (np.sqrt(ua / np.maximum(a, 1e-9)) > 1e-3) & (np.sqrt(ua / np.maximum(a, 1e-9)) < 2e-2)
        P.append(p); U.append(u); T.append(t[ok] + off); off += len(p)
    return np.concatenate(P), np.concatenate(U), np.concatenate(T)


def density(P, U, T):
    _, a = normals(P, T); ok = a > 1e-4; e1, e2 = U[T[:, 1]] - U[T[:, 0]], U[T[:, 2]] - U[T[:, 0]]
    r = np.sqrt(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 / np.maximum(a, 1e-9)); w = a[ok]
    return {'p10_50_90': np.percentile(r[ok], [10, 50, 90]).round(4).tolist(), 'area_share_below_0.001': round(float(w[r[ok] < 1e-3].sum() / w.sum()), 4),
            'area_share_above_0.02': round(float(w[r[ok] > 0.02].sum() / w.sum()), 4)}


def charts(SP, SU, ST):
    """Connected unwrap islands: triangles joined through vertices equal in position and UV1."""
    _, vid = np.unique(np.round(np.c_[SP * 50, SU * 4000]).astype(np.int64), axis=0, return_inverse=True); vid = vid.ravel()
    t = vid[ST]; n = vid.max() + 1
    g = coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(n, n))
    lab = connected_components(g, directed=False)[1][t[:, 0]]
    ids, cnt = np.unique(lab, return_counts=True)
    return [np.flatnonzero(lab == i) for i in ids[cnt >= 300]]


def footprint(SU, tris):
    im = Image.new('1', (RES, RES)); d = ImageDraw.Draw(im)
    for t in SU[tris]:
        d.polygon([(float(u) * RES, float(v) * RES) for u, v in t], fill=1, outline=1)
    near = distance_transform_edt(~np.array(im), return_indices=True)
    return near[0] / RES, near[1]


def rechart(P, T, SP, SU, ST):
    J = tri_gradients(SP, SU, ST); sn, _ = normals(SP, ST); n, area = normals(P, T); c = P[T].mean(1)
    isl = charts(SP, SU, ST); L = len(isl); cost = np.full((len(T), L), 1e6); corners = np.zeros((L, len(T), 3, 2)); dist = np.zeros((L, len(T))); foot = []
    for l, rows in enumerate(isl):
        k = min(24, len(rows)); _, cand = cKDTree(SP[ST[rows]].mean(1)).query(c, k=k); cand = rows[cand.reshape(len(T), k)]
        best = np.full(len(T), np.inf); bt = np.zeros(len(T), int); bq = np.zeros_like(c); buv = np.zeros((len(T), 2))
        for j in range(k):
            ti = cand[:, j]; t = ST[ti]; q, bary = closest_on_tris(c, SP[t[:, 0]], SP[t[:, 1]], SP[t[:, 2]])
            d = np.linalg.norm(q - c, axis=1); score = d + NORMAL_PENALTY * (1 - (n * sn[ti]).sum(1)) / 2
            b = score < best; best[b] = score[b]; bt[b] = ti[b]; bq[b] = q[b]; dist[l][b] = d[b]; buv[b] = (bary[:, :, None] * SU[t]).sum(1)[b]
        cu = buv[:, None] + np.einsum('tij,tkj->tki', J[bt], P[T] - bq[:, None]); f = footprint(SU, ST[rows]); foot.append(f)
        px = np.clip((cu * RES).astype(int), 0, RES - 1); over = np.abs(cu - np.clip(cu, 0, 1)).max(2)
        out = (f[0][px[..., 1], px[..., 0]] + over).max(1)                     # how far the triangle leaves the painted island
        corners[l] = cu; cost[:, l] = best + OUTSIDE_COST * out
    # one island per smooth region: iterated conditional modes over edges welded by position
    _, wid = np.unique(np.round(P * 100).astype(np.int64), axis=0, return_inverse=True); W = wid.ravel()[T]
    e = np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), 1); owner = np.tile(np.arange(len(T)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, owner = e[o], owner[o]; same = (e[1:] == e[:-1]).all(1)
    pa, pb = owner[:-1][same], owner[1:][same]; A = coo_matrix((np.ones(2 * len(pa)), (np.r_[pa, pb], np.r_[pb, pa])), shape=(len(T),) * 2).tocsr()
    lab = cost.argmin(1); rng = np.random.default_rng(0)
    for _ in range(60):
        want = (cost - SMOOTH * (A @ np.eye(L)[lab])).argmin(1); ch = (want != lab) & (rng.random(len(T)) < 0.6)
        if not (want != lab).any():
            break
        lab[ch] = want[ch]
    corner = corners[lab, np.arange(len(T))]; bd = dist[lab, np.arange(len(T))]
    for l in range(L):                                                          # what still leaves the island takes its border
        r = np.flatnonzero(lab == l); cu = corner[r]; px = np.clip((cu * RES).astype(int), 0, RES - 1); d, ix = foot[l]
        off = (d[px[..., 1], px[..., 0]] > PAD) | (np.abs(cu - np.clip(cu, 0, 1)).max(2) > 0); q = ix[:, px[..., 1], px[..., 0]]
        edge = (np.stack([q[1], q[0]], -1)[off] + 0.5) / RES; fold = 2 * edge - cu[off]        # mirrored back inside, same density
        fp = np.clip((fold * RES).astype(int), 0, RES - 1); inside = (d[fp[:, 1], fp[:, 0]] <= PAD) & (np.abs(fold - np.clip(fold, 0, 1)).max(1) == 0)
        cu[off] = np.where(inside[:, None], fold, edge); corner[r] = cu
    w = np.sqrt(np.maximum(area, 1e-6))
    # cluster the corners of each vertex
    flat = T.ravel(); order = np.argsort(flat, kind='stable'); cu = corner.reshape(-1, 2); cw = np.repeat(w, 3)
    newT = flat.copy(); uv = np.zeros((len(P), 2)); seen = np.zeros(len(P), bool); extra_src, extra_uv = [], []
    b0 = np.flatnonzero(np.r_[True, np.diff(flat[order]) > 0]); b1 = np.r_[b0[1:], len(order)]
    for a, b in zip(b0, b1):
        rows = order[a:b]; v = flat[rows[0]]; groups = []
        for r in rows:
            for g in groups:
                if np.abs(g[0] / g[1] - cu[r]).max() < MERGE:
                    g[0] = g[0] + cu[r] * cw[r]; g[1] += cw[r]; g[2].append(r); break
            else:
                groups.append([cu[r] * cw[r], cw[r], [r]])
        for gi, g in enumerate(sorted(groups, key=lambda g: -g[1])):
            if gi == 0:
                uv[v] = g[0] / g[1]; seen[v] = True
            else:
                newT[g[2]] = len(P) + len(extra_src); extra_src.append(v); extra_uv.append(g[0] / g[1])
    return newT.reshape(-1, 3), uv, seen, np.array(extra_src, int), np.array(extra_uv).reshape(-1, 2), bd


def posed(P, uv0, ref, sub, rep):
    m = gt.parse(Path(ref).read_bytes()); s = m.submeshes[sub]
    q = read_attr(m, s, 'POSITION', 0)[:, :3]; t = read_attr(m, s, 'TEXCOORD', 0)[:, :2]
    near = cKDTree(t).query_ball_point(uv0, 1.5e-3); out = np.full_like(P, np.nan)
    for i, c in enumerate(near):
        if c:
            out[i] = q[c[int(np.argmin(np.linalg.norm(q[c] - P[i], axis=1)))]]
    miss = np.isnan(out[:, 0]); ok = np.flatnonzero(~miss)
    _, j = cKDTree(P[ok]).query(P[miss]); out[miss] = P[miss] + (out[ok] - P[ok])[j]      # move with the closest match
    d = np.linalg.norm(out - P, axis=1); rep['posed'] = {'unmatched': int(miss.sum()), 'moved_p50_p95_max': np.percentile(d, [50, 95, 100]).round(1).tolist()}
    return out


def main(src, which, inp, out, subs, pose=None):
    which = 'all' if which == 'all' else {int(x) for x in which.split(',')}
    SP, SU, ST = source(src, which); data = Path(inp).read_bytes(); m = gt.parse(data); buf = bytearray(data)
    rep = {'source': Path(src).name, 'source_triangles': len(ST), 'source_density': density(SP, SU, ST), 'submeshes': {}}; grow = {}
    sm = m.section('SUBMESH')
    for si in subs:
        s = m.submeshes[si]; P = read_attr(m, s, 'POSITION', 0)[:, :3]; T = tris_of(m, s); old = read_attr(m, s, 'TEXCOORD', 1)[:, :2]
        extra = {}
        L = posed(P, read_attr(m, s, 'TEXCOORD', 0)[:, :2], pose[0], pose[1][subs.index(si)], extra) if pose else P
        nT, uv, seen, es, eu, dist = rechart(L, T, SP, SU, ST)
        uv[~seen] = old[~seen]; uv, eu = np.clip(uv, 0, 1), np.clip(eu, 0, 1)
        vb, x = attr_slot(m, s, 'TEXCOORD', 1); assert gt.DATA_TYPES[x['type']][1] == 'e' and s['vertex_offset'] == 0
        assert len(m.attributes[s['vertex_buffer']]['buffers']) == 1
        rows = np.frombuffer(data, np.uint8, vb['count'] * vb['stride'], vb['offset']).reshape(vb['count'], vb['stride'])
        allrows = np.concatenate([rows, rows[es]]).copy(); allrows[:, x['offset']:x['offset'] + 4] = np.concatenate([uv, eu]).astype('<f2').view(np.uint8).reshape(-1, 4)
        start, fmt, idx = gt.submesh_indices(m, s); assert len(allrows) < 65536 or fmt == 'I'
        struct.pack_into(f'<{len(idx)}{fmt}', buf, start, *nT.ravel().tolist())
        rec = sm['offset'] + 12 + 56 * si; assert struct.unpack_from('<I', buf, rec + 44)[0] == s['vertex_count']
        struct.pack_into('<I', buf, rec + 44, len(allrows)); grow[vb['offset']] = allrows.tobytes()
        full = np.concatenate([uv, eu]); PP = np.concatenate([P, P[es]])
        rep['submeshes'][si] = {**extra, 'vertices': [len(P), len(PP)], 'dist_p50_p95_max': np.percentile(dist, [50, 95, 100]).round(2).tolist(),
                                'before': density(P, old, T), 'after': density(PP, full, nT), 'uv': [full.min(0).round(3).tolist(), full.max(0).round(3).tolist()]}
    sec = m.section('VERTEX_BUFFERS'); body = bytearray(); p = sec['offset'] + 12
    for vb in m.vertex_buffers:
        hdr = bytearray(data[p:vb['offset']]); assert len(hdr) == 16 and struct.unpack_from('<2I', hdr, 4) == (vb['stride'], vb['count'])
        raw = grow.get(vb['offset'], data[vb['offset']:vb['offset'] + vb['stride'] * vb['count']])
        struct.pack_into('<I', hdr, 8, len(raw) // vb['stride']); body += hdr + raw; p = vb['offset'] + vb['stride'] * vb['count']
    assert p == sec['offset'] + sec['size']
    res = gt.replace_section(bytes(buf), m, 'VERTEX_BUFFERS', bytes(body)); r = gt.parse(res)
    assert r.size == len(res)
    for si in range(len(m.submeshes)):      # geometry seen by every submesh is unchanged
        a, b = m.submeshes[si], r.submeshes[si]
        for sem, lay in (('POSITION', 0), ('BLENDINDICES', 0), ('TEXCOORD', 0)):
            pa, pb = read_attr(m, a, sem, lay), read_attr(r, b, sem, lay)
            assert np.array_equal(pa[gt.submesh_indices(m, a)[2]], pb[gt.submesh_indices(r, b)[2]]), (si, sem)
    Path(out).write_bytes(res); print(json.dumps(rep))


def coverage(vanilla, vsubs, mod, msubs):
    """Rasterise both unwraps; what the mod covers outside the vanilla area reads uninitialised memory in game."""
    im = []
    for path, subs in ((vanilla, vsubs), (mod, msubs)):
        m = gt.parse(Path(path).read_bytes()); img = Image.new('1', (RES, RES)); d = ImageDraw.Draw(img)
        for i in subs:
            u = np.clip(read_attr(m, m.submeshes[i], 'TEXCOORD', 1)[:, :2], 0, 1) * (RES - 1)
            for t in tris_of(m, m.submeshes[i]):
                d.polygon([tuple(map(float, u[k])) for k in t], fill=1, outline=1)
        im.append(np.array(img))
    far = distance_transform_edt(~im[0]); out = im[1] & ~im[0]
    print(json.dumps({'outside_percent': round(100 * float(out.sum() / im[1].sum()), 2), 'outside_max_texels': round(float(far[im[1]].max()), 1),
                      'resolution': RES, 'vanilla_area_used_percent': round(100 * float((im[0] & im[1]).sum() / im[0].sum()), 1)}))


if __name__ == '__main__':
    a = sys.argv[1:]; ref = None
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); raise SystemExit(0)
    if a[0] == '--coverage':
        coverage(a[1], [int(x) for x in a[2].split(',')], a[3], [int(x) for x in a[4].split(',')]); raise SystemExit(0)
    if Path(a[3]).exists():
        raise SystemExit(f'refusing to overwrite {a[3]}')
    if '--pose' in a:
        k = a.index('--pose'); f, _, l = a[k + 1].rpartition(':'); ref = (f, [int(x) for x in l.split(',')]); del a[k:k + 2]
    main(a[0], a[1], a[2], a[3], [int(x) for x in a[4:]], ref)
