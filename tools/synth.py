"""모든 소리를 수식으로 합성한다. 외부 녹음은 쓰지 않는다. 48kHz."""
import numpy as np, os, subprocess, sys
from scipy.signal import butter, sosfilt, fftconvolve, lfilter
SR = 48000; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets', 'audio'); os.makedirs(OUT, exist_ok=True)
R = np.random.default_rng(1909)
def t(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def nz(d): return R.standard_normal(int(d * SR))
def slow(d, rate, seed=None): r = np.random.default_rng(seed) if seed is not None else R; n = max(4, int(d * rate) + 4); k = r.standard_normal(n); x = np.linspace(0, n - 3, int(d * SR)); return np.interp(x, np.arange(n), k)
def smooth(d, rate, seed=None):
    r = np.random.default_rng(seed) if seed is not None else R; n = max(4, int(d * rate) + 5); k = r.standard_normal(n); x = np.linspace(1, n - 3, int(d * SR)); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return k[i] * (1 - f) + k[i + 1] * f
def norm(x, p=.9): return x / max(np.abs(x).max(), 1e-9) * p
def ir(d=2.2, bright=5000, seed=2, pre=.012):
    r = np.random.default_rng(seed); n = int(d * SR); e = np.exp(-np.linspace(0, 6.9, n)); o = []
    for c in range(2): x = r.standard_normal(n) * e; x = lp(x, bright, 1); x = np.concatenate([np.zeros(int((pre + c * .003) * SR)), x])[:n]; o.append(x)
    o = np.stack(o, 1); return o / np.sqrt((o ** 2).sum(0))
def rev(x, wet=.3, d=2.2, bright=5000, tail=True):
    x = x if x.ndim == 2 else np.stack([x, x], 1); h = ir(d, bright); y = np.stack([fftconvolve(x[:, c], h[:, c]) for c in range(2)], 1); n = len(y) if tail else len(x); o = np.zeros((n, 2)); m = min(n, len(x)); o[:m] += x[:m] * (1 - wet * .5); o += y[:n] * wet; return o
def st(x, w=.3):  # 의사 스테레오
    d = int(.011 * SR); y = np.concatenate([np.zeros(d), x[:-d]]); return np.stack([x + y * w, x - y * w], 1)
def loopify(x, f=1.5): n = int(f * SR); a = np.linspace(0, 1, n)[:, None] if x.ndim == 2 else np.linspace(0, 1, n); h = x[-n:] * np.sqrt(1 - a) + x[:n] * np.sqrt(a); return np.concatenate([h, x[n:-n]])
def save(name, x, p=.9, br='112k'):
    x = norm(x, p); x = x if x.ndim == 2 else np.stack([x, x], 1); f = f'{OUT}/{name}.mp3'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-b:a', br, f], input=x.astype('<f4').tobytes(), check=True)

# ---------- 환경 ----------
def wind(d=20):
    o = []
    for c in range(2):
        x = nz(d); a = .5 + .5 * np.tanh(smooth(d, .35)); b = .5 + .5 * np.tanh(smooth(d, .6)); y = lp(x, 260) * (.7 + a) + bp(x, 300, 700) * a * .5 + bp(x, 900, 1500) * b ** 3 * .16; o.append(y)
    return np.stack(o, 1)
def voice(f0, dur, form, seed=0, breath=.03, tilt=1.3, vib=0.):
    """성문 펄스 + 포먼트 필터. f0: 함수/배열, form: [(t, [(F,B,A)...])]"""
    n = int(dur * SR); T = np.arange(n) / SR; f = f0 if np.ndim(f0) else np.full(n, f0); ph = np.cumsum(f / SR); fr = ph % 1; oq = .62; g = np.where(fr < oq * .66, .5 * (1 - np.cos(np.pi * fr / (oq * .66))), np.where(fr < oq, np.cos(np.pi / 2 * (fr - oq * .66) / (oq * .34)), 0)); s = np.diff(g, prepend=0) * 12; s = s + np.random.default_rng(seed).standard_normal(n) * breath * (.3 + g); K = len(form[0][1]); out = np.zeros(n); ts = [q[0] for q in form]
    B = 240  # 5ms 단위로 계수 갱신
    for k in range(K):
        F = np.interp(T[::B], ts, [q[1][k][0] for q in form]); W = np.interp(T[::B], ts, [q[1][k][1] for q in form]); A = np.interp(T[::B], ts, [q[1][k][2] for q in form]); z = np.zeros(2); y = np.empty(n)
        for i in range(len(F)):
            r = np.exp(-np.pi * W[i] / SR); a1 = -2 * r * np.cos(2 * np.pi * F[i] / SR); a2 = r * r; seg = s[i * B:(i + 1) * B]; o, z = lfilter([(1 - r) * np.sqrt(1 - 2 * r * np.cos(4 * np.pi * F[i] / SR) + r * r) * A[i]], [1, a1, a2], seg, zi=z); y[i * B:i * B + len(seg)] = o
        out += y
    return out
VOW = {'a': [(740, 90), (1250, 100), (2600, 140), (3500, 200)], 'o': [(500, 80), (880, 90), (2500, 140), (3300, 200)], 'e': [(520, 80), (1780, 110), (2500, 150), (3500, 200)], 'i': [(330, 70), (2200, 110), (2950, 160), (3600, 200)], 'u': [(360, 70), (760, 90), (2350, 140), (3300, 200)]}; AM = [1., .75, .42, .26]
def vf(v, s=1., amp=1.): return [(F * s, B, a * amp) for (F, B), a in zip(VOW[v], AM)]
def murmur(d=18, n=26, seed=3):
    """웅성거림: 짧은 모음 연쇄를 여러 명 겹친다(알아들을 수 있는 말은 없다)."""
    r = np.random.default_rng(seed); o = np.zeros((int(d * SR), 2))
    for k in range(n):
        fem = r.random() < .22; base = r.uniform(95, 140) * (1.7 if fem else 1); s = 1.16 if fem else r.uniform(.94, 1.04); p = r.uniform(0, 3); pan = r.uniform(.15, .85); far = r.uniform(.25, 1)
        while p < d - 2.5:
            L = r.uniform(.8, 2.2); m = int(L / .17); vs = r.choice(list('aoeiu'), m); form = []; am = []
            for j, v in enumerate(vs): form += [(j * .17, vf(v, s, .05)), (j * .17 + .06, vf(v, s, 1)), (j * .17 + .12, vf(v, s, .8))]
            T = t(L); f0 = base * (1 + .10 * np.sin(T * r.uniform(2, 4) + r.uniform(0, 6)) - .10 * T / L); x = voice(f0, L, form, seed=int(r.integers(1e6)), breath=.10); e = np.minimum(1, np.minimum(T / .05, (L - T) / .15)); x = norm(x * e, 1) * far; i = int(p * SR); o[i:i + len(x), 0] += x * (1 - pan); o[i:i + len(x), 1] += x * pan; p += L + r.uniform(.3, 2.4)
    return rev(np.stack([lp(o[:, 0], 2600), lp(o[:, 1], 2600)], 1), .45, 1.8, 2600, tail=False)
def steam(d=12):
    o = []
    for c in range(2): x = nz(d); a = .6 + .4 * np.tanh(smooth(d, 1.2)); o.append(bp(x, 1800, 9000) * a + bp(x, 500, 1500) * .35 * a + lp(x, 130) * .5)
    return np.stack(o, 1)
def tearoom(d=16):
    x = np.stack([lp(nz(d), 300) * .10, lp(nz(d), 300) * .10], 1); r = np.random.default_rng(8)
    for _ in range(13):
        i = int(r.uniform(.2, d - 1.2) * SR); T = t(.9); f = r.uniform(2400, 4200); s = sum(np.sin(2 * np.pi * f * k * T) * np.exp(-T * (9 + 8 * j)) / (j + 1) for j, k in enumerate((1, 1.51, 2.32, 3.1))) * r.uniform(.05, .22); p = r.uniform(.2, .8); x[i:i + len(s), 0] += s * (1 - p); x[i:i + len(s), 1] += s * p
    fire = (np.random.default_rng(9).random(int(d * SR)) > .99985) * r.uniform(.3, 1, int(d * SR)); fire = bp(fire, 700, 5000) * 2.2; x += st(fire); return rev(x, .25, .7, 4000, tail=False)
# ---------- 타격음 ----------
def heartbeat():
    T = t(.75); f = lambda a, f0, d0: np.sin(2 * np.pi * (f0 * np.maximum(T - a, 0) - 26 * np.maximum(T - a, 0) ** 2)) * np.exp(-np.maximum(T - a, 0) * d0) * (T >= a) * np.minimum(1, np.maximum(T - a, 0) / .008); x = f(.01, 62, 15) + .72 * f(.27, 74, 19); return np.tanh((x + .25 * lp(x * nz(.75), 200)) * 1.6)
def tick(hi=True):
    T = t(.12); f = 2100 if hi else 1650; return (np.sin(2 * np.pi * f * T) * np.exp(-T * 130) + .7 * np.sin(2 * np.pi * f * 2.76 * T) * np.exp(-T * 210) + .5 * bp(nz(.12), 2500, 8000) * np.exp(-T * 380) + .5 * np.sin(2 * np.pi * 310 * T) * np.exp(-T * 60))
def clock(d=8.):
    x = np.zeros(int(d * SR)); 
    for i in range(int(d)): k = tick(i % 2 == 0); x[i * SR:i * SR + len(k)] += k * (1 if i % 2 == 0 else .82)
    return rev(x, .22, .6, 5000, tail=False)
def gunshot():
    d = 3.4; T = t(d); n = nz(d); crack = hp(n, 1400) * np.exp(-T * 95) * 1.5; body = bp(n, 140, 1500) * np.exp(-T * 24) * 2.4; boom = np.sin(2 * np.pi * (88 * T - 60 * T ** 2 * np.exp(-T * 4))) * np.exp(-T * 13) * 1.5; click = np.zeros_like(T); click[:60] = np.hanning(60) * 2.2; x = np.tanh((crack + body + boom + click) * 1.9); m = x.copy()
    for dl, g, f in ((.083, .34, 3200), (.142, .26, 2400), (.231, .22, 1800), (.37, .15, 1300), (.62, .09, 900)): k = int(dl * SR); m[k:] += lp(x[:-k], f) * g
    y = rev(m, .55, 3.0, 2600, tail=False); y[:len(x)] += np.stack([x, x], 1) * .5; return y
def step(seed):
    r = np.random.default_rng(seed); T = t(.32); n = r.standard_normal(len(T)); h = bp(n, 90, 420) * np.exp(-T * 46) * 1.6 + np.sin(2 * np.pi * r.uniform(82, 100) * T) * np.exp(-T * 42) * .8 + bp(n, 1500, 5200) * np.exp(-T * 95) * .35; tl = np.maximum(T - .085, 0); h += (T > .085) * (bp(n, 300, 2400) * np.exp(-tl * 60) * .45); return rev(h, .16, .5, 3500, tail=False)
def whistle():
    d = 4.6; T = t(d); e = np.interp(T, [0, .12, .5, 2.0, 2.4, 2.55, 2.9, 4.0, 4.6], [0, .7, 1, 1, .1, .7, 1, .9, 0]); w = 1 + .006 * np.sin(2 * np.pi * 5.4 * T) - .05 * np.exp(-T * 9); x = sum(np.sin(2 * np.pi * np.cumsum(f * w) / SR + p) * a for f, p, a in ((392, 0, 1), (466, 1, .8), (587, 2, .65), (784, .5, .35), (1174, 3, .16))); x = np.tanh(x * .8) + bp(nz(d), 700, 5000) * .20; return rev(x * e, .55, 3.2, 3000)
def train_in(d=19.):
    """접근 → 제동 → 정차 증기"""
    T = t(d); x = np.zeros(len(T)); tt = 0.; stop = 11.8
    while tt < stop - .4:
        v = max(.12, 1 - tt / stop); per = .115 / (v ** .85 * .75 + .10); i = int(tt * SR); L = min(int(min(per * 1.4, .55) * SR), len(x) - i); q = np.arange(L) / SR; g = .25 + .75 * min(1, tt / 6); c = nz(L / SR + .001)[:L]; x[i:i + L] += (bp(c, 90, 900) * np.exp(-q * 9 / (per * 3)) * 1.4 + bp(c, 1000, 4200) * np.exp(-q * 22) * .5) * g * np.minimum(1, q / .012); tt += per
    rum = lp(nz(d), 95) * 3.2 * np.interp(T, [0, 5, 9, stop, stop + .6], [.2, .8, 1, .35, 0]); cl = np.zeros(len(T)); tc = .3
    while tc < stop - .5:
        v = max(.1, 1 - tc / stop); 
        for o in (0, .16 / (v + .2)): i = int((tc + o) * SR); L = min(int(.16 * SR), len(cl) - i); q = np.arange(max(L, 0)) / SR; cl[i:i + max(L, 0)] += (np.sin(2 * np.pi * 185 * q) * np.exp(-q * 38) + bp(nz(.17)[:len(q)] if len(q) else np.zeros(100), 500, 3000)[:len(q)] * np.exp(-q * 60) * .5) * .8 * min(1, tc / 5 + .2)
        tc += .62 / (v + .12)
    sq = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .01 * smooth(d, 9, k))) / SR) * a for k, (f, a) in enumerate(((2360, .5), (3120, .4), (4015, .25), (1720, .3)))) * np.interp(T, [0, 7.6, 9.4, 11.3, stop + .05, stop + .25], [0, 0, .22, .30, .22, 0]) * (.6 + .4 * np.abs(smooth(d, 14, 5))); hs = (bp(nz(d), 1400, 9000) + .4 * bp(nz(d), 300, 1200)) * np.interp(T, [0, 8, 9, stop, stop + .3, stop + 1.2, stop + 4.5, d], [0, .05, .25, .4, 1., .85, .25, 0]) * .9; ck = np.zeros(len(T))
    for a, g in ((stop + .1, 1.), (stop + .34, .6), (stop + .52, .35)): i = int(a * SR); q = t(.5); ck[i:i + len(q)] += (np.sin(2 * np.pi * 120 * q) * np.exp(-q * 16) + bp(nz(.5), 200, 2200) * np.exp(-q * 30)) * g
    m = x * .9 + rum * .5 + cl * .55 + sq * .5 + hs * .55 + ck * .9; return rev(st(np.tanh(m * .8), .25), .30, 2.4, 4200, tail=False)
def cheer(d=6.5, seed=20):
    r = np.random.default_rng(seed); o = np.zeros((int(d * SR), 2))
    for k in range(30):
        L = r.uniform(.9, 2.2); T = t(L); b = r.uniform(170, 300) * (1.5 if r.random() < .2 else 1); f0 = b * (1 + .22 * np.sin(np.pi * T / L)); v = r.choice(['a', 'a', 'o', 'e']); x = voice(f0, L, [(0, vf('u', 1, .3)), (.12, vf(v)), (L, vf(v, 1, .7))], seed=k, breath=.16); x = norm(np.tanh(norm(x, 2.0)), 1) * np.minimum(1, np.minimum(T / .08, (L - T) / .3)) * r.uniform(.2, .8); i = int(r.uniform(0, d - L - .1) * SR); p = r.uniform(.1, .9); o[i:i + len(x), 0] += x * (1 - p); o[i:i + len(x), 1] += x * p
    e = np.interp(np.linspace(0, d, len(o)), [0, 1, d - 2, d], [0, 1, .8, 0])[:, None]; return rev(np.stack([lp(o[:, c], 3200) for c in (0, 1)], 1) * e, .5, 2.2, 2800, tail=False)
def panic():
    d = 6.; x = cheer(d, 77) * 1.0; T = np.linspace(0, d, len(x)); run = np.zeros(len(x)); r = np.random.default_rng(6)
    for _ in range(210): i = int(r.beta(1.6, 2.2) * (d - .5) * SR); k = np.exp(-t(.09) * 55) * r.standard_normal(int(.09 * SR)); run[i:i + len(k)] += k * r.uniform(.2, 1)
    return x * np.interp(T, [0, .4, 1.4, 4, d], [0, 1, .9, .35, 0])[:, None] + st(bp(run, 120, 1400), .5) * .9
def shout():
    """'코레아! 우라!' — 유일한 음성 대사. 성문 펄스와 포먼트로 합성한 남성의 외침."""
    r = np.random.default_rng(5); d = 1.75; n = int(d * SR); T = np.arange(n) / SR
    f0 = np.interp(T, [0, .08, .20, .30, .46, .62, .70, .84, .92, 1.10, 1.45, 1.70, d], [196, 214, 236, 248, 272, 238, 212, 226, 262, 292, 280, 226, 196]) * (1 + .010 * np.sin(2 * np.pi * 5.8 * T) + .009 * smooth(d, 38, 7))
    o = lambda v, a, s=1.: [(F * s, B * 1.15, x * a) for (F, B), x in zip(VOW[v], (1., 1.25, 1.15, .85))]; mix = lambda p, q, k, a: [(A[0] * (1 - k) + B[0] * k, A[1], (A[2] * (1 - k) + B[2] * k) * a) for A, B in zip(o(p, 1), o(q, 1))]
    fm = [(0, o('o', .0)), (.055, o('o', .02)), (.075, o('o', .9)), (.20, o('o', 1.)), (.235, mix('o', 'e', .4, .34)), (.26, mix('o', 'e', .5, .20)), (.285, o('e', .85)), (.40, o('e', 1.)), (.455, mix('e', 'i', .75, .8)), (.52, mix('i', 'a', .7, .95)), (.66, o('a', .85)), (.72, o('a', .10)), (.775, o('u', .10)), (.81, o('u', .95)), (.92, o('u', .9)), (.955, mix('u', 'a', .4, .28)), (.98, mix('u', 'a', .5, .18)), (1.01, o('a', 1.05)), (1.45, o('a', 1.)), (1.66, o('a', .35)), (d, o('a', 0))]
    a = voice(f0, d, fm, seed=1, breath=.05); b = voice(f0 * 1.004, d, fm, seed=2, breath=.12); x = norm(a, 1) + .45 * norm(b, 1); x = norm(x, 1)
    rough = 1 + .22 * np.sin(np.pi * np.cumsum(f0) / SR) + .10 * smooth(d, 90, 8); x = np.tanh(x * rough * 2.6); x = x + .55 * bp(x, 2300, 3900) + .2 * bp(nz(d), 1500, 5000) * np.abs(lp(np.abs(x), 18)); k = nz(d) * np.exp(-((T - .045) / .010) ** 2); x += bp(k, 700, 2600) * 1.1  # ㅋ 파열음
    x = hp(lp(x, 6500), 130); x *= np.interp(T, [0, .02, 1.5, d], [0, 1, 1, 0]); return rev(np.concatenate([x, np.zeros(int(1.8 * SR))]), .50, 2.6, 3200, tail=False)
# ---------- 음악 ----------
def note(m): return 440 * 2 ** ((m - 69) / 12)
def brass(f, d, amp=1., bright=1., seed=0):
    T = t(d + .12); r = np.random.default_rng(seed); vib = 1 + .004 * np.sin(2 * np.pi * 5.2 * T + r.uniform(0, 6)) * np.minimum(1, T / .3); e = np.interp(T, [0, .035, .10, d * .8, d, d + .12], [0, 1, .82, .74, .6, 0]); ph = 2 * np.pi * np.cumsum(f * vib * (1 - .02 * np.exp(-T * 40))) / SR + r.uniform(0, 6); x = np.zeros(len(T))
    for k in range(1, 15):
        if f * k > 9000: break
        x += np.sin(ph * k + r.uniform(0, 6)) * np.exp(-((k - 1) / (3.2 * bright)) * (1.35 - .5 * e)) * e ** (1 + .10 * k)
    return x * amp
def drumhit(kind, seed=0):
    r = np.random.default_rng(seed); T = t(.45); n = r.standard_normal(len(T))
    if kind == 'b': return np.sin(2 * np.pi * (72 * T - 40 * T * T)) * np.exp(-T * 9) * 1.4 + lp(n, 300) * np.exp(-T * 30)
    if kind == 's': return bp(n, 900, 7000) * np.exp(-T * 24) * .8 + np.sin(2 * np.pi * 195 * T) * np.exp(-T * 32) * .6
    return hp(n, 5000) * np.exp(-T * 7) * .5
def march():
    """직접 작곡한 F장조 행진곡 16마디(2/4 두 단락). 실제 연주곡을 따오지 않았다."""
    bpm = 108; b = 60 / bpm; n = 32; tot = n * 2 * b / 2 * 2; L = int(tot * SR) + SR; o = np.zeros((L, 2)); F = 65
    mel = [(0, 1, 72), (1, .5, 72), (1.5, .5, 74), (2, 1, 77), (3, 1, 72), (4, 1, 74), (5, .5, 77), (5.5, .5, 79), (6, 2, 77), (8, 1, 81), (9, .5, 79), (9.5, .5, 77), (10, 1, 79), (11, 1, 74), (12, 1, 76), (13, .5, 77), (13.5, .5, 76), (14, 2, 72), (16, 1, 72), (17, .5, 72), (17.5, .5, 74), (18, 1, 77), (19, 1, 81), (20, 1, 82), (21, .5, 81), (21.5, .5, 79), (22, 2, 77), (24, 1, 79), (25, .5, 81), (25.5, .5, 79), (26, 1, 77), (27, 1, 74), (28, 1, 72), (29, 1, 76), (30, 2, 77)]
    mel += [(32 + a, d_, m) for a, d_, m in [(0, 1.5, 81), (1.5, .5, 79), (2, 1, 77), (3, 1, 81), (4, 1.5, 82), (5.5, .5, 81), (6, 2, 79), (8, 1.5, 79), (9.5, .5, 77), (10, 1, 76), (11, 1, 79), (12, 1.5, 81), (13.5, .5, 79), (14, 2, 77), (16, 1.5, 81), (17.5, .5, 82), (18, 1, 84), (19, 1, 81), (20, 1, 82), (21, 1, 79), (22, 2, 81), (24, 1, 79), (25, 1, 76), (26, 1, 72), (27, 1, 74), (28, 1, 76), (29, 1, 79), (30, 2, 77)]]
    ch = ['F', 'F', 'Bb', 'F', 'F', 'C', 'C', 'C', 'F', 'F', 'Bb', 'F', 'Bb', 'Bb', 'C', 'F'] + ['F', 'F', 'Bb', 'C', 'C', 'C', 'F', 'F', 'F', 'F', 'Bb', 'F', 'C', 'C', 'C', 'F']; Q = {'F': (41, 60, 65, 69), 'Bb': (46, 62, 65, 70), 'C': (48, 60, 64, 70)}; pos = lambda k: int(k * b * SR)
    def add(x, k, p, g): i = pos(k); m = min(len(x), L - i); o[i:i + m, 0] += x[:m] * g * (1 - p); o[i:i + m, 1] += x[:m] * g * p
    for j, (k, d_, m) in enumerate(mel):
        for dt, p, br in ((-5, .35, 1.05), (4, .65, .95)): add(brass(note(m) * 2 ** (dt / 1200), d_ * b * .92, 1, br, j + int(p * 10)), k, p, .30)
        add(brass(note(m - 12), d_ * b * .9, 1, .6, j + 50), k, .5, .16); add(brass(note(m - (4 if m % 12 in (9, 4, 2) else 5)), d_ * b * .88, 1, .8, j + 90), k, .55, .13)
    for i, c in enumerate(ch):
        r_, *tr = Q[c]; add(brass(note(r_), b * .72, 1, .9, i), i * 2, .5, .52); add(brass(note(r_ + (7 if r_ < 46 else -5)), b * .72, 1, .9, i + 7), i * 2 + 1, .5, .44)
        for h in (.5, 1.5):
            for q in tr: add(brass(note(q), b * .28, 1, .7, i + q), i * 2 + h, .45, .11)
        add(drumhit('b', i), i * 2, .5, .75); add(drumhit('b', i + 1), i * 2 + 1, .5, .5); add(drumhit('c', i), i * 2, .6, .28)
        for h, g in ((0, .16), (.5, .30), (.75, .16), (1, .16), (1.25, .14), (1.5, .34), (1.75, .2)): add(drumhit('s', int(i * 8 + h * 4)), i * 2 + h, .42, g)
    n = pos(64); y = rev(o, .30, 1.8, 4500, tail=False); y[:SR] += y[n:n + SR]; return y[:n]
def string(f, d, a=.5, rel=.8, seed=0, bright=1.):
    r = np.random.default_rng(seed); T = t(d + rel); e = np.interp(T, [0, a, d, d + rel], [0, 1, .92, 0]); x = np.zeros(len(T))
    for v in range(4):
        ff = f * 2 ** (r.normal(0, 5.5) / 1200) * (1 + .0045 * np.sin(2 * np.pi * r.uniform(4.6, 5.8) * T + r.uniform(0, 6)) * np.minimum(1, T / .7)); ph = 2 * np.pi * np.cumsum(ff) / SR + r.uniform(0, 6)
        for k in range(1, 18):
            if f * k > 7500: break
            x += np.sin(ph * k) / k ** (1.15 / bright) * (1 + .5 * np.exp(-((f * k - 1100) / 500) ** 2))
    return (x + bp(r.standard_normal(len(T)), 1500, 5000) * .06) * e * .25
def cello(notes, tot):
    o = np.zeros((int((tot + 3) * SR), 2))
    for i, (k, d_, m, g) in enumerate(notes): x = string(note(m), d_, min(.35, d_ * .35), .55, i, 1.0) * g; j = int(k * SR); n_ = min(len(x), len(o) - j); o[j:j + n_, 0] += x[:n_] * .6; o[j:j + n_, 1] += x[:n_] * .45
    return o
def tension(d=32.):
    T = t(d); o = np.zeros((len(T), 2)); 
    for m, g, p in ((26, .55, .5), (38, .4, .4), (45, .22, .6)): x = string(note(m), d - 1, 3, 1, m, .8)[:len(T)]; x = x * (.65 + .35 * np.sin(2 * np.pi * T / 8 + m)); o[:, 0] += x * g * (1 - p) * 2; o[:, 1] += x * g * p * 2
    for i, (k, m) in enumerate(((4, 62), (12, 63), (20, 57), (26, 58))): x = string(note(m), 4.5, 2., 2., i + 40, .7) * .16; j = int(k * SR); n_ = min(len(x), len(o) - j); o[j:j + n_, i % 2] += x[:n_]; o[j:j + n_, 1 - i % 2] += x[:n_] * .5
    b = np.zeros(len(T))
    for k in np.arange(0, d - .5, 1.0): j = int(k * SR); q = t(.5); b[j:j + len(q)] += np.sin(2 * np.pi * 49 * q) * np.exp(-q * 11) * (1 if k % 2 == 0 else .55)
    o += np.stack([b, b], 1) * .22; return rev(o, .4, 2.8, 3000, tail=False)
def sorrow(d=34.):
    """직접 작곡한 D단조 독주 선율(첼로)과 현 받침."""
    q = 1.15; m = [(0, 2, 50, .9), (2, 1, 53, .8), (3, 1, 55, .85), (4, 3, 57, 1.), (7, 1, 58, .9), (8, 2, 57, .95), (10, 1, 55, .8), (11, 1, 53, .8), (12, 4, 52, .9), (16, 2, 53, .9), (18, 1, 57, .95), (19, 1, 60, 1.), (20, 3, 62, 1.1), (23, 1, 60, .95), (24, 2, 57, .95), (26, 2, 53, .85), (28, 2, 52, .8)]; o = cello([(a * q, b * q, n, g) for a, b, n, g in m], d)[:int(d * SR)]
    for i, (k, ns) in enumerate(((0, (38, 50, 57)), (4, (41, 53, 57)), (8, (43, 50, 58)), (12, (45, 52, 61)), (16, (46, 53, 58)), (20, (43, 55, 58)), (24, (45, 53, 57)), (28, (38, 50, 53)))):
        for n in ns: x = string(note(n), 4 * q, 1.6, 2., n + i, .55) * .20; j = int(k * q * SR); n_ = min(len(x), len(o) - j); o[j:j + n_] += np.stack([x[:n_], x[:n_]], 1)
    return rev(o, .45, 3.2, 3400, tail=False)
def ui(kind):
    if kind == 'objective': T = t(1.2); x = np.sin(2 * np.pi * 146.8 * T) * np.exp(-T * 4) * .7 + np.sin(2 * np.pi * 293.7 * T) * np.exp(-T * 7) * .3
    elif kind == 'clue': T = t(.9); x = bp(nz(.9), 1500, 6000) * np.exp(-T * 30) * .35 + np.sin(2 * np.pi * 587 * T) * np.exp(-T * 8) * .3
    elif kind == 'found': T = t(2.4); x = sum(np.sin(2 * np.pi * f * T) * np.exp(-T * 2.2) for f in (73.4, 110, 146.8)) * .5 + np.sin(2 * np.pi * 440 * T) * np.exp(-T * 5) * .15
    else: T = t(2.2); x = sum(np.sin(2 * np.pi * f * T * (1 - .02 * T)) for f in (69.3, 73.4, 103.8, 110)) * np.exp(-T * 1.6) * np.minimum(1, T / .02) * .5 + lp(nz(2.2), 180) * np.exp(-T * 3)
    return rev(x, .4, 1.8, 4000, tail=False)
ALL = dict(wind=lambda: loopify(wind()), crowd=lambda: loopify(murmur()), steam=lambda: loopify(steam()), tearoom=lambda: loopify(tearoom()), clock=clock, march=march, music_tension=lambda: loopify(tension(), 3), music_sorrow=sorrow, heartbeat=heartbeat, gunshot=gunshot, step1=lambda: step(1), step2=lambda: step(2), step3=lambda: step(3), whistle=whistle, train_in=train_in, cheer=cheer, panic=panic, shout=shout, objective=lambda: ui('objective'), clue=lambda: ui('clue'), found=lambda: ui('found'), caught=lambda: ui('caught'))
if __name__ == '__main__':
    import time
    for n in (sys.argv[1:] or ALL): a = time.time(); R = np.random.default_rng(abs(hash(n)) % 99991 if False else sum(map(ord, n))); x = ALL[n](); save(n, x, .55 if n in ('steam', 'wind', 'tearoom') else .9); print(n, round(len(x) / SR, 2), 's', round(time.time() - a, 1), 's 소요', flush=True)
