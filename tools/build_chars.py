import sys, time
from outfits import *
def ahn():
    s = Outfit('ahn', dict(age=33, muscle=.60, weight=.52, H=1.665), {'head/head-oval': .35, 'head/head-rectangular': .25, 'cheek/l-cheek-bones-incr': .45, 'cheek/r-cheek-bones-incr': .45, 'chin/chin-width-incr': .2, 'chin/chin-prominent-incr': .2, 'nose/nose-scale-vert-incr': .15, 'nose/nose-width2-decr': .15, 'eyebrows/eyebrows-trans-down': .25, 'mouth/mouth-scale-horiz-incr': .15, 'neck/neck-scale-horiz-incr': .3, 'forehead/forehead-scale-vert-incr': .2, 'mouth/mouth-lowerlip-volume-decr': .3, 'mouth/mouth-upperlip-volume-decr': .3}, atlas=2048, seed=1, heye=True)
    col = (.265, .258, .268); hem = .50; wy = s.B.J['spine2'][1] + .02
    s.overcoat(col, hem, coll='stand', collh=.088, flare=.30, halfbelt=wy, collflare=.016, slen=.015)
    b = s.swatch((.05, .045, .04), .35); ys = np.linspace(s.B.J['neck'][1] - .055, s.B.J['thighL'][1] - .04, 6); s.buttons([(-.012, y) for y in ys], b, .0125)
    L = s.torso; c = L.P.shape[1]; am = np.linalg.norm(np.diff(L.P[np.argmin(np.abs(L.P[:, 0, 1] - wy))], axis=0), axis=-1).sum() / 2; s.buttons([(sg * (am - .13), wy) for sg in (1, -1)], b, .0125)
    s.trousers((.16, .155, .155)); s.shoes(); y = s.flatcap((.165, .15, .14), (.24, .22, .20))
    s.hair_proxy('hair_short02', 'hair_short02.png', (.045, .04, .04), cull_y=y + .004, tilt=.34); s.brows('eyebrows_eyebrow009', 'eyebrows_eyebrow009.png', (.035, .03, .03)); s.lashes(); s.moustache((.085, .070, .062), 300, .0105, w=.0009, wide=.026, thick=.5)
    s.skin('skin_young_asian_male.jpg', tone=(.90, .875, .85), sat=.80, paint=s.face_paint(stubble=.34, must=.42, scalp=.55, red=.12), eye='darkbrown', teeth=False, size=(1024, 2048)); s.export(hero=True); return s

ASIAN = dict(asian=1., caucasian=0.); EURO = dict(asian=0., caucasian=1.)
GREY = (.42, .385, .325); STEEL = (.50, .50, .50); GREEN = (.10, .20, .12); BLACK = (.145, .142, .150)

def rifle(s):
    """모신나강 M1891 계열 실루엣. prop 뼈 원점 = 개머리판 바닥."""
    w = s.swatch((.23, .13, .07), .45); m = s.swatch((.16, .16, .17), .38, .9); L = 1.30; o = s.B.J['prop']
    st = [(0, .0, .024, .062), (.02, .0, .025, .064), (.18, .004, .021, .050), (.30, .012, .018, .036), (.36, .010, .021, .040), (.50, .004, .022, .044), (.80, .002, .017, .030), (1.10, .002, .014, .024)]; V = []; F = []; n = 8
    for y, dz, a, b in st:
        for t in np.linspace(0, 2 * np.pi, n, endpoint=False): V.append([np.cos(t) * a, y, dz - .012 + np.sin(t) * b * .5 * (1 if np.sin(t) > 0 else 1.25)])
    for i in range(len(st) - 1):
        for j in range(n): F.append([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j])
    V = np.array(V); s.solid((V, np.array(F)[:, ::-1]), w, 'prop', maxlod=3); s.solid(tube([[0, .40, .006], [0, 1.0, .006], [0, L, .006]], [.011, .010, .009], 8), m, 'prop', maxlod=2)
    s.solid(tube([[.014, L - .06, .008], [.014, L + .02, .008], [.010, L + .40, .008]], [.010, .008, .002], 5), m, 'prop', maxlod=3); s.solid(box([.0, .43, -.030], (.020, .10, .040)), m, 'prop', maxlod=1, flat=True); s.solid(tube([[0, .46, .012], [-.045, .455, .006], [-.06, .45, -.002]], [.007, .006, .010], 6), m, 'prop', maxlod=1); s.solid(tube([[0, .34, -.022], [0, .345, -.045], [0, .39, -.045], [0, .40, -.022]], .003, 5), m, 'prop', maxlod=1)

def russ(name, face, skin, seed, top=(.36, .345, .30), hat='peaked', prop='rifle', must=(.20, .13, .08), beard=None, age=28, height=1.75, col=GREY, eye='blue', strap=GREEN):
    s = Outfit(name, dict(age=age, muscle=.62, weight=.55, H=height, **EURO), face, atlas=1024, seed=seed); hem = .36; by = s.B.J['spine2'][1] + .02
    s.overcoat(col, hem, kind='double', coll='fold', collh=.055, flare=.42, belt=by, pockets=True, vent=True, waist=.1, cuff=.11, slen=.015, sleeve_shrink=-.045, pip=None, tint=.85)
    s.belt(by, h=.042); s.straps(strap, edge=(.45, .10, .08) if prop != 'rifle' else strap); br = s.swatch((.55, .42, .20), .35, .9); ys = np.linspace(s.B.J['neck'][1] - .07, by + .07, 4); s.buttons([(sg * .072, y) for y in ys for sg in (1, -1)] + [(sg * .068, by - .10) for sg in (1, -1)], br, .0105)
    lt = s.swatch((.13, .085, .05), .5)
    if prop == 'rifle':
        for sg in (1, -1): u = s.u_of(sg * .13, by - .045); p, n = surf_at(s.torso, u, by - .045); s.solid(box(p + n * .024, (.095, .075, .042), frame_from(n)), lt, W=s.loft_w(s.torso, u, by - .045), maxlod=2, flat=True)
        rifle(s)
    s.boots(.44)
    if hat == 'peaked': y = s.peaked(top, GREEN if prop == 'rifle' else (.45, .10, .08), pip=(.12, .22, .14) if prop == 'rifle' else (.5, .12, .1))
    else: y = s.papakha()
    s.hair_proxy('hair_short02', 'hair_short02.png', must, cull_y=y + .004, tilt=.34); s.brows('eyebrows_eyebrow009', 'eyebrows_eyebrow009.png', tuple(np.array(must) * .7))
    if must: s.moustache(must, 300, .020, w=.0016, wide=.034, droop=.2)
    if beard: s.fullbeard(must, 900, beard, w=.0030, chin=1.4)
    if prop == 'horn':
        g = s.swatch((.75, .58, .25), .22, 1.); s.solid(tube([[0, 0, 0], [0, 0, .06], [0, -.01, .16], [0, -.02, .30], [0, -.02, .36]], [.010, .006, .008, .022, .062], 12, False), g, 'prop', maxlod=3); s.solid(tube([[.03, -.02, .05], [.035, -.085, .06], [.035, -.095, .15], [.03, -.03, .20], [-.0, -.02, .20]], .007, 7), g, 'prop', maxlod=1)
        for i in range(3): s.solid(tube([[.0, .005, .11 + i * .025], [.0, -.10, .11 + i * .025]], .010, 7), g, 'prop', maxlod=1)
    if prop == 'tuba':
        g = s.swatch((.72, .56, .25), .22, 1.); s.solid(tube([[0, 0, 0], [0, -.01, .05], [.05, -.05, .10], [.06, -.30, .13], [.06, -.52, .13], [0, -.60, .13], [-.07, -.52, .13], [-.09, -.20, .13], [-.10, .05, .13], [-.115, .22, .13], [-.12, .30, .13]], [.012, .008, .014, .022, .030, .040, .050, .062, .085, .13, .185], 14, False), g, 'prop', maxlod=3); s.solid(tube([[.02, -.10, .16], [.03, -.35, .18], [-.02, -.42, .18], [-.05, -.30, .18], [-.05, -.12, .17]], .014, 8), g, 'prop', maxlod=1)
    if prop == 'drum':
        g = s.swatch((.70, .55, .25), .3, .9); r = s.swatch((.40, .08, .06), .5); w = s.swatch((.80, .76, .66), .7); T = np.linspace(0, 2 * np.pi, 21)[:-1]; s.solid(tube([[0, -.10, 0], [0, .10, 0]], .185, 20, False), g, 'prop', maxlod=3); [s.solid(tube([[0, y0, 0], [0, y0 + .025, 0]], .194, 20, False), r, 'prop', maxlod=2) for y0 in (-.115, .09)]; s.solid(tube([[0, .098, 0], [0, .104, 0]], [.186, .186], 20), w, 'prop', maxlod=3)
        for sd in 'LR': H = s.B.J['hand' + sd]; s.solid(tube([H + [0, -.06, .02], H + [0, -.09, .30]], [.007, .005], 6), s.swatch((.45, .30, .16), .5), 'hand' + sd, maxlod=1)
    s.skin(skin, tone=(.98, .92, .90), paint=s.face_paint(stubble=.6 if beard else .25, must=.5 if must else .1, scol=tuple(.2 + .5 * np.array(must or (.2, .15, .1)) / max(must or (.2,))), red=.35), eye=eye, size=(512, 1024)); s.export(); return s
def guard(): return russ('guard', {'chin/chin-width-incr': .4, 'nose/nose-scale-vert-incr': .2, 'head/head-square': .4}, 'skin_young_caucasian_male.jpg', 11)
def guard2(): return russ('guard2', {'nose/nose-hump-incr': .4, 'head/head-oval': .4, 'cheek/l-cheek-bones-incr': .4, 'cheek/r-cheek-bones-incr': .4}, 'skin_young_caucasian_male2.jpg', 12, hat='papakha', must=(.16, .10, .06), beard=.018, age=38, eye='brown', height=1.78)
def bandA(): return russ('bandA', {'head/head-round': .3}, 'skin_middleage_caucasian_male.jpg', 13, prop='horn', age=35, must=(.17, .11, .07))
def bandB(): return russ('bandB', {'head/head-square': .4, 'head/head-fat-incr': .3}, 'skin_middleage_caucasian_male.jpg', 14, prop='tuba', age=42, must=(.25, .19, .13), eye='grey')
def bandC(): return russ('bandC', {'head/head-oval': .3}, 'skin_young_caucasian_male.jpg', 15, prop='drum', age=25, must=(.28, .18, .10))

def officer():
    s = Outfit('officer', dict(age=46, muscle=.58, weight=.58, H=1.78, **EURO), {'nose/nose-hump-incr': .3, 'chin/chin-prominent-incr': .3, 'head/head-rectangular': .4}, atlas=1024, seed=21); hem = .34; by = s.B.J['spine2'][1] + .02
    s.overcoat((.47, .475, .48), hem, kind='double', coll='fold', collh=.062, flare=.40, belt=by, waist=.25, cuff=.10, pip=(.45, .10, .08), sleeve_shrink=-.03, tint=.5); s.belt(by, sw_col=(.62, .52, .30), h=.045); s.straps((.72, .58, .28), rough=.35, metal=.7, edge=(.55, .42, .2)); br = s.swatch((.72, .55, .25), .28, 1.); ys = np.linspace(s.B.J['neck'][1] - .07, by + .06, 5); s.buttons([(sg * .078, y) for y in ys for sg in (1, -1)] + [(sg * .072, by - .1) for sg in (1, -1)], br, .0115)
    # 샤시카(칼집)
    k = s.swatch((.05, .045, .04), .35); p, n = surf_at(s.torso, s.u_of(.24, by - .02), by - .02); W = np.zeros(len(BONES)); W[BI['hips']] = 1; q = p + n * .05 + [0, -.13, -.03]; s.solid(tube([q + [0, .02, .02], q + [.004, -.15, -.03], q + [.008, -.32, -.09], q + [.012, -.48, -.16]], [.016, .0155, .014, .011], 8), k, W=W, maxlod=2); s.solid(tube([q + [0, .02, .02], q + [-.005, .10, .06], q + [-.005, .15, .075]], [.013, .012, .018], 7), br, W=W, maxlod=1)
    for i, c_ in enumerate([(.72, .55, .25), (.65, .65, .68), (.72, .55, .25)]): u = s.u_of(.055 + .034 * i + .035, s.B.J['chest'][1] + .10); p, n = surf_at(s.torso, u, s.B.J['chest'][1] + .10); s.solid(button(p + n * .004, n, .013, .004, 8), s.swatch(c_, .3, 1.), W=s.loft_w(s.torso, u, s.B.J['chest'][1] + .10), maxlod=1); s.solid(box(p + n * .003 + [0, .03, 0], (.022, .036, .003), frame_from(n)), s.swatch([(.55, .12, .10), (.15, .2, .45), (.1, .1, .1)][i], .7), W=s.loft_w(s.torso, u, s.B.J['chest'][1] + .10), maxlod=1, flat=True)
    s.boots(.44); y = s.peaked((.44, .445, .45), (.45, .10, .08), pip=(.6, .55, .5)); s.hair_proxy('hair_short02', 'hair_short02.png', (.30, .27, .24), cull_y=y + .004, tilt=.34); s.brows('eyebrows_eyebrow009', 'eyebrows_eyebrow009.png', (.2, .17, .14)); s.moustache((.32, .28, .24), 460, .026, w=.0017, wide=.038, droop=.0)
    s.skin('skin_middleage_caucasian_male.jpg', tone=(.98, .92, .9), paint=s.face_paint(stubble=.12, must=.4, scol=(.5, .45, .4), red=.3), eye='bluegreen', size=(512, 1024)); s.export(); return s

def gent(name, asian, seed, face, col, hat, skin, age, height, must=None, beard=None, bcol=None, weight=.52, vn=True, hem=.40, lap=None, eye='brown', bl=0., tie=(.07, .06, .08), brim=.045, beardw=.0026, stub=.1, hatcol=None, fur=None, gl=False, flare=.26, waist=.25):
    e = ASIAN if asian else EURO; s = Outfit(name, dict(age=age, muscle=.48, weight=weight, H=height, **e), face, atlas=1024, seed=seed); top = s.B.J['neck'][1]; vneck_tie[name] = tie
    s.overcoat(col, hem, coll='fold', collh=.052, colcol=lap or col, colpaint=fur_paint(fur) if fur else None, flare=flare, waist=waist, belly=bl, vneck=(top - .24, .085) if vn else None, lapcol=lap, tint=1., placket=True, vent=True, collflare=.010 if not fur else .03)
    b = s.swatch(np.array(col) * .5 + .02, .35); yb = top - (.27 if vn else .06); s.buttons([(-.012, y) for y in np.linspace(yb, s.B.J['thighL'][1] - .02, 4 if vn else 6)], b, .012); s.trousers((.10, .10, .11), tint=0.); s.shoes('shoes_shoes02')
    if vn:  # 셔츠 깃
        C = collar(s.B, s.T, s.torso.P[1] * [.93, 1, .93] + [0, .008, .004], 'stand', .036, .012, .0); W = np.zeros(C.shape[:2] + (len(BONES),)); W[..., BI['neck']] = 1; s.loft('shirtcol', C, flat_paint((.80, .79, .76), .02, .02, .7), W=W, wrap=False, lods=LODC, sm=(1.2, 3), maxlod=1).outward = None
    y = dict(bowler=lambda: s.bowler(hatcol or (.05, .047, .047), brim), tophat=lambda: s.tophat(hatcol or (.03, .03, .034)), papakha=lambda: s.papakha(hatcol or (.12, .085, .06), .11))[hat](); bc = bcol or (.05, .045, .04)
    s.hair_proxy('hair_short02', 'hair_short02.png', bc, cull_y=y + .004, tilt=.34); s.brows('eyebrows_eyebrow009', 'eyebrows_eyebrow009.png', tuple(np.array(bc) * .8))
    if must: s.moustache(bc, must[0], must[1], w=.0014, wide=.030)
    if beard: s.fullbeard(bc, beard[0], beard[1], w=beardw, chin=beard[2])
    s.skin(skin, tone=(.95, .90, .86) if asian else (.98, .92, .9), paint=s.face_paint(stubble=.72 if beard else stub, must=.6 if must else .05, scol=tuple(np.clip(.25 + .5 * np.array(bc) / max(bc), 0, .9)), red=.12 if asian else .3), eye=eye, size=(512, 1024)); s.export(); return s
def gentA(): return gent('gentA', True, 31, {'head/head-round': .3}, BLACK, 'bowler', 'skin_middleage_asian_male.jpg', 44, 1.62, must=(260, .013), lap=(.055, .053, .056))
def gentB(): return gent('gentB', False, 32, {'nose/nose-hump-incr': .5, 'head/head-rectangular': .4}, (.19, .183, .188), 'tophat', 'skin_old_caucasian_male.jpg', 58, 1.77, must=(300, .018), beard=(900, .022, 1.5), bcol=(.45, .42, .39), eye='grey', bl=.02, lap=(.07, .068, .07))
def gentC(): return gent('gentC', False, 33, {'head/head-square': .4, 'head/head-fat-incr': .4}, (.235, .175, .125), 'papakha', 'skin_middleage_caucasian_male.jpg', 48, 1.75, must=(320, .02), beard=(1200, .030, 1.5), bcol=(.22, .15, .10), vn=False, fur=(.15, .10, .07), hem=.32, weight=.62, bl=.04, flare=.34)
def gentD(): return gent('gentD', True, 34, {'head/head-oval': .5}, (.20, .185, .165), 'bowler', 'skin_young_asian_male.jpg', 30, 1.67, hatcol=(.16, .14, .125), vn=False, hem=.44, brim=.05)
def kokovtsov(): return gent('kokovtsov', False, 35, {'head/head-oval': .3, 'nose/nose-scale-vert-incr': .3, 'chin/chin-prominent-incr': .2, 'forehead/forehead-scale-vert-incr': .4}, (.165, .158, .168), 'tophat', 'skin_middleage_caucasian_male.jpg', 56, 1.75, must=(380, .018), beard=(1300, .020, 1.7), bcol=(.36, .31, .26), eye='grey', lap=(.05, .048, .052), tie=(.12, .11, .12), hem=.42)
def ito():
    s = Outfit('ito', dict(age=70, muscle=.35, weight=.50, H=1.57, asian=1., caucasian=0.), {'head/head-round': .35, 'cheek/l-cheek-bones-incr': .4, 'cheek/r-cheek-bones-incr': .4, 'mouth/mouth-angles-down': .2, 'nose/nose-width2-incr': .3, 'eyes/l-eye-bag-incr': .4, 'eyes/r-eye-bag-incr': .4, 'forehead/forehead-scale-vert-incr': .3}, atlas=1024, seed=41, heye=True); top = s.B.J['neck'][1]; vneck_tie['ito'] = (.10, .10, .13); col = (.150, .146, .154); hem = .42
    s.overcoat(col, hem, coll='fold', collh=.050, colcol=(.05, .048, .052), flare=.24, waist=.35, belly=.012, vneck=(top - .25, .095), lapcol=(.05, .048, .052), tint=0.); b = s.swatch((.05, .05, .05), .3); s.buttons([(-.012, y) for y in np.linspace(top - .28, s.B.J['thighL'][1] + .02, 3)], b, .012); s.trousers((.20, .20, .205)); s.shoes('shoes_shoes02')
    C = collar(s.B, s.T, s.torso.P[1] * [.93, 1, .93] + [0, .008, .004], 'stand', .036, .012, .0); W = np.zeros(C.shape[:2] + (len(BONES),)); W[..., BI['neck']] = 1; s.loft('shirtcol', C, flat_paint((.82, .81, .78), .02, .02, .7), W=W, wrap=False, lods=LODC, sm=(1.2, 3), maxlod=2).outward = None
    y = s.tophat((.028, .028, .031), h=.125); w = (.80, .79, .76); s.hair_proxy('hair_short02', 'hair_short02.png', w, cull_y=y + .004, tilt=.34); s.brows('eyebrows_eyebrow009', 'eyebrows_eyebrow009.png', (.62, .60, .57)); s.lashes(); s.moustache(w, 520, .022, w=.0013, wide=.033, droop=.5); s.fullbeard(w, 1900, .040, w=.0021, chin=1.9)
    s.skin('skin_old_asian_male.jpg', tone=(.95, .93, .91), sat=.82, paint=s.face_paint(stubble=.45, must=.4, scol=(.80, .80, .82), red=.12, scalp=1.1), eye='darkbrown', teeth=False, size=(1024, 2048)); s.export(); return s

def kimono():
    s = Outfit('kimono', dict(gender='female', age=30, muscle=.4, weight=.45, H=1.52, asian=1., caucasian=0.), {'head/head-oval': .3}, atlas=1024, seed=51); B = s.B; col = (.21, .20, .27); hem = .085; top = B.J['neck'][1]; vneck_tie['kimono'] = (.55, .52, .50)
    def pt(c):
        a, h = wool(c, col, .03, .03); S, Y = c.S, c.Y; ob = B.J['spine2'][1] + .03; r = np.random.default_rng(3); pat = np.zeros(S.shape)
        for _ in range(46): x, y = r.uniform(-.6, .6), hem + .55 * r.random() ** 2; q = np.hypot(S - x, Y - y); an = np.arctan2(Y - y, S - x); rr = r.uniform(.014, .026) * (1 + .35 * np.cos(an * 5)); pat = np.maximum(pat, 1 / (1 + np.exp((q - rr) / .0012)))
        a = a * (1 - pat[..., None] * .8) + np.array((.62, .52, .50)) * pat[..., None] * .8; e = .020 - (Y - (ob - .1)) * .32; cross = line(S + .05 - np.clip((top - Y), 0, .4) * .30 * 1., .003) * (Y > ob); a = a * (1 - .55 * cross)[..., None]
        k = 1 / (1 + np.exp((np.abs(Y - ob) - .085) / .0008)); on = fbm(c.h, c.w, [3, 6], c.rng); oc = np.array((.40, .30, .17)) * (1 + .15 * np.sign(np.sin(S * 260) * np.sin(Y * 260)) + .05 * on)[..., None]; a = a * (1 - k[..., None]) + oc * k[..., None]; g = line(Y - ob, .006); a = a * (1 - g[..., None]) + np.array((.55, .18, .15)) * g[..., None]
        vv = np.abs(S) - np.clip(Y - (top - .15), 0, 1) * .42; wv = (vv < .012) & (vv > -.010) & (Y > top - .15); a = np.where(wv[..., None], np.array((.78, .75, .72)), a); f = line(S + .06, .0025) * (Y < ob); a = a * (1 - .5 * f)[..., None]; return dict(alb=a, rough=.68, height=h + .012 * k, tint=np.where((k > .5) | wv, 0, 1.))
    P, th = torso_grid(B, s.T, hem=hem, flare=.02, waist=.0, ease=(.018, .020, .012)); P = sim_torso(B, P, B.J['uparmL'][1] - .02, shrink=-.012, frames=16); hip = B.J['thighL'][1]; s.hem = hem; my = (hip + hem) / 2 + .05; B.set_skirt(hip + .03, my); W = smooth_w(knn_weights(P, B.P[:13380], B.W[:13380], TOR), 4, 4, True); W = skirt_weights(P, W, B, hip + .06, hip - .16, my); s.torso = s.loft('torso', P, pt, W=W, lods=LODT, sm=(7, 7))
    for sd, sg in (('L', 1), ('R', -1)):  # 넓은 소매
        S = sleeve_grid(B, sd, r=(.058, .072, .085, .082), length=-.015); v = np.linspace(0, 1, len(S)); k = sstep(.45, .95, v)[:, None]; c_ = S.mean(1, keepdims=True); low = np.clip((c_[..., 1] - S[..., 1]) / .07, 0, 1.3); S[..., 1] -= k * low * .20; S[..., 0] -= sg * 0; s.loft('sleeve' + sd, S, (lambda c: (lambda a_h: dict(alb=np.where((c.v > .975)[..., None], np.array((.55, .20, .18)), a_h[0]), rough=.68, height=a_h[1], tint=1.))(wool(c, col, .03, .03))), allowed=SLV(sd), lods=LODS, sm=(6, 4), dens=.9)
    C = collar(B, s.T, P[1], 'stand', .022, .03, .02); W = np.zeros(C.shape[:2] + (len(BONES),)); W[..., BI['neck']] = .4; W[..., BI['chest']] = .6; s.loft('collar', C, flat_paint((.78, .75, .72), .02, .02, .7), W=W, wrap=False, lods=LODC, sm=(1.2, 3)).outward = None
    # 오비 매듭(등)
    p, n = surf_at(s.torso, .0, B.J['spine2'][1] + .03); s.solid(box(p + n * .045, (.20, .19, .075), frame_from(n)), s.swatch((.40, .30, .17), .7), W=s.loft_w(s.torso, .0, B.J['spine2'][1] + .03), maxlod=3, flat=True); s.shoes(col=(.60, .57, .52), rough=.8)
    s.hair_proxy('hair_rehmanpolanski_hair_bun_brown', 'hair_rehmanpolanski_hair_bun_brown.png', (.035, .03, .03)); s.brows('eyebrows_eyebrow001', 'eyebrows_eyebrow001.png', (.06, .05, .05)); s.skin('skin_young_asian_female.jpg', tone=(1., .97, .95), paint=s.face_paint(0, 0, red=.08, scalp=.22), eye='darkbrown', size=(512, 1024)); s.export(); return s

def lady():
    s = Outfit('lady', dict(gender='female', age=36, muscle=.42, weight=.5, H=1.64, asian=0., caucasian=1.), {'head/head-oval': .4}, atlas=1024, seed=61); col = (.26, .17, .17); hem = .10
    s.overcoat(col, hem, coll='fold', collh=.07, colpaint=fur_paint((.30, .23, .17)), flare=.62, waist=.75, pockets=False, collflare=.03, sr=(.054, .057, .050, .042), ease=(.024, .020, .016), shrink=-.02); b = s.swatch((.10, .07, .06), .4); s.buttons([(-.012, y) for y in np.linspace(s.B.J['neck'][1] - .07, s.B.J['thighL'][1], 7)], b, .011); s.shoes(col=(.06, .05, .05))
    H = s.H; y = H.eye + .058; t = -.16; g = hat_grid(H, y, [(.012, -.010, 1, 0), (.0, .0, 1, 0), (.02, .006, 1, 0), (.06, .012, 1, 0), (.085, .004, .95, 0), (.092, -.02, .6, 0), (.093, -.095, .01, 0)], pad=.012, tilt=t); s._brim(y, t, .115, (.13, .09, .09), .030); s.hat('hat', g, s._felt((.13, .09, .09)))
    r = np.random.default_rng(4); fc = s.swatch((.40, .30, .26), .9)
    for i in range(7): a = -1.9 + i * .28; c0, rr = H.ring(y, .02); p0 = np.array([np.sin(a) * .115, y + .035, c0[1] + np.cos(a) * .115]); s.solid(tube([p0, p0 + [np.sin(a) * .02, .04, np.cos(a) * .02], p0 + [np.sin(a) * .045, .065, np.cos(a) * .045 - .02]], [.022, .026, .006], 7), fc, 'head', maxlod=2)
    s.hair_proxy('hair_rehmanpolanski_hair_bun_brown', 'hair_rehmanpolanski_hair_bun_brown.png', (.22, .14, .08), cull_y=y + .01, tilt=.3); s.brows('eyebrows_eyebrow001', 'eyebrows_eyebrow001.png', (.16, .11, .08)); s.skin('skin_middleage_caucasian_female.jpg', tone=(1., .95, .93), paint=s.face_paint(0, 0, red=.25), eye='blue', size=(512, 1024)); s.export(); return s

def merchant():
    s = Outfit('merchant', dict(age=45, muscle=.45, weight=.52, H=1.67, asian=1., caucasian=0.), {'head/head-round': .3}, atlas=1024, seed=71); col = (.15, .17, .23); hem = .16; top = s.B.J['neck'][1]
    s.overcoat(col, hem, coll='stand', collh=.035, collflare=.0, flare=.16, waist=.0, placket=False, pockets=False, vent=False, sr=(.057, .064, .064, .060), slen=.03, rough=.75); b = s.swatch((.55, .42, .22), .4, .8); s.buttons([(-.02 - .10 * k, top - .06 - .035 * k ** 1.5) for k in (0, 1)] + [(-.12, y) for y in np.linspace(top - .16, top - .42, 4)], b, .009); s.trousers((.09, .09, .10)); s.shoes(col=(.05, .05, .055), rough=.8)
    H = s.H; y = H.eye + .052; g = hat_grid(H, y, [(.012, -.010, 1, 0), (.0, .0, 1, 0), (.02, .004, 1, 0), (.045, .0, .97, 0), (.070, -.006, .80, 0), (.083, -.02, .5, 0), (.086, -.095, .01, 0)], pad=.008, tilt=-.1); s.hat('cap', g, s._felt((.05, .05, .06), .7)); s.solid(button(H.B.J['head'] * [0, 0, 1] + [0, y + .085, .005], np.array([0, 1., -.05]), .012, .014), s.swatch((.5, .1, .08), .5), 'head', maxlod=1); bb = s.B.J['head']; W = np.zeros((1, len(BONES))); W[0, BI['chest']] = .8; W[0, BI['neck']] = .2
    bk = surf_at(s.torso, 0., top - .10)[0][2]; s.solid(tube([[0, y - .05, bb[2] - .085], [0, top + .03, bk - .012], [0, top - .15, bk - .018], [0, top - .42, bk - .012]], [.017, .015, .013, .006], 7), s.swatch((.045, .04, .04), .55), W=W[0], maxlod=2)
    s.brows('eyebrows_eyebrow009', 'eyebrows_eyebrow009.png', (.05, .045, .04)); s.moustache((.05, .045, .045), 120, .016, w=.0012, droop=.8); s.skin('skin_middleage_asian_male.jpg', tone=(.93, .87, .82), paint=s.face_paint(.12, .2, red=.15, scalp=.7), eye='darkbrown', size=(512, 1024)); s.export(); return s

ALL = dict(ahn=ahn, guard=guard, guard2=guard2, officer=officer, bandA=bandA, bandB=bandB, bandC=bandC, gentA=gentA, gentB=gentB, gentC=gentC, gentD=gentD, kokovtsov=kokovtsov, ito=ito, kimono=kimono, lady=lady, merchant=merchant)
if __name__ == '__main__':
    for n in (sys.argv[1:] or ALL): t = time.time(); ALL[n](); print(n, round(time.time() - t, 1), 's', flush=True)
