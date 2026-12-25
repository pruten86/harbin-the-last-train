import * as THREE from 'three';
import { G } from '../gfx/globals';
import type { World } from '../world/world';
import type { Stage } from '../world/stage';
import type { Hero } from '../chars/hero';
import { sst } from '../chars/rig';
import { TEXT } from '../text';
import { F_KR, F_LAT, F_TITLE, PAPER, PAPER_DIM, type Hud } from './hud';
import type { Game } from './game';
import type { Actor } from '../chars/crowd';

/** 의거 장면의 시간표(초). 게임은 플레이어의 첫 발이 0초다. */
export const SHOTS = [0, 1.05, 1.95, 3.15, 3.85, 4.5];
export const SHOUTS = [7.2, 9.1, 11.0];
const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
/** 총성부터 체포까지의 연출. 게임과 트레일러가 함께 쓴다. */
export class Climax {
  fired = 0; seizers: Actor[] = []; flash = 0; origin = V(HX, 0, HZ); yaw0 = 1.0; dropped = false; scattered = false;
  constructor(public w: World, public st: Stage, public hero: Hero, public onShot: (i: number) => void = () => {}, public onShout: (i: number) => void = () => {}) {}
  /** t 시점의 연출을 한 걸음 진행 */
  tick(t: number, dt: number) {
    const h = this.hero, p = h.p, a = h.a, S = this.st; h.p.speed *= Math.exp(-dt * 6); const face = Math.atan2(S.ito.pos.x - a.pos.x, S.ito.pos.z - a.pos.z); if (this.fired === 0) this.yaw0 = face; const aim = this.fired < 3 ? this.yaw0 : this.yaw0 - .16; let d = Math.atan2(Math.sin(aim - a.yaw), Math.cos(aim - a.yaw)); if (t < 5.4) a.yaw += d * Math.min(1, dt * 7);
    while (this.fired < SHOTS.length && t >= SHOTS[this.fired]) { const i = this.fired++; h.recoil = 1; this.flash = 1; G.uFlashP.value.copy(h.muzzle); this.w.fx.burst({ p: h.muzzle.clone(), d: V(Math.sin(a.yaw), .05, Math.cos(a.yaw)), speed: 2.6, spread: .18, s0: .07, s1: .62, life: 1.5, a: .34, buoy: .16, drag: 3.2 }, 9); this.onShot(i); if (i === 0) { S.itoState = 'hit'; } if (i === 1) { S.scatter(S.ito.pos.clone()); this.scattered = true; } }
    this.flash = Math.max(0, this.flash - dt * 9); G.uFlash.value.set(1, .74, .42, this.flash * 9);
    p.draw = t < 5.6 ? 1 : Math.max(0, p.draw - dt * 1.6); p.aim = t < 5.0 ? 1 : Math.max(0, p.aim - dt * 1.3); p.handIn = 0; p.look *= Math.exp(-dt * 4); p.lookP *= Math.exp(-dt * 4);
    // 이토 일행: 첫 발 뒤에는 수행원들이 에워싸고, 증기가 시야를 가린다
    if (this.fired > 0) { const I = S.ito; if (t > .55) I.visible = false; const ring = [S.kok, ...S.aides]; ring.forEach((q, i) => { const an = i * 1.5 + .4; const tx = I.pos.x + Math.cos(an) * .55, tz = I.pos.z + Math.sin(an) * .55; q.pos.x += (tx - q.pos.x) * Math.min(1, dt * 1.6); q.pos.z += (tz - q.pos.z) * Math.min(1, dt * 1.6); S.face(q, Math.atan2(I.pos.x - q.pos.x, I.pos.z - q.pos.z), dt, 5); if (q.clip !== 'flinch') q.play('flinch', { fade: .15 }); else if (q.t > 1.4) q.t = 1.4; }); if (Math.floor(t * 14) !== Math.floor((t - dt) * 14) && t < 7) this.w.fx.burst({ p: V(I.pos.x + (this.w.fx.rnd() - .5) * 1.8, .35, I.pos.z + (this.w.fx.rnd() - .5) * 1.8), speed: .5, spread: .9, s0: .6, s1: 2.6, life: 3.4, a: .30, buoy: .28, drag: 1 }, 1); S.escort.play('flinch', { fade: .1 }); if (S.escort.t > 1.2 && t < 3) S.escort.t = 1.2; }
    // 외침
    const sh = Math.max(...SHOUTS.map(s => sst(s - .55, s, t) * (1 - sst(s + 1.05, s + 1.6, t)))); p.shout = Math.max(sh, t > SHOUTS[0] && t < SHOUTS[2] ? .55 : 0) * (t > 13 ? 0 : 1); for (let i = 0; i < SHOUTS.length; i++) if (t - dt < SHOUTS[i] && t >= SHOUTS[i]) { this.onShout(i); this.w.fx.burst({ p: h.mouth.clone(), d: V(Math.sin(a.yaw), .1, Math.cos(a.yaw)), speed: 1.3, spread: .2, s0: .07, s1: .8, life: 2, a: .26, buoy: .1, drag: 1.5 }, 9); }
    // 체포: 달아나지 않는다
    if (t > 11.2) { if (!this.seizers.length) { for (let i = 0; i < 2; i++) { const g = this.w.cast.spawn('guard', a.pos.x - 3.4 + i * .3, a.pos.z + (i ? -3.2 : 3.4), 0); g.play('run', { fade: 0 }); this.seizers.push(g); } } const fx = Math.sin(a.yaw), fz = Math.cos(a.yaw); this.seizers.forEach((g, i) => { const s = i ? -1 : 1; const tx = a.pos.x + fz * s * .56 - fx * .20, tz = a.pos.z - fx * s * .56 - fz * .20; const dx = tx - g.pos.x, dz = tz - g.pos.z, L = Math.hypot(dx, dz); if (L > .12) { const v = Math.min(L, 3.1 * dt); g.pos.x += dx / L * v; g.pos.z += dz / L * v; g.yaw = Math.atan2(dx, dz); g.play('run'); } else { S.face(g, a.yaw + s * -.5, dt, 7); g.play('guardAlert', { fade: .25 }); } }); p.seized = Math.max(0, Math.min(1, (t - 12.6) / .9)); }
  }
}
const HX = .1, HZ = -8.2;
/** 컷별 카메라. t는 Climax 시간 */
export function climaxCam(cam: THREE.PerspectiveCamera, t: number, hero: Hero, ito: THREE.Vector3, w: World) {
  const a = hero.a, P = w.pl.post; const f = V(Math.sin(a.yaw), 0, Math.cos(a.yaw)), r = V(-f.z, 0, f.x); const at = (df: number, dr: number, y: number) => a.pos.clone().addScaledVector(f, df).addScaledVector(r, dr).setY(y); const k = hero.recoil * .018; let fov = 36; cam.up.set(0, 1, 0); P.dofNear = .35;
  if (t < .55) return false; if (t < 2.5) { const e = (t - .55) / 1.95; cam.position.copy(at(2.35 - e * .15, 1.15, 1.42)); cam.lookAt(at(.25, -.05, 1.44)); fov = 31; P.dofFocus = 2.5; P.dofRange = .8; } // 정면 비스듬히
  else if (t < 5.4) { const e = (t - 2.5) / 2.9; cam.position.copy(at(-3.4 - e * .5, 2.1, 1.75 + e * .1)); cam.lookAt(at(4.5, -.2, 1.15)); fov = 44; P.dofFocus = 6; P.dofRange = .2; } // 어깨 뒤 넓게: 흩어지는 군중
  else if (t < 11.1) { const e = (t - 5.4) / 5.7; cam.position.copy(at(2.25 - e * .45, .62 - e * .22, 1.18 + e * .10)); cam.lookAt(at(0, .02, 1.60)); fov = 34; P.dofFocus = 2.0; P.dofRange = .85; } // 정면 낮은 각도: 외침
  else { const e = Math.min(1, (t - 11.1) / 5); cam.position.copy(at(4.1 + e * 1.0, 1.7, 1.35 + e * .35)); cam.lookAt(at(0, 0, 1.25)); fov = 33; P.dofFocus = 4.4 + e; P.dofRange = .5; }
  cam.position.y += k * Math.sin(w.time * 90) * .6; cam.position.x += k * Math.cos(w.time * 77) * .6; cam.fov = fov; cam.updateProjectionMatrix(); w.pl.shadowCenter.set(a.pos.x + f.x * 2, 1, a.pos.z + f.z * 2); w.focusPt.copy(a.pos); return true;
}
/** 카피와 타이틀 */
export function drawCopy(h: Hud, k1: number, k2: number, y = 520) { const x = h.W / 2; h.text(TEXT.copy1, x, y, { size: 44, al: 'center', f: F_TITLE, a: k1, ls: 3 }); h.text(TEXT.copy2, x, y + 76, { size: 44, al: 'center', f: F_TITLE, a: k2, ls: 3 }); }
export function drawTitle(h: Hud, k: number, concept: string) { const x = h.W / 2; const c = h.c; c.save(); c.globalAlpha = k; h.text(TEXT.title, x, 520, { size: 168, al: 'center', f: F_LAT, ls: 44, sh: false }); const w = 330 * k; h.line(x - w, 566, x + w, 566, PAPER_DIM, 1.4); h.text(TEXT.title2, x, 622, { size: 42, al: 'center', f: F_LAT, ls: 24, sh: false }); h.text(TEXT.titleKr, x, 706, { size: 40, al: 'center', f: F_TITLE, ls: 8, sh: false }); c.restore(); h.text(concept, x, 1010, { size: 18, al: 'center', f: F_KR, col: PAPER_DIM, ls: 3, a: k * .9, sh: false }); }
export function drawShout(h: Hud, k: number) { const x = h.W / 2; h.text(TEXT.shout, x, 878, { size: 46, al: 'center', f: F_LAT, it: true, a: k, ls: 2 }); h.text(TEXT.shoutKr, x, 928, { size: 30, al: 'center', a: k, w: 700, ls: 2 }); }

export class Ending {
  t = 0; cx: Climax; end = false; T_BLACK = 16.4;
  constructor(public g: Game) { this.cx = new Climax(g.w, g.stage, g.hero, i => { g.hud.ammo = 6 - i; g.mix?.shot(i); }, () => g.mix?.play('shout', 1)); }
  start() { this.g.hud.prompt = null; this.g.hud.hint = null; this.g.hud.labels = []; this.g.hud.aim = 0; this.g.hud.sub = null; this.g.wide = false; this.g.mix?.phase('ending'); this.t = 0; }
  update(dt: number, skip: boolean) {
    const g = this.g; const P = g.w.pl.post; const slow = this.t < .55 ? .45 : this.t > 2.5 && this.t < 5.4 ? .7 : 1; if (skip && this.t > 1 && this.t < this.T_BLACK) this.t = this.T_BLACK; this.t += dt * (this.t < .55 ? .7 : 1); const t = this.t; const cut = climaxCam(g.cam, t, g.hero, g.stage.ito.pos, g.w); if (!cut) { g.cam.rotateX(g.hero.recoil * .02); } G.uFocus.value = 0; P.gray = 0; P.letter = .105 * sst(.3, .8, t) * (1 - sst(this.T_BLACK, this.T_BLACK + .5, t)); g.hud.show = Math.max(0, 1 - sst(4.4, 5.2, t)); g.w.cast.nearHide = t > 11 ? 2.3 : 1.3;
    if (t < this.T_BLACK + 2) { g.stage.tick(dt * slow); this.cx.tick(t, dt); g.hero.tick(dt * slow); g.w.tick(dt * slow, dt); g.gun.visible = g.hero.p.draw > .3; if (g.gun.visible) { g.gun.matrix.copy(g.hero.gunM); g.gun.matrixWorldNeedsUpdate = true; } }
    g.black = sst(this.T_BLACK - 1.4, this.T_BLACK, t); g.mix?.update(dt, g); if (t > this.T_BLACK + 14 && g.phase !== 'done') { g.phase = 'done'; g.log.push('done'); this.end = true; }
  }
  draw(h: Hud) { const t = this.t, B = this.T_BLACK; const s = Math.max(...SHOUTS.map(q => sst(q - .1, q + .15, t) * (1 - sst(q + 1.3, q + 1.7, t)))); if (s > 0) drawShout(h, s); const ar = sst(13.2, 13.9, t) * (1 - sst(15.4, 16, t)); if (ar > 0) h.text(TEXT.arrest, h.W / 2, 940, { size: 30, al: 'center', a: ar }); if (t > B) { const f = 1 - sst(B + 6.2, B + 7, t); if (f > 0) drawCopy(h, sst(B + .8, B + 2, t) * f, sst(B + 2.6, B + 3.8, t) * f); drawTitle(h, sst(B + 7.4, B + 9.2, t), TEXT.conceptDemo); if (this.end) h.text(TEXT.again, h.W / 2, 850, { size: 24, al: 'center', a: sst(B + 14, B + 15, t + 1) }); } }
}
