import * as THREE from 'three';
import type { Game, Input } from './game';
import { GAP_Z, HONOR_X } from '../world/stage';
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
/** 자동 플레이: 실제 입력(이동축, 시점, 버튼)만으로 처음부터 끝까지 진행한다. */
export class Bot {
  note = ''; path: [number, number][] = []; pi = 0; ph = ''; useT = 0; t = 0; stuck = 0; last = new THREE.Vector3(); testCaught = false; didCaught = false;
  constructor(public g: Game) {}
  private route(p: string) { this.pi = 0; this.path = p === 'blend' ? [[-2.9, 40.8], [-3.0, 36.6], [-3.4, 33.0], [-4.9, 29.0], [-5.6, 26.0]] : p === 'tea' ? [[-6.6, 25.4], [-7.6, 23.1], [-9.1, 23.1], [-10.6, 23.1], [-11.6, 21.6], [-11.5, 20.0]] : p === 'honor' ? [[-7.4, 19.5], [-7.0, 12.0], [-5.6, 8.0], [-5.2, 1.0], [-4.0, -1.8], [-3.6, -7.0], [-2.1, GAP_Z]] : p === 'approach' ? [[-1.2, GAP_Z], [HONOR_X - .75, GAP_Z]] : []; }
  drive(inp: Input, dt: number) {
    const g = this.g, a = g.hero.a; this.t += dt; Object.assign(inp, { mx: 0, my: 0, lookX: 0, lookY: 0, run: false, aim: false, focus: false, fire: false, use: false, wide: false, skip: false }); if (g.phase !== this.ph) { this.ph = g.phase; this.route(g.phase); this.t = 0; }
    const turn = (yaw: number, pitch = -.03) => { inp.lookX = -wrap(yaw - g.yaw) * Math.min(1, dt * 6); inp.lookY = -(pitch - g.pitch) * Math.min(1, dt * 6); };
    const follow = (run = false) => { if (this.pi >= this.path.length) return true; const [x, z] = this.path[this.pi]; const dx = x - a.pos.x, dz = z - a.pos.z, d = Math.hypot(dx, dz); if (d < .45) { this.pi++; return this.pi >= this.path.length; } const y = Math.atan2(dx, dz); turn(y); const e = wrap(y - g.yaw); inp.my = Math.max(0, Math.cos(e)); inp.mx = -Math.sin(e) * .6; inp.run = run; if (a.pos.distanceTo(this.last) < .02 * dt * 20) this.stuck += dt; else this.stuck = 0; this.last.copy(a.pos); if (this.stuck > 1.2) { inp.mx = Math.sin(this.t * 2) > 0 ? 1 : -1; inp.my = .4; if (this.stuck > 6) { this.pi++; this.stuck = 0; } } this.note = `${this.ph} ${this.pi}/${this.path.length}`; return false; };
    switch (g.phase) {
      case 'brief': inp.skip = Math.floor(this.t * 2) % 2 === 1; break;
      case 'blend': if (this.testCaught && !this.didCaught) { // 발각 시험: 경비 앞에서 뛴다
          this.path = this.path[0][0] === 1.5 ? this.path : [[1.5, 40.2], [2.4, 39.6], [3.4, 37.6], [1.5, 40.2], [2.6, 38.9]]; if (follow(true)) this.pi = 0; break; } follow(); break;
      case 'tea': if (follow()) { const near = Math.hypot(-10.55 - a.pos.x, 19.62 - a.pos.z); if (!g.sit) { if (near > 1.15) { turn(Math.atan2(-10.55 - a.pos.x, 19.62 - a.pos.z)); inp.my = .6; } inp.use = Math.floor(this.t * 3) % 2 === 1 && near < 1.4; } } break;
      case 'wait': turn(1.9, 0); break; case 'arrival': break;
      case 'honor': follow(); break;
      case 'ident': { const I = g.stage.ito; if (!I.visible) { turn(2.4); break; } const v = new THREE.Vector3(I.pos.x, I.type.rig.height * .82, I.pos.z).sub(g.cam.position); const y = Math.atan2(v.x, v.z), p = Math.atan2(v.y, Math.hypot(v.x, v.z)); turn(y, p); inp.focus = true; break; }
      case 'approach': follow(); break;
      case 'decide': { inp.aim = true; const I = g.stage.ito; const v = new THREE.Vector3(I.pos.x, 1.12, I.pos.z).sub(g.cam.position); turn(Math.atan2(v.x, v.z), Math.atan2(v.y, Math.hypot(v.x, v.z))); if (g.hero.p.aim > .95 && g.onTarget && g.aimT > .8) inp.fire = Math.floor(this.t * 4) % 2 === 1; this.note = `aim ${g.hero.p.aim.toFixed(2)} on ${g.onTarget}`; break; }
    }
    if (g.phase === 'caught') this.didCaught = true;
  }
}
