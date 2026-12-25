import * as THREE from 'three';
import { QUALITY } from './gfx/pipeline';
import { World } from './world/world';
import { lookStation } from './world/look';
import { populate } from './world/populate';
/** 장면 확인: ?shot=1&cam=&look=&fov=&train=z */
export async function shot(q: URLSearchParams) {
  const W = +(q.get('w') ?? 1280), H = +(q.get('h') ?? 720); const w = new World(document.getElementById('gl') as HTMLCanvasElement, { ...QUALITY[q.get('q') ?? 'high'] }); w.size(W, H); await w.load(); lookStation(w.pl);
  const S = populate(w, { phase: q.get('phase') ?? 'start' }); void S; const cam = new THREE.PerspectiveCamera(+(q.get('fov') ?? 40), W / H, .08, 400); const v = (k: string, d: string) => new THREE.Vector3(...(q.get(k) ?? d).split(',').map(Number)); cam.position.copy(v('cam', '-2.2,1.72,45.2')); cam.lookAt(v('look', '-.6,1.45,30')); w.focusPt.copy(cam.position); w.pl.shadowCenter.copy(v('sc', q.get('look') ?? '-.6,1.45,38')); if (q.has('train')) { w.train.setZ(+q.get('train')!); w.trainSteam(.3, .6); } if (q.has('dof')) { const d = q.get('dof')!.split(',').map(Number); w.pl.post.dofFocus = d[0]; w.pl.post.dofRange = d[1]; w.pl.post.dofNear = d[2] ?? 1; }
  for (let i = 0; i < +(q.get('pre') ?? 240); i++) w.tick(1 / 20); w.render(cam); const t0 = performance.now(); w.render(cam); const px = new Uint8Array(4); const gl = w.pl.r.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); console.log('frame', Math.round(performance.now() - t0), 'ms', 'tris', w.pl.r.info.render.triangles, 'calls', w.pl.r.info.render.calls); (window as any).__ready = true;
}
