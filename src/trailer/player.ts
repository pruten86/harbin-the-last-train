import { QUALITY } from '../gfx/pipeline';
import { World, CAST_CLIPS } from '../world/world';
import { Hud, loadFonts } from '../game/hud';
import { Director, FPS, TOTAL } from './director';
/** 프레임을 여러 프로세스가 나눠 그려도 같은 결과가 나오도록 난수를 고정한다 */
export function seedRandom(s: number) { let x = (s * 48271 + 11) % 2147483647; Math.random = () => (x = (x * 16807) % 2147483647) / 2147483647; }
/** ?trailer=1 : 실시간 재생. &cap=1 : 렌더링 스크립트가 프레임 단위로 구동 */
export async function trailer(q: URLSearchParams) {
  const gl = document.getElementById('gl') as HTMLCanvasElement, hv = document.getElementById('hud') as HTMLCanvasElement; const cap = q.has('cap'); if (cap) seedRandom(1); const W = +(q.get('w') ?? (cap ? 1920 : innerWidth)), H = +(q.get('h') ?? (cap ? 1080 : innerHeight)); const Q = { ...QUALITY[q.get('q') ?? (cap ? 'trailer' : 'high')] }; if (q.has('scale')) Q.scale = +q.get('scale')!; const w = new World(gl, Q); w.size(W, H); const hud = new Hud(hv); hud.size(W, H); await loadFonts(); await w.load(() => {}, CAST_CLIPS); const d = new Director(w); if (cap) d.onShot = i => seedRandom(i + 2); d.cam.aspect = W / H;
  const render = (f: number) => { d.go(f); d.cam.aspect = W / H; d.cam.updateProjectionMatrix(); w.pl.post.fade = Math.min(1, d.fade); w.render(d.cam); d.draw(hud, f); };
  if (cap) { const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d', { alpha: false })!; (window as any).__shots = d.shots.map(s => ({ a: Math.round(s.a * FPS), b: Math.round(s.b * FPS), name: s.name })); (window as any).__frame = async (f: number, url?: string) => { const t0 = performance.now(); render(f); x.drawImage(gl, 0, 0); x.drawImage(hv, 0, 0); const b = await new Promise<Blob>(r => c.toBlob(v => r(v!), 'image/jpeg', .95)); if (url) await fetch(url + '?f=' + f, { method: 'POST', body: b }); return Math.round(performance.now() - t0); }; (window as any).__ready = true; return; }
  const a = new Audio('assets/audio/trailer_mix.mp3'); const off = +(q.get('t') ?? 0); let t0 = -1; const start = () => { if (t0 >= 0) return; t0 = performance.now() - off * 1000; a.currentTime = off; a.play().catch(() => {}); }; addEventListener('pointerdown', start); addEventListener('keydown', start); const loop = () => { requestAnimationFrame(loop); const f = Math.min(TOTAL - 1, Math.max(0, Math.floor((t0 < 0 ? off : (performance.now() - t0) / 1000) * FPS))); if (f !== d.f || t0 < 0) render(f); }; loop(); (window as any).__ready = true;
}
