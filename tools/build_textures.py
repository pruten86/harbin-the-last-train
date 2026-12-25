"""모든 환경 재질을 수식으로 만든다(외부 이미지 없음). 주기적 FFT 노이즈라 이음매가 없다."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets', 'tex'); os.makedirs(OUT, exist_ok=True)
N = 1024
def noise(beta=1., lo=1, hi=1e9, seed=0, n=N, an=(1, 1)):
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((n, n))); k = np.fft.fftfreq(n) * n; ky, kx = np.meshgrid(k * an[0], k * an[1], indexing='ij'); q = np.hypot(kx, ky); q[0, 0] = 1; f *= q ** -beta * (q >= lo) * np.exp(-(q / hi) ** 2); f[0, 0] = 0; o = np.fft.ifft2(f).real; return o / o.std()
def u01(x): return np.clip(x * .22 + .5, 0, 1)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def normal(h, s): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s; gy = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s; n = np.stack([-gx, -gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def ao_from(h, r=12, s=1.):
    f = np.fft.fft2(h); k = np.fft.fftfreq(h.shape[0]); ky, kx = np.meshgrid(k, k, indexing='ij'); g = np.exp(-(kx ** 2 + ky ** 2) * 2 * (np.pi * r) ** 2); b = np.fft.ifft2(f * g).real; return np.clip(1 - np.clip(b - h, 0, 1) * s, 0, 1)
def save(name, alb, h, rough, ns, metal=0., aor=14, aos=1.2, alpha=None, size=None):
    to = lambda a: Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8)); im = to(np.clip(alb, 0, 1))
    if alpha is not None: im = im.convert('RGBA'); im.putalpha(to(alpha)); im.save(f'{OUT}/{name}_c.webp', quality=90)
    else: im.save(f'{OUT}/{name}_c.jpg', quality=88)
    to(normal(h, ns) * .5 + .5).save(f'{OUT}/{name}_n.jpg', quality=90, subsampling=0); o = np.stack([ao_from(h, aor, aos), np.broadcast_to(rough, h.shape), np.broadcast_to(metal, h.shape)], -1); to(o).resize((512, 512), Image.BOX).save(f'{OUT}/{name}_o.jpg', quality=88, subsampling=0)
Y, X = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing='ij'); col = lambda *c: np.array(c)[None, None]

def slabs():
    """승강장 석판: 4m 타일, 가로 줄눈 엇갈림"""
    r = np.random.default_rng(1); rows = 8; h = np.zeros((N, N)); idx = np.zeros((N, N)); wob = noise(1.6, 2, 40, 3) * .0012; yy = (Y + wob) % 1; ri = np.floor(yy * rows).astype(int); fy = yy * rows - ri; dmin = np.minimum(fy, 1 - fy) / rows; xo = noise(1.6, 2, 40, 4) * .0012; tone = np.zeros((N, N)); tilt = np.zeros((N, N))
    for j in range(rows):
        cuts = np.sort((np.arange(5) / 5 + r.uniform(-.05, .05, 5) + (j % 2) * .1) % 1); m = ri == j; x = (X + xo) % 1; k = np.searchsorted(cuts, x) % 5; lo = cuts[k - 1]; hi = cuts[k]; d1 = (x - lo) % 1; d2 = (hi - x) % 1; d = np.minimum(d1, d2); dmin = np.where(m, np.minimum(dmin, d), dmin); t = r.uniform(-1, 1, 5)[k]; tone = np.where(m, t, tone); a = r.uniform(-1, 1, (5, 2)); w = np.maximum((hi - lo) % 1, .01); tilt = np.where(m, a[k, 0] * (d1 / w - .5) + a[k, 1] * (fy - .5) + t * .5, tilt)
    n1, n2, n3 = noise(1.2, 3, 200, 5), noise(.6, 20, 500, 6), noise(1.8, 1, 30, 7); chip = ss(1.1, 2., noise(1., 10, 90, 8)); joint = ss(.0016, .0046 + .0012 * 1, dmin + n2 * .0004 - chip * .0022); h = joint * .55 + n1 * .035 + n2 * .018 + tilt * .10 - chip * .10 * joint; hh = u01(n1 * .6 + tilt * 1.6) * .5 + joint * .5
    a = col(.345, .335, .32) * (1 + .10 * tone + .06 * n1 + .05 * n2 + .08 * n3)[..., None]; a = a * (.42 + .58 * joint)[..., None]; a = a * (1 - .25 * ss(.4, 1.8, n3))[..., None] + col(.05, .045, .038) * ss(.6, 2, noise(1.4, 4, 80, 9))[..., None] * .4
    save('slab', a, h, np.clip(.74 + .06 * n2 + .1 * (1 - joint), 0, 1), 5.5, alpha=np.clip(hh, 0, 1))
def plaster(name, base, seed, stain=1.):
    n1, n2, n3 = noise(1.5, 2, 60, seed), noise(.7, 30, 400, seed + 1), noise(1.6, 1, 20, seed + 2, an=(.35, 1)); crack = np.abs(noise(1.3, 3, 60, seed + 3)); cr = ss(.03, .0, crack) * ss(.3, 1.4, noise(1.6, 1, 8, seed + 4)); a = col(*base) * (1 + .035 * n1 + .025 * n2 - .10 * stain * np.clip(n3, 0, 3))[..., None] * (1 - .45 * cr)[..., None]; h = n1 * .04 + n2 * .05 - cr * .35; save(name, a, h, np.clip(.86 + .04 * n2, 0, 1), 2.6)
def stone():
    """거친돌 쌓기 기단: 2m 타일"""
    r = np.random.default_rng(20); rows = 5; w = noise(1.6, 2, 30, 21) * .002; yy = (Y + w) % 1; ri = np.floor(yy * rows).astype(int); fy = yy * rows - ri; d = np.minimum(fy, 1 - fy) / rows; x = (X + (ri % 2) * .125 + w) % 1 * 4; k = np.floor(x).astype(int); fx = x - k; d = np.minimum(d, np.minimum(fx, 1 - fx) / 4); t = r.uniform(-1, 1, (rows, 5))[ri, k]; j = ss(.003, .014, d); n1, n2 = noise(1.1, 5, 300, 22), noise(.5, 40, 500, 23); h = j * .7 + n1 * .10 + n2 * .02; a = col(.40, .385, .36) * (1 + .10 * t + .08 * n1 + .05 * n2)[..., None] * (.55 + .45 * j)[..., None]; save('stone', a, h, .88, 6)
def wood(name, base, seed, planks=8, paint=None, worn=.3):
    x = X * planks; k = np.floor(x).astype(int); f = x - k; r = np.random.default_rng(seed); t = r.uniform(-1, 1, planks)[k]; g = noise(1.0, 2, 300, seed, an=(.06, 1.)); g2 = noise(.6, 20, 500, seed + 1, an=(.03, 1.)); d = np.minimum(f, 1 - f) / planks; j = ss(.0008, .0035, d); a = col(*base) * (1 + .12 * t + .14 * g + .07 * g2)[..., None]
    h = j * .5 + g * .05 + g2 * .03; ro = .72 + .05 * g
    if paint is not None: m = ss(-worn * 1.2, worn * 1.6 + .3, noise(1.3, 3, 120, seed + 3) * .7 + g * .35 + 1.15 - worn); a = a * (1 - m[..., None]) + col(*paint) * (1 + .05 * noise(1.5, 1, 30, seed + 5) + .025 * g)[..., None] * m[..., None]; h = h * .7 + m * .10; ro = ro * (1 - m) + .46 * m
    a = a * (.4 + .6 * j)[..., None]; save(name, a, h, np.clip(ro, 0, 1), 4)
def brick():
    r = np.random.default_rng(30); rows = 16; w = noise(1.6, 3, 60, 31) * .0012; yy = (Y + w) % 1; ri = np.floor(yy * rows).astype(int); fy = yy * rows - ri; x = ((X + w) % 1 * 6 + (ri % 2) * .5) % 6; k = np.floor(x).astype(int); fx = x - k; d = np.minimum(np.minimum(fy, 1 - fy) / rows, np.minimum(fx, 1 - fx) / 6); t = r.uniform(-1, 1, (rows, 7))[ri, k]; j = ss(.0022, .006, d); n1, n2 = noise(1, 6, 300, 32), noise(.5, 40, 500, 33); a = (col(.36, .17, .12) * (1 + .20 * t + .10 * n1 + .06 * n2)[..., None]) * j[..., None] + col(.42, .40, .37) * (1 - j[..., None]) * (1 + .06 * n2)[..., None]; save('brick', a, j * .6 + n1 * .06 + n2 * .03, .88, 5)
def gravel():
    r = np.random.default_rng(40); from scipy.spatial import cKDTree; P = r.random((3400, 2)); Q = np.concatenate([P + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]); q = np.stack([Y.ravel(), X.ravel()], 1); d, i = cKDTree(Q).query(q, k=2); e = (d[:, 1] - d[:, 0]).reshape(N, N) * 60; i = (i[:, 0] % len(P)).reshape(N, N); t = r.uniform(-1, 1, len(P))[i]; dome = np.clip(e, 0, 1) ** .6; tl = r.uniform(-1, 1, (len(P), 2)); n2 = noise(.6, 30, 500, 41); h = dome * .9 + t * .25 + n2 * .03; a = col(.30, .285, .265) * (1 + .28 * t + .07 * n2)[..., None] * (.30 + .70 * dome)[..., None]; a = a * (1 - .4 * ss(.3, 1.6, noise(1.7, 1, 12, 43)))[..., None]; save('gravel', a, h, .9, 6)
def metal(name, base, seed, rust=.3, rough=.42, met=0.):
    n1, n2 = noise(1.4, 2, 200, seed), noise(.6, 30, 500, seed + 1); m = ss(1.6 - rust * 2.2, 2.6 - rust * 2, n1 + .3 * n2); g = noise(1.5, 1, 30, seed + 3, an=(.3, 1)); a = col(*base) * (1 + .05 * n1 - .08 * np.clip(g, 0, 3) + .02 * n2)[..., None] * (1 - m[..., None]) + col(.23, .125, .07) * (1 + .2 * n2)[..., None] * m[..., None]; save(name, a, n1 * .02 + n2 * .012 - m * .08, np.clip(rough + .06 * n1 + .35 * m + .05 * np.clip(g, 0, 3), .08, 1), 2.2, metal=met * (1 - m))
def roof():
    x = X * 6; f = x - np.floor(x); d = np.minimum(f, 1 - f); s = ss(.05, .015, d); n1, n2 = noise(1.4, 2, 120, 60), noise(.7, 20, 400, 61); a = col(.20, .235, .225) * (1 + .08 * n1 + .04 * n2)[..., None] * (1 - .25 * ss(.10, .05, d) * (1 - s))[..., None]; save('roof', a, s * .9 + n1 * .03, np.clip(.55 + .08 * n1, 0, 1), 5)
def misc():
    a = np.stack([u01(noise(1.0, 2, 200, 70)), u01(noise(1.6, 2, 60, 71)), u01(noise(1.9, 1, 40, 72)), u01(noise(1.7, 2, 50, 73))], -1); Image.fromarray((a[::2, ::2] * 255).astype(np.uint8), 'RGBA').save(f'{OUT}/noise.png')
    # 양모 능직 미세 노멀(6cm 타일)
    n_ = 512; y, x = np.meshgrid(np.arange(n_), np.arange(n_), indexing='ij'); tw = np.sin((x + y) * 2 * np.pi * 26 / n_) * .5 + np.sin((x - y * .5) * 2 * np.pi * 52 / n_) * .22; h = tw * (1 + .4 * noise(1., 4, 90, 301, n=n_)) + noise(.7, 10, 200, 302, n=n_) * .55; Image.fromarray(((normal(h, .55) * .5 + .5) * 255).astype(np.uint8)).save(f'{OUT}/weave_n.jpg', quality=90, subsampling=0)
    # 연기 스프라이트 4x4: RGB=노멀 비슷한 방향광, A=밀도
    S = 256; A = np.zeros((S * 4, S * 4, 4)); y, x = np.meshgrid(np.linspace(-1, 1, S), np.linspace(-1, 1, S), indexing='ij'); rr = np.hypot(x, y)
    for i in range(16):
        n = noise(1.65, 2, 60, 100 + i, n=S); n2 = noise(1.4, 6, 80, 130 + i, n=S); n = noise(2.1, 2, 26, 100 + i, n=S); n2 = noise(1.9, 5, 40, 130 + i, n=S); d = np.clip(1 - rr * 1.10 + n * .17 + n2 * .07, 0, 1); d = ss(.02, .95, d) ** 1.25 * ss(1., .55, rr); H = np.clip(1 - rr * rr, 0, 1) ** .5 * .5 + d * (.25 + .10 * n + .07 * n2); nm = normal(H, 7); c = np.stack([nm[..., 0] * .5 + .5, nm[..., 1] * .5 + .5, np.clip(.55 + .45 * H, 0, 1), np.clip(d, 0, 1)], -1); A[(i // 4) * S:(i // 4 + 1) * S, (i % 4) * S:(i % 4 + 1) * S] = c
    Image.fromarray((A * 255).astype(np.uint8), 'RGBA').save(f'{OUT}/smoke.webp', quality=88)
def f(sz, name='serif'): 
    P = {'cyr': '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf', 'han': '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 'serif': '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf', 'it': '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'}[name]; return ImageFont.truetype(P, sz)
def signs():
    im = Image.new('RGB', (1024, 256), (226, 219, 200)); d = ImageDraw.Draw(im); d.rectangle((10, 10, 1013, 245), outline=(40, 38, 36), width=6); d.text((360, 128), 'ХАРБИНЪ', font=f(140, 'cyr'), fill=(28, 27, 26), anchor='mm'); d.text((830, 128), '哈爾濱', font=f(100, 'han'), fill=(28, 27, 26), anchor='mm'); a = np.asarray(im).astype(float) / 255; n = noise(1.4, 2, 90, 80)[:256] * .05 + noise(.7, 20, 300, 81)[:256] * .02; m = ss(1.2, 2.4, noise(1.2, 4, 90, 82)[:256])[..., None]; a = a * (1 + n)[..., None] * (1 - m * .5); Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(f'{OUT}/sign.jpg', quality=90)
    im = Image.new('RGB', (512, 512), (232, 226, 208)); d = ImageDraw.Draw(im); import math; d.ellipse((8, 8, 504, 504), outline=(30, 28, 26), width=10)
    for i in range(60):
        a_ = i * math.pi / 30; r0 = 214 if i % 5 else 200; d.line([256 + math.sin(a_) * r0, 256 - math.cos(a_) * r0, 256 + math.sin(a_) * 228, 256 - math.cos(a_) * 228], fill=(30, 28, 26), width=3 if i % 5 else 8)
    for i, t in enumerate(['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']): a_ = i * math.pi / 6; d.text((256 + math.sin(a_) * 164, 256 - math.cos(a_) * 164), t, font=f(48, 'cyr'), fill=(30, 28, 26), anchor='mm')
    d.text((256, 330), 'К.В.Ж.Д.', font=f(28, 'cyr'), fill=(90, 80, 70), anchor='mm'); mk = Image.new('L', (512, 512), 0); ImageDraw.Draw(mk).ellipse((4, 4, 508, 508), fill=255); bg = Image.new('RGB', (512, 512), (52, 36, 24)); bg.paste(im, (0, 0), mk); bg.save(f'{OUT}/clock.jpg', quality=92)
def railmap():
    """회상/지도 장면: 낡은 동청철도 지도(연출용 개략도)."""
    W, H = 2048, 1400; n1 = noise(1.6, 1, 60, 90, n=2048)[:H]; n2 = noise(.6, 30, 600, 91, n=2048)[:H]; base = np.array([.80, .725, .575])[None, None] * (1 + .055 * n1 + .028 * n2)[..., None]; im = Image.fromarray(np.clip(base * 255, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA'); ink = (52, 40, 30, 235); r = np.random.default_rng(3)
    sea = [(1500, 1400), (1530, 1290), (1610, 1240), (1700, 1180), (1770, 1090), (1850, 1060), (1930, 990), (2048, 930), (2048, 1400)]; d.polygon(sea, fill=(120, 140, 140, 70)); 
    for k in range(1, 7): d.line([(x - 0 + k * 7, y + k * 9) for x, y in sea[1:-1]], fill=(70, 90, 95, 70), width=2)
    d.polygon([(620, 1400), (660, 1290), (760, 1230), (820, 1290), (800, 1400)], fill=(120, 140, 140, 70))
    def wig(p, a=6, s=0): 
        q = []; rr = np.random.default_rng(s)
        for (x0, y0), (x1, y1) in zip(p[:-1], p[1:]):
            m = max(2, int(np.hypot(x1 - x0, y1 - y0) / 22)); q += [(x0 + (x1 - x0) * t / m + rr.normal(0, a), y0 + (y1 - y0) * t / m + rr.normal(0, a)) for t in range(m)]
        return q + [p[-1]]
    for p, w, s in (([(250, 180), (520, 260), (800, 330), (1060, 520), (1300, 470), (1560, 330), (1900, 200)], 7, 1), ([(1060, 520), (960, 700), (930, 900), (1010, 1050)], 5, 2), ([(1560, 330), (1620, 560), (1660, 800), (1700, 1000)], 5, 3)): d.line(wig(p, 9, s), fill=(75, 105, 115, 150), width=w, joint='curve')
    for _ in range(170):  # 산지 해칭
        cx, cy = r.choice([(300, 620), (520, 480), (1350, 820), (1500, 950), (420, 300), (1380, 230)], 1)[0] + r.normal(0, [130, 75]); s = r.uniform(9, 20)
        for a_ in np.linspace(.2, 2.9, 7): d.line([(cx, cy), (cx + np.cos(a_) * s * 1.4, cy + np.sin(a_) * s)], fill=(80, 62, 45, 95), width=2)
    def rail(p, s): 
        q = wig(p, 3, s); d.line(q, fill=ink, width=11, joint='curve'); d.line(q, fill=(205, 186, 148, 255), width=5, joint='curve')
        for (x0, y0), (x1, y1) in zip(q[:-1:1], q[1::1]): d.line([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2)], fill=ink, width=5)
    C = (1062, 560); rail([(60, 330), (330, 420), (640, 470), (860, 520), C], 11); rail([C, (1270, 640), (1490, 760), (1700, 900), (1810, 1040)], 12); rail([C, (1010, 720), (940, 900), (880, 1080), (800, 1230), (740, 1330)], 13)
    def st(x, y, t, sub=None, big=False, dx=26, dy=-8): rr = 17 if big else 10; d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(222, 204, 166, 255), outline=ink, width=5); d.text((x + dx, y + dy), t, font=f(58 if big else 34, 'cyr' if big else 'serif'), fill=ink, anchor='lm'); sub and d.text((x + dx + 4, y + dy + (50 if big else 32)), sub, font=f(38 if big else 25, 'han'), fill=(70, 54, 40, 220), anchor='lm')
    st(*C, 'ХАРБИНЪ', '哈爾濱', True, 34, -34); st(330, 420, 'Хайларъ', '海拉爾', dy=-44); st(640, 470, 'Цицикаръ', '齊齊哈爾', dy=-46, dx=-40); st(1010, 730, 'Цайцзягоу', '蔡家溝'); st(940, 900, 'Куаньчэнцзы', '寬城子'); st(880, 1080, 'Мукденъ', '奉天'); st(1490, 760, 'Муданьцзянъ', '牡丹江'); st(1700, 900, 'Пограничная', '綏芬河', dx=-60, dy=-46); st(1810, 1040, 'Владивостокъ', '海參崴', dx=-250, dy=-44)
    d.text((300, 1210), 'МАНЬЧЖУРІЯ', font=f(74, 'serif'), fill=(60, 46, 34, 130), anchor='mm'); d.rectangle((40, 40, W - 40, H - 40), outline=ink, width=5); d.rectangle((54, 54, W - 54, H - 54), outline=ink, width=2); d.text((1560, 120), 'Китайская Восточная желѣзная дорога', font=f(40, 'it'), fill=ink, anchor='mm')
    im = im.filter(ImageFilter.GaussianBlur(.7)); a = np.asarray(im).astype(float) / 255; yy, xx = np.meshgrid(np.linspace(0, 1, H), np.linspace(0, 1, W), indexing='ij'); fold = sum(np.exp(-((xx - c) / .0016) ** 2) for c in (.25, .5, .75)) + np.exp(-((yy - .5) / .0022) ** 2); edge = ss(.0, .10, np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy) * .7) + .02 * n1); stain = ss(1., 2.2, noise(1.7, 1, 14, 95, n=2048)[:H]); a = a * (1 - .22 * fold)[..., None] * (.62 + .38 * edge)[..., None] * (1 - .22 * stain[..., None] * np.array([.5, .8, 1.])); Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(f'{OUT}/railmap.jpg', quality=90)
def flagcloth():
    """회상 장면의 천: 태극기와 먹글씨 '大韓獨立' (혈서로 전해지나 피 표현을 피하려 먹색으로 연출)."""
    W, H = 1536, 1024; n1 = noise(1.6, 1, 40, 200, n=2048)[:H, :W]; n2 = noise(.6, 40, 700, 201, n=2048)[:H, :W]; im = Image.new('RGB', (W, H), (214, 205, 184)); d = ImageDraw.Draw(im); cx, cy, r = W // 2, H // 2, 205; import math; a0 = -33
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 180 + a0 * -1 - 66, 360 - a0 - 66, fill=(140, 48, 40)); d.pieslice((cx - r, cy - r, cx + r, cy + r), -a0 - 66, 180 - a0 - 66, fill=(38, 52, 92)); u = math.radians(-a0 - 66); q = r / 2; x1, y1 = cx - math.cos(u) * q, cy - math.sin(u) * q; x2, y2 = cx + math.cos(u) * q, cy + math.sin(u) * q; d.ellipse((x1 - q, y1 - q, x1 + q, y1 + q), fill=(140, 48, 40)); d.ellipse((x2 - q, y2 - q, x2 + q, y2 + q), fill=(38, 52, 92))
    def tri(x, y, ang, pat):
        g = Image.new('RGBA', (300, 300), (0, 0, 0, 0)); e = ImageDraw.Draw(g)
        for i, p in enumerate(pat):
            yy = 95 + i * 42
            if p: e.rectangle((75, yy, 225, yy + 26), fill=(34, 31, 29, 235))
            else: e.rectangle((75, yy, 141, yy + 26), fill=(34, 31, 29, 235)); e.rectangle((159, yy, 225, yy + 26), fill=(34, 31, 29, 235))
        g = g.rotate(ang, resample=Image.BICUBIC); im.paste(g, (int(x - 150), int(y - 150)), g)
    tri(cx - 400, cy - 265, 56, (1, 1, 1)); tri(cx + 400, cy + 265, 56, (0, 0, 0)); tri(cx + 400, cy - 265, -56, (0, 1, 0)); tri(cx - 400, cy + 265, -56, (1, 0, 1))
    for i, ch in enumerate('大韓獨立'): d.text((cx - 250 + i * 167 + [0, 4, -5, 3][i], 895 + [0, 8, -6, 5][i]), ch, font=f(140, 'han'), fill=(36, 28, 26), anchor='mm')
    im = im.filter(ImageFilter.GaussianBlur(1.1)); a = np.asarray(im).astype(float) / 255; w = np.sin(np.arange(W) * 2 * np.pi / 5)[None] * .012 + np.sin(np.arange(H) * 2 * np.pi / 5)[:, None] * .012; a = a * (1 + .05 * n1 + .03 * n2 + w)[..., None] * (1 - .16 * ss(1., 2.4, n1))[..., None]; Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).save(f'{OUT}/flag.jpg', quality=90)
if __name__ == '__main__':
    slabs(); plaster('plaster', (.68, .60, .44), 10); plaster('trim', (.74, .72, .66), 15, .6); stone(); wood('wood', (.27, .185, .12), 50); wood('woodgreen', (.30, .22, .15), 52, 6, (.115, .20, .165), .35); wood('floor', (.24, .165, .11), 56, 7); brick(); gravel(); metal('black', (.050, .052, .056), 62, .16, .34); metal('iron', (.105, .115, .115), 64, .35, .5); metal('carriage', (.085, .155, .115), 66, .06, .30); metal('carriageblue', (.075, .105, .185), 68, .05, .28); roof(); misc(); signs(); railmap(); flagcloth(); print('ok')
