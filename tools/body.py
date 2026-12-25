"""MakeHuman CC0 몸을 우리 게임 골격(항등 회전 바인드 포즈)으로 바꾼다. 단위 m, +Y 위, +Z 앞."""
import numpy as np, mhdata as mh
from scipy.spatial import cKDTree

BONES = [('hips', None), ('spine1', 'hips'), ('spine2', 'spine1'), ('chest', 'spine2'), ('neck', 'chest'), ('head', 'neck'), ('jaw', 'head'),
         ('eyeL', 'head'), ('eyeR', 'head')]
for s in 'LR':
    BONES += [(f'clav{s}', 'chest'), (f'uparm{s}', f'clav{s}'), (f'forearm{s}', f'uparm{s}'), (f'hand{s}', f'forearm{s}'),
              (f'idxA{s}', f'hand{s}'), (f'idxB{s}', f'idxA{s}'), (f'finA{s}', f'hand{s}'), (f'finB{s}', f'finA{s}'),
              (f'thA{s}', f'hand{s}'), (f'thB{s}', f'thA{s}'),
              (f'thigh{s}', 'hips'), (f'shin{s}', f'thigh{s}'), (f'foot{s}', f'shin{s}'), (f'toe{s}', f'foot{s}')]
for i in range(8): BONES += [(f'sk{i}a', 'hips'), (f'sk{i}b', f'sk{i}a')]
BONES += [('prop', None)]
BI = {n: i for i, (n, _) in enumerate(BONES)}
PAR = [-1 if p is None else BI[p] for _, p in BONES]

def _map(n):
    s = n[-1] if n[-2:] in ('.L', '.R') else ''
    b = n[:-2] if s else n
    if b in ('root', 'pelvis', 'spine05'): return 'hips'
    if b == 'spine04': return 'spine1'
    if b == 'spine03': return 'spine2'
    if b in ('spine02', 'spine01', 'breast'): return 'chest'
    if b.startswith('neck'): return 'neck'
    if b in ('clavicle', 'shoulder01'): return 'clav' + s
    if b.startswith('upperarm'): return 'uparm' + s
    if b.startswith('lowerarm'): return 'forearm' + s
    if b == 'wrist' or b.startswith('metacarpal'): return 'hand' + s
    if b == 'finger1-1': return 'thA' + s
    if b in ('finger1-2', 'finger1-3'): return 'thB' + s
    if b == 'finger2-1': return 'idxA' + s
    if b in ('finger2-2', 'finger2-3'): return 'idxB' + s
    if b.startswith('finger'): return ('finA' if b.endswith('-1') else 'finB') + s
    if b.startswith('upperleg'): return 'thigh' + s
    if b.startswith('lowerleg'): return 'shin' + s
    if b == 'foot': return 'foot' + s
    if b.startswith('toe'): return 'toe' + s
    if b == 'jaw' or b.startswith('tongue') or b in ('oris01', 'oris02', 'special04') or b.startswith('oris06.') or b.startswith('oris07'): return 'jaw'
    if b.startswith('oris06') and s: return 'jaw'
    return 'head'

def base_weights():
    m, a = mh.base(); W = np.zeros((m['vertexCount'], len(BONES)), np.float64)
    names = [BI[_map(b['name'])] for b in m['bones']]
    o = a['wOff'].astype(np.int64); vi = np.repeat(np.arange(len(o) - 1), np.diff(o))
    np.add.at(W, (vi, np.array(names)[a['wBone']]), a['wVal'])
    s = W.sum(1, keepdims=True); s[s == 0] = 1
    return W / s

def rotz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def roty(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rotx(a):
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

def align(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)

class Body:
    def __init__(s, macro, face=None, arm_down=None, expr=None):
        macro = dict(macro); H = macro.pop('H', None)
        if H:  # 목표 키(m)에 맞는 height 값을 선형으로 찾는다
            h = lambda v: np.ptp(mh.morph(mh.macro(**{**macro, 'height': v}))[:13380, 1]) * .1
            h0 = h(.5); v1 = .6 if H > h0 else .4; macro['height'] = float(np.clip(.5 + (H - h0) / (h(v1) - h0) * (v1 - .5), .05, .95))
        w = mh.macro(**macro); w.update(face or {})
        P = mh.morph(w); s.w = w
        # 데이터에 섞인 튄 정점 보정: 이웃 평균에서 2cm 이상 벗어난 머리 정점
        F0 = mh.base()[1]['faceVerts']; F0 = F0[(F0 < 13380).all(1)]
        for _ in range(2):
            A = np.zeros_like(P); n = np.zeros(len(P))
            for k in (1, 3): np.add.at(A, F0.ravel(), P[np.roll(F0, -k, 1).ravel()]); np.add.at(n, F0.ravel(), 1)
            m = A / np.maximum(n, 1)[:, None]; d = np.linalg.norm(P - m, axis=1); hd = np.zeros(len(P), bool); hd[:13380] = P[:13380, 1] > P[:13380, 1].max() - 2.6; bad = hd & (n > 0) & (d > .17); P[bad] = m[bad]
        P = P * .1; P[:, 1] -= P[:13380, 1].min()
        s.W = base_weights()
        # 바인드 포즈: 팔은 몸 옆으로, 다리는 곧게
        ar = np.radians(15 if arm_down is None else arm_down)
        for sd, sg in (('L', 1), ('R', -1)):
            names = lambda ks: [BI[k + sd] for k in ks]
            hand = ['hand', 'idxA', 'idxB', 'finA', 'finB', 'thA', 'thB']
            for ks, a_, b_, tgt in ((['uparm', 'forearm'] + hand, 'uparm', 'forearm', [sg * np.sin(ar), -np.cos(ar), -.02]),
                                    (['forearm'] + hand, 'forearm', 'hand', [sg * np.sin(ar * .75), -np.cos(ar), .20]),
                                    (['thigh', 'shin', 'foot', 'toe'], 'thigh', 'shin', [sg * .035, -1, .01]),
                                    (['shin', 'foot', 'toe'], 'shin', 'foot', [sg * .02, -1, -.05]),
                                    (['foot', 'toe'], 'foot', 'toe', None)):
                J = s._j(P); o = J[a_ + sd]; d = J[b_ + sd] - o
                if tgt is None:  # 발끝은 12도 바깥
                    yaw = np.arctan2(d[0], d[2]); R = roty(sg * np.radians(10) - yaw)
                    fl = np.arctan2(-(d[1]), np.hypot(d[0], d[2]))
                else: R = align(d, np.array(tgt))
                wt = s.W[:, names(ks)].sum(1, keepdims=True); P = P * (1 - wt) + ((P - o) @ R.T + o) * wt
        # 발바닥을 바닥에 맞춘다
        for sd in 'LR':
            J = s._j(P); o = J['foot' + sd]; wt = s.W[:, [BI['foot' + sd], BI['toe' + sd]]].sum(1, keepdims=True); f = np.where(wt[:13380, 0] > .9)[0]
            q = P[f]; heel = q[q[:, 2] < np.percentile(q[:, 2], 15)][:, 1].min(); ball = q[np.abs(q[:, 2] - J['toe' + sd][2]) < .03][:, 1].min()
            R = rotx(np.arctan2(ball - heel, .14)); P = P * (1 - wt) + ((P - o) @ R.T + o) * wt
        P[:, 1] -= P[:13380, 1].min(); J = s._j(P)
        s.P = P; s.J = J
        s.height = P[:13380, 1].max()
        m, a = mh.base(); s.F = a['faceVerts']; s.FUV = a['faceUVs']; s.UV = a['uvs']
        s.nrm = s._normals(P)

    def _j(s, P):
        q = mh.joints(P); h = lambda n: q[n + '____head']; J = {}
        J['hips'] = h('root'); J['spine1'] = h('spine04'); J['spine2'] = h('spine03'); J['chest'] = h('spine02'); J['neck'] = h('neck01')
        J['head'] = h('head'); J['jaw'] = h('jaw'); J['eyeL'] = h('eye.L'); J['eyeR'] = h('eye.R')
        for sd in 'LR':
            e = '.' + sd
            J['clav' + sd] = h('clavicle' + e); J['uparm' + sd] = h('upperarm01' + e); J['forearm' + sd] = h('lowerarm01' + e); J['hand' + sd] = h('wrist' + e)
            J['idxA' + sd] = h('finger2-1' + e); J['idxB' + sd] = h('finger2-2' + e); J['finA' + sd] = h('finger3-1' + e) * .5 + h('finger4-1' + e) * .5
            J['finB' + sd] = h('finger3-2' + e) * .5 + h('finger4-2' + e) * .5; J['thA' + sd] = h('finger1-1' + e); J['thB' + sd] = h('finger1-2' + e)
            J['thigh' + sd] = h('upperleg01' + e); J['shin' + sd] = h('lowerleg01' + e); J['foot' + sd] = h('foot' + e); J['toe' + sd] = h('toe2-1' + e)
        J['prop'] = np.zeros(3)
        return J

    def _normals(s, P):
        F = s.F; n = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]]); N = np.zeros_like(P)
        for k in range(4): np.add.at(N, F[:, k], n)
        l = np.linalg.norm(N, axis=1, keepdims=True); l[l == 0] = 1
        return N / l

    def set_skirt(s, top_y, mid_y, rad=.16, cz=0.):
        for i in range(8):
            a = i * np.pi / 4
            s.J[f'sk{i}a'] = np.array([np.sin(a) * rad, top_y, cz + np.cos(a) * rad])
            s.J[f'sk{i}b'] = np.array([np.sin(a) * rad * 1.15, mid_y, cz + np.cos(a) * rad * 1.15])

    def joint_array(s): return np.array([s.J[n] for n, _ in BONES])

    def wsum(s, names): return s.W[:, [BI[n] for n in names]].sum(1)

def top4(W):
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
    return i, w
