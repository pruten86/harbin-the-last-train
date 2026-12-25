import * as THREE from 'three';
import { Rig, BI, NB, qEuler, v3, sst, type Side } from './rig';
import { stand, gait, sitPose, armRest } from './clips';
import type { Actor } from './crowd';
/** 안중근. 매 프레임 포즈를 직접 계산해 걸음의 관성, 외투 자락, 조준을 연속으로 섞는다. */
export interface HeroPose { speed: number; run: number; sit: number; lean: number; draw: number; aim: number; pitch: number; look: number; lookP: number; shout: number; seized: number; crouch: number; handIn: number; turn: number; }
export class Hero {
  ph = 0; p: HeroPose = { speed: 0, run: 0, sit: 0, lean: 0, draw: 0, aim: 0, pitch: 0, look: 0, lookP: 0, shout: 0, seized: 0, crouch: 0, handIn: 0, turn: 0 }; t = 0; private A = Array.from({ length: NB }, () => new THREE.Quaternion()); private hA = new THREE.Vector3(); lag = 0; lagV = 0; sway = 0; swayV = 0; private lastSp = 0; recoil = 0; mouth = new THREE.Vector3(); muzzle = new THREE.Vector3(); gunM = new THREE.Matrix4(); handR = new THREE.Vector3();
  constructor(public a: Actor) { a.data.mouth = this.mouth; }
  private save(r: Rig) { r.q.forEach((q, i) => this.A[i].copy(q)); this.hA.copy(r.hips); }
  private mix(r: Rig, k: number) { r.q.forEach((q, i) => { const c = this.A[i].clone().slerp(q, k); q.copy(c); }); r.hips.lerpVectors(this.hA, r.hips, k); }
  tick(dt: number) {
    const p = this.p, a = this.a; this.t += dt; const run = p.run; const spd = p.speed; const stride = 1.30 + .1 * Math.min(1, spd / 1.6) + run * .9; if (spd > .04) this.ph = (this.ph + spd * dt / (stride * a.type.rig.s)) % 1; else this.ph += (Math.round(this.ph * 2) / 2 - this.ph) * Math.min(1, dt * 4);
    const acc = (spd - this.lastSp) / Math.max(dt, .001); this.lastSp = spd; const k = 46, c = 6.5; this.lagV += (-k * (this.lag - Math.min(.5, spd * .11 + acc * .05)) - c * this.lagV) * dt; this.lag += this.lagV * dt; this.swayV += (-38 * (this.sway + p.turn * .22) - 5 * this.swayV) * dt; this.sway += this.swayV * dt; this.recoil *= Math.exp(-dt * 7);
    a.setLive(r => this.fill(r));
  }
  /** IK를 켤 때 팔이 튀지 않도록, 직전 관절 회전에서 부드럽게 넘어간다 */
  private ease(r: Rig, sd: Side, e: number, f: () => void) { const id = ['uparm', 'forearm', 'hand'].map(b => BI[b + sd]); const old = id.map(i => r.q[i].clone()); f(); const k = sst(0, .4, e); if (k < 1) { id.forEach((i, n) => { const c = old[n].slerp(r.q[i], k); r.q[i].copy(c); }); } }
  fill(r: Rig) {
    const p = this.p, s = r.s, t = this.t; const mv = sst(.05, .9, p.speed);
    stand(r, { t, d: 4.2, w: .45 * (1 - mv), sway: .9, yawL: 12, yawR: 8 }); r.add('neck', 4, 0, 0); if (mv > 0) { this.save(r); gait(r, this.ph, { spd: Math.max(.5, p.speed), stride: 1.30 + .1 * Math.min(1, p.speed / 1.6) + p.run * .9, arm: .62 + p.run * .5, lean: 3.4 + p.run * 6, bounce: .85, head: 3 }); this.mix(r, mv); }
    if (p.lean > 0) { this.save(r); stand(r, { t, d: 5, w: .6, sway: .3 }); r.hips.z -= .10 * s; r.rot('hips', -7); r.rot('neck', 8); r.fkSpine(); r.legIK('L', v3(.10 * s, r.ankleH, .16 * s), qEuler(0, 10, 0), v3(0, 0, 1)); r.legIK('R', v3(-.05 * s, r.ankleH, .22 * s), qEuler(0, -14, 0), v3(0, 0, 1)); for (const sd of ['L', 'R'] as Side[]) { const k = sd === 'L' ? 1 : -1; r.armIK(sd, v3(k * .20 * s, .92 * s, .03 * s), v3(k * .8, 0, -1), qEuler(-16, -k * 16, k * 8)); } this.mix(r, sst(0, 1, p.lean)); }
    if (p.sit > 0) { this.save(r); sitPose(r, t, 4.5); r.fkSpine(); r.armIK('L', v3(.09 * s, .77 * s, .37 * s), v3(1, -.5, -.6), qEuler(-82, -40, 0)); r.armIK('R', v3(-.10 * s, .70 * s, .27 * s), v3(-1, -.3, -.6), qEuler(-50, 45, 0)); r.fingers('L', .5); r.fingers('R', .4); this.mix(r, sst(0, 1, p.sit)); }
    if (p.crouch > 0) { r.add('spine1', 8 * p.crouch); r.add('spine2', 8 * p.crouch); r.add('neck', 8 * p.crouch); }
    // 시선
    r.add('neck', p.lookP * .4, p.look * .38, 0); r.add('head', p.lookP * .5, p.look * .5, 0);
    // 품속으로 손 → 조준
    if (p.handIn > 0) { r.fkSpine(); const cur = r.wp[BI.handR].clone(); r.fk(BI.sk0a); cur.copy(r.wp[BI.handR]); const ch = r.wp[BI.chest], q = r.wq[BI.chest]; const tg = v3(.045 * s, .06 * s, .165 * s).applyQuaternion(q).add(ch); cur.lerp(tg, sst(0, 1, p.handIn)); this.ease(r, 'R', p.handIn, () => r.armIK('R', cur, v3(-1, -.7, .1), qEuler(-95 * p.handIn, 62 * p.handIn, 0))); r.fingers('R', .5); }
    r.propP.set(0, -50, 0);
    if (p.draw > 0 || p.aim > 0) { const e = sst(0, 1, p.aim), d = sst(0, 1, p.draw); r.add('spine2', 0, 16 * e, 0); r.add('chest', -p.pitch * .2 * e, 10 * e, 0); r.add('neck', 0, -10 * e, 0); r.add('head', -p.pitch * .4 * e, -14 * e, -5 * e); r.fkSpine(); const rc = this.recoil; const low = v3(-.27 * s, .92 * s, .16 * s), hi = v3(-.055 * s, 1.445 * s, .56 * s); const pr = p.pitch * Math.PI / 180; hi.y += Math.sin(pr) * .55 * s; hi.z = .56 * s * Math.cos(pr); hi.y += rc * .06; hi.z -= rc * .07; const tg = low.lerp(hi, e); r.fk(BI.sk0a); const cur = r.wp[BI.handR].clone().lerp(tg, d); const pitch = -12 * (1 - e) - 90 * e - p.pitch * e - rc * 26; this.ease(r, 'R', Math.max(d, p.handIn), () => r.armIK('R', cur, v3(-.8, -1, -.1), qEuler(pitch, 4 * e, 0))); r.fingers('R', .78, .42, .5); if (d < .3) r.fingers('R', .5); }
    if (p.shout > 0) { const e = sst(0, 1, p.shout); const b = Math.sin(t * 5.2) * .5 + .5; r.add('chest', -9 * e); r.add('neck', -11 * e); r.add('head', -8 * e); r.add('jaw', (13 + 9 * b) * e); r.fk(BI.sk0a); for (const sd of ['L', 'R'] as Side[]) { const k = sd === 'L' ? 1 : -1; const cur = r.wp[BI['hand' + sd]].clone().lerp(v3(k * .34 * s, (1.86 + b * .03) * s, .10 * s), e); this.ease(r, sd, e, () => r.armIK(sd, cur, v3(k, -.7, .2), qEuler(-168 * e, 0, k * 10 * e))); r.fingers(sd, .12 * e + .3 * (1 - e)); } }
    if (p.seized > 0) { const e = sst(0, 1, p.seized); r.fk(BI.sk0a); for (const sd of ['L', 'R'] as Side[]) { const k = sd === 'L' ? 1 : -1; const cur = r.wp[BI['hand' + sd]].clone().lerp(v3(k * .16 * s, .98 * s, -.20 * s), e); this.ease(r, sd, e, () => r.armIK(sd, cur, v3(k, .2, -.8), qEuler(20 * e, k * 60 * e, 0))); } r.add('spine1', 5 * e); r.add('head', -6 * e, 0, 0); }
    r.skirt(this.lag * mv + this.lag * .3, .01, this.sway); r.fk(BI.sk0a);
    const yq = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), this.a.yaw); const W = (v: THREE.Vector3) => v.multiplyScalar(this.a.scale).applyQuaternion(yq).add(this.a.pos); this.mouth.copy(W(v3(0, -.02 * s, .13 * s).applyQuaternion(r.wq[BI.head]).add(r.wp[BI.head]))); const hq = r.wq[BI.handR]; const gp = v3(0, -.075 * s, .022 * s).applyQuaternion(hq).add(r.wp[BI.handR]); const gq = yq.clone().multiply(hq).multiply(qEuler(90, 0, 0)); this.handR.copy(W(gp.clone())); this.gunM.compose(this.handR, gq, new THREE.Vector3(1, 1, 1)); this.muzzle.set(0, .058, .125).applyMatrix4(this.gunM);
  }
}
