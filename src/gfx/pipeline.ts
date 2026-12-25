import * as THREE from 'three';
import { G, COMMON, MAX_LAMPS } from './globals';
import type { UMat } from './material';

export const L_MAIN = 0, L_SHADOW = 1, L_REFL = 2, L_FX = 3, L_SHADOWF = 4;

export interface Quality { scale: number; msaa: number; shadow: number; refl: number; ao: boolean; vol: number; dof: boolean; bloom: boolean; }
export const QUALITY: Record<string, Quality> = {
  low: { scale: .75, msaa: 0, shadow: 1024, refl: 0, ao: false, vol: 0, dof: false, bloom: true },
  medium: { scale: 1, msaa: 4, shadow: 1024, refl: .3, ao: true, vol: 8, dof: true, bloom: true },
  high: { scale: 1, msaa: 4, shadow: 2048, refl: .5, ao: true, vol: 14, dof: true, bloom: true },
  trailer: { scale: 1, msaa: 4, shadow: 1536, refl: .34, ao: true, vol: 10, dof: true, bloom: true },
};

const QV = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;
const H = `precision highp float; varying vec2 vUv;\n`;

export class Pipeline {
  r: THREE.WebGLRenderer; q: Quality; w = 1; h = 1; W = 1; Hh = 1;
  rtMain!: THREE.WebGLRenderTarget; rtRefl!: THREE.WebGLRenderTarget; rtA!: THREE.WebGLRenderTarget; rtA2!: THREE.WebGLRenderTarget; rtV!: THREE.WebGLRenderTarget; rtV2!: THREE.WebGLRenderTarget; rtFx!: THREE.WebGLRenderTarget; rtD!: THREE.WebGLRenderTarget; rtD2!: THREE.WebGLRenderTarget; rtB: THREE.WebGLRenderTarget[] = []; rtC!: THREE.WebGLRenderTarget;
  shN!: THREE.WebGLRenderTarget; shF!: THREE.WebGLRenderTarget; camN = new THREE.OrthographicCamera(); camF = new THREE.OrthographicCamera(); camR = new THREE.PerspectiveCamera();
  quad: THREE.Mesh; qs = new THREE.Scene(); qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  m: Record<string, THREE.ShaderMaterial> = {};
  shadowCenter = new THREE.Vector3(); shadowNear = 9; shadowFar = 42; farEvery = 1; frame = 0;
  // 화면 연출 값
  post = { dofFocus: 6, dofRange: 0, dofNear: 1, bloom: .55, exposure: 1, vignette: .42, grain: .055, sat: .80, contrast: 1.06, warm: .0, tintLo: new THREE.Vector3(.93, .99, 1.09), tintHi: new THREE.Vector3(1.05, 1.0, .92), fade: 0, fadeCol: new THREE.Vector3(0, 0, 0), letter: 0, ca: .0012, blurAll: 0, gray: 0, vol: 1, lift: .008, shake: 0, sepia: 0 };
  cur: 'main' | 'refl' = 'main';
  reflY = 0; useRefl = true; useShadow = true;

  constructor(canvas: HTMLCanvasElement, q: Quality) {
    this.q = q; this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
    this.r.autoClear = false; this.r.toneMapping = THREE.NoToneMapping; this.r.outputColorSpace = THREE.LinearSRGBColorSpace; this.r.shadowMap.enabled = false; this.r.info.autoReset = false;
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.qs.add(this.quad); this.mk();
  }
  private rt(w: number, h: number, o: any = {}) { return new THREE.WebGLRenderTarget(Math.max(1, Math.round(w)), Math.max(1, Math.round(h)), { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, ...o }); }
  setSize(W: number, Hh: number) {
    this.W = W; this.Hh = Hh; const q = this.q; const w = this.w = Math.round(W * q.scale), h = this.h = Math.round(Hh * q.scale); this.r.setPixelRatio(1); this.r.setSize(W, Hh, false);
    for (const t of [this.rtMain, this.rtRefl, this.rtA, this.rtA2, this.rtV, this.rtV2, this.rtFx, this.rtD, this.rtD2, this.rtC, ...this.rtB]) t?.dispose();
    const dt = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); dt.minFilter = dt.magFilter = THREE.NearestFilter;
    this.rtMain = this.rt(w, h, { depthBuffer: true, depthTexture: dt, samples: q.msaa }); this.rtC = this.rt(w, h);
    const rf = q.refl || .1; this.rtRefl = this.rt(w * rf, h * rf, { depthBuffer: true, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    this.rtA = this.rt(w / 2, h / 2, { type: THREE.UnsignedByteType }); this.rtA2 = this.rt(w / 2, h / 2, { type: THREE.UnsignedByteType }); this.rtV = this.rt(w / 4, h / 4); this.rtV2 = this.rt(w / 4, h / 4); this.rtFx = this.rt(w / 2, h / 2); this.rtD = this.rt(w / 2, h / 2); this.rtD2 = this.rt(w / 2, h / 2);
    this.rtB = [2, 4, 8, 16, 32].map(k => this.rt(w / k, h / k)); 
    if (!this.shN) for (const k of ['shN', 'shF'] as const) { const s = q.shadow; const d = new THREE.DepthTexture(s, s, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; this[k] = new THREE.WebGLRenderTarget(s, s, { depthTexture: d, depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); }
    G.uShN.value = this.shN.depthTexture; G.uShF.value = this.shF.depthTexture; G.uShTexel.value.set(1 / q.shadow, 1 / q.shadow); G.uRefl.value = this.rtRefl.texture; G.uRes.value.set(w, h);
  }
  private mk() {
    const mk = (name: string, frag: string, u: Record<string, any> = {}, extra: any = {}) => { const uni: any = {}; for (const k in u) uni[k] = { value: u[k] }; const useG = frag.includes('uSunDir'); this.m[name] = new THREE.ShaderMaterial({ vertexShader: QV, fragmentShader: H + frag, uniforms: useG ? { ...G, ...uni } : uni, depthTest: false, depthWrite: false, ...extra }); };
    const DEP = `uniform sampler2D tDepth; uniform mat4 uIP; uniform vec2 uNF; float lin(float z){ float n = z * 2. - 1.; return 2. * uNF.x * uNF.y / (uNF.y + uNF.x - n * (uNF.y - uNF.x)); } vec3 vpos(vec2 uv){ float z = texture2D(tDepth, uv).r; vec4 p = uIP * vec4(vec3(uv, z) * 2. - 1., 1.); return p.xyz / p.w; }`;
    const d = { tDepth: null, uIP: new THREE.Matrix4(), uNF: new THREE.Vector2() };
    mk('sky', `${COMMON} uniform mat4 uIVP; void main(){ vec4 a = uIVP * vec4(vUv * 2. - 1., 1., 1.); vec3 d = normalize(a.xyz / a.w - uCam); vec3 c = fogCol(d); vec3 s = dome(d, .0); c = mix(c, s, smoothstep(.05, .7, d.y)); gl_FragColor = vec4(c, 1.); }`, { uIVP: new THREE.Matrix4() }, {});
    mk('ao', `${DEP} uniform vec2 uRes; float h(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
      void main(){ float z0 = texture2D(tDepth, vUv).r; if (z0 > .99999) { gl_FragColor = vec4(1.); return; } vec3 p = vpos(vUv); vec2 px = 1. / uRes; vec3 dx = vpos(vUv + vec2(px.x, 0.)) - p, dx2 = p - vpos(vUv - vec2(px.x, 0.)); vec3 dy = vpos(vUv + vec2(0., px.y)) - p, dy2 = p - vpos(vUv - vec2(0., px.y)); if (abs(dx2.z) < abs(dx.z)) dx = dx2; if (abs(dy2.z) < abs(dy.z)) dy = dy2; vec3 n = normalize(cross(dx, dy));
      float r = clamp(.42 / -p.z, .004, .22); float a0 = h(gl_FragCoord.xy) * 6.2831; float o = 0.; float asp = uRes.x / uRes.y;
      for (int i = 0; i < 10; i++) { float f = (float(i) + .5) / 10.; float a = a0 + float(i) * 2.399963; vec2 u = vUv + vec2(cos(a), sin(a) * asp) * r * sqrt(f); vec3 q = vpos(u) - p; float d2 = dot(q, q); float v = dot(q, n) / sqrt(d2 + 1e-5); o += max(v - .06, 0.) * smoothstep(.36, .0, d2); }
      o = clamp(1. - o / 10. * 2.3, 0., 1.); gl_FragColor = vec4(o, fract(-p.z / 64. * 255.) , -p.z / 64., 1.); }`, { ...d, uRes: new THREE.Vector2() });
    mk('aoblur', `uniform sampler2D t; uniform vec2 uPx; void main(){ vec4 c = texture2D(t, vUv); float s = 0., w = 0.; for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) { vec4 q = texture2D(t, vUv + (vec2(x, y) - .5) * uPx); float k = max(0., 1. - abs(q.b - c.b) * 40. / (c.b + .02)); s += q.r * k; w += k; } gl_FragColor = vec4(w > 0. ? s / w : c.r, 0., c.b, 1.); }`, { t: null, uPx: new THREE.Vector2() });
    mk('vol', `precision highp sampler2DShadow; ${COMMON} ${DEP} uniform mat4 uIVP; uniform sampler2DShadow uShF; uniform mat4 uShFM; uniform float uShOn; uniform vec4 uLampP[MAX_LAMPS], uLampC[MAX_LAMPS]; uniform float uAmt; uniform sampler2D tNoise;
      float nz(vec3 p){ vec2 a = texture2D(tNoise, p.xz * .035 + vec2(uTime * .006, p.y * .11)).ba; return a.x * .6 + a.y * .4; }
      void main(){ float z = texture2D(tDepth, vUv).r; vec4 a = uIVP * vec4(vec3(vUv, z) * 2. - 1., 1.); vec3 p = a.xyz / a.w; vec3 v = p - uCam; float L = length(v); vec3 d = v / L; L = min(L, 46.); float j = hash12(gl_FragCoord.xy + fract(uTime) * 0.); vec3 c = vec3(0.);
      float ph = pow(max(dot(d, uSunDir), 0.), 4.); float st = L / float(NS); float sum = 0.;
      for (int i = 0; i < NS; i++) { float t = (float(i) + j) * st; vec3 q = uCam + d * t; vec4 s = uShFM * vec4(q, 1.); vec3 e = abs(s.xyz - .5); float lit = max(max(e.x, e.y), e.z) < .495 ? texture(uShF, vec3(s.xy, s.z - .002)) : 1.; float den = exp(-max(q.y, 0.) * .35) * (.35 + 1.5 * smoothstep(.32, .75, nz(q))); sum += lit * den * exp(-t * uFog.x); }
      c += uSunCol * (sum * st * uFog.x * (.10 + .75 * ph));
      for (int i = 0; i < MAX_LAMPS; i++) { if (uLampC[i].a <= 0.) continue; vec3 q = uCam - uLampP[i].xyz; float b = dot(d, q), cc = dot(q, q); float s = 1. / sqrt(max(cc - b * b, .004)); float l = s * (atan((L + b) * s) - atan(b * s)); c += uLampC[i].rgb * uLampC[i].a * l * uFog.x * .32 * exp(-sqrt(cc) * uFog.x * .7) * smoothstep(uLampP[i].w * 3.5, uLampP[i].w * 1.5, sqrt(cc)); }
      gl_FragColor = vec4(c * uAmt, L); }`, { ...d, uIVP: new THREE.Matrix4(), uAmt: 1, tNoise: null }, { defines: { NS: Math.max(this.q.vol, 4) } });
    mk('volblur', `uniform sampler2D t; uniform vec2 uPx; void main(){ vec4 c = texture2D(t, vUv); vec3 s = vec3(0.); float w = 0.; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec4 q = texture2D(t, vUv + vec2(x, y) * uPx * 1.4); float k = 1. / (1. + abs(q.a - c.a) * .8); s += q.rgb * k; w += k; } gl_FragColor = vec4(s / w, c.a); }`, { t: null, uPx: new THREE.Vector2() });
    mk('comp', `uniform sampler2D tC, tA, tV, tFx; uniform float uAo, uV, uF; ${DEP} void main(){ vec3 c = texture2D(tC, vUv).rgb; float z = lin(texture2D(tDepth, vUv).r); if (uAo > 0.) { float a = texture2D(tA, vUv).r; c *= mix(1., a, uAo * exp(-z * .035)); } float fa = 0.; if (uF > 0.) { vec4 f = texture2D(tFx, vUv); vec2 h = .5 / vec2(textureSize(tFx, 0)); vec4 s4 = vec4(0.); float w4 = 0., am = 0.; for (int i = 0; i < 4; i++) { vec2 o = vec2(i < 2 ? -1. : 1., (i == 0 || i == 2) ? -1. : 1.) * h; vec2 q = (floor((vUv + o) / (h * 2.)) + .5) * h * 2.; float zz = lin(texture2D(tDepth, q).r); float w = 1. / (.02 + abs(zz - z) / z); vec4 t = texture2D(tFx, q); s4 += t * w; w4 += w; am = max(am, t.a); } if (am > .01) f = s4 / w4; c = c * (1. - f.a) + f.rgb; fa = f.a; } if (uV > 0.) c += texture2D(tV, vUv).rgb * (1. - fa * .25); gl_FragColor = vec4(c, z); }`, { ...d, tC: null, tA: null, tV: null, tFx: null, uAo: 1, uV: 1, uF: 1 });
    mk('dofpre', `uniform sampler2D t; uniform vec2 uPx; uniform vec3 uD; void main(){ vec4 a = texture2D(t, vUv + uPx * vec2(-.5, -.5)), b = texture2D(t, vUv + uPx * vec2(.5, -.5)), c = texture2D(t, vUv + uPx * vec2(-.5, .5)), e = texture2D(t, vUv + uPx * vec2(.5, .5)); float z = min(min(a.a, b.a), min(c.a, e.a)); float co = clamp((z - uD.x) / z * uD.y, -uD.z, 1.); gl_FragColor = vec4(min((a.rgb + b.rgb + c.rgb + e.rgb) * .25, vec3(12.)), co); }`, { t: null, uPx: new THREE.Vector2(), uD: new THREE.Vector3() });
    mk('dof', `uniform sampler2D t; uniform vec2 uPx; uniform float uR; float h(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); } void main(){ vec4 c = texture2D(t, vUv); vec3 s = c.rgb; float w = 1.; float bg = abs(c.a); float a0 = h(gl_FragCoord.xy) * 6.28; for (int i = 0; i < NT; i++) { float f = sqrt((float(i) + .5) / float(NT)); float a = a0 + float(i) * 2.399963; vec2 o = vec2(cos(a), sin(a)) * f * uR; vec4 q = texture2D(t, vUv + o * uPx); float r = abs(q.a) * uR; float k = smoothstep(f * uR - 1.5, f * uR + 1., (q.a > c.a + .05) ? min(r, abs(c.a) * uR + 0.) : r); s += q.rgb * k; w += k; bg = max(bg, q.a < 0. ? -q.a * k : 0.); } gl_FragColor = vec4(s / w, bg); }`, { t: null, uPx: new THREE.Vector2(), uR: 12 }, { defines: { NT: 22 } });
    mk('dofmix', `uniform sampler2D t, tB; uniform float uAll; void main(){ vec4 c = texture2D(t, vUv), b = texture2D(tB, vUv); gl_FragColor = vec4(mix(c.rgb, b.rgb, max(smoothstep(.03, .28, b.a), uAll)), c.a); }`, { t: null, tB: null, uAll: 0 });
    mk('down', `uniform sampler2D t; uniform vec2 uPx; uniform float uTh; void main(){ vec3 c = texture2D(t, vUv).rgb * .25; c += texture2D(t, vUv + uPx * vec2(1., 1.)).rgb * .1875; c += texture2D(t, vUv + uPx * vec2(-1., 1.)).rgb * .1875; c += texture2D(t, vUv + uPx * vec2(1., -1.)).rgb * .1875; c += texture2D(t, vUv + uPx * vec2(-1., -1.)).rgb * .1875; if (uTh > 0.) { c = min(c, vec3(24.)); float l = max(c.r, max(c.g, c.b)); c *= smoothstep(uTh, uTh * 3., l) * .85 + .04; } gl_FragColor = vec4(c, 1.); }`, { t: null, uPx: new THREE.Vector2(), uTh: 0 });
    mk('up', `uniform sampler2D t, tL; uniform vec2 uPx; uniform float uK; void main(){ vec3 c = vec3(0.); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) c += texture2D(tL, vUv + vec2(x, y) * uPx).rgb * (x == 0 ? 2. : 1.) * (y == 0 ? 2. : 1.); gl_FragColor = vec4(texture2D(t, vUv).rgb + c / 16. * uK, 1.); }`, { t: null, tL: null, uPx: new THREE.Vector2(), uK: 1 });
    mk('final', `uniform sampler2D tC, tB; uniform float uT, uBl, uEx, uVi, uGr, uSat, uCon, uFade, uLet, uCa, uGray, uLift, uSharp, uSep; uniform vec3 uFc, uLo, uHi; uniform vec2 uPx, uRes;
      float h(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
      vec3 tm(vec3 x){ const float a = 2.51, b = .03, c = 2.43, d = .59, e = .14; x *= .62; return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0., 1.); }
      void main(){ vec2 u = vUv, k = u - .5; float r2 = dot(k, k); vec3 c;
      if (uCa > 0.) { vec2 o = k * r2 * uCa * 8.; c = vec3(texture2D(tC, u + o).r, texture2D(tC, u).g, texture2D(tC, u - o).b); } else c = texture2D(tC, u).rgb;
      if (uSharp > 0.) { vec3 n = texture2D(tC, u + vec2(uPx.x, 0.)).rgb + texture2D(tC, u - vec2(uPx.x, 0.)).rgb + texture2D(tC, u + vec2(0., uPx.y)).rgb + texture2D(tC, u - vec2(0., uPx.y)).rgb; vec3 s = c * 4. - n; c = max(c + clamp(s * uSharp, -.18 * (c + .05), .18 * (c + .05)), 0.); }
      c = mix(c, texture2D(tB, u).rgb, uBl * .24) + texture2D(tB, u).rgb * uBl * .10; c *= uEx; c *= 1. - uVi * smoothstep(.08, .62, r2 * 1.35);
      c = tm(c); c = pow(c, vec3(1. / 2.2)); float l = dot(c, vec3(.299, .587, .114)); c = mix(vec3(l), c, uSat * (1. - uGray)); c = (c - .5) * uCon + .5; c *= mix(uLo, uHi, smoothstep(.05, .85, l)); c = mix(c, vec3(1.08, .96, .76) * l + vec3(.03, .015, 0.), uSep); c += uLift;
      vec2 gp = floor(vUv * uRes); float g = h(gp + fract(uT * 7.31) * 911.) + h(gp * .5 + fract(uT * 3.77) * 531.) - 1.; c += g * uGr * (1. - .55 * l) ;
      c = mix(c, uFc, uFade); if (uLet > 0. && (vUv.y < uLet || vUv.y > 1. - uLet)) c = vec3(0.); gl_FragColor = vec4(c, 1.); }`,
      { tC: null, tB: null, uT: 0, uBl: .5, uEx: 1, uVi: .4, uGr: .05, uSat: .8, uCon: 1, uFade: 0, uLet: 0, uCa: 0, uGray: 0, uLift: 0, uSharp: 0, uSep: 0, uFc: new THREE.Vector3(), uLo: new THREE.Vector3(1, 1, 1), uHi: new THREE.Vector3(1, 1, 1), uPx: new THREE.Vector2(), uRes: new THREE.Vector2() });
  }
  noiseTex: THREE.Texture | null = null;
  private pass(name: string, u: Record<string, any>, rt: THREE.WebGLRenderTarget | null) { const m = this.m[name]; for (const k in u) { const x = m.uniforms[k]; if (!x) continue; if (x.value && (x.value as any).copy && u[k]?.copy && !(u[k] as any).isTexture) x.value.copy(u[k]); else x.value = u[k]; } this.quad.material = m; this.r.setRenderTarget(rt); this.r.render(this.qs, this.qc); }

  private fitSun(cam: THREE.OrthographicCamera, c: THREE.Vector3, R: number, size: number) {
    const d = G.uSunDir.value; cam.left = cam.bottom = -R; cam.right = cam.top = R; cam.near = .1; cam.far = R * 2 + 90; cam.position.copy(c).addScaledVector(d, R + 45); cam.up.set(Math.abs(d.y) > .9 ? 1 : 0, Math.abs(d.y) > .9 ? 0 : 1, 0); cam.lookAt(c); cam.updateMatrixWorld();
    const t = 2 * R / size; const e = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorldInverse.copy(cam.matrixWorld).invert()); const ox = e.x - Math.round(e.x / t) * t, oy = e.y - Math.round(e.y / t) * t; const rx = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), ry = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1); cam.position.addScaledVector(rx, ox).addScaledVector(ry, oy); cam.updateMatrixWorld(); cam.matrixWorldInverse.copy(cam.matrixWorld).invert(); cam.updateProjectionMatrix();
  }
  private bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  private shadowPass(scene: THREE.Scene, cam: THREE.OrthographicCamera, rt: THREE.WebGLRenderTarget, M: THREE.Matrix4, L: number) {
    cam.layers.set(L); const sw: [THREE.Mesh, THREE.Material][] = []; scene.traverseVisible(o => { const m = o as THREE.Mesh; if (m.isMesh && m.layers.isEnabled(L)) { const dm = (m.material as UMat).depthMat; if (dm) { sw.push([m, m.material as THREE.Material]); m.material = dm; } } });
    this.r.setRenderTarget(rt); this.r.clear(true, true, false); this.r.render(scene, cam); for (const [m, a] of sw) m.material = a; M.copy(this.bias).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
  }
  private mirror(cam: THREE.PerspectiveCamera) {
    const c = this.camR, y = this.reflY; c.fov = cam.fov; c.aspect = cam.aspect; c.near = cam.near; c.far = cam.far; c.updateProjectionMatrix(); c.projectionMatrix.copy(cam.projectionMatrix); c.projectionMatrixInverse.copy(cam.projectionMatrixInverse);
    const S = new THREE.Matrix4().set(1, 0, 0, 0, 0, -1, 0, 2 * y, 0, 0, 1, 0, 0, 0, 0, 1); c.matrixAutoUpdate = false; c.matrixWorldAutoUpdate = false; const F = new THREE.Matrix4().makeScale(1, -1, 1); c.matrixWorld.copy(S).multiply(cam.matrixWorld).multiply(F); c.matrixWorldInverse.copy(c.matrixWorld).invert();
    G.uReflM.value.copy(this.bias).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
  }
  /** 근평면을 반사면에 맞춰 바닥 아래를 잘라낸다(프래그먼트 discard 없이) */
  private oblique(c: THREE.PerspectiveCamera) { const pl = new THREE.Plane(new THREE.Vector3(0, 1, 0), -this.reflY - .004).applyMatrix4(c.matrixWorldInverse); const v = new THREE.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant); const e = c.projectionMatrix.elements; const q = new THREE.Vector4((Math.sign(v.x) + e[8]) / e[0], (Math.sign(v.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); v.multiplyScalar(2 / v.dot(q)); e[2] = v.x; e[6] = v.y; e[10] = v.z + 1; e[14] = v.w; }
  prof: Record<string, number> | null = null; private pt = 0;
private mark(n: string) { if (!this.prof) return; const g = this.r.getContext(); const t0 = this.r.getRenderTarget(); this.r.setRenderTarget(this.rtC); g.readPixels(0, 0, 1, 1, g.RGBA, g.FLOAT, new Float32Array(4)); this.r.setRenderTarget(t0); const t = performance.now(); if (n) this.prof[n] = Math.round(t - this.pt); this.pt = t; }
  onPass: ((p: 'refl' | 'main') => void) | null = null;
  render(scene: THREE.Scene, cam: THREE.PerspectiveCamera, fx: THREE.Object3D | null, time: number) {
    const r = this.r, q = this.q, p = this.post; this.frame++; this.mark(''); r.info.reset(); cam.updateMatrixWorld(); G.uTime.value = time; scene.matrixWorldAutoUpdate = false; scene.updateMatrixWorld();
    if (this.useShadow) { this.fitSun(this.camN, this.shadowCenter, this.shadowNear, q.shadow); this.shadowPass(scene, this.camN, this.shN, G.uShNM.value, L_SHADOW); if (this.farEvery === 1 || this.frame % this.farEvery === 1) { this.fitSun(this.camF, this.shadowCenter, this.shadowFar, q.shadow); this.shadowPass(scene, this.camF, this.shF, G.uShFM.value, L_SHADOWF); } }
    this.mark('shadow'); G.uShOn.value = this.useShadow ? 1 : 0; const camPos = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld); const IVP = new THREE.Matrix4();
    const refl = q.refl > 0 && this.useRefl && camPos.y > this.reflY; G.uReflOn.value = refl ? 1 : 0;
    if (refl) { this.mirror(cam); const c = this.camR; G.uCam.value.setFromMatrixPosition(c.matrixWorld); c.layers.set(L_REFL); IVP.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).invert(); G.uRefl.value = null as any; this.oblique(c); r.setRenderTarget(this.rtRefl); r.clear(true, true, false); this.quad.material = this.m.sky; this.m.sky.uniforms.uIVP.value.copy(IVP); r.render(this.qs, this.qc); r.setRenderTarget(this.rtRefl); r.render(scene, c); G.uRefl.value = this.rtRefl.texture; }
    this.mark('refl'); G.uCam.value.copy(camPos); cam.layers.set(L_MAIN); IVP.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse).invert();
    r.setRenderTarget(this.rtMain); r.clear(true, true, false); this.quad.material = this.m.sky; this.m.sky.uniforms.uIVP.value.copy(IVP); r.render(this.qs, this.qc); r.setRenderTarget(this.rtMain); r.render(scene, cam);
    this.mark('main'); const dt = this.rtMain.depthTexture, D = { tDepth: dt, uIP: cam.projectionMatrixInverse, uNF: new THREE.Vector2(cam.near, cam.far) };
    if (q.ao) { this.pass('ao', { ...D, uRes: new THREE.Vector2(this.rtA.width, this.rtA.height) }, this.rtA); this.pass('aoblur', { t: this.rtA.texture, uPx: new THREE.Vector2(1 / this.rtA.width, 1 / this.rtA.height) }, this.rtA2); }
    this.mark('ao'); const vol = q.vol > 0 && p.vol > 0; if (vol) { this.pass('vol', { ...D, uIVP: IVP, uAmt: p.vol, tNoise: this.noiseTex }, this.rtV); this.pass('volblur', { t: this.rtV.texture, uPx: new THREE.Vector2(1 / this.rtV.width, 1 / this.rtV.height) }, this.rtV2); }
    this.mark('vol'); let hasFx = false; if (fx && fx.visible) { hasFx = true; r.setRenderTarget(this.rtFx); r.setClearColor(0, 0); r.clear(true, false, false); G2.tDepth.value = dt; G2.uNF.value.set(cam.near, cam.far); G2.uFxRes.value.set(this.rtFx.width, this.rtFx.height); cam.layers.set(L_FX); r.render(fx, cam); cam.layers.set(L_MAIN); }
    this.mark('fx'); this.pass('comp', { ...D, tC: this.rtMain.texture, tA: this.rtA2.texture, tV: this.rtV2.texture, tFx: this.rtFx.texture, uAo: q.ao ? 1 : 0, uV: vol ? 1 : 0, uF: hasFx ? 1 : 0 }, this.rtC);
    let src = this.rtC;
    if ((q.dof && p.dofRange > 0) || p.blurAll > 0) { this.pass('dofpre', { t: src.texture, uPx: new THREE.Vector2(1 / this.w, 1 / this.h), uD: new THREE.Vector3(p.dofFocus, p.dofRange + p.blurAll * 4, p.dofNear) }, this.rtD); this.pass('dof', { t: this.rtD.texture, uPx: new THREE.Vector2(1 / this.rtD.width, 1 / this.rtD.height), uR: 13 * this.h / 1080 * (1 + p.blurAll * 1.5) }, this.rtD2); this.pass('dofmix', { t: src.texture, tB: this.rtD2.texture, uAll: p.blurAll }, this.rtMain2()); src = this.rtMain2(); }
    this.mark('dof'); let s = src; for (let i = 0; i < 5; i++) { this.pass('down', { t: s.texture, uPx: new THREE.Vector2(1 / s.width, 1 / s.height), uTh: i === 0 ? .85 : 0 }, this.rtB[i]); s = this.rtB[i]; }
    for (let i = 3; i >= 0; i--) { this.upCopy(i); }
    this.pass('final', { tC: src.texture, tB: this.rtU[0].texture, uT: time, uBl: p.bloom, uEx: p.exposure, uVi: p.vignette, uGr: p.grain, uSat: p.sat, uCon: p.contrast, uFade: p.fade, uFc: p.fadeCol, uLet: p.letter, uCa: p.ca, uGray: p.gray, uLift: p.lift, uLo: p.tintLo, uHi: p.tintHi, uSep: p.sepia, uSharp: q.scale < 1 ? .28 : .10, uPx: new THREE.Vector2(1 / this.w, 1 / this.h), uRes: new THREE.Vector2(this.W, this.Hh) }, null); this.mark('post');
  }
  private _m2: THREE.WebGLRenderTarget | null = null;
  private rtMain2() { if (!this._m2 || this._m2.width !== this.w || this._m2.height !== this.h) { this._m2?.dispose(); this._m2 = this.rt(this.w, this.h); } return this._m2; }
  rtU: THREE.WebGLRenderTarget[] = [];
  private upCopy(i: number) { const b = this.rtB[i]; let u = this.rtU[i]; if (!u || u.width !== b.width || u.height !== b.height) { u?.dispose(); u = this.rtU[i] = this.rt(b.width, b.height); } const lo = i === 3 ? this.rtB[4] : this.rtU[i + 1]; this.pass('up', { t: b.texture, tL: lo.texture, uPx: new THREE.Vector2(1 / lo.width, 1 / lo.height), uK: 1.0 }, u); }
}
/** 입자(증기) 셰이더가 쓰는 유니폼 */
export const G2 = { tDepth: { value: null as THREE.Texture | null }, uNF: { value: new THREE.Vector2(.1, 300) }, uFxRes: { value: new THREE.Vector2(1, 1) } };
