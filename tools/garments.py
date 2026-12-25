import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
from scipy.spatial import cKDTree
from body import *
from loft import *
import clothsim as cs

def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def body_faces(B, pred):
    F = B.F[(B.F < 13380).all(1)]; return F[pred[F].all(1)]

def torso_grid(B, T, hem, ease=(.024, .026, .022), waist=.0, flare=.25, neck_y=None, neck_drop=.045, neck_r=1.12, rows=150, cols=161, hip_y=None, belly=0., waist_y=None):
    """ease: 어깨, 가슴, 엉덩이 여유(m). waist: 허리 조임 0(일자)~1(몸에 맞음). flare: 밑단 확장."""
    ny = neck_y or B.J['neck'][1] + .012; hip_y = hip_y or B.J['thighL'][1] + .02; sh = B.J['uparmL'][1]
    th = np.linspace(-np.pi, np.pi, cols)
    # 행 간격: 어깨는 촘촘하게
    a = np.linspace(0, 1, 26) ** 1.25; Y = np.concatenate([ny - (ny - sh + .02) * a, np.linspace(sh - .02, hem, rows - 25)[1:]])
    R = np.zeros((rows, cols)); CZ = np.zeros(rows)
    yy = np.repeat(Y[:, None], cols, 1); lift = .034 * sstep(sh - .10, sh + .0, Y)[:, None]; base = T.radius(yy - lift, np.repeat(th[None], rows, 0))
    # 허리/엉덩이 펴기: 외투는 오목한 곳을 메운다
    chest_y = B.J['chest'][1] + .15; k = (Y < chest_y) & (Y > hip_y)
    rc = T.radius(np.full((1, cols), chest_y), th[None])[0]; rh = T.radius(np.full((1, cols), hip_y), th[None])[0]
    t = np.clip((chest_y - Y) / (chest_y - hip_y), 0, 1)[:, None]; straight = rc * (1 - t) + np.maximum(rh, rc * .93) * t
    env = np.where(k[:, None], np.maximum(base, straight), base)
    R = base * waist + env * (1 - waist) if waist > 0 else env
    below = Y <= hip_y; rh2 = R[np.argmax(below)] if below.any() else R[-1]
    f = np.clip((hip_y - Y) / (hip_y - hem), 0, 1); R = np.where(below[:, None], rh2 * (1 + flare * f[:, None] ** .85), R)
    e = np.interp(Y, [hip_y, chest_y, sh, sh + .035, ny], [ease[2], ease[1], ease[0], ease[0] * .8, .004]); R = R + e[:, None]
    R = R + (.017 * np.exp(-((Y - (sh - .01)) / .055) ** 2))[:, None] * np.abs(np.sin(th))[None] ** 4  # 어깨 심지
    if belly: R = R + belly * np.exp(-((Y[:, None] - (hip_y + .14)) / .13) ** 2) * np.clip(np.cos(th), 0, 1)[None] ** 1.5
    # 어깨 끝 살짝 각지게
    R = gaussian_filter(R, (1.2, 0)); CZ = gaussian_filter1d(T.center(Y), 2)
    # 목 둘레: 타원으로 수렴
    nv = B.P[:13380]; sl = nv[(np.abs(nv[:, 1] - (ny + .02)) < .012) & (np.hypot(nv[:, 0], nv[:, 2]) < .12)]; nc = np.array([0, (sl[:, 2].max() + sl[:, 2].min()) / 2]); nr = hull_radius(sl[:, [0, 2]], nc, th) * neck_r + .004
    kn = sstep(sh + .035, ny, Y)[:, None]; k3 = sstep(ny - .02, ny, Y)[:, None]; R = np.maximum(R, nr[None]) * (1 - k3) + nr[None] * k3; CZ = CZ * (1 - kn[:, 0]) + nc[1] * kn[:, 0]
    tilt = neck_drop * sstep(sh - .05, ny, Y)
    P = np.stack([np.sin(th)[None] * R, yy - tilt[:, None] * (np.cos(th)[None] * .5 + .5) , np.cos(th)[None] * R + CZ[:, None]], -1)
    return P, th

def sleeve_grid(B, sd, r=(.056, .060, .057, .047), length=.01, rows=90, cols=65, start_in=.035, sag=0.):
    """어깨->팔꿈치->손목을 따라가는 튜브. r: 어깨, 상완, 팔꿈치 아래, 소매끝 반지름."""
    sg = 1 if sd == 'L' else -1; S, E, H = B.J['uparm' + sd], B.J['forearm' + sd], B.J['hand' + sd]
    H = H + norm(H - E) * length; S0 = S + np.array([-sg * start_in, -.016, -.004]); pts = np.array([S0, S + np.array([sg * .010, -.010, -.002]), S * .55 + E * .45, E, E * .5 + H * .5, H])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); t = np.linspace(0, L[-1], rows); from scipy.interpolate import PchipInterpolator, CubicSpline
    C = gaussian_filter1d(PchipInterpolator(L, pts)(t), 2.5, axis=0, mode='nearest'); D = norm(np.gradient(C, axis=0))
    D0 = norm(np.array([sg * 1., -.28, 0])); k = sstep(L[1] * .8, L[1] + .13, t)[:, None]; D = norm(D0 * (1 - k) + D * k)
    F = np.array([0, 0, 1.]); U = norm(F - D * (D @ F)[:, None]); Vv = np.cross(D, U)  # U 앞, V 옆
    th = np.linspace(-np.pi, np.pi, cols); aw = B.wsum(['uparm' + sd, 'forearm' + sd]) + .6 * B.wsum(['clav' + sd]); fc = body_faces(B, aw > .45); q = B.P[fc]; AV = np.concatenate([(q * (1 - k_) + np.roll(q, 1, 1) * k_).reshape(-1, 3) for k_ in (0, .33, .66)]); BR = np.zeros((rows, cols))
    for i in range(rows):
        d = AV - C[i]; dd = np.abs(d @ D[i]); near = (dd < .016) & (np.linalg.norm(d, axis=1) < .13); S_ = d[near]
        BR[i] = hull_radius(np.stack([S_ @ Vv[i], S_ @ U[i]], 1), np.zeros(2), th) if len(S_) > 8 else (BR[i - 1] if i else .05)
    BR = gaussian_filter(np.clip(BR, .025, .085), (3, 2), mode=('nearest', 'wrap')); s_ = t / L[-1]; ez = np.interp(s_, [0, .12, .3, .55, 1], [.008, .012, .016, .018, .016])[:, None]; mn = np.interp(s_, [0, .16, .5, .62, 1], [r[0], r[0], r[1], r[2] * 1.03, r[3]])[:, None]
    R = np.maximum(BR + ez, mn * .92); R = np.where(s_[:, None] < .16, np.minimum(R, .070), R); R = gaussian_filter(R, (2, 0), mode='nearest') * (.45 + .55 * np.sqrt(np.clip(t / (start_in * 1.3), 0, 1)))[:, None]
    P = C[:, None] + (np.cos(th)[None, :, None] * U[:, None] + np.sin(th)[None, :, None] * Vv[:, None]) * R[..., None]
    return P

def sim_torso(B, P, pin_y, frames=20, **kw):
    pred = B.wsum(['uparmL', 'uparmR', 'forearmL', 'forearmR', 'handL', 'handR']) < .3; F = body_faces(B, pred)
    y = P[..., 1]; pin = sstep(pin_y - .10, pin_y, y); pin = np.maximum(pin, 0)
    Q = cs.simulate(P, True, pin, B.P[:13380], F, frames=frames, **kw)
    # 재단된 상체는 원형을 살리고, 어깨 능선은 부드럽게
    k = (.75 * sstep(pin_y - .34, pin_y - .12, y))[..., None]; Q = Q * (1 - k) + P * k
    S = np.stack([gaussian_filter(Q[:, :-1, i], (2.6, 1.5), mode=('nearest', 'wrap')) for i in range(3)], -1); S = np.concatenate([S, S[:, :1]], 1); S[0] = Q[0]; h = sstep(pin_y - .12, pin_y - .04, y)[..., None]
    return Q * (1 - h) + S * h

def sim_sleeve(B, sd, P, frames=18, **kw):
    pred = B.wsum(['uparm' + sd, 'forearm' + sd, 'hand' + sd]) > .3; F = body_faces(B, pred)
    v = np.linspace(0, 1, len(P)); pin = np.maximum(1 - sstep(.12, .24, v), 1. * sstep(.88, .94, v))[:, None] * np.ones(P.shape[1])
    return cs.simulate(P, True, pin, B.P[:13380], F, frames=frames, **kw)

# ---------- 부품 ----------
def collar(B, T, ring, kind='stand', h=.075, gap=.018, flare=.012, cols=61, thick=.005):
    """ring: 몸통 첫 행(목 둘레, wrap). 앞 중앙(gap)을 띄우고 뒤로 돌아간다. u=0 오른쪽 앞, u=1 왼쪽 앞."""
    n = len(ring) - 1; q = ring[:-1]; th = np.linspace(-np.pi, np.pi, n + 1)[:-1]
    # 앞(0)에서 시작해 뒤를 돌아 앞으로
    t = np.linspace(gap / .12, 2 * np.pi - gap / .12, cols); idx = np.mod((t + np.pi) / (2 * np.pi) * n, n); i0 = np.floor(idx).astype(int); f = (idx - i0)[:, None]
    base = q[i0 % n] * (1 - f) + q[(i0 + 1) % n] * f; c = base.mean(0); out = base - c; out[:, 1] = 0; out = norm(out); front = np.cos(t)  # 1=앞
    fr = sstep(.2, .98, front)[:, None]; up = np.array([0, 1., 0])
    if kind == 'stand':
        H = h * (1 - .18 * fr[:, 0])[:, None]; prof = [(-.004, -.012), (.002, .25), (.006 + flare * .3, .6), (.010 + flare, .97), (.008 + flare, 1.02), (.002 + flare, 1.0), (-.002 + flare * .3, .6), (-.006, .1), (-.008, -.012)]
        rows = [base + out * (o + fr * o * .5) + up * (H * k if k > 0 else k) - np.array([0, 0, 0]) for o, k in prof]
    else:  # 접힌 칼라: 위로 올라갔다가 바깥으로 내려온다
        H = .034; L = h; prof = [(-.004, -.01), (.0, .5 * H), (.004, H * .9), (.009, H * 1.08), (.016, H * .95), (.026 + flare * .5, H - L * .5), (.036 + flare, H - L * 1.0), (.031 + flare, H - L * 1.02), (.020 + flare * .5, H - L * .5)]
        rows = []
        for j, (o, k) in enumerate(prof):
            ext = fr * (.5 * L if j in (6, 7) else (.25 * L if j in (5, 8) else 0)); rows.append(base + out * o + up * k - up * ext * .75 + np.sign(np.sin(t))[:, None] * np.array([1., 0, 0]) * ext * .35 + np.array([0, 0, 1.]) * ext * .35)
    P = np.array(rows); from scipy.interpolate import CubicSpline
    m = np.linspace(0, len(P) - 1, 25); P = np.stack([np.stack([np.interp(m, np.arange(len(P)), P[:, i, k]) for i in range(cols)], 1) for k in range(3)], -1)
    P[1:-1] = gaussian_filter(P, (.8, 0, 0), mode='nearest')[1:-1]
    return P

def ring_band(L, y0, y1, off=.004, cols=97, th_rng=None):
    """몸통 로프트 표면을 따라 도는 띠(벨트)."""
    P = L.P; N = L.normals(); C = P.shape[1]; u = np.linspace(0, 1, cols) if th_rng is None else np.linspace(th_rng[0], th_rng[1], cols); out = []
    ys = [(y0, -.002), (y0, off), ((y0 + y1) / 2, off * 1.15), (y1, off), (y1, -.002)]
    for y, o in ys:
        row = []
        for uu in u:
            c = uu * (C - 1); c0 = int(min(np.floor(c), C - 2)); f = c - c0; col = P[:, c0] * (1 - f) + P[:, c0 + 1] * f; nn = N[:, c0] * (1 - f) + N[:, c0 + 1] * f
            k = np.interp(-y, -col[:, 1], np.arange(len(col))); k0 = int(min(np.floor(k), len(col) - 2)); g = k - k0
            p = col[k0] * (1 - g) + col[k0 + 1] * g; nr = norm(nn[k0] * (1 - g) + nn[k0 + 1] * g); nr = norm(nr * [1, .2, 1]); row.append(p + nr * o)
        out.append(row)
    return np.array(out)

def surf_at(L, u, y):
    """로프트에서 (u, 높이 y) 위치의 점과 법선."""
    P = L.P; N = L.normals(); C = P.shape[1]; c = u * (C - 1); c0 = int(min(np.floor(c), C - 2)); f = c - c0; col = P[:, c0] * (1 - f) + P[:, c0 + 1] * f; nn = N[:, c0] * (1 - f) + N[:, c0 + 1] * f
    k = np.interp(-y, -col[:, 1], np.arange(len(col))); k0 = int(min(np.floor(k), len(col) - 2)); g = k - k0
    return col[k0] * (1 - g) + col[k0 + 1] * g, norm(nn[k0] * (1 - g) + nn[k0 + 1] * g)

def lathe(prof, n=12):
    """prof: [(r, z)] -> (V, F) z축 회전체."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); V = np.array([[r * np.cos(t), r * np.sin(t), z] for r, z in prof for t in a]); F = []
    for i in range(len(prof) - 1):
        for j in range(n): F.append([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j])
    return V, np.array(F)

def frame_from(n, up=(0, 1, 0)):
    n = norm(np.asarray(n, float)); x = np.cross(up, n); x = norm(x) if np.linalg.norm(x) > 1e-6 else np.array([1., 0, 0]); y = np.cross(n, x); return np.stack([x, y, n], 1)

def button(p, n, r=.011, h=.005, seg=10):
    V, F = lathe([(r, -.002), (r, h * .55), (r * .82, h), (r * .7, h * .75), (r * .001, h * .7)], seg); return V @ frame_from(n).T + p, F

def box(c, size, R=None, bev=.0):
    x, y, z = np.array(size) / 2; V = np.array([[sx * x, sy * y, sz * z] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]); F = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    if R is not None: V = V @ np.asarray(R).T
    return V + np.asarray(c, float), F

def tube(pts, r, seg=8, cap=True):
    pts = np.asarray(pts, float); n = len(pts); r = np.broadcast_to(np.asarray(r, float), (n,)); D = norm(np.gradient(pts, axis=0)); ref = np.array([0, 0, 1.]) if abs(D[0][2]) < .9 else np.array([1., 0, 0]); V = []; U = norm(np.cross(D[0], ref))
    for i in range(n):
        U = norm(U - D[i] * (U @ D[i])); W = np.cross(D[i], U); a = np.linspace(0, 2 * np.pi, seg, endpoint=False); V.append(pts[i] + (np.cos(a)[:, None] * U + np.sin(a)[:, None] * W) * r[i])
    V = np.concatenate(V); F = [[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(n - 1) for j in range(seg)]
    if cap:
        for e in (0, n - 1):
            V = np.concatenate([V, [pts[e]]]); k = len(V) - 1
            for j in range(seg):
                a_, b_ = e * seg + j, e * seg + (j + 1) % seg; F.append([k, b_, a_, a_] if e == 0 else [k, a_, b_, b_])
    return V, np.array(F)

def leg_grid(B, sd, y0, y1, ease=.018, rows=60, cols=49, brk=.012, seed=0, cuff=.075):
    """바지통."""
    rng = np.random.default_rng(seed); H, K, A = B.J['thigh' + sd], B.J['shin' + sd], B.J['foot' + sd]; Y = np.linspace(y0, y1, rows); th = np.linspace(-np.pi, np.pi, cols)
    cx = np.interp(-Y, [-H[1], -K[1], -A[1]], [H[0], K[0], A[0]]); cz = np.interp(-Y, [-H[1], -K[1], -A[1]], [H[2] - .005, K[2] - .01, A[2] + .004]); w = B.wsum(['thigh' + sd, 'shin' + sd]) > .6; fc = body_faces(B, w); q = B.P[fc]; V = np.concatenate([q.reshape(-1, 3)] + [(q * (1 - t) + np.roll(q, 1, 1) * t).reshape(-1, 3) for t in (.25, .5, .75)]); R = np.zeros((rows, cols))
    for i, y in enumerate(Y):
        S = V[np.abs(V[:, 1] - np.clip(y, A[1] + .05, H[1] - .07)) < .02][:, [0, 2]]; R[i] = hull_radius(S, np.array([cx[i], cz[i]]), th) + ease
    R = np.maximum(gaussian_filter(R, (2, 1.5), mode=('nearest', 'wrap')), cuff * np.clip(sstep(H[1] - .3, y1, Y), .7, 1)[:, None])
    d = Y - y1; f = brk * (np.exp(-(d / .10) ** 2)) + .004 * np.exp(-((Y - K[1]) / .08) ** 2); ph = rng.uniform(0, 6, 4)
    fold = np.sin(d[:, None] / .017 + 1.3 * np.sin(th[None] + ph[0]) + ph[1]) * (.6 + .4 * np.cos(th[None] + ph[2])); R = R + f[:, None] * fold * .55
    return np.stack([cx[:, None] + np.sin(th)[None] * R, np.repeat(Y[:, None], cols, 1), cz[:, None] + np.cos(th)[None] * R], -1)

def boot_grid(B, sd, y0, rows=40, cols=33, r=(.066, .058, .047), seed=1):
    rng = np.random.default_rng(seed); K, A = B.J['shin' + sd], B.J['foot' + sd]; Y = np.linspace(y0, .045, rows); th = np.linspace(-np.pi, np.pi, cols); cx = np.interp(-Y, [-K[1], -A[1]], [K[0], A[0]]); cz = np.interp(-Y, [-K[1], -A[1], -.045], [K[2] - .012, A[2] - .002, A[2] - .012])
    R = np.interp(-Y, [-y0, -(y0 * .6), -.12, -.045], [r[0], r[1], r[2], .046])[:, None] * np.ones(cols); ph = rng.uniform(0, 6, 3); R += .004 * np.exp(-((Y - .15) / .05) ** 2)[:, None] * np.sin(Y[:, None] / .010 + np.sin(th + ph[0]) * 1.5 + ph[1])
    return np.stack([cx[:, None] + np.sin(th)[None] * R, np.repeat(Y[:, None], cols, 1), cz[:, None] + np.cos(th)[None] * R], -1)

class Head:
    """모자용 머리 둘레 측정."""
    def __init__(s, B):
        P = B.P[:13380]; w = B.wsum(['head']) > .6; w = w[:13380]; s.V = P[w]; s.top = s.V[:, 1].max(); s.eye = (B.J['eyeL'][1] + B.J['eyeR'][1]) / 2; s.th = np.linspace(-np.pi, np.pi, 65)
        ears = np.abs(s.V[:, 0]) > .076; s.noear = s.V[~ears]; s.B = B
    def ring(s, y, pad):
        S = s.noear[np.abs(s.noear[:, 1] - y) < .012][:, [0, 2]]; S = np.concatenate([S, S * [-1, 1]]); c = np.array([0, (S[:, 1].max() + S[:, 1].min()) / 2]); return c, gaussian_filter1d(hull_radius(S, c, s.th), 1.5, mode='wrap') + pad

def hat_grid(H, y, prof, pad=.009, tilt=0., shift=None):
    """prof: [(dy, 반지름 추가, 배율, z이동)] 아래(안쪽)->위 중앙."""
    c, r = H.ring(y, pad); th = H.th; rows = []
    for dy, add, mul, dz in prof:
        rr = (r + add) * mul; rows.append(np.stack([np.sin(th) * rr, np.full(len(th), y + dy), c[1] + dz + np.cos(th) * rr], -1))
    P = np.array(rows); m = np.linspace(0, len(P) - 1, (len(P) - 1) * 3 + 1); P = np.stack([np.stack([np.interp(m, np.arange(len(P)), P[:, i, k]) for i in range(P.shape[1])], 1) for k in range(3)], -1)
    o = np.array([0, y, c[1]]); return (P - o) @ rotx(tilt).T + o

def visor_grid(H, y, pad=.012, out=.045, drop=.018, half=62, rows=9, cols=33, tilt=0., dz=0., thick=.003):
    c, r = H.ring(y, pad); t = np.radians(np.linspace(-half, half, cols)); rr = np.interp(t, H.th, r); prof = [(0, 0)] + [(k, 0) for k in np.linspace(.15, 1, rows - 1)] + [(1, 1), (.5, 1), (0, 1)]; P = []
    w = np.cos(t / np.radians(half) * np.pi / 2) ** .55
    for k, u in prof:
        q = rr + out * k * w; P.append(np.stack([np.sin(t) * q, y - drop * k ** 1.3 * w - .012 * (np.abs(t) / np.radians(half)) ** 2 * 0 - u * thick, c[1] + dz + np.cos(t) * q], -1))
    P = np.array(P); o = np.array([0, y, c[1]]); return (P - o) @ rotx(tilt).T + o
