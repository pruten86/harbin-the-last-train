import { G } from '../gfx/globals';
import type { Pipeline } from '../gfx/pipeline';
/** 장면별 빛과 색 */
export function lookStation(pl: Pipeline, o: { fog?: number; sun?: [number, number, number] } = {}) {
  const s = o.sun ?? [.30, .235, -.925]; G.uSunDir.value.set(s[0], s[1], s[2]).normalize(); G.uSunCol.value.setRGB(1.0, .84, .66).multiplyScalar(1.55); G.uSkyTop.value.setRGB(.225, .295, .375); G.uSkyHor.value.setRGB(.315, .385, .455); G.uGround.value.setRGB(.10, .10, .10); G.uGlow.value.set(.44, .60, 6.5, 110); G.uAmb.value = 1.12; G.uFog.value.set(o.fog ?? .025, .16, 0, 1); G.uFogTint.value.setRGB(1, 1, 1); G.uCan.value = 1; G.uWet.value = 1;
  Object.assign(pl.post, { exposure: 1.0, sat: .82, contrast: 1.12, bloom: .75, vignette: .46, grain: .045, lift: .004, vol: 1, gray: 0, sepia: 0, ca: .0010, blurAll: 0 }); pl.post.tintLo.set(.88, .985, 1.13); pl.post.tintHi.set(1.05, 1.0, .925); pl.useRefl = true; pl.useShadow = true;
}
