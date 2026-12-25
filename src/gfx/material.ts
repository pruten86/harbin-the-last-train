import * as THREE from 'three';
import { G, COMMON, MAX_LAMPS } from './globals';

export interface MatOpts {
  map?: THREE.Texture | null; normalMap?: THREE.Texture | null; ormMap?: THREE.Texture | null; roughMap?: THREE.Texture | null;
  color?: THREE.ColorRepresentation; rough?: number; metal?: number; normalScale?: number; emissive?: THREE.ColorRepresentation; emissiveI?: number;
  vat?: boolean; vcol?: boolean; alphaTest?: number; alphaHash?: boolean; double?: boolean; sheen?: number; skin?: boolean; ground?: boolean; glass?: boolean; detail?: THREE.Texture | null; detailScale?: number; detailAmt?: number;
  uvScale?: [number, number]; triplanar?: number; hair?: boolean; wetTop?: number; instanced?: boolean; eyeSpec?: boolean; flag?: boolean;
}

const VERT = /* glsl */`
#ifdef VAT
attribute vec4 aJi; attribute vec4 aJw; attribute vec4 aI0; attribute vec4 aI1; attribute vec4 aI2;
uniform sampler2D tVat; uniform sampler2D tLive;
#endif
#ifdef INST
attribute vec4 aM0; attribute vec4 aM1; attribute vec4 aM2;
#endif
#ifdef VCOL
attribute vec4 aCol; varying vec4 vCol;
#endif
#ifdef FLAG
uniform float uTime;
#endif
varying vec2 vUv; varying vec3 vW; varying vec3 vN; varying vec4 vTint; varying vec3 vObj;
uniform vec2 uUvS;
#ifdef VAT
mat4 bm(float f, float b){
  int x = int(b + .5) * 3; vec4 a, c, d;
  if (f < 0.) { int y = int(-f - .5); a = texelFetch(tLive, ivec2(x, y), 0); c = texelFetch(tLive, ivec2(x + 1, y), 0); d = texelFetch(tLive, ivec2(x + 2, y), 0); }
  else { int y = int(f + .5); a = texelFetch(tVat, ivec2(x, y), 0); c = texelFetch(tVat, ivec2(x + 1, y), 0); d = texelFetch(tVat, ivec2(x + 2, y), 0); }
  return mat4(a.x, c.x, d.x, 0., a.y, c.y, d.y, 0., a.z, c.z, d.z, 0., a.w, c.w, d.w, 1.);
}
mat4 pose(float f){ mat4 m = bm(f, aJi.x) * aJw.x; if (aJw.y > 0.) m += bm(f, aJi.y) * aJw.y; if (aJw.z > 0.) m += bm(f, aJi.z) * aJw.z; if (aJw.w > 0.) m += bm(f, aJi.w) * aJw.w; return m; }
#endif
void vtx(out vec3 p, out vec3 n){
  p = position; n = normal; vObj = position;
#ifdef FLAG
  float k = clamp(uv.x, 0., 1.); p.z += sin(k * 6. - uTime * 5. + position.y * 2.) * .10 * k; n = normalize(vec3(-cos(k * 6. - uTime * 5.) * .5 * k, 0., 1.));
#endif
#ifdef VAT
  mat4 m = pose(aI1.y); if (aI1.w > .002) { mat4 m2 = pose(aI1.z); m = m * (1. - aI1.w) + m2 * aI1.w; }
  p = (m * vec4(p, 1.)).xyz * aI1.x; n = mat3(m) * n; float c = cos(aI0.w), s = sin(aI0.w); mat3 r = mat3(c, 0., -s, 0., 1., 0., s, 0., c); p = r * p + aI0.xyz; n = r * n; vTint = aI2;
#else
  vTint = vec4(1., 1., 1., 0.);
#ifdef INST
  mat4 im = mat4(vec4(aM0.x, aM1.x, aM2.x, 0.), vec4(aM0.y, aM1.y, aM2.y, 0.), vec4(aM0.z, aM1.z, aM2.z, 0.), vec4(aM0.w, aM1.w, aM2.w, 1.)); p = (im * vec4(p, 1.)).xyz; n = mat3(im) * n;
#endif
  p = (modelMatrix * vec4(p, 1.)).xyz; n = mat3(modelMatrix) * n;
#endif
}
`;

const FRAG = /* glsl */`
precision highp float; precision highp sampler2DShadow;
${COMMON}
varying vec2 vUv; varying vec3 vW; varying vec3 vN; varying vec4 vTint; varying vec3 vObj;
#ifdef VCOL
varying vec4 vCol;
#endif
uniform sampler2D tMap, tNrm, tOrm, tRgh, tDet; uniform vec3 uColor; uniform float uRough, uMetal, uNs, uSheen, uAT, uDetS, uDetA, uWetTop; uniform vec3 uEmis;
uniform sampler2DShadow uShN, uShF; uniform mat4 uShNM, uShFM; uniform float uShOn; uniform vec2 uShTexel;
uniform vec4 uLampP[MAX_LAMPS]; uniform vec4 uLampC[MAX_LAMPS]; uniform float uWet, uFocus; uniform vec4 uFlash; uniform vec3 uFlashP;
#ifdef GROUND
uniform sampler2D uRefl; uniform mat4 uReflM; uniform float uReflOn;
#endif
float shTap(sampler2DShadow m, vec3 c, float r){
  float s = 0.; float a = 6.2831 * hash12(gl_FragCoord.xy); vec2 d = vec2(cos(a), sin(a)) * r * uShTexel, e = vec2(-d.y, d.x);
  s += texture(m, vec3(c.xy + d * .35, c.z)); s += texture(m, vec3(c.xy - d, c.z)); s += texture(m, vec3(c.xy + e, c.z)); s += texture(m, vec3(c.xy - e * .6, c.z)); s += texture(m, vec3(c.xy + d * .9 + e * .4, c.z)); return s * .2;
}
float shadow(vec3 p, vec3 n){
  if (uShOn < .5) return 1.; vec3 q = p + n * .035; vec4 a = uShNM * vec4(q, 1.); vec3 c = a.xyz / a.w; vec3 b = abs(c - .5);
  if (max(b.x, b.y) < .49 && b.z < .5) return shTap(uShN, vec3(c.xy, c.z - .0012), 2.6);
  a = uShFM * vec4(p + n * .10, 1.); c = a.xyz / a.w; b = abs(c - .5); if (max(b.x, b.y) < .495 && b.z < .5) return shTap(uShF, vec3(c.xy, c.z - .0022), 1.6); return 1.;
}
vec3 perturb(vec3 n, vec3 mn){
  vec3 q0 = dFdx(vW), q1 = dFdy(vW); vec2 s0 = dFdx(vUv), s1 = dFdy(vUv); vec3 a = cross(q1, n), b = cross(n, q0); vec3 T = a * s0.x + b * s1.x, B = a * s0.y + b * s1.y; float d = max(dot(T, T), dot(B, B)); float k = d == 0. ? 0. : inversesqrt(d); return normalize(T * (mn.x * k) + B * (mn.y * k) + n * mn.z);
}
float D_GGX(float a, float nh){ float a2 = a * a; float d = nh * nh * (a2 - 1.) + 1.; return a2 / (3.14159 * d * d + 1e-6); }
float V_S(float a, float nl, float nv){ float k = a * .5 + .0001; return .25 / ((nl * (1. - k) + k) * (nv * (1. - k) + k)); }
vec2 envBRDF(float r, float nv){ vec4 c0 = vec4(-1., -.0275, -.572, .022), c1 = vec4(1., .0425, 1.04, -.04); vec4 q = r * c0 + c1; float a = min(q.x * q.x, exp2(-9.28 * nv)) * q.x + q.y; return vec2(-1.04, 1.04) * a + q.zw; }
void main(){
#ifdef VAT
  { float fd = (fract(vTint.a + .004) - .004) * 2.5; if (fd > .01 && hash12(gl_FragCoord.xy + fract(uTime * 3.1) * 61.) < fd) discard; } /* 카메라 앞을 가리는 사람은 통째로 흐려진다 */
#endif
  vec2 uv = vUv; vec4 alb = vec4(uColor, 1.);
#ifdef MAP
  alb *= texture2D(tMap, uv);
#endif
#ifdef ATEST
  if (alb.a < uAT) discard;
#endif
  vec3 V = normalize(uCam - vW); vec3 N = normalize(vN);
#ifdef DOUBLE
  if (!gl_FrontFacing) N = -N;
#endif
  float ro = uRough, me = uMetal, ao = 1.; vec3 Ng = N;
#ifdef VCOL
  alb.rgb *= vCol.rgb; ao *= vCol.a;
#endif
#ifdef VAT
  float tm = 1.;
#endif
#ifdef ORM
  vec3 orm = texture2D(tOrm, uv).rgb; ro *= orm.g; me = orm.b;
  #ifdef VAT
  tm = orm.r;
  #else
  ao *= orm.r;
  #endif
#endif
#ifdef RGH
  ro = texture2D(tRgh, uv).r;
#endif
#ifdef VAT
  #ifdef CLOTH
  alb.rgb *= mix(vec3(1.), vTint.rgb, tm);
  #endif
#endif
#ifdef NRM
  vec3 mn = texture2D(tNrm, uv).xyz * 2. - 1.; mn.xy *= uNs;
  #ifdef DETAIL
  vec3 dn = texture2D(tDet, uv * uDetS).xyz * 2. - 1.; mn.xy += dn.xy * uDetA;
  #endif
  N = perturb(N, normalize(mn));
#endif
  float nv = max(dot(N, V), .02);
  float pud = 0.;
#ifdef GROUND
  { float hgt = alb.a; float w1 = texture2D(tDet, vW.xz * .043).a, w2 = texture2D(tDet, vW.xz * .17 + .37).a; pud = smoothstep(.50, .72, w1 * .72 + w2 * .32 - hgt * .14 + (uWet - 1.) * .3); float damp = sat(.45 + pud); alb.rgb *= mix(1., .50, damp * uWet); ro = mix(ro, .30, damp * .55 * uWet); ro = mix(ro, .045, pud); N = normalize(mix(N, vec3(0., 1., 0.), pud * .93)); nv = max(dot(N, V), .02); }
#endif
#ifdef WETTOP
  { float t = sat(Ng.y * 1.4 - .3); alb.rgb = mix(alb.rgb, vec3(.62, .66, .70), t * uWetTop); }
#endif
  float sh = 1.; float nl0 = dot(Ng, uSunDir);
#if defined(SKINMAT) || defined(HAIR)
  sh = shadow(vW, Ng);
#else
  if (nl0 > -.1) sh = shadow(vW, Ng);
#endif
  float ndl = dot(N, uSunDir); float nl = sat(ndl); vec3 H = normalize(V + uSunDir); float nh = sat(dot(N, H)), vh = sat(dot(V, H)); float a = max(ro * ro, .004);
  vec3 f0 = mix(vec3(.04), alb.rgb, me); vec3 dif = alb.rgb * (1. - me);
  vec3 F = f0 + (1. - f0) * pow(1. - vh, 5.); vec3 col; vec3 sc = uSunCol * sh;
#ifdef SKINMAT
  vec3 wr = vec3(sat((ndl + .38) / 1.38), sat((ndl + .18) / 1.18), sat((ndl + .12) / 1.12)); col = dif * sc * wr * mix(sh, 1., .0) * .95;
#elif defined(HAIR)
  col = dif * sc * sat((ndl + .5) / 1.5) * .8;
#else
  col = dif * sc * nl;
#endif
  col += sc * nl * F * min(D_GGX(a, nh) * V_S(a, max(nl, .001), nv), 24.);
  // 주변광: 안개 돔에서 직접
  float sv = skyVis(vW); vec3 amb = dome(N, 1.) * uAmb * sv; col += dif * amb * ao;
  vec3 R = reflect(-V, N); vec2 eb = envBRDF(ro, nv); vec3 spec = (f0 * eb.x + eb.y); float so = sat(pow(nv + ao, 2.) - 1. + ao); vec3 env = dome(R, ro) * uAmb * mix(sv, 1., .15);
#ifdef GROUND
  if (uReflOn > .5) { vec4 rp = uReflM * vec4(vW + vec3(N.x, 0., N.z) * .8 * (1. - pud * .6), 1.); vec2 ruv = rp.xy / rp.w; float lod = mix(4.6, .8, pud) ; float vig = smoothstep(0., .06, ruv.x) * smoothstep(1., .94, ruv.x) * smoothstep(0., .06, ruv.y) * smoothstep(1., .94, ruv.y); vec3 rc = textureLod(uRefl, clamp(ruv, .002, .998), lod).rgb; env = mix(env, rc, vig); }
#endif
#ifdef VAT
  env *= .5;
#endif
  col += env * spec * so;
#ifdef SHEEN
  { float f = pow(1. - nv, 3.5); float back = pow(sat(dot(-V, uSunDir) * .5 + .5), 3.); col += (amb * .55 + uSunCol * back * .30 * mix(.35, 1., sh)) * f * uSheen * (alb.rgb * 1.2 + .05) * ao; }
#endif
#if defined(HAIR) || defined(SKINMAT)
  { float f = pow(1. - nv, 4.); float back = pow(sat(dot(-V, uSunDir) * .5 + .5), 3.); col += uSunCol * back * f * .10 * mix(.3, 1., sh); }
#endif
  for (int i = 0; i < MAX_LAMPS; i++) {
    vec4 lp = uLampP[i]; if (uLampC[i].a <= 0.) continue; vec3 l = lp.xyz - vW; float d2 = dot(l, l); float r2 = lp.w * lp.w; if (d2 > r2) continue;
    float at = sat(1. - d2 * d2 / (r2 * r2)); at = at * at / (d2 + .35); l *= inversesqrt(d2 + 1e-4); float n2 = dot(N, l);
#if defined(SKINMAT) || defined(HAIR)
    n2 = (n2 + .3) / 1.3;
#endif
    if (n2 <= 0.) continue; vec3 h = normalize(l + V); vec3 lc = uLampC[i].rgb * (uLampC[i].a * at); col += lc * n2 * (dif * mix(1., ao, .5) + (f0 + (1. - f0) * pow(1. - sat(dot(V, h)), 5.)) * min(D_GGX(max(a, .01), sat(dot(N, h))) * V_S(a, n2, nv), 16.));
  }
  if (uFlash.w > 0.) { vec3 l = uFlashP - vW; float d2 = dot(l, l); col += dif * uFlash.rgb * uFlash.w * sat(dot(N, normalize(l)) * .7 + .3) / (d2 + .4); }
  col += uEmis;
#ifdef EMISMAP
  col += alb.rgb * uEmis * 0.;
#endif
#ifdef GLASS
  { vec3 g = uEmis; }
#endif
  col = applyFog(col, vW);
#ifdef VAT
  if (uFocus > 0. && vTint.a > .5) { float f = pow(1. - nv, 1.6);
#ifdef HAIR
  f *= .25;
#endif
  vec3 hc = vTint.a < 1.5 ? vec3(1.1, .10, .05) : vec3(1.0, .78, .42); col = mix(col, hc * (.22 + .75 * f), uFocus * (.12 + .55 * f)); }
#endif
  float al = 1.;
#ifdef A2C
  al = sat((alb.a - uAT) / max(fwidth(alb.a), .0001) + .5);
#endif
  gl_FragColor = vec4(min(col, vec3(60.)), al);
}
`;

const white = (() => { const t = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); t.needsUpdate = true; return t; })();

export type UMat = THREE.ShaderMaterial & { depthMat?: THREE.ShaderMaterial };

export function makeMat(o: MatOpts): UMat {
  const d: Record<string, any> = {};
  if (o.vat) d.VAT = 1; if (o.instanced) d.INST = 1; if (o.vcol) d.VCOL = 1; if (o.map) d.MAP = 1; if (o.normalMap) d.NRM = 1; if (o.ormMap) d.ORM = 1; if (o.roughMap) d.RGH = 1; if (o.detail && !o.ground) d.DETAIL = 1; if (o.alphaTest) { d.ATEST = 1; d.A2C = 1; } if (o.double) d.DOUBLE = 1; if (o.sheen) d.SHEEN = 1; if (o.skin) d.SKINMAT = 1; if (o.hair) d.HAIR = 1; if (o.ground) d.GROUND = 1; if (o.wetTop) d.WETTOP = 1; if (o.vat && o.sheen) d.CLOTH = 1; if (o.flag) d.FLAG = 1;
  const own: Record<string, THREE.IUniform> = {
    tMap: { value: o.map ?? white }, tNrm: { value: o.normalMap ?? white }, tOrm: { value: o.ormMap ?? white }, tRgh: { value: o.roughMap ?? white }, tDet: { value: o.detail ?? white },
    uColor: { value: new THREE.Color(o.color ?? 0xffffff) }, uRough: { value: o.rough ?? 1 }, uMetal: { value: o.metal ?? 0 }, uNs: { value: o.normalScale ?? 1 }, uSheen: { value: o.sheen ?? 0 }, uAT: { value: o.alphaTest ?? 0 }, uDetS: { value: o.detailScale ?? 8 }, uDetA: { value: o.detailAmt ?? .3 }, uWetTop: { value: o.wetTop ?? 0 }, uEmis: { value: new THREE.Color(o.emissive ?? 0).multiplyScalar(o.emissiveI ?? 1) },
    uUvS: { value: new THREE.Vector2(...(o.uvScale ?? [1, 1])) }, tVat: { value: null }, tLive: { value: null },
  };
  const m = new THREE.ShaderMaterial({ defines: d, uniforms: { ...G, ...own } as any, side: o.double ? THREE.DoubleSide : THREE.FrontSide,
    vertexShader: VERT + `void main(){ vec3 p, n; vtx(p, n); vW = p; vN = n; vUv = uv * uUvS;\n#ifdef VCOL\nvCol = aCol;\n#endif\ngl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
    fragmentShader: FRAG }) as UMat;
  if (o.alphaTest) m.alphaToCoverage = true;
  m.depthMat = new THREE.ShaderMaterial({ defines: d, uniforms: m.uniforms, side: o.double ? THREE.DoubleSide : THREE.FrontSide,
    vertexShader: VERT + `void main(){ vec3 p, n; vtx(p, n); vW = p; vN = n; vUv = uv * uUvS; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
    fragmentShader: `varying vec2 vUv; uniform sampler2D tMap; uniform float uAT; void main(){\n#ifdef ATEST\nif (texture2D(tMap, vUv).a < uAT) discard;\n#endif\ngl_FragColor = vec4(1.); }` });
  return m;
}

const texLoader = new THREE.TextureLoader();
const cache = new Map<string, Promise<THREE.Texture>>();
export function loadTex(url: string, srgb = false, repeat = false, aniso = Number(new URLSearchParams(location.search).get('an') ?? 4)): Promise<THREE.Texture> {
  const k = url + srgb + repeat; let p = cache.get(k);
  if (!p) { p = texLoader.loadAsync(url).then(t => { t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; return t; }); cache.set(k, p); }
  return p;
}
