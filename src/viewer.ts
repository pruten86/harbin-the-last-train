import * as THREE from 'three';
import { Pipeline, QUALITY, L_REFL } from './gfx/pipeline';
import { makeMat } from './gfx/material';
import { Cast } from './chars/crowd';
import { CLIPS } from './chars/clips';
/** 캐릭터/동작 확인용 화면: ?viewer=ahn&clip=walk&t=0.3&cam=x,y,z&look=x,y,z&fov=30&n=4 */
export async function viewer(q: URLSearchParams) {
  const W = +(q.get('w') ?? 1280), H = +(q.get('h') ?? 720); const pl = new Pipeline(document.getElementById('gl') as HTMLCanvasElement, { ...QUALITY.high }); pl.setSize(W, H); pl.useRefl = false;
  const scene = new THREE.Scene(); const g = new THREE.Mesh(new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2), makeMat({ color: 0x6a6660, rough: .9 })); scene.add(g); void L_REFL;
  const names = q.get('viewer')!.split(','); const clips = (q.get('clip') ?? 'idleA').split(','); const cast = new Cast(); await cast.load('assets/chars', Object.fromEntries(names.map(n => [n, [...new Set(clips)]]))); scene.add(cast.group);
  const n = Math.max(names.length, clips.length, +(q.get('n') ?? 1)); const sp = +(q.get('sp') ?? 1); const ya = (q.get('yaw') ?? '0').split(',').map(Number); const ts = (q.get('t') ?? '0').split(',').map(Number);
  for (let i = 0; i < n; i++) { const a = cast.spawn(names[i % names.length], (i - (n - 1) / 2) * sp, 0, ya[i % ya.length] * Math.PI / 180); a.clip = clips[i % clips.length]; a.t = ts[i % ts.length]; a.forceLod = q.has('lod') ? +q.get('lod')! : -1; if (!CLIPS[a.clip]) throw new Error(a.clip); }
  const cam = new THREE.PerspectiveCamera(+(q.get('fov') ?? 30), W / H, .05, 200); const c = (q.get('cam') ?? '0,1.3,4').split(',').map(Number), l = (q.get('look') ?? '0,1,0').split(',').map(Number); cam.position.set(c[0], c[1], c[2]); cam.lookAt(l[0], l[1], l[2]);
  const { G } = await import('./gfx/globals'); const sd = (q.get('sun') ?? '.5,.5,.8').split(',').map(Number); G.uSunDir.value.set(sd[0], sd[1], sd[2]).normalize(); G.uFog.value.x = .01; pl.post.vol = 0; pl.shadowCenter.set(0, 1, 0); pl.shadowNear = 3; pl.post.exposure = +(q.get('ex') ?? 1.1);
  cast.update(cam); pl.render(scene, cam, null, 1); cast.update(cam); pl.render(scene, cam, null, 1); (window as any).__ready = true;
}
