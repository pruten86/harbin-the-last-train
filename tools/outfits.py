"""복식 정의: 외투, 군복, 기모노, 모자, 수염과 등장인물 목록."""
import sys
from char import *

TOR = ['hips', 'spine1', 'spine2', 'chest', 'neck', 'clavL', 'clavR', 'thighL', 'thighR']
def SLV(sd): return ['clav' + sd, 'uparm' + sd, 'forearm' + sd]
LODT = ((150, 129), (52, 45), (18, 19), (9, 10)); LODS = ((90, 49), (32, 23), (11, 11), (5, 7)); LODC = ((25, 61), (11, 33), (6, 13), (4, 8)); LODH = ((60, 97), (22, 33), (9, 15), (5, 9)); LODG = ((60, 41), (20, 17), (8, 9), (4, 6)); LODB = ((40, 33), (14, 15), (7, 8), (4, 6)); LODBD = ((5, 97), (5, 41), (3, 17), (2, 9))

def wool(c, col, fine=.07, coarse=.06, weave=.0):
    n = fbm(c.h, c.w, [2, 4], c.rng); m = fbm(c.h, c.w, [40, 90], c.rng); a = np.array(col)[None, None] * (1 + fine * n + coarse * m)[..., None]
    fz = fbm(c.h, c.w, [1.5], c.rng); a = a + np.clip(fz - 2.0, 0, 1)[..., None] * .05
    return a, .00012 * n + .0006 * m
def dirt(c, a, y0, amt=.5, col=(.30, .27, .24)):
    n = fbm(c.h, c.w, [12, 40], c.rng); k = np.clip(sstep(y0 + .16, y0, c.Y + .02 * n) * amt, 0, 1)[..., None]; return a * (1 - k) + np.array(col) * k

def coat_paint(col, hem, kind='single', placket=True, pockets=True, halfbelt=None, vent=True, pip=None, patches=None, vneck=None, lapcol=None, tint=1., belt_y=None, rough=.92, open_front=0.):
    def f(c):
        a, h = wool(c, col); S, Y = c.S, c.Y; rows = np.linspace(0, len(c.arcmax) - 1, c.h); am = np.interp(rows, np.arange(len(c.arcmax)), c.arcmax)[:, None]; bk = am - np.abs(S); hip = c.c.B.J['thighL'][1]; top = c.c.B.J['neck'][1]; tn = np.full(S.shape, tint, float); ro = np.full(S.shape, rough)
        def seam(d, w=.0016, k=.45, dep=.0012):
            nonlocal a, h
            g = line(d, w); a = a * (1 - (k * g)[..., None]); h = h - dep * g
        w = -.05 if kind == 'single' else -.10
        if placket:
            st = 1 / (1 + np.exp(-(S - w) / .0006)); h = h + .0035 * st * (1 - sstep(.03, .13, S)); seam(S - w, .0014, .6, .0004); seam(S - (w + .009), .0009, .22, .0006)
        if vent:
            on = sstep(hip - .02, hip - .04, Y); side = np.sign(S); d = np.where(side > 0, bk, bk + .0); st = 1 / (1 + np.exp(-((bk - .0) * 1 - .001) / .0007)); seam(bk, .0018, .7 * on + .25 * (1 - on), .0012 + .003 * on)
        seam(np.abs(S) - am * .52, .0012, .22, .0009)
        seam(Y - hem - .035, .001, .18, .0006)
        if pockets:
            for sg in (1, -1):
                u = (S * sg - .175); v = Y - (hip + .035) - u * .12; dx = np.abs(u) - .078; dy = np.abs(v) - .029; d = np.maximum(dx, dy); st = 1 / (1 + np.exp(d / .0006)); h = h + .003 * st; seam(d, .0013, .55, .0002); seam(d + .007, .0008, .2, .0006); a = a * (1 - .3 * np.exp(-np.clip(-(v + .029), 0, 1) / .006) * (dx < 0) * (v < -.028))[..., None]
        if halfbelt:
            v = Y - halfbelt; d = np.maximum(np.abs(v) - .024, bk - .15); st = 1 / (1 + np.exp(d / .0006)); h = h + .0045 * st; seam(d, .0013, .55, .0002); seam(d + .006, .0008, .2, .0006)
        if vneck:  # V 자 앞섶: 셔츠와 넥타이, 라펠
            yb, wd = vneck; t = np.clip((Y - yb) / (top - yb), 0, 1.2); lim = wd * t; inn = np.abs(S) - lim; k = 1 / (1 + np.exp(inn / .0008)) * (Y > yb); sh = np.array([.80, .79, .76]) * (1 + .03 * fbm(c.h, c.w, [3], c.rng))[..., None]; tie = np.abs(S) < (.017 + .012 * np.clip((top - .02 - Y) / .2, 0, 1)); tc = np.array(vneck_tie.get(c.c.name, (.06, .06, .08))); sh = np.where(tie[..., None], tc * (1 + .12 * np.sin((S + Y) * 900))[..., None], sh)
            wing = np.abs(np.abs(S) - .022 - (top - Y) * .55); sh = sh * (1 - .35 * line(np.abs(np.abs(S) - (.019 + .012 * np.clip((top - .02 - Y) / .2, 0, 1))), .003))[..., None]
            a = a * (1 - k[..., None]) + sh * k[..., None]; tn = tn * (1 - k); ro = ro * (1 - k) + .75 * k; h = h - .008 * k * 1.; a = a * (1 - .55 * np.exp(-np.abs(np.minimum(inn, 0)) / .012) * k)[..., None]
            lw = wd * .95 * np.sin(np.clip(t, 0, 1) * np.pi * .62) ** .8 + .004; d = np.maximum(inn - lw, -inn); notch = np.abs(Y - (top - .085) - (np.abs(S) - .09) * .3) < .0035; notch &= inn > lw * .5; st = 1 / (1 + np.exp(d / .0007)) * (Y > yb) * (~notch); h = h + .0045 * st; seam(np.where(Y > yb, d, 1), .0014, .6, .0002)
            if lapcol is not None: a = a * (1 - st[..., None]) + np.array(lapcol) * (1 + .1 * fbm(c.h, c.w, [2], c.rng))[..., None] * st[..., None]
        if pip is not None: g = line(S - w, .0028) * (Y > hip - .3); a = a * (1 - g[..., None]) + np.array(pip) * g[..., None]
        a = dirt(c, a, hem, .45); return dict(alb=a, rough=ro, height=h, tint=tn)
    return f
vneck_tie = {}

def sleeve_paint(col, cuff=.0, cuffcol=None, tint=1., rough=.92, buttons=True, pip=None):
    def f(c):
        a, h = wool(c, col); L = c.v * c.P[..., 0].size ** 0; ln = (c.P[0, 0] - c.P[-1, 0]); H = np.linalg.norm(ln); d = (1 - c.v) * H; g = line(d - .012, .001); a = a * (1 - .25 * g[..., None])
        if cuff:
            st = 1 / (1 + np.exp((d - cuff) / .0006)); h = h + .003 * st; g = line(d - cuff, .0015); a = a * (1 - .5 * g[..., None])
            if cuffcol is not None: a = a * (1 - st[..., None]) + np.array(cuffcol) * (1 + .08 * fbm(c.h, c.w, [2], c.rng))[..., None] * st[..., None]
            if pip is not None: g = line(d - cuff, .0022); a = a * (1 - g[..., None]) + np.array(pip) * g[..., None]
        s = np.minimum(np.abs(c.u - .92), 1); a = a * (1 - .22 * line(s, .0035))[..., None]; return dict(alb=a, height=h, rough=rough, tint=tint)
    return f
def flat_paint(col, fine=.06, coarse=.05, rough=.9, metal=0., tint=0., hgain=1.):
    def f(c): a, h = wool(c, col, fine, coarse); return dict(alb=a, rough=rough, metal=metal, tint=tint, height=h * hgain)
    return f
def leather_paint(col, rough=.42, tint=0.):
    def f(c):
        n = fbm(c.h, c.w, [3, 7, 30], c.rng); return dict(alb=np.array(col) * (1 + .12 * n)[..., None], rough=np.clip(rough + .1 * n, .2, .95), tint=tint, height=.0002 * n)
    return f
def fur_paint(col, tint=0.):
    def f(c):
        n = fbm(c.h, c.w, [5, 9], c.rng); m = fbm(c.h, c.w, [2], c.rng); return dict(alb=np.array(col) * np.clip(1 + .35 * n + .2 * m, .2, 3)[..., None], rough=.95, tint=tint, height=.0035 * n + .0008 * m)
    return f
def tweed_paint(col, col2, tint=0.):
    def f(c):
        x = c.S * 1; y = c.Y; n = fbm(c.h, c.w, [1.5, 3], c.rng); hb = np.sign(np.sin((c.u * c.w + np.abs((c.v * c.h / 9) % 2 - 1) * 9) * 1.1)); a = np.array(col) * (1 + .16 * n)[..., None] + (np.array(col2) - np.array(col)) * (.25 * (hb > 0))[..., None]; seam = line(np.abs(np.mod(c.u * 8, 1) - .5) - .5, .012) * sstep(.15, .3, c.v); return dict(alb=a * (1 - .35 * seam)[..., None], rough=.95, height=.0002 * n - .0012 * seam, tint=tint)
    return f

class Outfit(Char):
    def overcoat(s, col, hem, kind='single', coll='stand', collh=.075, colcol=None, flare=.28, waist=.18, belt=None, ease=(.031, .027, .022), sr=(.050, .060, .057, .048), shrink=-.012, neck_gap=.008, colpaint=None, collflare=.012, slen=.012, cuff=0., cuffcol=None, pip=None, belly=0., tint=1., sleeve_shrink=-.035, **pk):
        B, T = s.B, s.T; s.hem = hem; P, th = torso_grid(B, T, hem=hem, flare=flare, waist=waist, ease=ease, belly=belly)
        P = sim_torso(B, P, B.J['uparmL'][1] - .02, shrink=shrink)
        if belt:  # 벨트로 허리를 조인다
            y = P[..., 1]; r = np.hypot(P[..., 0], P[..., 2] - np.interp(y, T.ys, T.cz)); tr = T.radius(np.full((1, P.shape[1]), belt), th[None])[0] + .020; k = np.exp(-((y - belt) / .045) ** 2) * .92; cz = np.interp(y, T.ys, T.cz); nr = r * (1 - k) + np.minimum(r, tr[None]) * k; P = np.stack([P[..., 0] * nr / r, y, cz + (P[..., 2] - cz) * nr / r], -1)
        hip = B.J['thighL'][1]; W = smooth_w(knn_weights(P, B.P[:13380], B.W[:13380], TOR), 4, 4, True); my = (hip + .03 + hem) / 2; B.set_skirt(hip + .03, my, cz=.0); W = skirt_weights(P, W, B, hip + .06, hip - .16, my); s.my = my
        s.torso = s.loft('torso', P, coat_paint(col, hem, kind, pip=pip, belt_y=belt, tint=tint, **pk), W=W, lods=LODT, sm=(7, 7)); s.torso.sg = 1
        for sd in 'LR':
            S = s.conform(P, sim_sleeve(B, sd, sleeve_grid(B, sd, r=sr, length=slen), shrink=sleeve_shrink)); s.loft('sleeve' + sd, S, sleeve_paint(col, cuff, cuffcol, tint=tint, pip=pip), allowed=SLV(sd), lods=LODS, sm=(6, 4), dens=.9)
        if coll:
            C = collar(B, T, P[1], coll, collh, neck_gap, collflare); W = np.zeros(C.shape[:2] + (len(BONES),)); W[..., BI['neck']] = .55; W[..., BI['chest']] = .45; L = s.loft('collar', C, colpaint or flat_paint(colcol or col, tint=tint if colcol is None else 0.), W=W, wrap=False, lods=LODC, sm=(1.2, 3)); L.outward = None
        return P
    def conform(s, P, S):
        """소매산을 어깨 능선 아래로 눌러 이음새를 매끄럽게 한다."""
        C = P.shape[1] - 1; c = P[:, C * 3 // 4] * .5 + P[:, C // 4] * [-.5, .5, .5]; x, y = np.abs(c[:, 0]), c[:, 1]; k = int(np.argmax((np.gradient(y) / np.maximum(np.gradient(x), 1e-5) < -1.0) & (x > .09))) or len(x) - 1; xs, ys = x[:k + 1], y[:k + 1]; m = np.maximum.accumulate(xs); X = np.abs(S[..., 0]); d = np.maximum(X - m[-1], 0); line_ = np.where(X <= m[-1], np.interp(X, m, ys), ys[-1] - d * .72 - d * d * 5.5) - .004
        f = sstep(.34, .16, np.linspace(0, 1, len(S)))[:, None]; over = np.maximum(S[..., 1] - line_, 0); S = S.copy(); S[..., 1] -= over * f; return S
    def u_of(s, S, y):
        L = s.torso; c = L.P.shape[1]; r = int(np.argmin(np.abs(L.P[:, c // 2, 1] - y))); seg = np.linalg.norm(np.diff(L.P[r], axis=0), axis=-1); a = np.concatenate([[0], np.cumsum(seg)]); a -= a[c // 2]; return np.interp(S, a, np.linspace(0, 1, c))
    def buttons(s, pts, sw, r=.0115, h=.005, ml=1):
        for S, y in pts: u = s.u_of(S, y); p, n = surf_at(s.torso, u, y); s.solid(button(p + n * .003, n, r, h), sw, W=s.loft_w(s.torso, u, y), maxlod=ml)
    def belt(s, y, sw_col=(.12, .08, .05), h=.045, buckle=True, th_rng=None):
        P = ring_band(s.torso, y - h / 2, y + h / 2, .005); W = smooth_w(knn_weights(P, s.B.P[:13380], s.B.W[:13380], TOR), 0, 3, True); s.loft('belt', P, leather_paint(sw_col), W=W, lods=LODBD, sm=(1, 6))
        if buckle: p, n = surf_at(s.torso, .5, y); R = frame_from(n); s.solid(box(p + n * .010, (.055, .046, .006), R), s.swatch((.62, .47, .22), .35, 1.), W=s.loft_w(s.torso, .5, y), maxlod=2, flat=True)
    def straps(s, col, w=.046, rough=.8, metal=0., edge=None):
        """견장"""
        for sg in (1, -1):
            u0 = .5 + sg * .25; rows = []; vv = np.linspace(.035, .118, 8); L = s.torso; N = L.normals()
            for v in vv:
                c = L.sample(np.array([u0]), np.array([v]))[0]; n = norm(L.sample(np.array([u0]), np.array([v]), N)[0]); n = n if n[1] > 0 else -n; rows.append([c + np.array([0, 0, dz * w / 2]) + n * (.009 if e else -.004) for dz, e in ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0))])
            P = np.array(rows); W = np.zeros(P.shape[:2] + (len(BONES),)); W[..., BI['clav' + ('L' if sg > 0 else 'R')]] = .6; W[..., BI['chest']] = .4; s.loft('strap' + str(sg), P, (lambda c: dict(alb=np.where((np.minimum(c.u, 1 - c.u) < .28)[..., None], np.array(edge if edge is not None else col), np.array(col)) * (1 + .1 * fbm(c.h, c.w, [2], c.rng))[..., None], rough=rough, metal=metal, tint=0., height=np.zeros((c.h, c.w)))), W=W, wrap=False, lods=((8, 5), (4, 5), (2, 5), (2, 3)), sm=(1, .5)).outward = None
    def trousers(s, col, y1=.055, ease=.018, cuff=.075, brk=.012, tint=0., y0=None):
        for sd in 'LR': s.loft('leg' + sd, leg_grid(s.B, sd, y0 or min(s.hem + .13, s.B.J['thighL'][1] - .06), y1, ease=ease, cuff=cuff, brk=brk, seed=ord(sd)), flat_paint(col, tint=tint), allowed=['thigh' + sd, 'shin' + sd], lods=LODG, sm=(6, 4), dens=.7)
    def shoes(s, pid='shoes_shoes02', col=(.05, .045, .04), rough=.35):
        f = mh.fit(pid, s.B.P); V = f['V']; F = [(q if len(q) == 4 else (q + [q[-1]])) for q in f['faces']]; j = cKDTree(s.B.P[:13380]).query(V)[1]; W = s.B.W[j].copy(); sw = s.swatch(col, rough); s.solid((V, np.array(F)), sw, W=W, maxlod=1)
        # 먼 LOD용 단순 구두
        for sd in 'LR':
            A = s.B.J['foot' + sd]; T_ = s.B.J['toe' + sd]; d = norm((T_ - A) * [1, 0, 1]); P = tube([A + d * -.05 + [0, .02 - A[1] + .02, 0], A + d * .05 + [0, .045 - A[1], 0], A + d * .14 + [0, .035 - A[1], 0], A + d * .20 + [0, .028 - A[1], 0]], [.035, .042, .042, .02], 6)
            W = np.zeros((len(P[0]), len(BONES))); W[:, BI['foot' + sd]] = 1; s.solids.append((P[0], P[1], W, sw, -2, False))
    def boots(s, y0=.40, col=(.035, .032, .03)):
        for sd in 'LR': s.loft('boot' + sd, boot_grid(s.B, sd, y0, seed=ord(sd)), leather_paint(col, .38), allowed=['shin' + sd, 'foot' + sd], lods=LODB, sm=(5, 3), dens=.7)
        s.shoes(col=col, rough=.35)
    # ---- 모자 ----
    def hat(s, name, P, paint, lods=LODH, sm=(1.5, 3)): return s.loft(name, P, paint, bone='head', lods=lods, sm=sm)
    def flatcap(s, col, col2):
        H = s.H; y = H.eye + .052; t = -.10
        g = hat_grid(H, y, [(.012, -.012, 1, 0), (.0, -.002, 1, 0), (.0, .003, 1, 0), (.012, .007, 1.0, 0), (.026, .020, 1.03, .004), (.044, .026, 1.04, .008), (.060, .016, 1.02, .010), (.072, -.008, .92, .012), (.079, -.02, .65, .014), (.082, -.02, .3, .014), (.083, -.095, .01, .014)], pad=.008, tilt=t)
        # 앞으로 눌린 모양과 잔주름
        k = np.clip((g[..., 1] - y) / .08, 0, 1); f = g[..., 2] - H.ring(y, 0)[0][1]; g[..., 1] -= k * np.clip(f, -.03, .2) * .24; g[..., 2] += k * .012; an = np.arctan2(g[..., 0], f); g += (np.sin(an * 7 + 1.3) * .0022 * k * (1 - k) * 4)[..., None] * np.array([1, 1, 1.]); s.hat('cap', g, tweed_paint(col, col2)); s.hat('visor', visor_grid(H, y + .002, pad=.012, out=.050, drop=.024, half=58, tilt=t), tweed_paint(np.array(col) * .8, col2), lods=((12, 33), (12, 17), (12, 9), (4, 5)), sm=(.6, 2)).outward = None; s.haty = (y, t); return y
    def peaked(s, top, band, visor=(.03, .03, .03), pip=None, cockade=True):
        H = s.H; y = H.eye + .048; t = -.12; g = hat_grid(H, y, [(.012, -.012, 1, 0), (.0, -.002, 1, 0), (.0, .003, 1, 0), (.02, .004, 1, 0), (.042, .004, 1, 0), (.046, .007, 1, .002), (.062, .030, 1.04, .006), (.076, .042, 1.06, .008), (.084, .036, 1.03, .008), (.084, .0, .8, .008), (.080, -.02, .4, .008), (.079, -.095, .01, .008)], pad=.008, tilt=t); f = g[..., 2] - .02; k = np.clip((g[..., 1] - y - .045) / .04, 0, 1); g[..., 1] += k * np.clip(f, -.1, .1) * .16
        def p(c):
            a, h = wool(c, top); b = (c.v < .37) ; a = np.where(b[..., None], np.array(band) * (1 + .06 * fbm(c.h, c.w, [2], c.rng))[..., None], a); 
            if pip is not None:
                for e in (.37, .70): g_ = line(c.v - e, .010); a = a * (1 - g_[..., None]) + np.array(pip) * g_[..., None]
            return dict(alb=a, rough=.9, tint=np.where(b, 0., 0.), height=h)
        s.hat('cap', g, p); s.hat('visor', visor_grid(H, y + .001, pad=.011, out=.046, drop=.030, half=60, tilt=t), leather_paint(visor, .22), lods=((12, 33), (12, 17), (12, 9), (4, 5)), sm=(.6, 2)).outward = None
        if cockade: P, _ = g[8, g.shape[1] // 2], 0; s.solid(button(P + np.array([0, 0, .001]), np.array([0, .15, 1.]), .013, .004, 10), s.swatch((.60, .42, .16), .4, .8), 'head', maxlod=1)
        s.haty = (y, t); return y
    def papakha(s, col=(.05, .047, .045), h=.125):
        H = s.H; y = H.eye + .040; t = -.10; g = hat_grid(H, y, [(.012, -.010, 1, 0), (.0, .0, 1, 0), (.0, .014, 1, 0), (.02, .022, 1, 0), (h * .5, .022, 1.0, -.002), (h * .85, .014, .99, -.004), (h, .0, .93, -.004), (h * 1.03, -.02, .6, -.004), (h * .99, -.095, .01, -.004)], pad=.008, tilt=t); r = np.random.default_rng(2); g[3:-4] += (gaussian_filter(r.standard_normal(g[3:-4].shape[:2]), (1, 1.4), mode='wrap') * .0045)[..., None] * norm((g[3:-4] - g.mean((0, 1))) * [1, .2, 1]); g[:, -1] = g[:, 0]; s.hat('papakha', g, fur_paint(col), sm=(2, 3)); s.solid(button(g[12, g.shape[1] // 2] + np.array([0, 0, .002]), np.array([0, .1, 1.]), .014, .004, 10), s.swatch((.60, .42, .16), .4, .8), 'head', maxlod=1); s.haty = (y, t); return y
    def bowler(s, col=(.045, .042, .042), brim=.045):
        H = s.H; y = H.eye + .052; t = -.10; g = hat_grid(H, y, [(.012, -.010, 1, 0), (.0, .0, 1, 0), (.012, .004, 1, 0), (.04, .005, 1, 0), (.075, .001, .985, 0), (.100, -.004, .86, 0), (.115, -.012, .62, 0), (.121, -.03, .35, 0), (.122, -.095, .01, 0)], pad=.007, tilt=t); s._brim(y, t, brim, col, .014); s.hat('bowler', g, s._felt(col)); s.haty = (y, t); return y
    def tophat(s, col=(.022, .022, .025), h=.135, brim=.05):
        H = s.H; y = H.eye + .055; t = -.10; g = hat_grid(H, y, [(.012, -.010, 1, 0), (.0, .0, 1, 0), (.012, .003, 1, 0), (.04, .002, .985, 0), (h * .7, .001, .985, 0), (h, .008, 1.02, 0), (h + .003, .003, 1.0, 0), (h + .003, .0, .5, 0), (h + .003, -.095, .01, 0)], pad=.007, tilt=t); s._brim(y, t, brim, col, .016, rough=.35); s.hat('tophat', g, s._felt(col, .32)); s.haty = (y, t); return y
    def _felt(s, col, rough=.85):
        def p(c):
            a, h = wool(c, col, .05, .04); b = (c.v > .14) & (c.v < .34); a = np.where(b[..., None], np.array(col) * .55, a); return dict(alb=a, rough=np.where(b, .55, rough), tint=0., height=h + .0012 * b)
        return p
    def _brim(s, y, t, w, col, curl, rough=.85):
        H = s.H; c, r = H.ring(y, .007); th = H.th; rows = []; sd = np.abs(np.sin(th)); 
        for k, u in [(-.05, 0), (.3, 0), (.6, .1), (.85, .5), (1., 1.), (1.02, 1.2), (.98, .95), (.8, .2), (.5, -.12), (-.05, -.15)]:
            q = r + w * k; rows.append(np.stack([np.sin(th) * q, y + .002 + curl * u * (.35 + .65 * sd), c[1] + np.cos(th) * q * 1.04], -1))
        P = np.array(rows); o = np.array([0, y, c[1]]); P = (P - o) @ rotx(t).T + o; L = s.hat('brim', P, flat_paint(col, rough=rough), lods=((10, 65), (10, 33), (6, 15), (4, 9)), sm=(.7, 2)); L.outward = None
    # ---- 얼굴 ----
    def lm(s):
        j = mh.joints(s.B.P); return dict(ml=j['oris05____tail'], nb=j['special03____tail'], ch=j['jaw____tail'], mc=j['oris03.L____tail'], low=j['oris01____tail'], eye=s.B.J['eyeL'], jaw=s.B.J['jaw'])
    def moustache(s, color, n=420, L=.018, droop=.35, w=.0022, wide=.030, thick=1.):
        w = w * 1.5
        m = s.lm(); yb = m['ml'][1] + .003; yt = m['nb'][1] - .009
        mask = lambda p, nn: ((np.abs(p[:, 0]) < wide) & (p[:, 1] > yb - np.clip(np.abs(p[:, 0]) - .008, 0, 1) * .35) & (p[:, 1] < yt - np.clip(np.abs(p[:, 0]) - .012, 0, 1) * .45) & (p[:, 2] > m['mc'][2] - .022)).astype(float)
        d = lambda p, nn: np.stack([np.sign(p[:, 0]) * (.25 + np.abs(p[:, 0]) / wide * 1.0), -np.full(len(p), .75 - .25 * np.abs(p[:, 0]) / wide + droop * np.abs(p[:, 0]) / wide), np.full(len(p), .10)], 1)
        s.beard(mask, n, lambda p: L * (1 + .4 * np.abs(p[:, 0]) / wide), w, d, color, lift=.22 * thick)
    def fullbeard(s, color, n=1500, L=.03, w=.003, chin=1.5, side=True, goatee=False, curl=.0):
        w = w * 1.7; m = s.lm(); ya = m['low'][1] - .004; earz = m['jaw'][2]
        def mask(p, nn):
            ax = np.abs(p[:, 0]); mouth = (ax < .026) & (p[:, 1] > ya - .004) & (p[:, 2] > m['mc'][2] - .03); line_y = np.interp(ax, [0, .02, .034, .05, .066, .075], [ya, ya + .002, m['ml'][1] + .004, m['ml'][1] + .012, m['nb'][1] + .012, m['eye'][1] - .004]); low = p[:, 1] > m['ch'][1] - .030 + np.clip(earz + .03 - p[:, 2], 0, 1) * .3; k = (~mouth) & (p[:, 1] < line_y) & low & (p[:, 2] > earz - .004 + np.clip(m['ml'][1] - p[:, 1], 0, .03) * .3)
            if goatee: k &= ax < .034
            return k.astype(float)
        d = lambda p, nn: np.stack([p[:, 0] * 3, -np.ones(len(p)), .25 + 0 * p[:, 0]], 1) + nn * .35
        s.beard(mask, n, lambda p: L * (1 + (chin - 1) * np.exp(-(p[:, 0] / .025) ** 2) * (p[:, 1] < ya + .004)), w, d, color, lift=.3, curl=curl)
    def face_paint(s, stubble=0., must=0., scol=(.32, .30, .30), red=.10, scalp=1., lips=.0, dark=1.):
        m = None
        def f(P, N, val, A, c):
            m = c.lm(); X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(X); M = np.ones(P.shape); fr = val & (Z > m['jaw'][2] - .01); g = lambda x, y, r: np.exp(-((ax - x) ** 2 + (Y - y) ** 2) / r ** 2) * fr
            rd = np.clip(g(0, m['nb'][1], .016) * 1.2 + g(.042, m['nb'][1] + .006, .022) * .8 + g(.075, m['eye'][1] - .012, .03) * .6, 0, 1) * red; M = M * (1 - rd[..., None] * np.array([.0, .75, .65]))
            nz = fbm(*Y.shape, [1.2, 2.5], np.random.default_rng(1)); jaw = fr * sstep(m['nb'][1] - .002, m['ml'][1] - .002, Y) * sstep(m['ch'][1] - .07, m['ch'][1] - .03, Y) * sstep(m['jaw'][2] - .01, m['jaw'][2] + .02, Z); lip = np.exp(-(ax / .024) ** 4) * np.exp(-((Y - (m['ml'][1] + m['low'][1]) / 2) / .010) ** 4) * fr; k = np.clip(jaw * (1 - lip) * (1 + .10 * nz), 0, 1) * stubble; M = M * (1 - k[..., None] * (1 - np.array(scol)))
            mu = fr * np.exp(-(ax / .030) ** 6) * sstep(m['ml'][1] + .001, m['ml'][1] + .005, Y) * sstep(m['nb'][1] - .004, m['nb'][1] - .011, Y) * (1 + .25 * nz); M = M * (1 - np.clip(mu * must, 0, 1)[..., None] * (1 - np.array(scol)))
            up = val & (Y > m['eye'][1] - .06); lum = A.mean(-1); sc = np.clip((.62 - lum) / .25, 0, 1) * up; M = M * (1 - sc[..., None] * (1 - np.array([scalp] * 3)))
            ro = -.10 * g(0, m['nb'][1] + .01, .02) - .06 * lip + .06 * fbm(*Y.shape, [2, 5], np.random.default_rng(2)) + .35 * sc
            return M * dark, ro
        return f
