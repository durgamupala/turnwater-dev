import { W as seenW, H as seenH, onSize } from './size';
import * as THREE from 'three';
import { installSky, SKY, skyTaken } from '../foot/sky';
import { DIR } from './dir';
import { installReal, REAL, realAirMix, RealCam, realPuff } from './realair';

// The film look shared by the new playable tests: scene in linear HDR -> soft bloom -> sun shafts -> filmic curve, split-tone
// grade, vignette, grain. Phone budget: one full-size MSAA pass, five small bloom passes, one composite.
export interface Grade { exposure: number; bloom: number; threshold: number; shafts: number; lift: THREE.Color; gain: THREE.Color; shadow: THREE.Color; light: THREE.Color; sat: number; contrast: number; vignette: number; grain: number }
export const GRADE = (o: Partial<Grade> = {}): Grade => ({ exposure: 1, bloom: 0.55, threshold: 1.1, shafts: 0.5, lift: new THREE.Color(0, 0, 0), gain: new THREE.Color(1, 1, 1), shadow: new THREE.Color(0.86, 0.98, 1.1), light: new THREE.Color(1.08, 1.0, 0.9), sat: 1.12, contrast: 1.08, vignette: 0.32, grain: 0.025, ...o });

const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const pass = (fs: string, uniforms: Record<string, THREE.IUniform>, o: THREE.ShaderMaterialParameters = {}) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms, depthTest: false, depthWrite: false, toneMapped: false, ...o });

/** A point that is no number at all: a phone's chip may drop a test like !(x >= 0.0), because it assumes that every number is one, so its bits are looked at. Without this the glow makes a white blob of it */
export const SANE = 'bool odd(vec3 c){ uvec3 b = floatBitsToUint(c) & 0x7f800000u; return b.x == 0x7f800000u || b.y == 0x7f800000u || b.z == 0x7f800000u; } vec3 sane(vec3 c){ return odd(c) ? vec3(0.0) : c; }\n';

export class Cine {
  renderer: THREE.WebGLRenderer; grade = GRADE(); sun = new THREE.Vector3(0, 0.2, -1);
  /** screen-space moments the game can push: x aberration, y radial smear, z desaturate-to-cold, w white flash */
  hit = new THREE.Vector4(0, 0, 0, 0); focus = new THREE.Vector2(0.5, 0.5); /** streak: direction, strength; and what stays sharp */ mv = new THREE.Vector3(); at = new THREE.Vector2(0.5, 0.5); at2 = new THREE.Vector2(9, 9);
  /** also read by speed.ts */ rt: THREE.WebGLRenderTarget; private mips: THREE.WebGLRenderTarget[] = []; private ups: THREE.WebGLRenderTarget[] = []; private shaft: THREE.WebGLRenderTarget;
  private quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); private qs = new THREE.Scene(); private qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private mBright: THREE.ShaderMaterial; private mDown: THREE.ShaderMaterial; private mUp: THREE.ShaderMaterial; private mShaft: THREE.ShaderMaterial; private mOut: THREE.ShaderMaterial; private t = 0; private real?: RealCam; private mSoft?: THREE.ShaderMaterial; private mClean?: THREE.ShaderMaterial; private soft?: THREE.WebGLRenderTarget; private flat?: THREE.WebGLRenderTarget; private mAo?: THREE.ShaderMaterial; private mAoB?: THREE.ShaderMaterial; private ao?: THREE.WebGLRenderTarget; private ao2?: THREE.WebGLRenderTarget; /** soft shade where things meet: how much, and how far it reaches in metres. Only after clean() */ touch = new THREE.Vector2(0, 0.5); /** also read by speed.ts */ crisp = 0;
  /** what lies far behind goes a little soft, as through a lens: from, to (metres), how much. Only after clean() */ far = new THREE.Vector3(12, 60, 0);
  constructor(public dpr = Math.min(devicePixelRatio, 1.6), /** the size of the picture, for a page that does not fill the window */ private size: () => [number, number] = () => [seenW(), seenH()]) {
    this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: new URLSearchParams(location.search).has('shot') }); /* asking each program for its complaints makes the page wait for every one of them */ if (!import.meta.env.DEV) this.renderer.debug.checkShaderErrors = false;
    const r = this.renderer; r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.info.autoReset = false;
    const H = { type: THREE.HalfFloatType, depthBuffer: false };
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }); this.shaft = new THREE.WebGLRenderTarget(4, 4, H);
    for (let i = 0; i < 5; i++) { this.mips.push(new THREE.WebGLRenderTarget(4, 4, H)); this.ups.push(new THREE.WebGLRenderTarget(4, 4, H)); }
    this.quad.frustumCulled = false; this.qs.add(this.quad);
    this.mBright = pass(`${SANE}uniform sampler2D t; uniform vec2 px; uniform float th, ex; varying vec2 vUv;
      vec3 s(vec2 o){ vec3 c = clamp(sane(texture2D(t, vUv + o * px).rgb) * ex, vec3(0.0), vec3(24.0)); float l = max(c.r, max(c.g, c.b)); return c / (1.0 + l * 0.25); }
      void main(){ vec3 c = (s(vec2(-1.0)) + s(vec2(1.0, -1.0)) + s(vec2(-1.0, 1.0)) + s(vec2(1.0))) * 0.25; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(th * 0.6, th * 1.6, l), 1.0); }`, { t: { value: null }, px: { value: new THREE.Vector2() }, th: { value: 1 }, ex: { value: 1 } });
    this.mDown = pass(`uniform sampler2D t; uniform vec2 px; varying vec2 vUv; void main(){ vec3 c = texture2D(t, vUv).rgb * 4.0; for (int i = 0; i < 4; i++) { vec2 o = vec2(i < 2 ? -1.0 : 1.0, i == 0 || i == 2 ? -1.0 : 1.0); c += texture2D(t, vUv + o * px).rgb; } gl_FragColor = vec4(c / 8.0, 1.0); }`, { t: { value: null }, px: { value: new THREE.Vector2() } });
    this.mUp = pass(`uniform sampler2D t, b; uniform vec2 px; uniform float k; varying vec2 vUv; void main(){ vec3 c = vec3(0.0);
      c += texture2D(t, vUv + vec2(-2.0, 0.0) * px).rgb + texture2D(t, vUv + vec2(2.0, 0.0) * px).rgb + texture2D(t, vUv + vec2(0.0, 2.0) * px).rgb + texture2D(t, vUv + vec2(0.0, -2.0) * px).rgb;
      c += 2.0 * (texture2D(t, vUv + vec2(-1.0, 1.0) * px).rgb + texture2D(t, vUv + vec2(1.0, 1.0) * px).rgb + texture2D(t, vUv + vec2(1.0, -1.0) * px).rgb + texture2D(t, vUv + vec2(-1.0, -1.0) * px).rgb);
      gl_FragColor = vec4(texture2D(b, vUv).rgb + c / 12.0 * k, 1.0); }`, { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 0.9 } });
    this.mShaft = pass(`uniform sampler2D t; uniform vec2 s; varying vec2 vUv; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main(){ vec2 d = (s - vUv) * 0.85 / 20.0; vec2 u = vUv + d * h(gl_FragCoord.xy); vec3 c = vec3(0.0); float w = 1.0, W = 0.0; for (int i = 0; i < 20; i++) { vec2 e = (u - s) * vec2(1.0, 1.6); c += texture2D(t, u).rgb * w * exp(-dot(e, e) * 14.0); W += w; w *= 0.94; u += d; } gl_FragColor = vec4(c / W, 1.0); }`, { t: { value: null }, s: { value: new THREE.Vector2() } });
    this.mOut = pass(`${SANE}uniform sampler2D t, b, sh; uniform float ex, bl, sk, sat, con, vig, gr, tm, rim; uniform sampler2D so, dp, ao; uniform float tch, skz; uniform vec3 far; uniform vec2 nf; uniform vec3 lift, gain, cS, cL; uniform vec4 hit; uniform vec2 foc, res, at, at2; uniform vec3 mv; varying vec2 vUv;
      float h(vec2 p){ p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
      vec3 film(vec3 x){ x = max(x, 0.0); return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
      void main(){ vec2 d = vUv - foc; float ca = rim + hit.x * 0.012; vec3 c;
        if (hit.y > 0.001 && (mv.z < 0.02 || hit.y > 0.3)) { c = vec3(0.0); for (int i = 0; i < 9; i++) { float k = 1.0 - hit.y * 0.16 * float(i) / 8.0 * smoothstep(0.08, 0.6, length(d)); c += texture2D(t, foc + d * k).rgb; } c /= 9.0; }
        else if (mv.z > 0.003) { vec2 as = vec2(res.x / res.y, 1.0), q = (vUv - at) * as, q2 = (vUv - at2) * as; float w = smoothstep(0.15, 0.42, length(q)) * smoothstep(0.10, 0.30, length(q2)) * mv.z; vec2 s = vec2(mv.x, mv.y * res.x / res.y) * w; c = vec3(0.0); float ws = 0.0; for (int i = 0; i < 15; i++) { vec3 e = texture2D(t, vUv + s * (float(i) / 7.0 - 1.0)).rgb; float g = 1.0 / (1.0 + dot(e, vec3(0.33))); c += e * g; ws += g; } c /= ws; }
        else if (rim == 0.0) { /* one bright point alone among dark ones is the sky through a hair's breadth between two pieces: it would glitter as you walk */ c = texture2D(t, vUv).rgb; vec2 p = 1.0 / res; vec3 n = texture2D(t, vUv + vec2(0.0, p.y)).rgb, s = texture2D(t, vUv - vec2(0.0, p.y)).rgb, e = texture2D(t, vUv + vec2(p.x, 0.0)).rgb, w = texture2D(t, vUv - vec2(p.x, 0.0)).rgb, g = vec3(0.3, 0.6, 0.1); float H = max(max(dot(n, g), dot(s, g)), max(dot(e, g), dot(w, g))); if (dot(c, g) > H * 1.6 + 0.01) c = (n + s + e + w) * 0.25; }
        else c = vec3(texture2D(t, foc + d * (1.0 + ca)).r, texture2D(t, vUv).g, texture2D(t, foc + d * (1.0 - ca)).b);
        if (odd(c)) { /* its neighbours stand in for it */ vec2 p = 2.0 / res; vec4 n = vec4(0.0); for (int i = 0; i < 8; i++) { float a = float(i) * 0.7854; vec3 e = texture2D(t, vUv + vec2(cos(a), sin(a)) * p * (i % 2 == 0 ? 1.0 : 2.0)).rgb; if (!odd(e)) n += vec4(e, 1.0); } c = n.rgb / max(n.a, 1.0); }
        if (tch > 0.0) { float a = texture2D(ao, vUv - 1.0 / res).r; c *= pow(vec3(a), vec3(0.92, 1.0, 1.06)); }
        if (far.z > 0.0 && hit.y < 0.001 && mv.z < 0.003) { float z = nf.x * nf.y / (nf.y - texture2D(dp, vUv).r * (nf.y - nf.x)); c = mix(c, texture2D(so, vUv).rgb, smoothstep(far.x, far.y, z) * far.z); }
        c = c * ex + texture2D(b, vUv).rgb * bl + texture2D(sh, vUv).rgb * sk * (skz > 0.0 ? 1.0 - 0.94 * exp(-nf.x * nf.y / (nf.y - texture2D(dp, vUv).r * (nf.y - nf.x)) / skz) : 1.0); /* a beam is lit dust: the more air lies before a thing, the more of it; a man one metre away has none */
        c = c * gain + lift; float l0 = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(c, vec3(l0) * vec3(0.72, 0.95, 1.3), hit.z * 0.8); c += hit.w * vec3(1.0, 0.97, 0.9);
        { /* fire keeps its colour on the way to white: orange must not clip to yellow */ float m = max(c.r, max(c.g, c.b)); c = mix(film(c), c / max(m, 1e-4) * film(vec3(m)), 0.5 * smoothstep(1.0, 2.2, m)); } float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c *= mix(cS, cL, smoothstep(0.08, 0.7, l)); c = mix(vec3(l), c, sat);
        c = pow(max(c, 0.0), vec3(1.0 / 2.2)); if (rim > 0.0) c = clamp(mix(vec3(0.5), c, con), 0.0, 1.0); else { /* the same steepness in the middle, but shade keeps its drawing and light does not clip */ c = min(c, 1.0); c = mix(0.5 * pow(max(2.0 * c, 0.0), vec3(con)), 1.0 - 0.5 * pow(max(2.0 * (1.0 - c), 0.0), vec3(con)), step(0.5, c)); }
        vec2 v = (vUv - 0.5) * vec2(0.8, 1.0); c *= 1.0 - vig * smoothstep(0.15, 0.85, dot(v, v) * 2.4);
        c += (h(floor(vUv * res) + tm) - 0.5) * gr; gl_FragColor = vec4(c, 1.0); }`,
      { t: { value: null }, b: { value: null }, sh: { value: null }, ex: { value: 1 }, bl: { value: 0 }, sk: { value: 0 }, sat: { value: 1 }, con: { value: 1 }, vig: { value: 0 }, gr: { value: 0 }, tm: { value: 0 }, rim: { value: 0.0012 }, so: { value: null }, ao: { value: null }, tch: { value: 0 }, skz: { value: 0 }, dp: { value: null }, far: { value: this.far }, nf: { value: new THREE.Vector2(0.05, 1200) }, lift: { value: null }, gain: { value: null }, cS: { value: null }, cL: { value: null }, hit: { value: this.hit }, foc: { value: this.focus }, at: { value: this.at }, at2: { value: this.at2 }, mv: { value: this.mv }, res: { value: new THREE.Vector2() } });
    if (REAL) this.real = new RealCam(this.rt, this.mOut, pass);
    document.body.prepend(r.domElement); this.fit(); onSize(() => this.fit());
  }
  /** ?fps: a small readout for testing on a real phone. Pictures a second over the last two seconds, the slowest one in twenty, and what was drawn */
  private meter = new URLSearchParams(location.search).has('fps') ? (() => {
    const d = document.createElement('div'); d.style.cssText = 'position:fixed;left:6px;bottom:6px;z-index:99;padding:5px 8px;background:rgba(0,0,0,.72);color:#fff;font:600 12px/1.35 ui-monospace,monospace;white-space:pre;pointer-events:none'; document.body.append(d); let last = performance.now(), shown = last; const all: { t: number; ms: number }[] = [];
    return () => { const t = performance.now(); all.push({ t, ms: t - last }); last = t; while (all.length && all[0].t < t - 2000) all.shift(); if (t - shown < 500 || all.length < 2) return; shown = t; const s = all.map((a) => a.ms).sort((a, b) => a - b), i = this.renderer.info.render;
      d.textContent = `${((all.length - 1) * 1000 / (t - all[0].t)).toFixed(0)} fps   slow ${s[Math.floor(s.length * 0.95)].toFixed(0)} ms\n${i.calls} draws  ${(i.triangles / 1000).toFixed(0)}k tris\n${this.rt.width} x ${this.rt.height}  light ${this.light}`; };
  })() : null; /** how far the picture has been lightened (pace.ts) */ light: number | string = '-';
  /** A clean picture on a phone: the scene is drawn at `dpr`, its edges are smoothed once the colours are final (bright sky against a dark roof
      stays jagged however many samples the scene has), and it is laid on a finer canvas. No colour fringes; far things may go soft (far). */
  clean(crisp = Math.min(devicePixelRatio, 2.5)) {
    this.crisp = crisp; this.mOut.uniforms.rim.value = 0; this.rt.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
    this.soft = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }); this.flat = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false });
    // the soft picture: a small disc, and nothing near bleeds into what is far
    this.mSoft = pass(`${SANE}uniform sampler2D t, dp; uniform vec2 px, nf; uniform vec3 far; varying vec2 vUv; float z(vec2 u){ return nf.x * nf.y / (nf.y - texture2D(dp, u).r * (nf.y - nf.x)); }
      void main(){ vec3 c = vec3(0.0); float W = 0.0; for (int i = 0; i < 16; i++) { float f = float(i), r = sqrt((f + 0.5) / 16.0), a = f * 2.3999632; vec2 u = vUv + vec2(cos(a), sin(a)) * r * px; vec3 e = clamp(sane(texture2D(t, u).rgb), vec3(0.0), vec3(12.0)); float w = 0.02 + smoothstep(far.x * 0.6, far.x * 1.5, z(u)); c += e * w; W += w; } gl_FragColor = vec4(c / W, 1.0); }`, { t: { value: null }, dp: { value: null }, px: { value: new THREE.Vector2() }, nf: this.mOut.uniforms.nf, far: { value: this.far } });
    // shade from depth: how much of the half space over a point is filled by its neighbours; every point turns its samples in a pattern of four by four, and exactly four by four are averaged after it, so no weave is left
    this.ao2 = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }); this.mAoB = pass('uniform sampler2D t; uniform vec2 px; varying vec2 vUv; void main(){ vec2 u = vUv + px * 0.5; gl_FragColor = 0.25 * (texture2D(t, u - px) + texture2D(t, u + px) + texture2D(t, u + vec2(px.x, -px.y)) + texture2D(t, u + vec2(-px.x, px.y))); }', { t: { value: null }, px: { value: new THREE.Vector2() } });
    this.ao = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false });
    this.mAo = pass(`uniform sampler2D dp; uniform vec2 nf, tn, k; varying vec2 vUv; vec3 at(vec2 u){ float z = nf.x * nf.y / (nf.y - texture2D(dp, u).r * (nf.y - nf.x)); return vec3((u * 2.0 - 1.0) * tn * z, z); }
      void main(){ vec3 P = at(vUv); if (P.z > 45.0) { gl_FragColor = vec4(1.0); return; } vec3 N = normalize(cross(dFdy(P), dFdx(P))); vec2 g = floor(mod(gl_FragCoord.xy, 4.0)); float a0 = (g.x + g.y * 4.0) * 2.3562, r = k.y / P.z, s = 0.0; r = min(r, 0.35);
        for (int i = 0; i < 10; i++) { float f = (float(i) + 0.5) / 10.0, a = a0 + float(i) * 2.3999632; vec3 v = at(vUv + vec2(cos(a), sin(a)) * f * r * 0.5 / tn) - P; float vv = dot(v, v); s += max(dot(v, N) - 0.012 * P.z * 0.5 - 0.004, 0.0) / (vv + 0.012) * sqrt(vv) * smoothstep(k.y * k.y * 1.6, 0.0, vv); }
        gl_FragColor = vec4(vec3(1.0 - k.x * clamp(s / 10.0 * 2.2, 0.0, 1.0) * smoothstep(45.0, 25.0, P.z)), 1.0); }`, { dp: { value: null }, nf: this.mOut.uniforms.nf, tn: { value: new THREE.Vector2() }, k: { value: this.touch } });
    // edge smoothing along the edge, then a little sharpening that never leaves the range of its neighbours
    this.mClean = pass(`uniform sampler2D t; uniform vec2 px; varying vec2 vUv; float l(vec3 c){ return dot(c, vec3(0.299, 0.587, 0.114)); }
      void main(){ vec3 m = texture2D(t, vUv).rgb, a = texture2D(t, vUv + px * vec2(-0.5, -0.5)).rgb, b = texture2D(t, vUv + px * vec2(0.5, -0.5)).rgb, c = texture2D(t, vUv + px * vec2(-0.5, 0.5)).rgb, d = texture2D(t, vUv + px * vec2(0.5, 0.5)).rgb;
        vec3 n = texture2D(t, vUv + vec2(0.0, px.y)).rgb, s = texture2D(t, vUv - vec2(0.0, px.y)).rgb, e = texture2D(t, vUv + vec2(px.x, 0.0)).rgb, w = texture2D(t, vUv - vec2(px.x, 0.0)).rgb;
        float la = l(a), lb = l(b), lc = l(c), ld = l(d), lm = l(m), lo = min(lm, min(min(l(n), l(s)), min(l(e), l(w)))), hi = max(lm, max(max(l(n), l(s)), max(l(e), l(w)))), R = hi - lo; vec3 o = m;
        float edge = smoothstep(max(0.035, hi * 0.10), max(0.08, hi * 0.24), R);
        if (edge > 0.0) { vec2 g = vec2(-((la + lb) - (lc + ld)), (la + lc) - (lb + ld)); float k = 1.0 / (min(abs(g.x), abs(g.y)) + max((la + lb + lc + ld) * 0.03, 0.008)); g = clamp(g * k, -6.0, 6.0) * px;
          vec3 A = 0.5 * (texture2D(t, vUv - g / 6.0).rgb + texture2D(t, vUv + g / 6.0).rgb), B = A * 0.5 + 0.25 * (texture2D(t, vUv - g * 0.5).rgb + texture2D(t, vUv + g * 0.5).rgb); float lB = l(B); o = mix(m, lB < lo || lB > hi ? A : B, edge); }
        vec3 av = (n + s + e + w) * 0.25, mn = min(m, min(min(n, s), min(e, w))), mx = max(m, max(max(n, s), max(e, w))); o = mix(clamp(o + (m - av) * 0.45, mn, mx), o, edge); gl_FragColor = vec4(o, 1.0); }`, { t: { value: null }, px: { value: new THREE.Vector2() } });
    this.fit();
  }
  /** how fine the canvas is on which the finished picture is laid, at most */ canvas(most: number) { if (!this.finest) this.finest = this.crisp; this.crisp = Math.min(this.finest, most); } private finest = 0;
  fit() {
    const r = this.renderer; r.setPixelRatio(Math.max(this.dpr, this.crisp)); r.setSize(...this.size()); const s = r.getDrawingBufferSize(new THREE.Vector2()); if (this.crisp) { const z = this.size(); s.set(Math.round(z[0] * this.dpr), Math.round(z[1] * this.dpr)); this.flat!.setSize(s.x, s.y); this.soft!.setSize(s.x >> 2, s.y >> 2); this.ao!.setSize(s.x >> 1, s.y >> 1); this.ao2!.setSize(s.x >> 1, s.y >> 1); } this.rt.setSize(s.x, s.y);
    for (let i = 0; i < 5; i++) { const w = Math.max(2, s.x >> (i + 2)), h = Math.max(2, s.y >> (i + 2)); this.mips[i].setSize(w, h); this.ups[i].setSize(w, h); } this.shaft.setSize(s.x >> 3, s.y >> 3); (this.mOut.uniforms.res.value as THREE.Vector2).copy(s);
  }
  /** everything that will be drawn goes to the chip without the page standing still meanwhile, at most `most` ms: first all programs at once in the background, then one thing of each look, a few at a time. Whoever isn't ready by then is made when it's drawn */
  async warm(scene: THREE.Scene, camera: THREE.Camera, most = 45000) {
    const r = this.renderer, c = r.getContext() as WebGL2RenderingContext, end = performance.now() + most, nap = (ms: number) => new Promise((y) => setTimeout(y, ms)), on = <T>(f: () => T) => { const was = r.getRenderTarget(); r.setRenderTarget(this.rt); try { return f(); } finally { r.setRenderTarget(was); } };
    scene.updateMatrixWorld(); await Promise.race([on(() => r.compileAsync(scene, camera)), nap(most)]);
    const seen = new Set<string>(), all: THREE.Object3D[] = [], one: THREE.Mesh[] = []; scene.traverseVisible((o) => { const m = o as THREE.Mesh; if (!m.isMesh && !(o as THREE.Points).isPoints && !(o as THREE.Line).isLine && !(o as THREE.Sprite).isSprite) return; all.push(o); const k = [m.material].flat().map((q) => q.uuid).join() + ((o as THREE.InstancedMesh).isInstancedMesh ? 'i' : '') + ((o as THREE.SkinnedMesh).isSkinnedMesh ? 's' : ''); if (!seen.has(k)) { seen.add(k); one.push(m); } });
    const shade = r.shadowMap.autoUpdate, need = r.shadowMap.needsUpdate; r.shadowMap.autoUpdate = false; r.shadowMap.needsUpdate = false;
    for (let i = 0; i < one.length && performance.now() < end; i += 6) { const some = one.slice(i, i + 6), mask = new Map(all.map((o) => [o, o.layers.mask])), cull = some.map((o) => o.frustumCulled); for (const o of all) o.layers.mask = 0; some.forEach((o) => { o.layers.mask = mask.get(o)!; o.frustumCulled = false; }); try { on(() => r.render(scene, camera)); } finally { mask.forEach((m, o) => (o.layers.mask = m)); some.forEach((o, n) => (o.frustumCulled = cull[n])); }
      const f = c.fenceSync(c.SYNC_GPU_COMMANDS_COMPLETE, 0); c.flush(); while (f && performance.now() < end && c.clientWaitSync(f, 0, 0) === c.TIMEOUT_EXPIRED) await nap(8); if (f) c.deleteSync(f); await nap(0); }
    r.shadowMap.autoUpdate = shade; r.shadowMap.needsUpdate = need;
  }
  private run(m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null) { this.quad.material = m; this.renderer.setRenderTarget(to); this.renderer.render(this.qs, this.qc); }
  render(scene: THREE.Scene, camera: THREE.PerspectiveCamera) {
    this.meter?.(); const r = this.renderer, g = this.grade; r.info.reset(); this.real?.tick(scene); r.setRenderTarget(this.rt); skyTaken(camera.position); r.render(scene, camera); this.real?.before(this.rt, scene, camera, g.exposure, (m, to) => this.run(m, to));
    const b = this.mBright.uniforms; b.t.value = this.rt.texture; b.px.value.set(1 / this.rt.width, 1 / this.rt.height); b.th.value = g.threshold; b.ex.value = g.exposure; this.run(this.mBright, this.mips[0]);
    for (let i = 1; i < 5; i++) { const u = this.mDown.uniforms, s = this.mips[i - 1]; u.t.value = s.texture; u.px.value.set(1 / s.width, 1 / s.height); this.run(this.mDown, this.mips[i]); }
    let low = this.mips[4]; for (let i = 3; i >= 0; i--) { const u = this.mUp.uniforms; u.t.value = low.texture; u.b.value = this.mips[i].texture; u.px.value.set(1 / low.width, 1 / low.height); this.run(this.mUp, this.ups[i]); low = this.ups[i]; }
    // sun shafts: only when the sun is ahead of the camera
    const p = this.sun.clone().multiplyScalar(1e4).add(camera.position).project(camera), f = camera.getWorldDirection(new THREE.Vector3()).dot(this.sun); const k = f > 0 ? THREE.MathUtils.smoothstep(f, 0.3, 0.8) * g.shafts : 0;
    if (k > 0) { this.mShaft.uniforms.t.value = this.mips[1].texture; this.mShaft.uniforms.s.value.set(p.x * 0.5 + 0.5, p.y * 0.5 + 0.5); this.run(this.mShaft, this.shaft); }
    const o = this.mOut.uniforms; o.t.value = this.rt.texture; o.b.value = this.ups[0].texture; o.sh.value = this.shaft.texture; o.ex.value = g.exposure; o.bl.value = g.bloom * 0.35; o.sk.value = k; o.sat.value = g.sat; o.con.value = g.contrast; o.vig.value = g.vignette; o.gr.value = g.grain; o.tm.value = (this.t = (this.t + 0.137) % 7); o.lift.value = g.lift; o.gain.value = g.gain; o.cS.value = g.shadow; o.cL.value = g.light; this.real?.grade(o);
    if (!this.crisp) { this.run(this.mOut, null); return; }
    const u = o.nf.value as THREE.Vector2; u.set(camera.near, camera.far); if (k > 0) { o.dp.value = this.rt.depthTexture; o.skz.value = 14; } o.tch.value = this.touch.x; if (this.touch.x > 0) { const v = this.mAo!.uniforms, e = camera.projectionMatrix.elements; v.dp.value = this.rt.depthTexture; v.tn.value.set(1 / e[0], 1 / e[5]); this.run(this.mAo!, this.ao!); const w = this.mAoB!.uniforms; w.t.value = this.ao!.texture; w.px.value.set(1 / this.ao!.width, 1 / this.ao!.height); this.run(this.mAoB!, this.ao2!); o.ao.value = this.ao2!.texture; } if (this.far.z > 0) { const v = this.mSoft!.uniforms; v.t.value = this.rt.texture; v.dp.value = o.dp.value = this.rt.depthTexture; v.px.value.set(0.0042 * camera.projectionMatrix.elements[5] / camera.aspect, 0.0042 * camera.projectionMatrix.elements[5]); this.run(this.mSoft!, this.soft!); o.so.value = this.soft!.texture; }
    this.run(this.mOut, this.flat!); const c = this.mClean!.uniforms; c.t.value = this.flat!.texture; c.px.value.set(1 / this.flat!.width, 1 / this.flat!.height); this.run(this.mClean!, null);
  }
}

// ---------- air ----------
// One haze for everything: exponential in distance, thicker low down, and it glows toward the sun. Replaces three's fog
// chunks, so every built-in material with fog picks it up. Custom shaders call airGLSL + air(col, worldPos).
export const AIR = { uAirSun: { value: new THREE.Vector3(0, 0.2, -1) }, uAirCool: { value: new THREE.Color(0.2, 0.3, 0.4) }, uAirWarm: { value: new THREE.Color(1.5, 0.8, 0.4) }, uAirD: { value: new THREE.Vector4(0.002, 0.02, 0, 8) }, /** mist begins this many metres away; 0 = at the eye */ uAirFrom: { value: 0 }, /** you, for seeThrough() below; w = 1 while you are in the picture */ uSeeTo: { value: new THREE.Vector4() } };   // density, fall-off with height, base height, glow tightness
export const airGLSL = realAirMix(/* glsl */ `uniform vec3 uAirSun, uAirCool, uAirWarm; uniform vec4 uAirD; uniform float uAirFrom;
  vec3 airCol(vec3 V){ float m = max(dot(V, uAirSun), 0.0); return uAirCool * (0.75 + 0.25 * V.y) + uAirWarm * (pow(m, uAirD.w) * 0.75 + 0.12 * m); }
  float airAmt(vec3 p){ vec3 d = p - cameraPosition; float L = length(d), h0 = cameraPosition.y - uAirD.z, dy = d.y; float k = uAirD.y * dy; float I = exp(-uAirD.y * h0) * (abs(k) > 1e-3 ? (1.0 - exp(-k)) / k : 1.0); return 1.0 - exp(-uAirD.x * max(L - uAirFrom, 0.0) * min(I, 40.0)); }
  vec3 air(vec3 c, vec3 p){ return mix(c, airCol(normalize(p - cameraPosition)), airAmt(p)); }`);
export function installAir() {
  installReal(AIR);
  const C = THREE.ShaderChunk as Record<string, string>;
  C.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vAirP;\n#endif';
  C.fog_vertex = '#ifdef USE_FOG\n{ vec4 aw = vec4(transformed, 1.0);\n#ifdef USE_INSTANCING\naw = instanceMatrix * aw;\n#endif\nvAirP = (modelMatrix * aw).xyz; }\n#endif';
  C.fog_pars_fragment = '#ifdef USE_FOG\nvarying vec3 vAirP;\n#ifdef SEE_THROUGH\nuniform vec4 uSeeTo;\n#endif\n' + airGLSL + '\n#endif';
  C.clipping_planes_fragment += '\n#if defined(USE_FOG) && defined(SEE_THROUGH)\nif (uSeeTo.w > 0.5 && /* what does not reach his head stays whole */ vAirP.y > uSeeTo.y + 0.2) { vec3 a = uSeeTo.xyz - cameraPosition, b = vAirP - cameraPosition; float L = length(a), t = dot(a, b) / L, r = length(b - a * (t / L)), h = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))); if (t < L - 0.45 && r < 0.1 + (0.42 + 0.12 * h) * max(t, 0.0) / L) discard; }\n#endif';
  C.fog_fragment = '#ifdef USE_FOG\ngl_FragColor.rgb = air(gl_FragColor.rgb, vAirP);\n#endif';
  // built-in shaders get the shared uniforms by reference
  for (const s of Object.values(THREE.ShaderLib)) if ((s as { uniforms?: object }).uniforms) Object.assign((s as { uniforms: Record<string, THREE.IUniform> }).uniforms, AIR, SKY); installSky();
}
/** things that may stand between the camera and you: whatever covers you is left out. Before airOn(), and only for what needs it, because phones draw such materials more slowly */
export function seeThrough(root: THREE.Object3D) { root.traverse((o) => { const m = (o as THREE.Mesh).material; for (const x of Array.isArray(m) ? m : m ? [m] : []) if (!x.userData.whole) x.defines = { ...x.defines, SEE_THROUGH: '' }; }); }
/** three clones ShaderLib uniforms per material, so each built-in material is pointed back at the shared ones */
export function airOn(root: THREE.Object3D) {
  root.traverse((o) => { const m = (o as THREE.Mesh).material; for (const x of Array.isArray(m) ? m : m ? [m] : []) hookAir(x); });
}
export function hookAir(m: THREE.Material) {
  if (m.userData.air || (m as THREE.ShaderMaterial).isShaderMaterial) return; m.userData.air = true; const prev = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m);
  m.onBeforeCompile = (s, r) => { prev(s, r); Object.assign(s.uniforms, AIR, SKY); }; m.customProgramCacheKey = () => key() + '|air';
}

export const NOISE = /* glsl */ `float h31(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float n3(vec3 x){ vec3 i = floor(x), f = fract(x), s = f * f * (3.0 - 2.0 * f); return mix(mix(mix(h31(i), h31(i + vec3(1,0,0)), s.x), mix(h31(i + vec3(0,1,0)), h31(i + vec3(1,1,0)), s.x), s.y), mix(mix(h31(i + vec3(0,0,1)), h31(i + vec3(1,0,1)), s.x), mix(h31(i + vec3(0,1,1)), h31(i + vec3(1,1,1)), s.x), s.y), s.z); }
  float fbm(vec3 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 6; i++) { s += a * n3(p); p = p * 2.03 + vec3(1.7, 9.2, 3.1); a *= 0.5; } return s; }`;

// ---------- sky ----------
export interface SkyLook { sun: THREE.Vector3; zenith: THREE.Color; mid: THREE.Color; low: THREE.Color; glow: THREE.Color; disc: THREE.Color; cloudLit: THREE.Color; cloudDark: THREE.Color; cover: number; seed: number; scale?: number; ground?: THREE.Color }
/** paints the whole sky once (clouds lit from the sun's side), as the backdrop and as the light everything reflects */
export function paintSky(renderer: THREE.WebGLRenderer, L: SkyLook, w = 2048) {
  const rt = new THREE.WebGLRenderTarget(w, w / 2, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false }); rt.texture.mapping = THREE.EquirectangularReflectionMapping; rt.texture.wrapS = THREE.RepeatWrapping;
  const m = pass(`varying vec2 vUv; uniform vec3 sun, zen, mid, low, glow, disc, lit, dark, gnd; uniform float cover, seed, sc; ${NOISE}
    float dens(vec3 q){ vec3 w = vec3(fbm(q * 0.6 + seed), 0.0, fbm(q * 0.6 + seed + 7.3)); return fbm(q * vec3(1.0, 1.0, 1.0) + w * 1.3 + seed); }
    void main(){ float th = (vUv.x - 0.5) * 6.2831853, ph = (vUv.y - 0.5) * 3.14159265; vec3 V = vec3(cos(th) * cos(ph), sin(ph), sin(th) * cos(ph));
      float y = max(V.y, 0.0), m = max(dot(V, sun), 0.0); vec3 c = mix(low, mid, smoothstep(0.0, 0.22, y)); c = mix(c, zen, smoothstep(0.12, 0.75, y));
      c += glow * (pow(m, 6.0) * 0.45 + pow(m, 40.0) * 0.9 + pow(m, 400.0) * 3.0) * exp(-y * 1.5); c += disc * smoothstep(0.99955, 0.99985, m);
      if (V.y > 0.005) { vec3 P = V / (V.y + 0.16) * sc; vec3 q = vec3(P.x, 0.0, P.z);
        float d = dens(q), a = smoothstep(1.0 - cover, 1.0 - cover + 0.28, d); vec3 sd = normalize(vec3(sun.x, 0.0, sun.z)) * 0.22;
        float t = max(0.0, dens(q + sd) - d + 0.12) * 3.2; float lt = exp(-t * 2.2) ; float thick = smoothstep(0.0, 0.5, d - (1.0 - cover));
        vec3 k = mix(lit * (0.35 + 1.6 * pow(m, 3.0) + 2.6 * pow(m, 24.0) * (1.0 - thick)), dark, clamp(1.0 - lt * (1.0 - thick * 0.75), 0.0, 1.0));
        c = mix(c, k, a * smoothstep(0.005, 0.1, V.y) * 0.96); }
      if (V.y < 0.0) c = mix(${REAL ? 'c' : 'low + glow * pow(m, 8.0) * 0.4'}, gnd, smoothstep(0.0, -0.18, V.y));
      gl_FragColor = vec4(c, 1.0); }`, { sun: { value: L.sun }, zen: { value: L.zenith }, mid: { value: L.mid }, low: { value: L.low }, glow: { value: L.glow }, disc: { value: L.disc }, lit: { value: L.cloudLit }, dark: { value: L.cloudDark }, gnd: { value: L.ground ?? L.low }, cover: { value: L.cover }, seed: { value: L.seed }, sc: { value: L.scale ?? 1 } });
  const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; const s = new THREE.Scene(), flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); s.add(q); const draw = (to: THREE.WebGLRenderTarget) => { renderer.setRenderTarget(to); renderer.render(s, flat); renderer.setRenderTarget(null); }; draw(rt);
  /* what things reflect needs a quarter of the points */ const half = Math.min(w, 1024), sm = half === w ? rt : new THREE.WebGLRenderTarget(half, half / 2, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false }); if (sm !== rt) { sm.texture.mapping = THREE.EquirectangularReflectionMapping; sm.texture.wrapS = THREE.RepeatWrapping; draw(sm); }
  const pm = new THREE.PMREMGenerator(renderer), er = pm.fromEquirectangular(sm.texture); pm.dispose(); m.dispose(); q.geometry.dispose(); if (sm !== rt) sm.dispose(); return { back: rt.texture, env: er.texture, /** gives the memory back: throwing away a texture that was painted here does not */ free() { rt.dispose(); er.dispose(); } };
}

/** the painted sky behind everything. As scene.background three.js keeps it a second time, as a cube of 48 MB */
export function skyDome() {
  const m = new THREE.ShaderMaterial({ uniforms: { t: { value: null as THREE.Texture | null } }, side: THREE.DoubleSide, depthTest: false, depthWrite: false, toneMapped: false,
    /* one triangle over the whole picture: on a box round the camera its edge showed as a hard line in the sky */ vertexShader: 'varying vec3 vD; void main(){ vec2 p = position.xy * 2.0; vD = vec3((p + projectionMatrix[2].xy) / vec2(projectionMatrix[0][0], projectionMatrix[1][1]), -1.0) * mat3(viewMatrix); gl_Position = vec4(p, 1.0, 1.0); }',
    fragmentShader: 'uniform sampler2D t; varying vec3 vD; void main(){ vec3 d = normalize(vD); vec2 u = vec2(atan(d.z, d.x) * 0.15915494 + 0.5, asin(clamp(d.y, -1.0, 1.0)) * 0.31830989 + 0.5); gl_FragColor = vec4(textureLod(t, u, 0.0).rgb, 1.0); }' });
  const o = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-0.5, -0.5, 0, 1.5, -0.5, 0, -0.5, 1.5, 0], 3)), m); o.name = 'sky'; o.frustumCulled = false; o.renderOrder = -1e6; o.raycast = () => { /* nothing to hit */ }; return { o, set: (x: THREE.Texture) => { m.uniforms.t.value = x; } };
}

// ---------- particles ----------
// One pool, two draws: lit smoke / dust (alpha) and light (sparks, fire, additive). Integrated on the GPU from the spawn state.
export type Puff = { p: THREE.Vector3; v?: THREE.Vector3; life: number; size: number; grow?: number; drag?: number; up?: number; col: THREE.Color; a?: number; kind?: 0 | 1 | 2 | 3; stretch?: number };   // kind 0 smoke, 1 fire, 2 spark, 3 flash
export class Puffs {
  group = new THREE.Group(); t = 0; /** 1 = as they are; less while the player has to choose where to throw */ thin = { value: 1 }; /** the most it goes back to */ thick = 1; /** people near the camera (x, y of the chest, z, 1). Thin grey smoke between them and the camera fades: over a dark coat it has the colour of the street behind, and the man looked see-through */ men = { value: Array.from({ length: 12 }, () => new THREE.Vector4()) }; private pools: { n: number; next: number; a: THREE.InstancedBufferAttribute[]; m: THREE.ShaderMaterial; lo: number; hi: number }[] = [];
  /** the ground came this far toward you, and the smoke over it with it */ drift(d: number) { for (const p of this.pools) { const v = p.a[0].array; for (let i = 2; i < v.length; i += 4) v[i] += d; p.lo = 0; p.hi = p.n - 1; } }
  constructor(n = 1200, nl = 1600, sunCol = new THREE.Color(1, 0.7, 0.4)) {
    for (const [k, N] of [[0, n], [1, nl]] as const) { const g = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1); g.index = q.index; g.setAttribute('position', q.getAttribute('position')); g.instanceCount = N;
      const a = ['aP', 'aV', 'aS', 'aC'].map((nm) => { const at = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute(nm, at); return at; }); for (let i = 0; i < N; i++) a[0].array[i * 4 + 3] = -1e6; const aK = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4).setUsage(THREE.DynamicDrawUsage); g.setAttribute('aK', aK); a.push(aK);
      const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: k ? THREE.CustomBlending : THREE.NormalBlending, ...(k ? { blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor } : {}), uniforms: { ...AIR, uT: { value: 0 }, uSunC: { value: sunCol }, uThin: this.thin, uMen: this.men },
        vertexShader: `attribute vec4 aP, aV, aS, aC, aK; uniform float uT; uniform vec4 uMen[12]; varying vec2 vUv; varying vec4 vC; varying vec4 vK; varying vec3 vW; varying float vX; ${DIR ? 'varying float vH;' : ''}
          void main(){ float age = uT - aP.w, life = aV.w; if (age < 0.0 || age > life) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } float x = age / life, k = max(aS.z, 1e-3), ek = (1.0 - exp(-k * age)) / k;
            vec3 g = vec3(0.0, aS.w, 0.0) / k, p = aP.xyz + (aV.xyz - g) * ek + g * age, v = (aV.xyz - g) * exp(-k * age) + g; float size = aS.x * (1.0 + aS.y * (1.0 - exp(-3.0 * x)));
            vec4 mv = viewMatrix * vec4(p, 1.0); vec2 c = position.xy; if (aK.y > 0.0) { vec2 vv = (viewMatrix * vec4(v, 0.0)).xy; float L = length(vv); vec2 ax = L > 1e-4 ? vv / L : vec2(1.0, 0.0), ay = vec2(-ax.y, ax.x); mv.xy += ax * c.x * (size + L * aK.y) + ay * c.y * size; }
            else { float a = aK.z * 6.28 + age * (aK.z - 0.5) * 0.7, cs = cos(a), sn = sin(a); mv.xy += mat2(cs, sn, -sn, cs) * c * size; ${DIR ? 'vH = p.y + (sn * c.x + cs * c.y) * size;' : ''} }
            vUv = position.xy + 0.5; vC = aC; vK = aK; if (aK.x < 0.5 && size < 2.6) { float clear = 1.0; for (int i = 0; i < 12; i++) { if (uMen[i].w < 0.5) break; vec3 d = uMen[i].xyz - cameraPosition; float L = length(d); d /= L; vec3 o = p - cameraPosition; float t = dot(o, d); if (t > L + 0.9 + size * 0.4 || t < 0.0) continue; o -= d * t; o.y *= 0.6; clear = min(clear, smoothstep(size * 0.4, size * 0.5 + 0.7, length(o))); } vC.a *= mix(0.16, 1.0, clear); /* and no cloud right before his eyes: its edge cut a face in two */ if (size > 0.8) vC.a *= smoothstep(0.6, 2.6, -mv.z); } vX = x; vW = p; gl_Position = projectionMatrix * mv; if (aK.x < 1.5) { /* a cloud has depth: compare it from its near side, so walls do not slice it */ vec4 nr = mv; nr.xyz *= 1.0 - min(0.7, size * 0.75 / length(mv.xyz)); vec4 c2 = projectionMatrix * nr; gl_Position.z = c2.z / c2.w * gl_Position.w; } }`,
        fragmentShader: `varying vec2 vUv; varying vec4 vC, vK; varying vec3 vW; varying float vX; ${DIR ? 'varying float vH;' : ''} uniform float uT, uThin; uniform vec3 uSunC; ${airGLSL} ${NOISE}
          void main(){ vec2 q = vUv * 2.0 - 1.0; float r = length(q); vec3 c = vC.rgb; float a = vC.a * uThin, oc = 0.0;
            if (vK.x < 0.5) { float n = n3(vec3(q * 1.6 + vK.z * 40.0, vX * 1.8)) * 0.65 + n3(vec3(q * 4.2 + vK.z * 90.0, vX * 2.6)) * 0.35; ${DIR ? '/* it thins out before it meets the ground, so the ground never cuts it with a hard edge */ a *= smoothstep(-0.8, 2.6, vH);' : ''} float b = 1.0 - smoothstep(0.35, 1.0, r + (n - 0.5) * 0.9); a *= b * smoothstep(0.0, 0.08, vX) * pow(max(1.0 - vX, 0.0), 1.3); if (a < 0.004) discard;
              vec3 V = normalize(vW - cameraPosition); float m = max(dot(V, uAirSun), 0.0); float e = (1.0 - b), so = smoothstep(0.06, 0.03, dot(vC.rgb, vec3(0.33))); /* soot stays black: little sun gets into it, less haze over it */ c = c * (0.55 + 0.75 * n + 0.35 * q.y) + uSunC * (0.10 + pow(m, 6.0) * 1.1 * e) * (0.4 + n * 0.6) * (1.0 - 0.72 * so); c = mix(c, air(c, vW), 1.0 - 0.55 * so); }
            else if (vK.x < 1.5) { if (vK.y > 0.0) { q.y *= 1.35 + 0.95 * q.x; q.x *= 0.95; r = length(q); } vec2 qq = q + (vec2(n3(vec3(q * 2.6 + vK.z * 31.0, vX * 2.0)), n3(vec3(q * 2.6 + vK.z * 57.0 + 7.0, vX * 2.0))) - 0.5) * 0.7; float n = n3(vec3(qq * 2.4 + vK.z * 40.0 - vec2(0.0, vX * 3.0), vX * 3.0)) * 0.5 + (1.0 - abs(2.0 * n3(vec3(qq * 5.5 + vK.z * 90.0, vX * 4.0)) - 1.0)) * 0.32 + n3(vec3(qq * 13.0 + vK.z * 70.0, vX * 6.0)) * 0.18; float b = 1.0 - smoothstep(0.15, 0.95, r + (n - 0.5) * 1.9); a *= smoothstep(0.0, 0.95, b) * smoothstep(1.0, 0.35, vX); /* a soft body with a hot heart; each one burns a little differently */ float h = clamp(0.80 * smoothstep(0.0, 0.8, b) + (n - 0.5) * (2.3 + 1.3 * fract(vK.z * 7.3)) - 0.12 - 0.22 * fract(vK.z * 3.7) - vX * 0.95, 0.0, 1.0); c = c * (vec3(0.22, 0.03, 0.004) * smoothstep(0.0, 0.25, h) + vec3(0.62, 0.165, 0.022) * smoothstep(0.15, 0.62, h) + vec3(0.95, 0.62, 0.42) * smoothstep(0.52, 0.95, h)) + vec3(0.05, 0.036, 0.03) * (1.0 - h) * uSunC; oc = a * mix(0.30, 0.72, smoothstep(0.0, 0.6, h)) * smoothstep(0.0, 0.5, a); }
            else if (vK.x < 2.5) { /* a glowing grain: round at the head, a thin tail behind, never a wedge */ float hd = q.x * 0.5 + 0.5, dx = hd > 0.84 ? (hd - 0.84) / 0.16 : (0.84 - hd) / 0.84, b = pow(max(0.0, 1.0 - length(vec2(dx, q.y * (hd > 0.84 ? 1.7 : 1.7 + 2.4 * dx)))), 1.4); a *= b * (1.0 - vX * vX); }
            else { a *= pow(max(0.0, 1.0 - r), 3.0) * (1.0 - vX); }
            gl_FragColor = vec4(c${k ? ' * a * (1.0 - airAmt(vW) * 0.45), oc' : ', a'}); }` }); if (!k) realPuff(m);
      const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 10 + k; this.group.add(mesh); const P = { n: N, next: 0, a, m, lo: N, hi: -1 }; this.pools.push(P); mesh.onAfterRender = () => { P.lo = P.n; P.hi = -1; }; /* new particles stay queued until a frame is really drawn */ }
  }
  add(o: Puff) {
    const k = o.kind ?? 0, P = this.pools[k ? 1 : 0], i = P.next; P.next = (i + 1) % P.n; const v = o.v, A = P.a;
    A[0].setXYZW(i, o.p.x, o.p.y, o.p.z, this.t); A[1].setXYZW(i, v?.x ?? 0, v?.y ?? 0, v?.z ?? 0, o.life); A[2].setXYZW(i, o.size, o.grow ?? 1, o.drag ?? 1, o.up ?? 0); A[3].setXYZW(i, o.col.r, o.col.g, o.col.b, o.a ?? 1); A[4].setXYZW(i, k, o.stretch ?? 0, Math.random(), 0);
    P.lo = Math.min(P.lo, i); P.hi = Math.max(P.hi, i);
  }
  /** the air is clean again (a new battle) */
  clear() { for (const P of this.pools) { for (let i = 0; i < P.n; i++) P.a[0].array[i * 4 + 3] = -1e6; P.lo = 0; P.hi = P.n - 1; } }
  update(dt: number) {
    this.t += dt; for (const P of this.pools) { P.m.uniforms.uT.value = this.t; if (P.hi < 0) continue; for (const a of P.a) { a.clearUpdateRanges(); a.addUpdateRange(P.lo * 4, (P.hi - P.lo + 1) * 4); a.needsUpdate = true; } }
  }
}
export const rnd = (a = 0, b = 1) => a + Math.random() * (b - a);
export const seeded = (s: number) => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) ^ Math.imul(s ^ (s >>> 13), 3266489917)), ((s ^= s >>> 16) >>> 0) / 4294967296);
/** Shadow edges without the woven pattern: three turns five samples by a different angle in every pixel, which a phone shows as cross-hatching. Here nine
    samples stand still in a soft tent. Before the first material is made. */
export function calmShadows() {
  const C = THREE.ShaderChunk as Record<string, string>, k = 'shadowmap_pars_fragment', a = 'float phi = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;', i = C[k].indexOf(a), end = ') * 0.2;', j = C[k].indexOf(end, i); if (i < 0 || j < 0) { console.warn('calmShadows: three has changed'); return; }
  const at = (x: number, y: number, w: number) => `texture( shadowMap, vec3( shadowCoord.xy + vec2( ${x.toFixed(1)}, ${y.toFixed(1)} ) * radius, shadowCoord.z ) ) * ${w.toFixed(1)}`;
  C[k] = C[k].slice(0, i) + `shadow = ( ${[-1, 0, 1].flatMap((x) => [-1, 0, 1].map((y) => at(x * 1.3, y * 1.3, (2 - Math.abs(x)) * (2 - Math.abs(y))))).join(' + ')} ) / 16.0;` + C[k].slice(j + end.length);
}
