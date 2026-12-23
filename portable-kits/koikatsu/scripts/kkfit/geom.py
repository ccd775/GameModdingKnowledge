"""Small geometry helpers: closest point on a triangle mesh, vertex normals, mesh Laplacian smoothing."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree


def closest_on_tris(P, A, B, C):
    """vectorised closest point on triangles (Ericson). P, A, B, C: (n,3). Returns (Q, bary (n,3))."""
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = P - B
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = P - C
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    n = len(P)
    bary = np.zeros((n, 3))
    done = np.zeros(n, bool)

    def setb(mask, u, v, w):
        m = mask & ~done
        bary[m, 0], bary[m, 1], bary[m, 2] = u[m] if np.ndim(u) else u, v[m] if np.ndim(v) else v, w[m] if np.ndim(w) else w
        done[m] = True

    one, zero = np.ones(n), np.zeros(n)
    setb((d1 <= 0) & (d2 <= 0), one, zero, zero)
    setb((d3 >= 0) & (d4 <= d3), zero, one, zero)
    setb((d6 >= 0) & (d5 <= d6), zero, zero, one)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = d1 / (d1 - d3)
        setb((vc <= 0) & (d1 >= 0) & (d3 <= 0), 1 - v, v, zero)
        w = d2 / (d2 - d6)
        setb((vb <= 0) & (d2 >= 0) & (d6 <= 0), 1 - w, zero, w)
        w2 = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        setb((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), zero, 1 - w2, w2)
        den = 1 / (va + vb + vc)
        v3, w3 = vb * den, vc * den
        setb(np.ones(n, bool), 1 - v3 - w3, v3, w3)
    bary = np.nan_to_num(bary)
    Q = A * bary[:, :1] + B * bary[:, 1:2] + C * bary[:, 2:]
    return Q, bary


class MeshQuery:
    def __init__(self, V, F):
        self.V, self.F = np.asarray(V, np.float64), np.asarray(F)
        self.cen = self.V[self.F].mean(1)
        self.tree = cKDTree(self.cen)
        e = np.linalg.norm(self.V[self.F] - self.cen[:, None], axis=2).max(1)
        self.rmax = float(e.max())

    def closest(self, P, k=24):
        P = np.asarray(P, np.float64)
        k = min(k, len(self.F))
        _, cand = self.tree.query(P, k=k)
        best_d = np.full(len(P), np.inf)
        best_q = np.zeros_like(P)
        best_t = np.zeros(len(P), int)
        best_b = np.zeros((len(P), 3))
        for j in range(k):
            t = cand[:, j]
            T = self.F[t]
            Q, b = closest_on_tris(P, self.V[T[:, 0]], self.V[T[:, 1]], self.V[T[:, 2]])
            d = np.linalg.norm(P - Q, axis=1)
            better = d < best_d
            best_d[better], best_q[better], best_t[better], best_b[better] = d[better], Q[better], t[better], b[better]
        return best_q, best_t, best_b, best_d


def vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)


def adjacency(F, nv):
    i = np.concatenate([F[:, 0], F[:, 1], F[:, 2], F[:, 1], F[:, 2], F[:, 0]])
    j = np.concatenate([F[:, 1], F[:, 2], F[:, 0], F[:, 0], F[:, 1], F[:, 2]])
    A = coo_matrix((np.ones(len(i)), (i, j)), shape=(nv, nv)).tocsr()
    A.data[:] = 1.0
    return A


def smooth_field(D, F, valid, iters=30, keep=0.0):
    """diffuse a per-vertex field over the mesh; valid vertices are pulled toward their measured values
    with strength `keep`, invalid ones are filled from neighbours."""
    A = adjacency(F, len(D))
    deg = np.asarray(A.sum(1)).ravel()
    X = np.where(valid[:, None], D, 0.0)
    W = valid.astype(float)
    for _ in range(iters):
        num = A @ (X * W[:, None]); den = A @ W
        avg = num / np.maximum(den, 1e-12)[:, None]
        has = den > 0
        newX = np.where(has[:, None], avg, X)
        newX[valid] = keep * D[valid] + (1 - keep) * newX[valid]
        X = newX
        W = np.maximum(W, has.astype(float) * 0.999)
    return X
