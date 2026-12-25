import * as THREE from 'three';
import { G, MAX_LAMPS } from '../gfx/globals';
import { Pipeline, L_REFL, type Quality } from '../gfx/pipeline';
import { loadMaterials, type Mats, type WorldTex } from './materials';
import { Station, LAY, type Lamp } from './station';
import { Train } from './train';
import { Geo } from './geo';
import { Fx, type Emitter } from './fx';
import { Cast, CharType } from '../chars/crowd';

/** 등장인물별로 굽는 동작 */
const RUSS = ['attention', 'present', 'guardIdle', 'guardWalk', 'guardAlert', 'run', 'flinch', 'salute', 'idleA'];
const CIV = ['idleA', 'idleB', 'idleC', 'idleD', 'look', 'talk', 'listen', 'hatRaise', 'wave', 'walk', 'walkSlow', 'panic', 'flinch', 'cheer', 'bow', 'sit'];
export const CAST_CLIPS: Record<string, string[]> = { ahn: ['idleA', 'walk', 'sit', 'idleC'], guard: RUSS, guard2: RUSS, officer: ['officer', 'salute', 'idleA', 'walk', 'run', 'flinch', 'guardAlert'], bandA: ['horn', 'idleA', 'flinch', 'run', 'attention'], bandB: ['tuba', 'idleA', 'flinch', 'attention'], bandC: ['drum', 'idleA', 'flinch', 'attention'], gentA: CIV, gentB: CIV, gentC: CIV, gentD: CIV, kokovtsov: ['idleA', 'walk', 'walkSlow', 'talk', 'hatRaise', 'flinch', 'listen'], ito: ['idleA', 'walkOld', 'hatRaise', 'listen', 'talk'], kimono: ['idleB', 'bow', 'look', 'walkLady', 'listen', 'flinch', 'wave', 'panic'], lady: ['idleB', 'look', 'talk', 'listen', 'walkLady', 'wave', 'flinch', 'panic'], merchant: CIV };

export class World {
  scene = new THREE.Scene(); pl: Pipeline; mats!: Mats; tex!: WorldTex; st!: Station; train!: Train; fx!: Fx; cast = new Cast(); lamps: Lamp[] = []; steam: Record<string, Emitter> = {}; time = 0; breath = true; stationGroup!: THREE.Group; focusPt = new THREE.Vector3(); lampScale = 1; hands: [THREE.Object3D, THREE.Object3D][] = [];
  /** 역 시계와 찻집 벽시계 바늘 (초) */
  setClock(s: number) { for (const [h, m] of this.hands) { h.rotation.z = -(s / 43200) * Math.PI * 2; m.rotation.z = -((s % 3600) / 3600) * Math.PI * 2; } } private breathT = new Map<object, number>();
  constructor(canvas: HTMLCanvasElement, q: Quality) { this.pl = new Pipeline(canvas, q); }
  async load(progress: (p: number, s: string) => void = () => {}, castClips = CAST_CLIPS) {
    progress(.05, '재질'); const { mats, tex } = await loadMaterials(); this.mats = mats; this.tex = tex; this.pl.noiseTex = tex.noise; progress(.35, '하얼빈역'); this.st = new Station().build(); this.stationGroup = this.st.g.build(mats, { chunk: 14 }); for (const m of this.stationGroup.children) if (m.name === 'slab') m.layers.disable(L_REFL); this.scene.add(this.stationGroup); this.lamps = this.st.lamps; for (const c of this.st.clocks) { const h = new THREE.Group(); h.position.copy(c.p); h.rotation.y = c.ry; const mk = (l: number, wd: number, z: number) => { const g = new Geo(); g.box('black2', 0, -l * .18, z, wd, l * 1.18, .006 * (c.s / .4), .001); const o = g.build(mats, { refl: false, shadow: false }); h.add(o); return o; }; this.hands.push([mk(c.s * .52, c.s * .075, .006), mk(c.s * .80, c.s * .05, .014)]); this.stationGroup.add(h); } progress(.5, '특별열차'); this.train = new Train(mats); this.scene.add(this.train.root); this.train.setZ(-400); progress(.6, '사람들'); await this.cast.load('assets/chars', castClips); this.scene.add(this.cast.group);
    this.fx = new Fx(tex.smoke); const e = (n: string, x: number, y: number, z: number, o: Partial<Emitter>) => this.steam[n] = this.fx.emitter(new THREE.Vector3(x, y, z), o);
    // 승강장 바닥을 흐르는 옅은 김과 먼 곳의 대기 증기
    e('mist', 1, .25, 0, { box: new THREE.Vector3(9, .2, 50), rate: 7, speed: .1, s0: 1.4, s1: 4.6, life: 10, a: .085, buoy: .03, drag: .4 }); e('vent1', 6.4, -.2, 22, { d: new THREE.Vector3(-.5, .8, .1), rate: 12, speed: 1.3, s0: .3, s1: 3.6, life: 6.5, a: .34, buoy: .30, drag: .7, r: .2 }); e('vent2', 6.6, -.2, -10, { d: new THREE.Vector3(-.3, 1, 0), rate: 12, speed: 1.3, s0: .4, s1: 4.2, life: 7, a: .32, buoy: .4, drag: .6, r: .3 }); e('vent3', 6.2, -.3, 31.5, { d: new THREE.Vector3(-.9, .55, .1), rate: 13, speed: 1.5, s0: .25, s1: 3.4, life: 5.5, a: .36, buoy: .26, drag: .8, r: .15 }); e('yard', 16, 2.6, -36, { rate: 9, speed: 1.6, s0: .8, s1: 7, life: 9, a: .26, buoy: .8, drag: .5, r: .4 });
    // 기관차
    const off = { on: false }; e('stack', 0, 0, 0, { ...off, d: new THREE.Vector3(0, 1, 0), rate: 26, speed: 4.2, s0: .55, s1: 5.2, life: 5.5, a: .42, buoy: 1.1, drag: .8, spread: .12, dark: .34 }); e('cylL', 0, 0, 0, { ...off, d: new THREE.Vector3(-1, .02, .35), rate: 34, speed: 5.0, s0: .22, s1: 3.6, life: 3.4, a: .40, buoy: .30, drag: 1.5, spread: .22 }); e('cylR', 0, 0, 0, { ...off, d: new THREE.Vector3(1, .02, .35), rate: 20, speed: 4.4, s0: .25, s1: 3, life: 3, a: .34, buoy: .3, drag: 1.5, spread: .22 }); e('valve', 0, 0, 0, { ...off, d: new THREE.Vector3(0, 1, 0), rate: 18, speed: 5.5, s0: .10, s1: 2.6, life: 2.6, a: .32, buoy: 1.2, drag: 1.1, spread: .08 }); e('under', 0, 0, 0, { ...off, box: new THREE.Vector3(1.2, .1, 20), d: new THREE.Vector3(-1, .2, 0), rate: 16, speed: 1.0, s0: .4, s1: 3, life: 4, a: .20, buoy: .2, drag: 1 });
    progress(.95, '마무리');
  }
  /** 열차 증기 발생 위치를 열차에 맞춘다. pw: 출력 0..1 */
  trainSteam(pw: number, cyl: number) { const z = this.train.root.position.z, x = LAY.trackX, y = LAY.railY; const s = this.steam; s.stack.p.set(x, y + 4.0, z - 1.95); s.cylL.p.set(x - 1.35, y + .75, z - 1.1); s.cylR.p.set(x + 1.35, y + .75, z - 1.1); s.valve.p.set(x, y + 3.6, z - 5.7); s.under.p.set(x - 1.2, y + .5, z - 22); s.stack.on = pw > .01; s.stack.rate = 6 + 26 * pw; s.cylL.on = s.cylR.on = cyl > .02; s.cylL.rate = 44 * cyl; s.cylR.rate = 26 * cyl; s.cylL.speed = 2 + 4 * cyl; s.valve.on = pw > .02 && pw < .5; s.under.on = cyl > .02; }
  resetBreath() { this.breathT.clear(); this.fx.reseed(); }
  size(w: number, h: number) { this.pl.setSize(w, h); }
  /** 카메라에서 의미 있는 가스등 8개를 고른다 */
  private pickLamps(cam: THREE.Camera) { const c = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld), f = new THREE.Vector3(0, 0, -1).transformDirection(cam.matrixWorld); const L = this.lamps.map(l => { const v = l.p.clone().sub(c), d = v.length(); return { l, d, s: d - 7 * Math.max(-.6, v.normalize().dot(f)) }; }).sort((a, b) => a.s - b.s); const cut = L[MAX_LAMPS]?.s ?? 1e9; for (let i = 0; i < MAX_LAMPS; i++) { const o = L[i]; const P = G.uLampP.value[i], C = G.uLampC.value[i]; if (!o) { C.set(0, 0, 0, 0); continue; } const fl = .94 + .04 * Math.sin(this.time * 7.3 + o.l.flick) + .03 * Math.sin(this.time * 13.1 + o.l.flick * 2.3); P.set(o.l.p.x, o.l.p.y, o.l.p.z, o.l.r); C.set(o.l.c.r, o.l.c.g, o.l.c.b, o.l.i * fl * this.lampScale * Math.min(1, Math.max(0, (cut - o.s) / 3))); } }
  tick(dt: number, real = dt) { this.time += real; this.fx.tick(dt); this.cast.tick(dt);
    if (this.breath) for (const a of this.cast.all()) { if (!a.visible || a.pos.distanceTo(this.focusPt) > 11) continue; let t = this.breathT.get(a) ?? Math.random() * 3; t -= dt; if (t <= 0) { t = 2.6 + Math.random() * 1.6; const h = a.type.rig.height * a.scale; const m = a.data.mouth as THREE.Vector3 | undefined; const s = Math.sin(a.yaw), c = Math.cos(a.yaw); this.fx.burst({ p: m ?? new THREE.Vector3(a.pos.x + s * .15, h * .905 + a.pos.y - (a.clip === 'sit' ? .42 * h / 1.7 : 0), a.pos.z + c * .15), d: new THREE.Vector3(s, -.12, c), speed: .55, spread: .14, s0: .05, s1: .34, life: 1.5, a: .17, buoy: .07, drag: 1.6 }, 4); } this.breathT.set(a, t); } }
  render(cam: THREE.PerspectiveCamera) { cam.updateMatrixWorld(); this.pickLamps(cam); CharType.shadowCenter.copy(this.pl.shadowCenter); this.cast.update(cam); this.fx.update(cam); this.pl.render(this.scene, cam, this.fx.root, this.time); }
}
