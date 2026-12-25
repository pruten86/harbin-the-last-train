import * as THREE from 'three';
import type { World } from './world';
import type { Actor } from '../chars/crowd';
const R = (s: number) => () => (s = (s * 16807) % 2147483647) / 2147483647;
export interface Pop { ahn: Actor; guards: Actor[]; crowd: Actor[]; honor: Actor[]; band: Actor[]; officer: Actor[]; vip: Record<string, Actor>; }
const TINT = [[1, 1, 1], [1.25, 1.2, 1.1], [.8, .85, 1], [1.4, 1.2, 1], [.7, .7, .75], [1.1, 1.25, 1.1]] as const;
/** 군중 묶음: 중심 주변에 자연스럽게 모아 세운다 */
export function cluster(w: World, r: () => number, cx: number, cz: number, n: number, rad: number, types: string[], face?: THREE.Vector3): Actor[] { const out: Actor[] = []; let tries = 0; while (out.length < n && tries++ < 400) { const a = r() * 6.283, d = Math.sqrt(r()) * rad; const x = cx + Math.cos(a) * d * 1.0, z = cz + Math.sin(a) * d * 1.25; if (out.some(o => Math.hypot(o.pos.x - x, o.pos.z - z) < .62)) continue; const t = types[Math.floor(r() * types.length)]; const C = w.cast.types[t].clips; const pool = t === 'kimono' || t === 'lady' ? ['idleB', 'look', 'listen'] : ['idleA', 'idleB', 'idleC', 'idleD', 'look', 'talk', 'listen', 'idleC', 'idleA']; const clip = pool.filter(c => C[c])[Math.floor(r() * pool.filter(c => C[c]).length)]; const yaw = face ? Math.atan2(face.x - x, face.z - z) + (r() - .5) * .9 : Math.atan2(cx - x, cz - z) + (r() - .5) * 1.6; const act = w.cast.spawn(t, x, z, yaw, { scale: .965 + r() * .07 }); const k = TINT[Math.floor(r() * TINT.length)], b = .85 + r() * .3; act.tint.setRGB(k[0] * b, k[1] * b, k[2] * b); act.play(clip, { fade: 0, t: r() * 5, speed: .85 + r() * .3 }); out.push(act); } return out; }
export function populate(w: World, o: { phase: string }): Pop {
  w.cast.clear(); const r = R(4242); const P: Pop = { ahn: w.cast.spawn('ahn', -1.95, 43.3, Math.PI - .10), guards: [], crowd: [], honor: [], band: [], officer: [], vip: {} }; void o;
  const guard = (x: number, z: number, yaw: number, clip = 'guardIdle', t = r() < .3 ? 'guard2' : 'guard') => { const a = w.cast.spawn(t, x, z, yaw, { scale: .98 + r() * .05 }); a.tint.setRGB(.92 + r() * .16, .92 + r() * .14, .92 + r() * .14); a.play(clip, { fade: 0, t: r() * 5 }); P.guards.push(a); return a; };
  guard(1.75, 38.3, -.42, 'attention', 'guard'); guard(4.3, 36.4, -.8, 'attention', 'guard'); guard(4.4, 33.9, -.9, 'attention', 'guard2'); guard(4.4, 31.6, -.9, 'attention', 'guard'); guard(-6.9, 33.0, .8, 'guardIdle'); guard(1.1, 26.8, -.2, 'guardWalk', 'guard2'); guard(4.4, 22, -1.2, 'guardIdle'); guard(-1.5, 12, .1, 'guardWalk');
  for (let i = 0; i < 9; i++) { const a = w.cast.spawn(i % 4 === 3 ? 'guard2' : 'guard', 4.9, 16 - i * 1.6, -Math.PI / 2, { scale: .99 + r() * .03 }); a.play('attention', { fade: 0, t: r() * 4 }); P.honor.push(a); }
  const J = ['gentA', 'gentD', 'gentA', 'kimono', 'gentD'], E = ['gentB', 'gentC', 'lady', 'gentC', 'gentB'], M = [...J, ...E, 'merchant'];
  P.crowd.push(...cluster(w, r, -1.0, 36.6, 5, 1.25, J), ...cluster(w, r, -.2, 33.4, 6, 1.4, ['gentA', 'gentD', 'kimono', 'gentB', 'kimono']), ...cluster(w, r, -4.9, 37.4, 4, 1.1, ['gentC', 'lady', 'gentB', 'merchant']), ...cluster(w, r, 1.3, 31.6, 6, 1.7, M), ...cluster(w, r, -3.2, 29.0, 6, 1.7, E), ...cluster(w, r, .2, 22.6, 8, 2.2, M), ...cluster(w, r, -4.6, 18.2, 5, 1.4, J), ...cluster(w, r, 1.6, 8, 8, 2.4, M));
  const of = w.cast.spawn('officer', .9, 33.6, .35); of.play('officer', { fade: 0 }); P.officer.push(of);
  return P;
}
