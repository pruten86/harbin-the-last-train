import * as THREE from 'three';

export const BONES = ['hips', 'spine1', 'spine2', 'chest', 'neck', 'head', 'jaw', 'eyeL', 'eyeR',
  ...['L', 'R'].flatMap(s => ['clav', 'uparm', 'forearm', 'hand', 'idxA', 'idxB', 'finA', 'finB', 'thA', 'thB', 'thigh', 'shin', 'foot', 'toe'].map(b => b + s)),
  ...Array.from({ length: 8 }, (_, i) => [`sk${i}a`, `sk${i}b`]).flat(), 'prop'];
export const BI: Record<string, number> = Object.fromEntries(BONES.map((b, i) => [b, i]));
export const NB = BONES.length;
export type Side = 'L' | 'R';
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
const D2R = Math.PI / 180;
const _e = new THREE.Euler(), _q = Q(), _q2 = Q(), _v = V(), _v2 = V(), _v3 = V(), _m = new THREE.Matrix4();
export const sst = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** 캐릭터 하나의 골격과 현재 포즈. 모든 뼈의 바인드 회전은 항등(캐릭터 축: +X 왼쪽, +Y 위, +Z 앞). */
export class Rig {
  bind: THREE.Vector3[]; off: THREE.Vector3[]; par: number[]; height: number;
  q: THREE.Quaternion[]; wq: THREE.Quaternion[]; wp: THREE.Vector3[]; hips = V(); propP = V(); propQ = Q();
  Lu: number; Lf: number; Lt: number; Ls: number; ankleH: number; footX: number; s: number;
  constructor(joints: number[][], parents: number[], height: number) {
    this.bind = joints.map(j => new THREE.Vector3(j[0], j[1], j[2])); this.par = parents; this.height = height; this.off = this.bind.map((b, i) => parents[i] < 0 ? b.clone() : b.clone().sub(this.bind[parents[i]]));
    this.q = BONES.map(Q); this.wq = BONES.map(Q); this.wp = BONES.map(V); const d = (a: string, b: string) => this.bind[BI[a]].distanceTo(this.bind[BI[b]]);
    this.Lu = d('uparmL', 'forearmL'); this.Lf = d('forearmL', 'handL'); this.Lt = d('thighL', 'shinL'); this.Ls = d('shinL', 'footL'); this.ankleH = this.bind[BI.footL].y; this.footX = this.bind[BI.footL].x; this.s = height / 1.70;
  }
  reset() { for (const q of this.q) q.identity(); this.hips.copy(this.bind[0]); this.propP.set(0, -50, 0); this.propQ.identity(); }
  /** 도 단위 오일러. YXZ 순서: 비틀기 후 굽힘 후 벌림 */
  rot(b: string, x: number, y = 0, z = 0) { _e.set(x * D2R, y * D2R, z * D2R, 'YXZ'); this.q[BI[b]].setFromEuler(_e); }
  add(b: string, x: number, y = 0, z = 0) { _e.set(x * D2R, y * D2R, z * D2R, 'YXZ'); this.q[BI[b]].multiply(_q.setFromEuler(_e)); }
  private fk1(i: number) { const p = this.par[i]; if (p < 0) { if (i === 0) { this.wp[0].copy(this.hips); this.wq[0].copy(this.q[0]); } else { this.wp[i].copy(this.propP); this.wq[i].copy(this.propQ); } return; } this.wq[i].multiplyQuaternions(this.wq[p], this.q[i]); this.wp[i].copy(this.off[i]).applyQuaternion(this.wq[p]).add(this.wp[p]); }
  fk(upto = NB) { for (let i = 0; i < upto; i++) this.fk1(i); }
  fkSpine() { for (let i = 0; i <= BI.head; i++) this.fk1(i); this.fk1(BI.clavL); this.fk1(BI.uparmL); this.fk1(BI.clavR); this.fk1(BI.uparmR); }
  /** 부모 기준 회전으로 되돌려 저장 */
  private setWorld(i: number, w: THREE.Quaternion) { this.wq[i].copy(w); this.q[i].copy(_q2.copy(this.wq[this.par[i]]).invert()).multiply(w); }
  /** 두 뼈 IK. pole: 관절이 향할 방향(캐릭터 공간). 바인드에서 뼈 방향은 off로 안다. */
  private ik2(a: number, b: number, c: number, target: THREE.Vector3, pole: THREE.Vector3, twist: THREE.Vector3) {
    const A = this.wp[a], l1 = this.off[b].length(), l2 = this.off[c].length(); const d = _v.copy(target).sub(A); let L = d.length(); const mx = (l1 + l2) * .9995; if (L > mx) { L = mx; } if (L < Math.abs(l1 - l2) + .01) L = Math.abs(l1 - l2) + .01; d.normalize();
    const pn = pole.clone().addScaledVector(d, -pole.dot(d)).normalize(); const ca = Math.min(1, Math.max(-1, (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L))), sa = Math.sqrt(1 - ca * ca); const dir1 = d.clone().multiplyScalar(ca).addScaledVector(pn, sa); const mid = A.clone().addScaledVector(dir1, l1); const end = A.clone().addScaledVector(d, L); const dir2 = end.sub(mid).normalize();
    const frame = (bd: THREE.Vector3, bt: THREE.Vector3, dir: THREE.Vector3, tw: THREE.Vector3) => { const f = (y: THREE.Vector3, z: THREE.Vector3) => { const Y = y.clone().normalize(), Z = z.clone().addScaledVector(Y, -z.dot(Y)).normalize(), X = new THREE.Vector3().crossVectors(Y, Z); return Q().setFromRotationMatrix(_m.makeBasis(X, Y, Z)); }; return f(dir, tw).multiply(f(bd, bt).invert()); };
    // 관절 굽힘 평면의 기준축: 바인드에서 twist 방향이 pole 쪽
    this.setWorld(a, frame(this.off[b], twist, dir1, pn)); this.fk1(b); this.setWorld(b, frame(this.off[c], twist, dir2, pn)); this.fk1(c);
  }
  legIK(s: Side, ankle: THREE.Vector3, footQ: THREE.Quaternion, pole: THREE.Vector3) { const t = BI['thigh' + s], k = BI['shin' + s], f = BI['foot' + s]; this.fk1(t); this.ik2(t, k, f, ankle, pole, _v3.set(0, 0, 1).clone()); this.setWorld(f, footQ); }
  /** 손목을 target으로. pole은 팔꿈치 방향. handQ가 있으면 손의 캐릭터 공간 회전. */
  armIK(s: Side, target: THREE.Vector3, pole: THREE.Vector3, handQ?: THREE.Quaternion) { const c = BI['clav' + s], a = BI['uparm' + s], b = BI['forearm' + s], h = BI['hand' + s]; this.fk1(c); this.fk1(a); this.ik2(a, b, h, target, pole, new THREE.Vector3(0, 0, -1)); if (handQ) this.setWorld(h, handQ); this.fk1(h); }
  fingers(s: Side, curl: number, idx = curl, thumb = curl * .5) { const k = s === 'L' ? 1 : -1; this.rot('finA' + s, 0, 0, -k * curl * 62); this.rot('finB' + s, 0, 0, -k * curl * 80); this.rot('idxA' + s, 0, 0, -k * idx * 58); this.rot('idxB' + s, 0, 0, -k * idx * 78); this.rot('thA' + s, -thumb * 20, k * thumb * 25, 0); this.rot('thB' + s, 0, 0, -k * thumb * 30); }
  world(b: string, out = V()) { return out.copy(this.wp[BI[b]]); }
  /** 다리 움직임을 치마(외투 자락) 뼈에 전달 */
  skirt(lag = 0, flare = 0, sway = 0) {
    this.fk(BI.sk0a); const c = this.wq[0]; const inv = _q2.copy(c).invert().clone(); const dirs = (['L', 'R'] as Side[]).map(s => { const t = this.wp[BI['shin' + s]].clone().sub(this.wp[BI['thigh' + s]]).normalize().applyQuaternion(inv); const k = this.wp[BI['foot' + s]].clone().sub(this.wp[BI['thigh' + s]]).normalize().applyQuaternion(inv); return { t, k, x: s === 'L' ? 1 : -1 }; });
    for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, dx = Math.sin(a), dz = Math.cos(a); let pu = 0, pl = 0;
      for (const d of dirs) { const side = .5 + .5 * Math.max(-1, Math.min(1, dx * d.x * 1.6 + (Math.abs(dx) < .1 ? .55 : 0))); const u = (d.t.x * dx + d.t.z * dz) - .02, l = (d.k.x * dx + d.k.z * dz) - .04; pu = Math.max(pu, u * side); pl = Math.max(pl, l * side); }
      // 반대편은 조금 끌려 온다
      const pull = Math.max(0, -Math.min(...dirs.map(d => d.t.x * dx + d.t.z * dz))) * .22; const ang = Math.asin(Math.min(.96, Math.max(0, pu * .96))) - pull * .5 + flare; const ang2 = (Math.asin(Math.min(.9, Math.max(0, pl))) - Math.asin(Math.min(.9, Math.max(0, pu)))) * .55 + lag * -dz * .35 + sway * dx * .3;
      // 바깥(dx,dz)으로 ang만큼: 축 = (−dz,0,dx)
      const ax = _v.set(-dz, 0, dx); this.q[BI[`sk${i}a`]].setFromAxisAngle(ax, ang); this.q[BI[`sk${i}b`]].setFromAxisAngle(ax, ang2); }
  }
  /** 피부 행렬(3x4 행 우선)을 out에 기록 */
  write(out: Float32Array, o: number) {
    this.fk(); for (let i = 0; i < NB; i++) { const q = this.wq[i], p = this.wp[i], b = this.bind[i]; const x = q.x, y = q.y, z = q.z, w = q.w; const x2 = x + x, y2 = y + y, z2 = z + z, xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2, wx = w * x2, wy = w * y2, wz = w * z2; const a = 1 - (yy + zz), c = xy - wz, d = xz + wy, e = xy + wz, f = 1 - (xx + zz), g = yz - wx, h = xz - wy, k = yz + wx, l = 1 - (xx + yy);
      out[o++] = a; out[o++] = c; out[o++] = d; out[o++] = p.x - (a * b.x + c * b.y + d * b.z); out[o++] = e; out[o++] = f; out[o++] = g; out[o++] = p.y - (e * b.x + f * b.y + g * b.z); out[o++] = h; out[o++] = k; out[o++] = l; out[o++] = p.z - (h * b.x + k * b.y + l * b.z); }
  }
}
export const qEuler = (x: number, y: number, z: number, o: THREE.EulerOrder = 'YXZ') => new THREE.Quaternion().setFromEuler(new THREE.Euler(x * D2R, y * D2R, z * D2R, o));
export const v3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
