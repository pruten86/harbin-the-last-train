"""모든 옷은 (행=v, 열=u) 격자 '로프트'로 만든다. LOD와 텍스처 굽기가 같은 매개변수 공간에서 이뤄진다."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
from scipy.spatial import ConvexHull, cKDTree
from body import BI, BONES

def norm(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def grid_normals(P, wrap, flip=False):
    if wrap:
        Q = P[:, :-1]; du = np.roll(Q, -1, 1) - np.roll(Q, 1, 1); du = np.concatenate([du, du[:, :1]], 1)
    else: du = np.gradient(P, axis=1)
    dv = np.gradient(P, axis=0); n = np.cross(dv, du)
    l = np.linalg.norm(n, axis=-1, keepdims=True); bad = l[..., 0] < 1e-10
    n = n / np.maximum(l, 1e-12)
    if bad.any():
        r = np.where(bad.any(1))[0]
        for k in r: n[k] = n[min(k + 1, len(n) - 1)] if k < len(n) / 2 else n[k - 1]
    return -n if flip else n

class Loft:
    """P: (R,C,3). wrap이면 마지막 열 = 첫 열 (UV 이음매). 바깥 법선이 되도록 flip 지정."""
    def __init__(s, name, P, wrap=True, W=None, flip=False, lod=1., double=False):
        s.name = name; s.P = np.asarray(P, float); s.wrap = wrap; s.W = W; s.flip = flip; s.lod = lod; s.double = double
        s.rect = None; s.paint = None
        s.fix_wrap()
    def fix_wrap(s):
        if s.wrap: s.P[:, -1] = s.P[:, 0]
        if s.wrap and s.W is not None: s.W[:, -1] = s.W[:, 0]
    def normals(s): return grid_normals(s.P, s.wrap, s.flip)
    def size(s):
        w = np.linalg.norm(np.diff(s.P, axis=1), axis=-1).sum(1).max(); h = np.linalg.norm(np.diff(s.P, axis=0), axis=-1).sum(0).max(); return w, h
    def sample(s, u, v, arr=None):
        A = s.P if arr is None else arr; R, C = A.shape[:2]; u = np.asarray(u, float); v = np.asarray(v, float)
        co = np.stack([np.clip(v, 0, 1) * (R - 1), np.clip(u, 0, 1) * (C - 1)])
        return np.stack([map_coordinates(A[..., k], co.reshape(2, -1), order=1).reshape(u.shape) for k in range(A.shape[-1])], -1)

def hull_radius(pts, cen, th):
    """2D 점들의 볼록 껍질까지의 반지름 (th: 0=+z, +x방향 증가)."""
    q = pts - cen; h = ConvexHull(q); V = q[h.vertices]; n = len(V)
    d = np.stack([np.sin(th), np.cos(th)], 1); best = np.zeros(len(th))
    for i in range(n):
        a = V[i]; e = V[(i + 1) % n] - a
        den = d[:, 0] * e[1] - d[:, 1] * e[0]
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (a[0] * e[1] - a[1] * e[0]) / den; k = (a[0] * d[:, 1] - a[1] * d[:, 0]) / den
        ok = (np.abs(den) > 1e-12) & (k >= -1e-9) & (k <= 1 + 1e-9) & (t > 0); best = np.where(ok, np.maximum(best, t), best)
    return best

class TorsoField:
    """몸통의 높이별 볼록 단면 r(y,theta)."""
    def __init__(s, B, extra=None, ys=None):
        torso = B.wsum(['hips', 'spine1', 'spine2', 'chest', 'neck', 'clavL', 'clavR', 'thighL', 'thighR', 'uparmL', 'uparmR']) > .98
        armw = B.wsum(['uparmL', 'uparmR']); keep = torso & (armw < .45); keep[13380:] = False
        P = B.P[keep]; self_top = P[:, 1].max(); s.th = np.linspace(-np.pi, np.pi, 145); crotch = B.J['thighL'][1] - .07; s.crotch = crotch
        s.neck_y = B.J['neck'][1]
        s.ys = np.arange(crotch, min(s.neck_y + .09, self_top - .012), .006); rr = []; cc = []
        for y in s.ys:
            S = P[np.abs(P[:, 1] - y) < .013][:, [0, 2]]
            S = np.concatenate([S, S * [-1, 1]]); c = np.array([0, (S[:, 1].max() + S[:, 1].min()) / 2]); cc.append(c); rr.append((S, c))
        cc = np.array(cc); cc[:, 1] = gaussian_filter1d(cc[:, 1], 6); s.cz = cc[:, 1]
        s.r = np.array([hull_radius(S, cc[i], s.th) for i, (S, _) in enumerate(rr)])
        s.r = gaussian_filter(s.r, (1.5, 2.0), mode=('nearest', 'wrap'))
    def radius(s, y, th):
        yi = np.clip((y - s.ys[0]) / (s.ys[1] - s.ys[0]), 0, len(s.ys) - 1); ti = (np.mod(th + np.pi, 2 * np.pi)) / (s.th[1] - s.th[0])
        return map_coordinates(s.r, np.stack([yi.ravel(), ti.ravel()]), order=1, mode='nearest').reshape(y.shape)
    def center(s, y): return np.interp(y, s.ys, s.cz)

def knn_weights(P, src_P, src_W, allowed, k=6, extra=None):
    A = np.zeros(len(BONES)); A[[BI[n] for n in allowed]] = 1
    w = src_W * A; ok = w.sum(1) > .35; t = cKDTree(src_P[ok]); d, i = t.query(P.reshape(-1, 3), k=k)
    ww = 1 / (d + .008) ** 2; W = (w[ok][i] * ww[..., None]).sum(1); W /= W.sum(1, keepdims=True)
    return W.reshape(P.shape[:2] + (-1,))

def smooth_w(W, sr, sc, wrap):
    if wrap:
        Q = gaussian_filter(W[:, :-1], (sr, sc, 0), mode=('nearest', 'wrap', 'nearest')); return np.concatenate([Q, Q[:, :1]], 1)
    return gaussian_filter(W, (sr, sc, 0), mode='nearest')

def skirt_weights(P, W, B, y_top, y_blend, y_mid, cz=0.):
    """y_top 아래로 갈수록 엉덩이->치마 뼈. 각도에 따라 8체인 보간."""
    a = np.mod(np.arctan2(P[..., 0], P[..., 2] - cz), 2 * np.pi) / (np.pi / 4); i0 = np.floor(a).astype(int) % 8; f = a - np.floor(a); i1 = (i0 + 1) % 8
    k = np.clip((y_top - P[..., 1]) / (y_top - y_blend), 0, 1); k = k * k * (3 - 2 * k)
    m = np.clip((y_mid + .07 - P[..., 1]) / .16, 0, 1); m = m * m * (3 - 2 * m)
    S = np.zeros_like(W); R, C = P.shape[:2]; rr, cc = np.meshgrid(np.arange(R), np.arange(C), indexing='ij')
    A0 = BI['sk0a']
    for ii, ff in ((i0, 1 - f), (i1, f)):
        S[rr, cc, A0 + ii * 2] += ff * (1 - m); S[rr, cc, A0 + ii * 2 + 1] += ff * m
    return W * (1 - k[..., None]) + S * k[..., None]
