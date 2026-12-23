"""Body masks: which part of the KK body is covered by a garment, painted in body UV0 space.

KK hides body texels through the body material's _AlphaMask. A top brings its own through the list fields
OverBodyMaskAB/OverBodyMask (texture R = visible in the normal state, G = half state; black hides, white keeps).
Other slots can declare one for the KK_ChaAlphaMask plugin in manifest.xml (PNG, white hides, R/G/B = state 0/1/2).
Masking the skin under tight clothes stops any body shape (uncensor bodies differ at the crotch and feet) from
poking through, instead of pushing the cloth further out."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree


def covered(V, N, X, F, outer=0.03, inner=0.015, chunk=4000):
    """bool per body vertex: the segment V + t*N, t in [-inner, outer], crosses the cloth triangles X[F].
    inner catches skin that already pokes through the cloth."""
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    A, B, C = X[F[:, 0]], X[F[:, 1]], X[F[:, 2]]
    ctr = (A + B + C) / 3.0
    rad = np.maximum.reduce([np.linalg.norm(P - ctr, axis=1) for P in (A, B, C)])
    reach = max(outer, inner) + float(np.quantile(rad, 0.999)) + 1e-4
    tree = cKDTree(ctr)
    hit = np.zeros(len(V), bool)
    for s in range(0, len(V), chunk):
        cand = tree.query_ball_point(V[s:s + chunk], r=reach)
        vi = np.fromiter((i for i, c in enumerate(cand) for _ in c), int)
        if not len(vi):
            continue
        ti = np.fromiter((t for c in cand for t in c), int)
        vi += s
        O, D = V[vi], N[vi]
        a, e1, e2 = A[ti], B[ti] - A[ti], C[ti] - A[ti]
        p = np.cross(D, e2)
        det = (e1 * p).sum(1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        sv = O - a
        u = (sv * p).sum(1) * inv
        q = np.cross(sv, e1)
        v = (D * q).sum(1) * inv
        t = (e2 * q).sum(1) * inv
        good = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= -inner) & (t <= outer)
        hit[np.unique(vi[good])] = True
    return hit


def raster(uv, F, hidden_tri, size=1024, bleed=4):
    """uint8 image, 255 where body texels are hidden. Hidden triangles are painted in UV0 (v up), then the paint
    bleeds `bleed` px into texels no body triangle uses, so bilinear sampling and mips do not leak skin at seams."""
    P = np.c_[uv[:, 0] * size, (1.0 - uv[:, 1]) * size]
    hid = Image.new("L", (size, size), 0)
    occ = Image.new("L", (size, size), 0)
    dh, do = ImageDraw.Draw(hid), ImageDraw.Draw(occ)
    for k, f in enumerate(F):
        poly = [tuple(P[i]) for i in f]
        do.polygon(poly, fill=255)
        if hidden_tri[k]:
            dh.polygon(poly, fill=255)
    h = np.array(hid) > 0
    free = np.array(occ) == 0
    for _ in range(bleed):
        h |= ndimage.binary_dilation(h) & free
    return (h * 255).astype(np.uint8)


def envelope_normals(V, N, F, radius=0.04):
    """area-weighted mean of the body normals within `radius` (~4 cm): the outward direction of the body's envelope,
    so concave or very dense spots (uncensor crotch mesh, arch, between toes) still look out at the covering cloth.
    A metric ball, not mesh rings: ring smoothing barely moves in the dense crotch mesh."""
    Nn = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    ta = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    area = np.zeros(len(V))
    for k in range(3):
        np.add.at(area, F[:, k], ta / 3.0)
    tree = cKDTree(V)
    Ne = np.zeros_like(Nn)
    for i, nb in enumerate(tree.query_ball_point(V, r=radius)):
        Ne[i] = (Nn[nb] * area[nb, None]).sum(0)
    return Ne / np.maximum(np.linalg.norm(Ne, axis=1, keepdims=True), 1e-12)


def body_mask(cap, parts_geo, outer=0.03, inner=0.015, size=1024, below=None):
    """parts_geo: list of (X, F) cloth meshes in the capture's root space. A body vertex is covered when the cloth
    crosses the segment along its own normal or along the envelope normal. below: also cover every body vertex
    under this height (closed shoes: the toe tips of a longer KK foot can stick out past the rays' reach).
    Returns (image, stats)."""
    hit = np.zeros(len(cap.V), bool) if below is None else cap.V[:, 1] < below
    Ne = envelope_normals(cap.V, cap.N, cap.F)
    for X, F in parts_geo:
        hit |= covered(cap.V, cap.N, X, F, outer, inner)
        hit |= covered(cap.V, Ne, X, F, outer, inner)
    tri = hit[cap.F].all(1)
    img = raster(cap.uv0, cap.F, tri, size)
    return img, dict(vertices=int(hit.sum()), triangles=int(tri.sum()), texels=float((img > 0).mean()))


def save_native_top(img, path):
    """OverBodyMask texture: R = normal-state visibility (black hides), G = half state (kept: our tops have no
    half-off renderers), B/A white."""
    vis = 255 - img
    w = np.full_like(img, 255)
    Image.fromarray(np.dstack([vis, w, w, w]), "RGBA").save(path)


def save_alphamask_plugin(img, path):
    """KK_ChaAlphaMask input: white hides; R/G/B = clothes state 0/1/2, all the same here."""
    Image.fromarray(np.dstack([img, img, img]), "RGB").save(path)
