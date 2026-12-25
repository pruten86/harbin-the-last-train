import * as THREE from 'three';

/** 모든 재질이 공유하는 전역 유니폼. 값만 바꾸면 전 장면에 즉시 반영된다. */
export const MAX_LAMPS = 8;
export const G = {
  uTime: { value: 0 },
  uCam: { value: new THREE.Vector3() },
  // 태양 / 하늘 / 안개 돔
  uSunDir: { value: new THREE.Vector3(0.12, 0.2, 1).normalize() },
  uSunCol: { value: new THREE.Color(1.0, 0.86, 0.68).multiplyScalar(2.6) },
  uSkyTop: { value: new THREE.Color(0.30, 0.36, 0.44) },
  uSkyHor: { value: new THREE.Color(0.52, 0.57, 0.62) },
  uGround: { value: new THREE.Color(0.13, 0.125, 0.12) },
  uGlow: { value: new THREE.Vector4(0.95, 0.55, 5.0, 60.0) }, // 넓은 세기, 좁은 세기, 넓은 지수, 좁은 지수
  uAmb: { value: 1.0 },
  uFog: { value: new THREE.Vector4(0.030, 0.30, 0.0, 1.0) }, // 밀도, 높이감쇠, 기준높이, 최대불투명
  uFogTint: { value: new THREE.Color(1, 1, 1) },
  // 그림자 2단
  uShN: { value: null as THREE.Texture | null }, uShF: { value: null as THREE.Texture | null },
  uShNM: { value: new THREE.Matrix4() }, uShFM: { value: new THREE.Matrix4() },
  uShOn: { value: 1.0 }, uShTexel: { value: new THREE.Vector2(1 / 2048, 1 / 2048) },
  // 가스등 등 점광원 (xyz, 반경) / (rgb, 세기)
  uLampP: { value: Array.from({ length: MAX_LAMPS }, () => new THREE.Vector4(0, -100, 0, 1)) },
  uLampC: { value: Array.from({ length: MAX_LAMPS }, () => new THREE.Vector4(0, 0, 0, 0)) },
  // 반사 / 클립
  uRefl: { value: null as THREE.Texture | null }, uReflM: { value: new THREE.Matrix4() }, uClipY: { value: -1e4 }, uReflOn: { value: 1.0 },
  uRes: { value: new THREE.Vector2(1, 1) },
  uWet: { value: 1.0 },
  uCan: { value: 1.0 }, // 캐노피/실내 하늘 가림 (역 장면에서만 1)
  uFocus: { value: 0.0 }, // 집중 시야
  uFlash: { value: new THREE.Vector4(0, 0, 0, 0) }, uFlashP: { value: new THREE.Vector3() },
};

export const COMMON = /* glsl */`
#define MAX_LAMPS ${MAX_LAMPS}
uniform float uTime; uniform vec3 uCam; uniform vec3 uSunDir, uSunCol, uSkyTop, uSkyHor, uGround; uniform vec4 uGlow; uniform float uAmb;
uniform vec4 uFog; uniform vec3 uFogTint;
float sat(float x){ return clamp(x, 0., 1.); }
// 안개 낀 하늘을 해석식 돔으로 정의한다. k: 0=선명(하늘) 1=완전 확산
vec3 dome(vec3 d, float k){
  float h = d.y; float up = smoothstep(-.15 - k * .5, .55 + k * .5, h);
  vec3 c = mix(uSkyHor, uSkyTop, up);
  float s = max(dot(d, uSunDir), 0.); float e1 = mix(uGlow.z, 1.2, k), e2 = mix(uGlow.w, 2.5, k);
  c += uSunCol * (uGlow.x * pow(s, e1) * mix(.30, .16, k) + uGlow.y * pow(s, e2) * mix(.55, .04, k));
  return mix(c, uGround, smoothstep(.05 + k * .35, -.12 - k * .75, h) * mix(.0, .85, k));
}
float fogT(vec3 ro, vec3 p){
  vec3 v = p - ro; float L = length(v); float k = uFog.y; float a = max(ro.y - uFog.z, -2.), b = max(p.y - uFog.z, -2.);
  float dh = b - a; float I = abs(dh) < .01 ? exp(-k * a) : (exp(-k * a) - exp(-k * b)) / (k * dh);
  return exp(-uFog.x * L * (.35 + .65 * I));
}
vec3 fogCol(vec3 d){ vec3 q = normalize(vec3(d.x, max(d.y, -.04) * .6 + .02, d.z)); return dome(q, .06) * uFogTint; }
vec3 applyFog(vec3 c, vec3 p){ vec3 v = p - uCam; float t = max(fogT(uCam, p), 1. - uFog.w); return mix(fogCol(normalize(v)), c, t); }
uniform float uCan;
// 역의 큰 가림(캐노피 아래, 실내)을 해석식으로
float skyVis(vec3 p){ if (uCan < .5) return 1.; float inZ = smoothstep(36.5, 34., abs(p.z)); float c = smoothstep(-2.6, -6.6, p.x) * smoothstep(5.0, 4.0, p.y) * inZ; float r = smoothstep(-8.95, -9.25, p.x) * smoothstep(6.2, 5.4, p.y) * inZ; return mix(1. - .52 * c, .13, r); }
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
`;
