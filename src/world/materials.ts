import * as THREE from 'three';
import { loadTex, type UMat } from '../gfx/material';
import { std } from './geo';
const B = 'assets/tex/';
export type Mats = Record<string, UMat>;
export interface WorldTex { noise: THREE.Texture; smoke: THREE.Texture; railmap: THREE.Texture; }
/** 월드 재질. [파일, 한 타일의 크기(m), 옵션] */
export async function loadMaterials(): Promise<{ mats: Mats; tex: WorldTex }> {
  const defs: Record<string, [string, number, any?]> = { plaster: ['plaster', 4], trim: ['trim', 4], stone: ['stone', 2.4], wood: ['wood', 1.6, { color: 0xddd2c8 }], woodgreen: ['woodgreen', 1.6], floor: ['floor', 1.8], brick: ['brick', 1.6], gravel: ['gravel', 2.6], black: ['black', 2.4, { sheen: 0 }], iron: ['iron', 1.2], carriage: ['carriage', 3], carriageblue: ['carriageblue', 3], roof: ['roof', 3] };
  const mats: Mats = {}; const load = async (k: string, f: string, tile: number, o: any = {}) => { const [c, n, r] = await Promise.all([loadTex(`${B}${f}_c.jpg`, true, true), loadTex(`${B}${f}_n.jpg`, false, true), loadTex(`${B}${f}_o.jpg`, false, true)]); mats[k] = std({ map: c, normalMap: n, ormMap: r, uvScale: [1 / tile, 1 / tile], ...o }); };
  await Promise.all(Object.entries(defs).map(([k, [f, t, o]]) => load(k, f, t, o)));
  const [sc, sn, so, noise, smoke, railmap, sign, clock] = await Promise.all([loadTex(B + 'slab_c.webp', true, true), loadTex(B + 'slab_n.jpg', false, true), loadTex(B + 'slab_o.jpg', false, true), loadTex(B + 'noise.png', false, true), loadTex(B + 'smoke.webp', false), loadTex(B + 'railmap.jpg', true), loadTex(B + 'sign.jpg', true), loadTex(B + 'clock.jpg', true)]);
  mats.slab = std({ map: sc, normalMap: sn, ormMap: so, uvScale: [1 / 4, 1 / 4], ground: true, detail: noise, normalScale: .8 });
  const flat = (k: string, o: any) => { mats[k] = std(o); };
  flat('glowwin', { color: 0x1a1410, rough: .12, emissive: 0xffa04a, emissiveI: .20 }); flat('glowlamp', { color: 0xffffff, rough: .4, emissive: 0xffc070, emissiveI: 9 }); flat('darkglass', { color: 0x0c1012, rough: .08 }); flat('glasscar', { color: 0x15100c, rough: .10, emissive: 0xff9a45, emissiveI: .20 });
  flat('white', { color: 0xc9c4b8, rough: .8 }); flat('cream', { color: 0xb8ab8c, rough: .7 }); flat('brass', { color: 0xb08a45, rough: .30, metal: 1 }); flat('steel', { color: 0x9a9da0, rough: .26, metal: 1 }); flat('rust', { color: 0x4a3024, rough: .85 }); flat('leather', { color: 0x4b2f1e, rough: .5 }); flat('leather2', { color: 0x2a1c15, rough: .45 }); flat('canvas', { color: 0x7d7461, rough: .95 }); flat('coal', { color: 0x0a0a0b, rough: .92 }); flat('red', { color: 0x5c1512, rough: .5 }); flat('cloth', { color: 0xa9a294, rough: .95, sheen: .5 }); flat('porcelain', { color: 0xd8d5cc, rough: .18 }); flat('dark', { color: 0x0b0a0a, rough: .9 }); flat('paper', { color: 0xbfb294, rough: .95 }); flat('tea', { color: 0x4a1e08, rough: .06 }); flat('black2', { color: 0x101113, rough: .38 }); flat('snow', { color: 0xc4cad0, rough: .9 }); flat('wallgreen', { color: 0x3f4d42, rough: .85 }); flat('tree', { color: 0x1c1815, rough: .95 });
  mats.sign = std({ map: sign, rough: .5 }); mats.clock = std({ map: clock, rough: .35, emissive: 0xffd9a0, emissiveI: .035 }); mats.map = std({ map: railmap, rough: .9 }); mats.flag = std({ map: await loadTex(B + 'flag.jpg', true), rough: .95 }); flat('wax', { color: 0xd9cfae, rough: .45, emissive: 0xff9a40, emissiveI: .35 }); flat('glowflame', { color: 0xffffff, rough: 1, emissive: 0xffb050, emissiveI: 14 }); flat('glowcold', { color: 0xffffff, rough: 1, emissive: 0xc8d8f0, emissiveI: 2.2 });
  return { mats, tex: { noise, smoke, railmap } };
}
