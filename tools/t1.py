import sys,time; t0=time.time()
from garments import *
B=Body(dict(age=31,muscle=.55,weight=.5,height=.52)); T=TorsoField(B); print(B.height)
P,th=torso_grid(B,T,hem=.50,flare=.33); print('grid',time.time()-t0)
P2=sim_torso(B,P,B.J['uparmL'][1]-.02); print('sim',time.time()-t0, np.abs(P2-P).max())
S=sleeve_grid(B,'L'); S2=sim_sleeve(B,'L',S,shrink=-.05); print('sleeve',time.time()-t0)
np.savez('.data/t1.npz',P=P,P2=P2,S=S,S2=S2)
bf=B.F[(B.F<13380).all(1)]; bv=B.P[:13380]
g=lambda Q:(Q.reshape(-1,3),cs.grid_faces(*Q.shape[:2],False))
m=S2*[-1,1,1]
for n,c in (('f',(0.9,1.1,3.0)),('b',(-.9,1.2,-3.0))):
    cs.preview([(bv,bf,(.6,.42,.33)),(*g(P2),(.12,.12,.14)),(*g(S2),(.12,.12,.14)),(*g(m),(.12,.12,.14))],f'/tmp/claude-0/s/669685007197/scratchpad/p_{n}.png',cam=c,samples=16)
print(time.time()-t0)
