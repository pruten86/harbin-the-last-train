"""트레일러 180초 사운드 믹스. 장면 시간표는 src/trailer/director.ts와 같다."""
import synth as S, numpy as np, subprocess, os, sys
SR = S.SR; D = 180; M = np.zeros((D * SR, 2)); T = np.arange(D * SR) / SR
def seed(n): S.R = np.random.default_rng(sum(map(ord, n)))
def st(x): return x if x.ndim == 2 else np.stack([x, x], 1)
def add(x, t0, g=1.): x = st(x); i = int(t0 * SR); n = min(len(x), len(M) - i); M[i:i + n] += x[:n] * g
def bed(x, pts, lp=None):
    """x를 반복해 깔고 (시각, 크기) 꺾은선으로 음량을 준다"""
    x = S.norm(st(x), .8); a, b = pts[0][0], pts[-1][0]; n = int((b - a) * SR); y = np.tile(x, (n // len(x) + 1, 1))[:n]; tt = a + np.arange(n) / SR
    if lp is not None:  # (시각, 차단주파수): 몇 단계 필터를 섞는다
        f = np.interp(tt, [p[0] for p in lp], [np.log(p[1]) for p in lp]); cs = np.log([16000, 4000, 1400, 500, 220]); vs = [y] + [np.stack([S.lp(y[:, c], np.exp(q)) for c in (0, 1)], 1) for q in cs[1:]]; o = np.zeros_like(y)
        for i, v in enumerate(vs): w = np.clip(1 - np.abs(f - cs[i]) / 1.1, 0, 1); o += v * w[:, None]
        y = o
    add(y * np.interp(tt, [p[0] for p in pts], [p[1] for p in pts])[:, None], a)
def g(n, f, p=.8): seed(n); return S.norm(st(f()), p)
wind = g('wind', lambda: S.loopify(S.wind())); crowd = g('crowd', lambda: S.loopify(S.murmur())); steam = g('steam', lambda: S.loopify(S.steam())); tea = g('tearoom', lambda: S.loopify(S.tearoom())); march = g('march', S.march); ten = g('music_tension', lambda: S.loopify(S.tension(), 3)); sor = g('music_sorrow', S.sorrow); hb = g('heartbeat', S.heartbeat); gun = g('gunshot', S.gunshot, .98); shout = g('shout', S.shout, .95); steps = [g(f'step{i}', lambda i=i: S.step(i)) for i in (1, 2, 3)]; wh = g('whistle', S.whistle); tr = g('train_in', S.train_in); ch = g('cheer', S.cheer); pn = g('panic', S.panic); ob = g('objective', lambda: S.ui('objective')); cl = g('clue', lambda: S.ui('clue')); fo = g('found', lambda: S.ui('found'))
def boom(d=4., f=43): q = S.t(d); return S.rev(np.sin(2 * np.pi * (f * q - 3 * q * q * np.exp(-q))) * np.exp(-q * 1.5) * np.minimum(1, q / .006) + S.lp(S.nz(d), 120) * np.exp(-q * 3) * .8, .5, 3, 1200, tail=False)
bm = g('boom', boom)
bed(wind, [(0, 0), (2, .42), (12, .40), (23.4, .36), (24.4, .02), (39.8, .02), (54.4, .02), (55.4, .28), (69.6, .28), (70.4, .08), (84.6, .10), (85.4, .30), (100, .20), (118, .20), (124, .10), (134.4, .04), (134.9, 0), (138.2, 0), (141, .20), (150, .40), (161, .40), (164, .18), (172, .16), (177, .08), (180, 0)], [(0, 9000), (118, 9000), (126, 700), (134, 300), (138, 9000), (180, 5000)])
bed(ten, [(0, 0), (3, .34), (20, .42), (24, .12), (25, 0)]); add(bm, 3.0, .55); add(bm, 12.0, .28)
for i in range(23): add(steps[i % 3], 12.2 + i * .515, .30 if i % 2 else .26)
bed(tea, [(24.2, 0), (25, .26), (39.4, .26), (40, 0)], [(24, 2600), (40, 2600)]); add(sor * np.interp(np.arange(len(sor)) / SR, [0, 28.5, 30.8, 34], [1, 1, 0, 0])[:, None], 24.6, .60)
seed('clock'); ck = S.norm(S.clock(8.), .8); bed(ck, [(40.4, 0), (42, .16), (54, .20), (54.8, 0)]); add(bm, 49.75, .55); add(steps[0], 49.7, .3)
# 게임 화면
bed(crowd, [(54.8, 0), (55.8, .50), (69.5, .50), (70.4, .11), (84.6, .12), (85.6, .46), (99, .50), (118, .40), (124, .18), (134.2, .05), (134.8, 0)], [(55, 9000), (64.9, 9000), (65.5, 900), (67.8, 900), (68.5, 9000), (70, 9000), (70.4, 700), (84.8, 700), (85.4, 9000), (99.9, 9000), (100.8, 1500), (118, 1500), (125, 400), (134, 230)]); add(ob, 55.3, .30)
bed(ten, [(55, 0), (58, .26), (69, .30), (72, .20), (84, .34), (86, .10), (100, .22), (117, .40), (126, .30), (134.5, .34), (134.9, 0)])
for i in range(22): add(steps[i % 3], 58.9 + i * .49, .22)
bed(tea, [(69.8, 0), (70.6, .34), (84.4, .28), (85.1, 0)]); bed(ck, [(70, 0), (71, .20), (75.3, .28), (75.5, .75), (78.5, .75), (79.2, .42), (84.6, .50), (85, 0)])
k = 71.5; v = .28
while k < 84.8: add(hb, k, v); v = min(.78, v + .035); k += .92 - .012 * (k - 71.5)
add(wh, 83.0, .16); add(wh, 85.1, .34); add(tr, 86.0, 1.0); add(ch, 91.8, .34); add(ch, 95.6, .28); bed(steam, [(92, 0), (96.4, .22), (98, .42), (101, .16), (118, .08), (126, 0)])
bed(march, [(88.5, 0), (90, .20), (96.2, .30), (96.6, .62), (99.8, .62), (100.4, .34), (117.8, .34), (123, .16), (131, .05), (134.6, 0)], [(88, 3000), (96.2, 3000), (96.5, 14000), (99.9, 14000), (100.8, 1700), (118, 1700), (125, 500), (134, 220)])
for q, s in ((102.7, .5), (105.4, .5), (107.1, .5), (110.0, .55), (111.4, .55), (112.8, .55), (114.2, .55)): add(cl, q, s)
add(fo, 115.8, .75); k = 117.5; v = .40
while k < 134.6: add(hb, k, v); v = min(1.0, v + .04); k += .84 + .010 * (k - 117.5)
# 135.0~138.0 완전한 정적
M[int(134.95 * SR):int(138 * SR)] = 0; f = int(.25 * SR); M[int(134.95 * SR) - f:int(134.95 * SR)] *= np.linspace(1, 0, f)[:, None]
SH = [0, 1.05, 1.95, 3.15, 3.85, 4.5]
for i, q in enumerate(SH): add(gun, 138 + q, 1.25 if i == 0 else .95)
q = S.t(6.5); add(np.sin(2 * np.pi * 4150 * q) * np.exp(-q * .75) * np.minimum(1, q / .05), 138.05, .050); add(pn, 139.2, .70); add(pn, 142.6, .55); add(ch[::1] * .6, 143.4, .25)
c = S.t(.9); clink = (np.sin(2 * np.pi * 1870 * c) + .6 * np.sin(2 * np.pi * 3310 * c) + .4 * np.sin(2 * np.pi * 5120 * c)) * np.exp(-c * 17) + S.bp(S.nz(.9), 500, 4000) * np.exp(-c * 60); add(S.rev(clink, .3, 1.2, 5000, tail=False), 147.38, .22); add(bm, 143.4, .35)
for q in (150.95, 152.85, 154.75): add(shout, q, 1.05)
for i in range(14): add(steps[i % 3], 155.2 + i * .17 + (i % 2) * .03, .28)
bed(crowd, [(154, 0), (156, .16), (160, .14), (162, 0)], [(154, 1500), (162, 900)]); add(sor * np.interp(np.arange(len(sor)) / SR, [0, 3, 20.5, 24.4, 34], [.35, 1, 1, 0, 0])[:, None], 155.6, .85); add(bm, 172.4, .95)
for m, p in ((38, .5), (45, .4), (50, .6), (57, .45), (62, .55)): x = S.string(S.note(m), 5.2, 1.4, 1.6, m, .8); add(np.stack([x * (1 - p), x * p], 1), 172.3, .16)
M *= np.interp(T, [0, .4, 177.6, 179.9, 180], [0, 1, 1, 0, 0])[:, None]
# 마스터: 소프트 리미터
M = np.stack([S.hp(M[:, c], 32) for c in (0, 1)], 1); M[int(134.95 * SR):int(138 * SR)] = 0
env = np.abs(M).max(1); w = int(.004 * SR); from scipy.ndimage import maximum_filter1d, uniform_filter1d; e = uniform_filter1d(maximum_filter1d(env, w * 2), w * 4); G = 1.12; gr = np.minimum(1, .86 / np.maximum(e * G, 1e-6)) ; gr = uniform_filter1d(gr, w); O = np.clip(M * G * gr[:, None], -.97, .97); rd = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'render'); os.makedirs(rd, exist_ok=True); assert len(O) == D * SR
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'aresample=192000,alimiter=limit=0.79:attack=2:release=60:level=false,aresample=48000', '-c:a', 'pcm_s16le', f'{rd}/trailer.wav'], input=O.astype('<f4').tobytes(), check=True); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{rd}/trailer.wav', '-b:a', '128k', f'{S.OUT}/trailer_mix.mp3'], check=True)
for a in range(0, 180, 15): r = O[a * SR:(a + 15) * SR]; print(a, 'rms %.1f dB peak %.2f' % (20 * np.log10(np.sqrt((r ** 2).mean()) + 1e-9), np.abs(r).max()))
print('정적 구간 최대', np.abs(O[int(135.1 * SR):int(137.95 * SR)]).max())
