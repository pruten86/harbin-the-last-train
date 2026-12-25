"""CC0 MakeHuman 데이터(ara3d-data 패키지로 재배포된 것) 로더. numpy만 사용한다."""
import gzip, json, struct, os, numpy as np
ROOT = os.environ.get('MH_DATA', os.path.join(os.path.dirname(os.path.abspath(__file__)), '.data', 'mh'))
T = {'Uint32Array': np.uint32, 'Uint16Array': np.uint16, 'Uint8Array': np.uint8, 'Float32Array': np.float32, 'Int16Array': np.int16}

def load_pack(path):
    b = gzip.open(path).read()
    assert b[:4] == b'MHP1'
    n = struct.unpack('<I', b[4:8])[0]
    h = json.loads(b[8:8 + n])
    base = (8 + n + 3) & ~3
    out = {}
    for a in h['arrays']:
        out[a['name']] = np.frombuffer(b, T[a['type']], a['length'], base + a['offset']).copy()
    return h['meta'], out

_base = None
def base():
    global _base
    if _base is None:
        m, a = load_pack(f'{ROOT}/base.pack')
        a['positions'] = a['positions'].reshape(-1, 3).astype(np.float64)
        a['uvs'] = a['uvs'].reshape(-1, 2)
        a['faceVerts'] = a['faceVerts'].reshape(-1, 4).astype(np.int64)
        a['faceUVs'] = a['faceUVs'].reshape(-1, 4).astype(np.int64)
        _base = (m, a)
    return _base

_tc = {}
def target(name):
    """name: 'nose/nose-point-up' 형식. (idx, delta) 반환, 단위 데시미터."""
    if name in _tc: return _tc[name]
    cat, t = name.split('/', 1)
    f = 'expression-units' if cat == 'expression' else name.replace('/', '_')
    m, a = load_pack(f'{ROOT}/web/targets/{f}.pack')
    s, n, sc = m['targets'][name]
    d = np.stack([(a[c + 'lo'][s:s + n].astype(np.int32) | (a[c + 'hi'][s:s + n].astype(np.int32) << 8)).astype(np.uint16) for c in 'xyz'], 1)
    # format 2: 인덱스와 값이 모두 차분 부호화되어 있다
    d = np.cumsum(d.astype(np.int64), 0).astype(np.uint16).astype(np.int16) * sc
    idx = np.cumsum(a['idx'][s:s + n].astype(np.int64)) & 0xffff
    _tc[name] = (idx, d)
    return _tc[name]

def macro(gender='male', age=30, muscle=.5, weight=.5, height=.5, asian=1., caucasian=0.):
    """MakeHuman 매크로 가중치. age: 25(young)~90(old). muscle/weight/height 0..1."""
    old = np.clip((age - 25) / 65, 0, 1); ages = {'young': 1 - old, 'old': old}
    def tri(v, lo, mid, hi):
        return {lo: max(0, 1 - 2 * v), mid: 1 - abs(2 * v - 1), hi: max(0, 2 * v - 1)}
    mu = tri(muscle, 'minmuscle', 'averagemuscle', 'maxmuscle'); we = tri(weight, 'minweight', 'averageweight', 'maxweight')
    he = {'minheight': max(0, 1 - 2 * height), 'maxheight': max(0, 2 * height - 1)}
    W = {}
    for a, wa in ages.items():
        for e, we_ in (('asian', asian), ('caucasian', caucasian)):
            W[f'macrodetails/{e}-{gender}-{a}'] = wa * we_
        for m, wm in mu.items():
            for w, ww in we.items():
                W[f'macrodetails/universal-{gender}-{a}-{m}-{w}'] = wa * wm * ww
                for h, wh in he.items():
                    W[f'macrodetails/height/{gender}-{a}-{m}-{w}-{h}'] = wa * wm * ww * wh
    return {k: v for k, v in W.items() if v > 1e-4}

def morph(weights):
    m, a = base(); P = a['positions'].copy()
    for k, w in weights.items():
        if abs(w) < 1e-4: continue
        i, d = target(k); np.add.at(P, i, d * w)
    return P

def fit(kind_id, P):
    """프록시(옷, 눈, 머리 등)를 변형된 몸에 맞춘다."""
    m, a = load_pack(f'{ROOT}/proxies/{kind_id}.pack')
    r = a['refs'].reshape(-1, 3).astype(np.int64); w = a['weights'].reshape(-1, 3); o = a['offsets'].reshape(-1, 3)
    sc = np.ones(3)
    if m.get('scale'):
        for i, (v1, v2, den) in enumerate(m['scale']): sc[i] = abs(P[v1][i] - P[v2][i]) / den
    V = (P[r] * w[..., None]).sum(1) + o * sc
    fs = a['faceSizes'].astype(np.int64); off = np.concatenate([[0], np.cumsum(fs)])
    faces = [a['faceVerts'][off[i]:off[i + 1]].astype(int).tolist() for i in range(len(fs))]
    fuv = [a['faceUVs'][off[i]:off[i + 1]].astype(int).tolist() for i in range(len(fs))]
    return dict(meta=m, V=V, faces=faces, fuv=fuv, uvs=a['uvs'].reshape(-1, 2), refs=r, w=w, delete=a.get('deleteVerts'))

def joints(P):
    m, _ = base()
    return {k: P[v].mean(0) for k, v in m['joints'].items()}
