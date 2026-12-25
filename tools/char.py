"""캐릭터 조립: 로프트(옷) + 고정 부품 + 피부 + 눈 + 털 -> LOD별 메시와 텍스처."""
import json, struct, os, io
from garments import *
import mhdata as mh
from PIL import Image
from scipy.ndimage import zoom, map_coordinates
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets', 'chars')
TEX = f'{mh.ROOT}/textures/'

def fbm(h, w, scales, rng, amps=None):
    o = np.zeros((h, w))
    for i, s in enumerate(scales):
        sy, sx = (s, s) if np.isscalar(s) else s; n = rng.standard_normal((int(h / sy) + 3, int(w / sx) + 3)); z = zoom(n, (h / (n.shape[0] - 2), w / (n.shape[1] - 2)), order=3 if min(sy, sx) > 1.5 else 1)[:h, :w]
        o += z * (amps[i] if amps else 1 / (i + 1))
    return o / max(o.std(), 1e-9)

def line(d, w): return np.exp(-(d / w) ** 2)
def srgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.

class Ctx: pass

class Char:
    def __init__(s, name, macro, face=None, atlas=1024, seed=0, **kw):
        s.name = name; s.B = Body(macro, face); s.T = TorsoField(s.B); s.H = Head(s.B); s.lofts = []; s.solids = []; s.atlas = atlas; s.rng = np.random.default_rng(seed); s.sw = {}; s.hair_parts = []; s.kw = kw; s.swl = []; s.seed = seed
        s.cull_y = None

    # ---- 재질 견본 ----
    def swatch(s, color, rough=.7, metal=0., tint=0.):
        c = tuple(np.round(srgb(color) if isinstance(color, str) else color, 4)); k = (c, rough, metal, tint)
        if k not in s.swl: s.swl.append(k)
        return s.swl.index(k)

    def loft(s, name, P, paint, W=None, wrap=True, lods=((97, 97), (33, 33), (13, 13), (7, 7)), bone=None, allowed=None, dens=1., sm=(6, 6), double=False, wsm=(3, 3), maxlod=3):
        L = Loft(name, P, wrap, double=double); N = L.normals(); c = L.P.mean((0, 1)); 
        if bone:
            W = np.zeros(P.shape[:2] + (len(BONES),)); W[..., BI[bone]] = 1
        elif W is None:
            W = smooth_w(knn_weights(L.P, s.B.P[:13380], s.B.W[:13380], allowed), *wsm, wrap)
        L.W = W; L.paint = paint; L.lods = lods; L.dens = dens; L.sm = sm; L.maxlod = maxlod; s.lofts.append(L); return L

    def solid(s, VF, sw, bone=None, W=None, maxlod=1, flat=False):
        V, F = VF
        if bone is not None: W = np.zeros((len(V), len(BONES))); W[:, BI[bone]] = 1
        elif W is not None and W.ndim == 1: W = np.repeat(W[None], len(V), 0)
        s.solids.append((np.asarray(V, float), np.asarray(F), W, sw, maxlod, flat))

    def loft_w(s, L, u, y):
        C = L.P.shape[1]; c = int(round(u * (C - 1))); r = int(np.argmin(np.abs(L.P[:, c, 1] - y))); return L.W[r, c]

    # ---- 털 ----
    def hair_proxy(s, pid, tex, color, cull_y=None, tilt=0., scale=1.):
        f = mh.fit(pid, s.B.P); V = f['V'].copy()
        if cull_y is not None:  # 모자 속으로 들어가는 머리카락은 두피에 붙인다
            t = cKDTree(s.H.V); d, i = t.query(V); hp = s.B.J['head']; yy = V[:, 1] + np.tan(tilt) * (V[:, 2] - hp[2]); k = sstep(cull_y - .012, cull_y + .004, yy)[:, None]; V = V * (1 - k) + (s.H.V[i] * .97 + np.array([hp[0], hp[1] + .08, hp[2]]) * .03) * k
        s.hair_parts.append(dict(V=V, F=f['faces'], uv=f['uvs'], fuv=f['fuv'], kind='hair', tex=tex, color=color, maxlod=2))
    def brows(s, pid, tex, color):
        f = mh.fit(pid, s.B.P); s.hair_parts.append(dict(V=f['V'], F=f['faces'], uv=f['uvs'], fuv=f['fuv'], kind='brow', tex=tex, color=color, maxlod=1))
    def lashes(s):
        f = mh.fit('eyelashes_eyelashes01', s.B.P); s.hair_parts.append(dict(V=f['V'], F=f['faces'], uv=f['uvs'], fuv=f['fuv'], kind='lash', tex='eyelashes_eyelashes01.png', color=(.08, .06, .05), maxlod=0))

    def face_points(s, mask_fn, n):
        """얼굴 표면에서 mask 확률로 점을 뽑는다."""
        B = s.B; F = B.F[(B.F < 13380).all(1)]; P = B.P; w = B.wsum(['head', 'jaw']) > .5; F = F[w[F].all(1)]; T = np.concatenate([F[:, :3], F[:, [0, 2, 3]]]); a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1)
        t = s.rng.choice(len(T), n * 40, p=a / a.sum()); r = s.rng.random((len(t), 2)); r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r); b = np.stack([1 - r.sum(1), r[:, 0], r[:, 1]], 1)
        p = (P[T[t]] * b[..., None]).sum(1); nn = norm((B.nrm[T[t]] * b[..., None]).sum(1)); W = (B.W[T[t]] * b[..., None]).sum(1)
        m = mask_fn(p, nn); ok = s.rng.random(len(p)) < m; ok = np.where(ok)[0][:n]; return p[ok], nn[ok], W[ok]

    def beard(s, mask_fn, n, length, width, dir_fn, color, segs=3, maxlod=1, lift=.35, curl=.0):
        p, nn, W = s.face_points(mask_fn, n); k = len(p)
        if not k: return
        d = norm(dir_fn(p, nn)); L = length(p) * s.rng.uniform(.75, 1.2, k); w = width * s.rng.uniform(.7, 1.3, k); side = norm(np.cross(nn, d) + s.rng.normal(0, .35, (k, 3))); V = []; uv = []; strip = s.rng.integers(0, 8, k)
        for j in range(segs + 1):
            t = j / segs; q = p - nn * .001 + d * (L * t)[:, None] + nn * (L * lift * np.sin(t * 2.0) * .6)[:, None] + np.array([0, -1, 0]) * (L * .35 * t * t)[:, None] + side * (np.sin(t * 5 + strip) * curl * L)[:, None]
            for e, sg in enumerate((-1, 1)): V.append(q + side * (w * sg * (1 - .3 * t))[:, None]); uv.append(np.stack([(strip + .04 + .92 * e) / 8, np.full(k, 1 - t)], 1))
        V = np.stack(V, 1); uv = np.stack(uv, 1); F = []; m = 2 * (segs + 1)
        for j in range(segs): F.append(np.array([2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2])[None] + np.arange(k)[:, None] * m)
        s.hair_parts.append(dict(V=V.reshape(-1, 3), F=np.concatenate(F), uv=uv.reshape(-1, 2), fuv=np.concatenate(F), kind='strand', W=np.repeat(W, m, 0), N=np.repeat(norm(nn + .3 * d), m, 0), color=color, maxlod=maxlod, card=m))

    # ---- 굽기 ----
    def pack(s):
        A = s.atlas; SW = A // 32; H = A - SW - 2; sz = [L.size() for L in s.lofts]
        def tryd(d):
            it = sorted(range(len(sz)), key=lambda i: -sz[i][1] * s.lofts[i].dens); x = y = rowh = 0; R = {}
            for i in it:
                w = int(np.ceil(sz[i][0] * d * s.lofts[i].dens)); h = int(np.ceil(sz[i][1] * d * s.lofts[i].dens)); w = max(w, 24); h = max(h, 24)
                if w > A - 2: return None
                if x + w + 2 > A: x = 0; y += rowh + 3; rowh = 0
                if y + h > H: return None
                R[i] = (x + 1, y + 1, w, h); x += w + 3; rowh = max(rowh, h)
            return R
        lo, hi = 50, 4000
        for _ in range(24):
            m = (lo + hi) / 2
            if tryd(m): lo = m
            else: hi = m
        R = tryd(lo); s.density = lo
        for i, L in enumerate(s.lofts): L.rect = R[i]
        s.SW = SW

    def bake(s):
        s.pack(); A = s.atlas; alb = np.full((A, A, 3), .3); orm = np.zeros((A, A, 3)); orm[..., 1] = .8; nrm = np.zeros((A, A, 3)); nrm[..., 2] = 1
        for i, (c, r, m, t) in enumerate(s.swl):
            x0 = i * s.SW; alb[A - s.SW:, x0:x0 + s.SW] = c; orm[A - s.SW:, x0:x0 + s.SW] = (t, r, m)
        assert len(s.swl) <= 32, len(s.swl)
        for L in s.lofts:
            x, y, w, h = L.rect; ctx = Ctx(); R, C = L.P.shape[:2]; vv, uu = np.meshgrid(np.linspace(0, 1, h), np.linspace(0, 1, w), indexing='ij'); co = np.stack([vv.ravel() * (R - 1), uu.ravel() * (C - 1)])
            smp = lambda Q, o=1: np.stack([map_coordinates(Q[..., k], co, order=o, mode='nearest').reshape(h, w) for k in range(Q.shape[-1])], -1)
            Pt = smp(L.P, 3); seg = np.linalg.norm(np.diff(L.P, axis=1), axis=-1); arc = np.concatenate([np.zeros((R, 1)), np.cumsum(seg, 1)], 1); arc = arc - arc[:, [C // 2]]
            ctx.u = uu; ctx.v = vv; ctx.P = Pt; ctx.Y = Pt[..., 1]; ctx.S = map_coordinates(arc, co, order=1).reshape(h, w); ctx.rng = np.random.default_rng(s.seed + len(L.name)); ctx.h, ctx.w = h, w; ctx.ppm = w / L.size()[0]; ctx.arcmax = arc.max(1); ctx.c = s
            r = dict(alb=np.full((h, w, 3), .3), rough=.85, metal=0., tint=1., height=np.zeros((h, w))); r.update(L.paint(ctx))
            sm = (L.sm[0], L.sm[1]); Q = L.P
            if L.wrap: Ps = np.stack([gaussian_filter(Q[:, :-1, k], sm, mode=('nearest', 'wrap')) for k in range(3)], -1); Ps = np.concatenate([Ps, Ps[:, :1]], 1)
            else: Ps = np.stack([gaussian_filter(Q[..., k], sm, mode='nearest') for k in range(3)], -1)
            Ng = grid_normals(Ps, L.wrap); 
            # 바깥 방향 판정
            cen = Ps.mean(1, keepdims=True); sg = np.sign((Ng * (Ps - cen)).sum(-1).mean()) or 1
            if hasattr(L, 'outward'):  # 얇은 판(칼라, 챙): 단면 중심에서 바깥으로
                sg = np.sign((Ng * (Ps - Ps.mean(0, keepdims=True))).sum(-1).mean()) or 1
            Ng = Ng * sg; L.sg = sg; L.Ns = Ng; Nt = norm(smp(Ng)); Tn = np.gradient(Ps, axis=1); Bn = -np.gradient(Ps, axis=0); Tn = norm(smp(Tn)); Bn = norm(smp(Bn))
            hd = r['height']; Pd = Pt + Nt * hd[..., None]
            if L.wrap: Pw = np.concatenate([Pd[:, -3:-1], Pd, Pd[:, 1:3]], 1); n = grid_normals(Pw, False)[:, 2:-2]
            else: n = grid_normals(Pd, False)
            n = n * np.sign((n * Nt).sum(-1, keepdims=True).mean()); Tn = norm(Tn - Nt * (Tn * Nt).sum(-1, keepdims=True)); Bn = norm(Bn - Nt * (Bn * Nt).sum(-1, keepdims=True))
            nt = np.stack([(n * Tn).sum(-1), (n * Bn).sum(-1), np.maximum((n * Nt).sum(-1), .15)], -1); nt = norm(nt); L.hgrid = hd
            def put(D, S):
                D[y:y + h, x:x + w] = S; D[y - 1, x:x + w] = S[0] if np.ndim(S) else S; D[y:y + h, x - 1] = S[:, 0] if np.ndim(S) else S
                if y + h < A: D[y + h, x:x + w] = S[-1]
                if x + w < A: D[y:y + h, x + w] = S[:, -1]
            put(alb, np.clip(.070 + r['alb'] * .93, 0, 1)); put(nrm, nt); o = np.zeros((h, w, 3)); o[..., 0] = r['tint']; o[..., 1] = r['rough']; o[..., 2] = r['metal']; put(orm, o)
        s.alb, s.nrm, s.orm = alb, nrm, orm

    def lod_mesh(s, L, rows, cols):
        """로프트를 rows x cols로 다시 표본화."""
        R, C = L.P.shape[:2]; rows = min(rows, R); cols = min(cols, C); vv, uu = np.meshgrid(np.linspace(0, 1, rows), np.linspace(0, 1, cols), indexing='ij'); co = np.stack([vv.ravel() * (R - 1), uu.ravel() * (C - 1)])
        smp = lambda Q: np.stack([map_coordinates(Q[..., k], co, order=1, mode='nearest') for k in range(Q.shape[-1])], -1)
        Lp = L.P; sg_ = (max(R / rows * .42 - .3, 0), max(C / cols * .42 - .3, 0))
        if max(sg_) > .2:  # 낮은 LOD는 먼저 흐려서 주름 앨리어싱을 막는다
            Lp = np.stack([gaussian_filter(L.P[:, :-1, k], sg_, mode=('nearest', 'wrap')) for k in range(3)], -1) if L.wrap else np.stack([gaussian_filter(L.P[..., k], sg_, mode='nearest') for k in range(3)], -1); Lp = np.concatenate([Lp, Lp[:, :1]], 1) if L.wrap else Lp; Lp[0] = L.P[0]; Lp[-1] = L.P[-1]
        P = smp(Lp); N = norm(smp(L.Ns)); h = L.hgrid; hh = map_coordinates(h, np.stack([vv.ravel() * (h.shape[0] - 1), uu.ravel() * (h.shape[1] - 1)]), order=1); P = P + N * hh[:, None]; W = smp(L.W); x, y, w, hg = L.rect; A = s.atlas
        uv = np.stack([(x + .5 + uu.ravel() * (w - 1)) / A, 1 - (y + .5 + vv.ravel() * (hg - 1)) / A], 1)
        F = cs.grid_faces(rows, cols, False); q = P[F]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); flip = (fn * N[F].mean(1)).sum(-1).sum() < 0
        if flip: F = F[:, ::-1]
        T = np.concatenate([F[:, :3], F[:, [0, 2, 3]]]); q = P[T]; ar = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); T = T[ar > 1e-9]
        return P, N, uv, W, T

    def skin(s, base_tex, tone=(1, 1, 1), paint=None, eye='brown', size=(1024, 2048), sat=1., teeth=False):
        s.skinp = dict(base=base_tex, tone=tone, paint=paint, eye=eye, size=size, sat=sat, teeth=teeth)

    def build_skin(s):
        B = s.B; k = s.skinp; im = np.asarray(Image.open(TEX + k['base']).convert('RGB')).astype(float) / 255; hc = (1262, 350, 2048, 1770); ha = (730, 1690, 1560, 2030); W, H = 1024, 2048
        A = np.zeros((H, W, 3)); hd = im[hc[1]:hc[3], hc[0]:hc[2]]; A[4:4 + hd.shape[0], 4:4 + hd.shape[1]] = hd; hn = im[ha[1]:ha[3], ha[0]:ha[2]]; y1 = 1440; A[y1:y1 + hn.shape[0], 4:4 + hn.shape[1]] = hn
        mean = im[900:1000, 1500:1700].mean((0, 1)) if False else hd[640:700, 560:640].mean((0, 1)); A[1800:1860, 0:60] = mean; A[1800:1860, 80:140] = (.30, .08, .07); A[1800:1860, 160:220] = (.80, .74, .62)
        ey = Image.open(TEX + f"eyes_{k['eye']}.png").convert('RGB').resize((224, 224), Image.LANCZOS); A[1800:2024, 240:464] = np.asarray(ey) / 255.
        g = hd.mean(-1, keepdims=True); lum = A.mean(-1, keepdims=True); reg = np.ones((H, W, 1)); reg[1800:] = 0; A = A * (1 - reg) + (lum + (A - lum) * k['sat']) * np.array(k['tone']) * reg
        rough = np.full((H, W), .52); rough[1800:2024, 240:464] = .1
        # 얼굴 위치 지도
        fsel = ((B.F < 13380).all(1)) & ((B.wsum(['head', 'jaw', 'neck', 'eyeL', 'eyeR']) > .5)[B.F].all(1) | (B.wsum([a + b for b in 'LR' for a in ('hand', 'idxA', 'idxB', 'finA', 'finB', 'thA', 'thB')]) > .12)[B.F].all(1))
        F = B.F[fsel]; FU = B.FUV[fsel]; uv = B.UV[FU]; px = np.stack([uv[..., 0] * 2048, (1 - uv[..., 1]) * 2048], -1); inh = ((px >= np.array(hc[:2])) & (px <= np.array(hc[2:]))).all((1, 2)); inn = ((px >= np.array(ha[:2])) & (px <= np.array(ha[2:]))).all((1, 2)) & ~inh
        q = np.zeros_like(px); q[inh] = px[inh] - np.array(hc[:2]) + 4; q[inn] = px[inn] - np.array(ha[:2]) + np.array([4, y1]); oth = ~(inh | inn); red = s._texmean(im, px[oth]); isred = (red[:, 0] - red[:, 1] > .28); m = np.array([30., 1830]) + isred[:, None] * np.array([80., 0]); q[oth] = m[:, None] + 0
        pm = np.full((H // 2, W // 2, 3), np.nan); T = np.concatenate([F[inh][:, :3], F[inh][:, [0, 2, 3]]]); QT = np.concatenate([q[inh][:, :3], q[inh][:, [0, 2, 3]]]) / 2; nm = np.zeros_like(pm)
        for t in range(len(T)):
            a, b, c = QT[t]; x0, y0 = np.floor(QT[t].min(0)).astype(int); x1, y1_ = np.ceil(QT[t].max(0)).astype(int); xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, W // 2)), np.arange(max(y0, 0), min(y1_ + 1, H // 2))); den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-9: continue
            l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den; l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den; l2 = 1 - l0 - l1; ok = (l0 >= -.05) & (l1 >= -.05) & (l2 >= -.05); V = B.P[T[t]]; NN = B.nrm[T[t]]
            pm[ys[ok], xs[ok]] = l0[ok][:, None] * V[0] + l1[ok][:, None] * V[1] + l2[ok][:, None] * V[2]; nm[ys[ok], xs[ok]] = l0[ok][:, None] * NN[0] + l1[ok][:, None] * NN[1] + l2[ok][:, None] * NN[2]
        val = ~np.isnan(pm[..., 0]); pm = np.nan_to_num(pm, nan=-9.); up = lambda Z: np.repeat(np.repeat(Z, 2, 0), 2, 1)
        if k['paint']:
            half = A.reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3)); mul, ro = k['paint'](pm, nm, val, half, s); mu = np.stack([zoom(mul[..., i], 2, order=1) for i in range(3)], -1); A = A * mu
            if ro is not None: rough = rough + zoom(ro, 2, order=1)
        s.skin_alb = np.clip(A, 0, 1); s.skin_rough = np.clip(rough, .05, 1)
        # 메시(코너 분리)
        cu = q.reshape(-1, 2); uvn = np.stack([cu[:, 0] / W, 1 - cu[:, 1] / H], 1); vi = F.reshape(-1); key = np.concatenate([vi[:, None], np.round(uvn * 8192).astype(int)], 1); _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1, 4)
        s.sk = dict(V=B.P[vi[idx]], N=B.nrm[vi[idx]], uv=uvn[idx], W=B.W[vi[idx]], F=np.concatenate([inv[:, :3], inv[:, [0, 2, 3]]]))
        # 눈
        E = []
        for pid, ml in (('eyes_high-poly', 0), ('eyes_low-poly', 1)):
            f = mh.fit(pid, B.P); V = f['V']; ea = np.asarray(Image.open(TEX + f"eyes_{k['eye']}.png").convert('RGBA'))[..., 3]; okf = [ea[int(np.clip((1 - np.mean([f['uvs'][j][1] for j in b])) * 1023, 0, 1023)), int(np.clip(np.mean([f['uvs'][j][0] for j in b]) * 1023, 0, 1023))] > 200 for b in f['fuv']]; FA = [x for x, q_ in zip(f['faces'], okf) if q_]; fu = [x for x, q_ in zip(f['fuv'], okf) if q_]; vi = []; uvs = []; tr = []
            for a, b in zip(FA, fu):
                o = len(vi); vi += list(a); uvs += [f['uvs'][j] for j in b]; tr += [[o, o + j, o + j + 1] for j in range(1, len(a) - 1)]
            vi = np.array(vi); uvs = np.array(uvs); VV = V[vi]; Wt = np.zeros((len(VV), len(BONES))); Wt[np.arange(len(VV)), np.where(VV[:, 0] > 0, BI['eyeL'], BI['eyeR'])] = 1; cen = np.where(VV[:, :1] > 0, B.J['eyeL'], B.J['eyeR']); uv = np.stack([(240 + np.clip(uvs[:, 0], 0, 1) * 223 + .5) / W, 1 - (1800 + (1 - np.clip(uvs[:, 1], 0, 1)) * 223 + .5) / H], 1); E.append(dict(V=VV, N=norm(VV - cen), uv=uv, W=Wt, F=np.array(tr)))
        s.eyes = E
        if k['teeth']:
            f = mh.fit('teeth_teeth_base', B.P); vi = []; tr = []
            for a in f['faces']: o = len(vi); vi += list(a); tr += [[o, o + j, o + j + 1] for j in range(1, len(a) - 1)]
            V = f['V'][vi]; W_ = np.zeros((len(V), len(BONES))); mid = f['V'][:, 1].mean(); W_[np.arange(len(V)), np.where(V[:, 1] > mid, BI['head'], BI['jaw'])] = 1; fn = np.cross(V[1::4] - V[0::4], V[2::4] - V[0::4]) if False else None; Vn = norm(V - np.array([0, mid, B.J['jaw'][2]])); s.teeth = dict(V=V, N=Vn, uv=np.tile([[190 / W, 1 - 1830 / H]], (len(V), 1)), W=W_, F=np.array(tr))

    @staticmethod
    def _texmean(im, px):
        c = np.clip(px.mean(1), 0, 2047).astype(int); return im[c[:, 1], c[:, 0]]

    def decimate(s, M, ratio):
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True); V, F = M['V'], M['F']
        # UV 이음매가 벌어지지 않도록 위치 기준으로 합친 뒤 줄인다
        key = np.round(V * 1e5).astype(int); _, i0, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); f = inv[F]; ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f = f[ok]; F2 = F[ok]
        me = bpy.data.meshes.new('m'); me.from_pydata(V[i0].tolist(), [], f.tolist()); ul = me.uv_layers.new(name='u'); 
        if len(me.polygons) == len(f): ul.data.foreach_set('uv', M['uv'][F2].reshape(-1).astype(np.float32))
        o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles()
        nv = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get('co', nv); nv = nv.reshape(-1, 3); lt = np.empty(len(ev.loop_triangles) * 3, int); ev.loop_triangles.foreach_get('loops', lt); lv = np.empty(len(ev.loops), int); ev.loops.foreach_get('vertex_index', lv); uv = np.empty(len(ev.loops) * 2); ev.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        vi = lv[lt]; u = uv[lt]; key = np.concatenate([vi[:, None], np.round(u * 8192).astype(int)], 1); _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); P = nv[vi[idx]]; dd, j = cKDTree(V).query(P)
        return dict(V=P, N=M['N'][j], uv=u[idx], W=M['W'][j], F=inv.ravel().reshape(-1, 3))

    def build_hair(s):
        A = np.zeros((1024, 1024, 4)); hp = [p for p in s.hair_parts if p['kind'] == 'hair']
        def load(tex, sz, color, gain=1.):
            im = Image.open(TEX + tex).convert('RGBA').resize(sz, Image.LANCZOS); a = np.asarray(im).astype(float) / 255; l = a[..., :3].mean(-1); o = a[..., 3] > .3; l = l / max(l[o].mean() if o.any() else 1, 1e-3); return np.concatenate([np.clip(np.array(color) * (np.clip(l, .3, 2.2) ** .8 * gain)[..., None], 0, 1), a[..., 3:]], -1)
        A[..., :3] = np.array(s.hair_parts[0]['color']) if s.hair_parts else .1
        if hp: A[:768, :768] = load(hp[0]['tex'], (768, 768), hp[0]['color'])
        for p in s.hair_parts:
            if p['kind'] == 'brow': A[0:256, 768:1024] = load(p['tex'], (256, 256), p['color'])
            if p['kind'] == 'lash': A[256:512, 768:1024] = load(p['tex'], (256, 256), p['color'])
        rng = np.random.default_rng(5); S = np.zeros((248, 1024))  # 수염 가닥: 8칸
        for c in range(8):
            for _ in range(34):
                x = rng.uniform(14, 114); a = rng.normal(0, 7); b = rng.normal(0, 5); l = rng.uniform(.6, 1.); y = np.arange(248); xx = c * 128 + 64 + (x - 64) * (1 - .45 * y / 248) + a * (y / 248) ** 2 + b * np.sin(y / 60 + c); w = np.where(y / 248 < l, 2.7 * (1 - .75 * (y / 248 / l) ** 2), 0)
                for yi in range(248):
                    if w[yi] > 0: g = np.arange(max(c * 128, int(xx[yi]) - 5), min(c * 128 + 128, int(xx[yi]) + 7)); S[yi, g] = np.maximum(S[yi, g], np.clip(w[yi] - np.abs(g - xx[yi]) + .5, 0, 1) * rng.uniform(.75, 1.))
        st = [p for p in s.hair_parts if p['kind'] == 'strand']; col = np.array(st[0]['color'] if st else (.1, .1, .1)); A[776:1024, :, :3] = col * (.65 + .55 * S[..., None]); A[776:1024, :, 3] = S
        s.hair_tex = A; M = []
        for p in s.hair_parts:
            if p['kind'] == 'strand': uv = p['uv'] * [1, 246 / 1024] + [0, 1 / 1024.]; Q = dict(V=p['V'], N=p['N'], uv=uv, W=p['W'], F=np.concatenate([p['F'][:, :3], p['F'][:, [0, 2, 3]]]), card=p['card'])
            else:
                r = dict(hair=(0, 0, 768), brow=(768, 0, 256), lash=(768, 256, 256))[p['kind']]; vi = []; uvs = []; tr = []
                for a, b in zip(p['F'], p['fuv']): o = len(vi); vi += list(a); uvs += [p['uv'][j] for j in b]; tr += [[o, o + j, o + j + 1] for j in range(1, len(a) - 1)]
                vi = np.array(vi); uvs = np.clip(np.array(uvs), 0, 1); key = np.concatenate([vi[:, None], np.round(uvs * 4096).astype(int)], 1); _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); V = p['V'][vi[idx]]; uv = np.stack([(r[0] + uvs[idx, 0] * (r[2] - 1) + .5) / 1024, 1 - (r[1] + (1 - uvs[idx, 1]) * (r[2] - 1) + .5) / 1024], 1)
                c = s.B.J['head'] + np.array([0, .07, .01]); W_ = np.zeros((len(V), len(BONES))); W_[:, BI['head']] = 1; N = norm(V - c); N = norm(N + np.array([0, 0, .8]) * (p['kind'] != 'hair')); Q = dict(V=V, N=N, uv=uv, W=W_, F=inv.ravel()[np.array(tr)])
            Q['maxlod'] = p['maxlod']; Q['kind'] = p['kind']; M.append(Q)
        s.hairM = M

    def ao(s):
        """헤미스피어 광선으로 접촉 그늘을 굽는다."""
        import mathutils; from mathutils.bvhtree import BVHTree
        VV = []; FF = []; o = 0
        for L in s.lofts:
            P, N, uv, W, T = s.lod_mesh(L, min(40, L.P.shape[0]), min(40, L.P.shape[1])); VV.append(P); FF.append(T + o); o += len(P)
        VV.append(s.sk['V']); FF.append(s.sk['F'] + o); bv = BVHTree.FromPolygons(np.concatenate(VV).tolist(), np.concatenate(FF).tolist()); rng = np.random.default_rng(0); d = norm(rng.standard_normal((26, 3)))
        def calc(P, N, R=.22):
            out = np.ones(len(P))
            for i, (p, n) in enumerate(zip(P, N)):
                q = norm(d + n * 1.05); h = 0; pp = mathutils.Vector((p + n * .007).tolist())
                for r in q:
                    t = bv.ray_cast(pp, mathutils.Vector(r.tolist()), R)[3]
                    if t is not None: h += 1 - t / R * .6
                out[i] = 1 - h / len(q)
            return out
        for L in s.lofts:
            r, c = min(26, L.P.shape[0]), min(30, L.P.shape[1]); P, N, uv, W, T = s.lod_mesh(L, r, c); a = calc(P, N).reshape(r, c); x, y, w, h = L.rect; a = zoom(gaussian_filter(a, .6), (h / r, w / c), order=1); a = a[:h, :w]; s.alb[y:y + h, x:x + w] *= (.22 + .78 * np.clip(a * 1.08, 0, 1))[..., None]
        s.skin_ao = calc(s.sk['V'][::1], s.sk['N'][::1]) if len(s.sk['V']) < 9000 else None

    def export(s, hero=False, skirt=None, meta=None):
        s.build_skin(); s.bake(); s.build_hair(); s.ao(); os.makedirs(OUT, exist_ok=True); sk = s.sk
        lods = []; nl = 4 if hero else 3
        base = 0 if hero else 1
        dec = {0: sk, 1: sk if not hero else sk, 2: s.decimate(sk, .16), 3: s.decimate(sk, .045)}
        for l in range(base, 4):
            G = {}
            def add(g, V, N, uv, W, F): G.setdefault(g, []).append((V, N, uv, W, F))
            for L in s.lofts:
                if l <= L.maxlod: r, c = L.lods[l]; add('cloth', *[x for x in (lambda t: (t[0], t[1], t[2], t[3], t[4]))(s.lod_mesh(L, r, c))])
            for V, F, W, sw, ml, flat in s.solids:
                if (ml == -2 and l < 2) or (ml != -2 and l > ml): continue
                T = np.concatenate([F[:, :3], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F; VV = V[T].reshape(-1, 3); fn = np.cross(VV[1::3] - VV[0::3], VV[2::3] - VV[0::3]); ln = np.linalg.norm(fn, axis=1); ok = ln > 1e-12
                if flat: V2 = VV; N2 = np.repeat(norm(fn), 3, 0); W2 = W[T].reshape(-1, len(BONES)); T2 = np.arange(len(VV)).reshape(-1, 3)[ok]
                else:
                    N2 = np.zeros_like(V); [np.add.at(N2, T[:, k], fn) for k in range(3)]; N2 = norm(N2); V2 = V; W2 = W; T2 = T[ok]
                A = s.atlas; uv = np.tile([[(sw + .5) * s.SW / A, .5 * s.SW / A]], (len(V2), 1)); add('cloth', V2, N2, uv, W2, T2)
            M = dec[l]; ao = 1.
            add('skin', M['V'], M['N'], M['uv'], M['W'], M['F'])
            if l < 3: E = s.eyes[0 if (hero and l < 2) or l == 1 and s.kw.get('heye') else 1]; add('skin', E['V'], E['N'], E['uv'], E['W'], E['F'])
            if s.skinp['teeth'] and l < 2: E = s.teeth; add('skin', E['V'], E['N'], E['uv'], E['W'], E['F'])
            for M in s.hairM:
                if l > M['maxlod']: continue
                F = M['F']; V = M['V']
                if 'card' in M and l >= 2:  # 먼 거리에서는 가닥 수를 줄이고 굵게
                    k = F[:, 0] // M['card'] % 3 == 0; F = F[k]
                add('hair', V, M['N'], M['uv'], M['W'], F)
            lod = {}; 
            for g, ps in G.items():
                o = 0; out = [[], [], [], [], []]
                for V, N, uv, W, F in ps:
                    for a, b in zip(out, (V, N, uv, W, F + o)): a.append(b)
                    o += len(V)
                V, N, uv, W, F = [np.concatenate(a) for a in out]; used = np.unique(F); rm = np.full(len(V), -1); rm[used] = np.arange(len(used)); lod[g] = (V[used], N[used], uv[used], W[used], rm[F])
            lods.append(lod)
        J = s.B.joint_array(); hdr = dict(name=s.name, bones=[n for n, _ in BONES], parents=PAR, joints=np.round(J, 5).tolist(), height=float(s.B.height), hero=hero, lods=[], meta=meta or {}); blob = bytearray()
        def put(a):
            while len(blob) % 4: blob.append(0)
            o = len(blob); blob.extend(a.tobytes()); return o
        for lod in lods:
            e = {}
            for g, (V, N, uv, W, F) in lod.items():
                i, w = top4(W); wq = np.round(w * 255).astype(int); wq[:, 0] += 255 - wq.sum(1); e[g] = dict(n=len(V), t=len(F), pos=put(V.astype(np.float32)), nrm=put(np.concatenate([np.clip(np.round(N * 127), -127, 127), np.zeros((len(N), 1))], 1).astype(np.int8)), uv=put(np.clip(np.round(uv * 65535), 0, 65535).astype(np.uint16)), ji=put(i.astype(np.uint8)), jw=put(wq.astype(np.uint8)), idx=put(F.astype(np.uint32)))
            hdr['lods'].append(e)
        j = json.dumps(hdr).encode(); j += b' ' * (-len(j) % 4)
        open(f'{OUT}/{s.name}.bin', 'wb').write(struct.pack('<4sI', b'HRB1', len(j)) + j + bytes(blob))
        to8 = lambda a: np.clip(a * 255 + .5, 0, 255).astype(np.uint8)
        Image.fromarray(to8(s.alb)).save(f'{OUT}/{s.name}_c.jpg', quality=88); Image.fromarray(to8(s.nrm * .5 + .5)).save(f'{OUT}/{s.name}_n.jpg', quality=90, subsampling=0); Image.fromarray(to8(s.orm)).resize((s.atlas // 2,) * 2, Image.BOX).save(f'{OUT}/{s.name}_o.jpg', quality=88, subsampling=0)
        sz = s.skinp['size']; Image.fromarray(to8(s.skin_alb)).resize(sz, Image.LANCZOS).save(f'{OUT}/{s.name}_s.jpg', quality=88); Image.fromarray(to8(s.skin_rough)).resize((256, 512), Image.BOX).save(f'{OUT}/{s.name}_sr.png')
        hs = 1024 if hero else 512; Image.fromarray(to8(s.hair_tex)).resize((hs, hs), Image.LANCZOS).save(f'{OUT}/{s.name}_h.webp', quality=88)
        print(s.name, 'height', round(s.B.height, 3), 'density', int(s.density), 'px/m; tris', [sum(e[g]['t'] for g in e) for e in hdr['lods']], [{g: e[g]['t'] for g in e} for e in hdr['lods']][:1], len(blob) // 1024, 'KB')
