import * as THREE from 'three';
import { Rig, NB } from './rig';
import { CLIPS } from './clips';
import { makeMat, loadTex, type UMat } from '../gfx/material';
import { L_MAIN, L_SHADOW, L_SHADOWF, L_REFL } from '../gfx/pipeline';

const FPS = 30, LIVE = 6;
/** 등장인물 한 명 */
export class Actor {
  type: CharType; pos = new THREE.Vector3(); yaw = 0; scale = 1; tint = new THREE.Color(1, 1, 1); mark = 0; visible = true;
  clip = 'idleA'; t = 0; speed = 1; prevClip = ''; prevT = 0; fade = 1; fadeDur = .35; live = -1; lodBias = 0; data: any = {}; forceLod = -1; noShadow = false;
  constructor(type: CharType) { this.type = type; }
  play(c: string, o: { fade?: number; t?: number; speed?: number; restart?: boolean } = {}) { if (this.clip === c && !o.restart) { if (o.speed !== undefined) this.speed = o.speed; return; } this.prevClip = this.clip; this.prevT = this.t; this.fade = (o.fade ?? .35) > 0 ? 0 : 1; this.fadeDur = Math.max(o.fade ?? .35, .001); this.clip = c; this.t = o.t ?? 0; if (o.speed !== undefined) this.speed = o.speed; }
  tick(dt: number) { this.t += dt * this.speed; if (this.fade < 1) { this.fade = Math.min(1, this.fade + dt / this.fadeDur); this.prevT += dt * this.speed; } }
  /** 직접 포즈(주연용): rig를 채운 뒤 live 행에 쓴다 */
  setLive(fill: (r: Rig) => void) { if (this.live < 0) this.live = this.type.allocLive(); const r = this.type.rig; fill(r); r.write(this.type.liveData, this.live * NB * 12); this.type.liveTex.needsUpdate = true; }
}
interface Lod { groups: { mat: string; mesh: THREE.Mesh; refl: THREE.Mesh | null }[]; geo: THREE.InstancedBufferGeometry[]; i0: THREE.InstancedBufferAttribute; i1: THREE.InstancedBufferAttribute; i2: THREE.InstancedBufferAttribute; n: number; tris: number; }
const CAP = 96;

export class CharType {
  name = ''; rig!: Rig; hdr: any; lods: Lod[] = []; reflLods: Lod[] = []; shN!: Lod; shF!: Lod; static shadowCenter = new THREE.Vector3(); group = new THREE.Group(); mats: Record<string, UMat> = {}; vat!: THREE.DataTexture; liveTex!: THREE.DataTexture; liveData!: Float32Array; private nLive = 0; clips: Record<string, { row: number; n: number; dur: number; loop: boolean }> = {}; actors: Actor[] = []; lodDist = [5.5, 13, 30];
  freeLive() { this.nLive = 0; }
  allocLive() { if (this.nLive >= LIVE) throw new Error('live rows full: ' + this.name); return this.nLive++; }
  static async load(base: string, name: string, clipNames: string[]): Promise<CharType> {
    const T = new CharType(); T.name = name; const u = `${base}/${name}`;
    const [wv, buf, c, n, o, s, sr, h] = await Promise.all([loadTex('assets/tex/weave_n.jpg', false, true), fetch(u + '.bin').then(r => { if (!r.ok) throw new Error(u); return r.arrayBuffer(); }), loadTex(u + '_c.jpg', true), loadTex(u + '_n.jpg'), loadTex(u + '_o.jpg'), loadTex(u + '_s.jpg', true), loadTex(u + '_sr.png'), loadTex(u + '_h.webp', true)]);
    const dv = new DataView(buf); const hl = dv.getUint32(4, true); const hdr = T.hdr = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl))); const B = 8 + hl; T.rig = new Rig(hdr.joints, hdr.parents, hdr.height);
    const hero = hdr.hero;
    T.mats = { cloth: makeMat({ map: c, normalMap: n, ormMap: o, vat: true, sheen: 1, double: true, normalScale: hero ? 1.0 : 1.1, detail: wv, detailScale: 34, detailAmt: .55 }), skin: makeMat({ map: s, roughMap: sr, vat: true, skin: true }), hair: makeMat({ map: h, rough: .58, vat: true, hair: true, alphaTest: .38, double: true }) };
    // 동작 굽기
    let rows = 0; const list: { c: string; n: number }[] = []; for (const cn of clipNames) { const k = CLIPS[cn]; if (!k) throw new Error('clip ' + cn); const nf = Math.max(1, Math.round(k.dur * FPS)); T.clips[cn] = { row: rows, n: nf, dur: k.dur, loop: k.loop }; list.push({ c: cn, n: nf }); rows += nf; }
    const W = NB * 3; const data = new Float32Array(W * 4 * Math.max(rows, 1)); let off = 0; for (const l of list) { const k = CLIPS[l.c]; for (let i = 0; i < l.n; i++) { k.fn(T.rig, k.loop ? i / l.n * k.dur : i / FPS, k.dur); T.rig.skirt(); T.rig.write(data, off); off += NB * 12; } }
    const mk = (d: Float32Array, h: number) => { const t = new THREE.DataTexture(d, W, h, THREE.RGBAFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; };
    T.vat = mk(data, Math.max(rows, 1)); T.liveData = new Float32Array(W * 4 * LIVE); T.liveTex = mk(T.liveData, LIVE); for (const m of Object.values(T.mats)) { m.uniforms.tVat.value = T.vat; m.uniforms.tLive.value = T.liveTex; }
    const nl = hdr.lods.length; const mkLod = (li: number, layer: number): Lod => {
      const e = hdr.lods[li]; const mkA = () => { const a = new THREE.InstancedBufferAttribute(new Float32Array(CAP * 4), 4); a.setUsage(THREE.DynamicDrawUsage); return a; }; const L: Lod = { groups: [], geo: [], i0: mkA(), i1: mkA(), i2: mkA(), n: 0, tris: 0 };
      for (const g of Object.keys(e)) { const d = e[g]; const geo = new THREE.InstancedBufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(buf, B + d.pos, d.n * 3), 3)); geo.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(buf, B + d.nrm, d.n * 4), 4, true)); geo.setAttribute('uv', new THREE.BufferAttribute(new Uint16Array(buf, B + d.uv, d.n * 2), 2, true)); geo.setAttribute('aJi', new THREE.BufferAttribute(new Uint8Array(buf, B + d.ji, d.n * 4), 4, false)); geo.setAttribute('aJw', new THREE.BufferAttribute(new Uint8Array(buf, B + d.jw, d.n * 4), 4, true)); geo.setIndex(new THREE.BufferAttribute(new Uint32Array(buf, B + d.idx, d.t * 3), 1)); geo.setAttribute('aI0', L.i0); geo.setAttribute('aI1', L.i1); geo.setAttribute('aI2', L.i2); geo.instanceCount = 0; const m = new THREE.Mesh(geo, T.mats[g]); m.frustumCulled = false; m.visible = false; m.layers.set(layer); if ((layer === L_SHADOW || layer === L_SHADOWF) && g === 'hair' && !hero) continue; L.groups.push({ mat: g, mesh: m, refl: null }); L.geo.push(geo); L.tris += d.t; T.group.add(m); } return L; };
    for (let i = 0; i < nl; i++) T.lods.push(mkLod(i, L_MAIN)); T.reflLods = [mkLod(Math.max(0, nl - 2), L_REFL), mkLod(nl - 1, L_REFL)]; T.shN = mkLod(Math.max(0, nl - 2), L_SHADOW); T.shF = mkLod(nl - 1, L_SHADOWF); T.lodDist = hero ? [2.6, 6, 18] : [3.6, 13];
    return T;
  }
  frameOf(c: string, t: number): [number, number, number] { const k = this.clips[c]; if (!k) throw new Error(`${this.name}: clip ${c} not baked`); let f = t * FPS; if (k.loop) { f = ((f % k.n) + k.n) % k.n; const a = Math.floor(f); return [k.row + a, k.row + (a + 1) % k.n, f - a]; } f = Math.min(Math.max(f, 0), k.n - 1); const a = Math.floor(f); return [k.row + a, k.row + Math.min(a + 1, k.n - 1), f - a]; }
  /** 카메라 기준으로 LOD를 나누고 인스턴스 버퍼를 채운다 */
  /** nearHide: 연출 컷에서 카메라 근처 인물을 통째로 숨김. nearFade: 플레이 중 카메라에 아주 가까운 인물을 짧게 흐림 */
  static nearHide = 0; static nearFade = 0;
  update(cam: THREE.PerspectiveCamera, fr: THREE.Frustum, lodScale: number) {
    const cp = _cp.setFromMatrixPosition(cam.matrixWorld); const AL = [...this.lods, ...this.reflLods, this.shN, this.shF]; for (const L of AL) L.n = 0; const f = 45 / cam.fov * lodScale;
    for (const a of this.actors) { if (!a.visible) continue; const d = cp.distanceTo(a.pos); _s.center.copy(a.pos); _s.center.y += .9; _s.radius = 1.5; const inF = fr.intersectsSphere(_s); let l = 0; const df = d / f; while (l < this.lods.length - 1 && df > this.lodDist[l]) l++; l = Math.min(this.lods.length - 1, Math.max(0, l + a.lodBias)); if (a.forceLod >= 0) l = Math.min(a.forceLod, this.lods.length - 1);
      let fa: number, fb: number, bl: number; if (a.live >= 0) { fa = fb = -(a.live + 1); bl = 0; } else { [fa, fb, bl] = this.frameOf(a.clip, a.t); if (a.fade < 1 && a.prevClip) { const [pa] = this.frameOf(a.prevClip, a.prevT); const e = a.fade * a.fade * (3 - 2 * a.fade); fb = pa; bl = 1 - e; } }
      const put = (L: Lod) => { if (L.n >= CAP) return; const i = L.n++; L.i0.setXYZW(i, a.pos.x, a.pos.y, a.pos.z, a.yaw); L.i1.setXYZW(i, a.scale, fa, fb, bl); L.i2.setXYZW(i, a.tint.r, a.tint.g, a.tint.b, a.mark + nf * .39); }; const hid = CharType.nearHide > 0 && a.live < 0 && Math.hypot(cp.x - a.pos.x, cp.z - a.pos.z) < CharType.nearHide && cp.y < 2.6; let nf = 0; if (CharType.nearFade > 0 && a.live < 0) { const h = Math.hypot(cp.x - a.pos.x, cp.z - a.pos.z), N = CharType.nearFade; nf = Math.min(1, Math.max(0, (N - h) / (N * .26))); } if (inF && !hid && nf < .97) { put(this.lods[l]); if (d < 38) put(this.reflLods[d < 6 ? 0 : 1]); } if (!a.noShadow) { const sd = a.pos.distanceTo(CharType.shadowCenter); if (sd < 11) put(this.shN); if (sd < 45) put(this.shF); } }
    for (const L of AL) { if (L.n) { L.i0.needsUpdate = L.i1.needsUpdate = L.i2.needsUpdate = true; } for (const g of L.geo) g.instanceCount = L.n; for (const g of L.groups) g.mesh.visible = L.n > 0; }
  }
}
const _cp = new THREE.Vector3(), _s = new THREE.Sphere(), _fr = new THREE.Frustum(), _pm = new THREE.Matrix4();
export class Cast {
  types: Record<string, CharType> = {}; group = new THREE.Group(); lodScale = 1; get nearHide() { return CharType.nearHide; } set nearHide(v: number) { CharType.nearHide = v; CharType.nearFade = 0; } set nearFade(v: number) { CharType.nearHide = 0; CharType.nearFade = v; }
  async load(base: string, defs: Record<string, string[]>) { await Promise.all(Object.entries(defs).map(async ([n, c]) => { const t = await CharType.load(base, n, c); this.types[n] = t; this.group.add(t.group); })); }
  spawn(type: string, x: number, z: number, yaw = 0, o: Partial<Actor> = {}): Actor { const T = this.types[type]; if (!T) throw new Error('type ' + type); const a = new Actor(T); a.pos.set(x, 0, z); a.yaw = yaw; Object.assign(a, o); T.actors.push(a); return a; }
  clear() { for (const t of Object.values(this.types)) { t.actors.length = 0; t.freeLive(); } }
  remove(a: Actor) { const i = a.type.actors.indexOf(a); if (i >= 0) a.type.actors.splice(i, 1); }
  tick(dt: number) { for (const t of Object.values(this.types)) for (const a of t.actors) a.tick(dt); }
  update(cam: THREE.PerspectiveCamera) { cam.updateMatrixWorld(); _fr.setFromProjectionMatrix(_pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse.copy(cam.matrixWorld).invert())); for (const t of Object.values(this.types)) t.update(cam, _fr, this.lodScale); }
  all(): Actor[] { return Object.values(this.types).flatMap(t => t.actors); }
}
