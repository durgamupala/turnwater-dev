import * as THREE from 'three';
// The same shape of post as cine.ts (one MSAA pass, five small bloom passes down, four up, one composite), graded with picture B's own numbers.
const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const mk = (fs: string, u: Record<string, THREE.IUniform>) => new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: 'varying vec2 vUv;' + fs, uniforms: u, depthTest: false, depthWrite: false, toneMapped: false });
export class Post {
  rt: THREE.WebGLRenderTarget; private down: THREE.WebGLRenderTarget[] = []; private up: THREE.WebGLRenderTarget[] = []; private q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); private s = new THREE.Scene(); private c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private mB = mk('uniform sampler2D t; uniform vec2 px; vec3 s(vec2 o){ vec3 c = min(texture2D(t, vUv + o * px).rgb, vec3(30.0)); return c * clamp((dot(c, vec3(.2126,.7152,.0722)) - 1.0) / 1.5, 0.0, 1.0); } void main(){ gl_FragColor = vec4((s(vec2(-1.0)) + s(vec2(1.0,-1.0)) + s(vec2(-1.0,1.0)) + s(vec2(1.0))) * .25, 1.0); }', { t: { value: null }, px: { value: new THREE.Vector2() } });
  private mD = mk('uniform sampler2D t; uniform vec2 px; void main(){ vec3 c = texture2D(t, vUv).rgb * 4.0; c += texture2D(t, vUv + px).rgb + texture2D(t, vUv - px).rgb + texture2D(t, vUv + px * vec2(1.0,-1.0)).rgb + texture2D(t, vUv + px * vec2(-1.0,1.0)).rgb; gl_FragColor = vec4(c / 8.0, 1.0); }', { t: { value: null }, px: { value: new THREE.Vector2() } });
  private mU = mk('uniform sampler2D t, b; uniform vec2 px; uniform float kt, kb; void main(){ vec3 c = texture2D(t, vUv + vec2(-2.0,0.0)*px).rgb + texture2D(t, vUv + vec2(2.0,0.0)*px).rgb + texture2D(t, vUv + vec2(0.0,2.0)*px).rgb + texture2D(t, vUv + vec2(0.0,-2.0)*px).rgb; c += 2.0*(texture2D(t, vUv + vec2(-1.0,1.0)*px).rgb + texture2D(t, vUv + vec2(1.0,1.0)*px).rgb + texture2D(t, vUv + vec2(1.0,-1.0)*px).rgb + texture2D(t, vUv + vec2(-1.0,-1.0)*px).rgb); gl_FragColor = vec4(texture2D(b, vUv).rgb * kb + c / 12.0 * kt, 1.0); }', { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, kt: { value: 1 }, kb: { value: 1 } });
  out = mk(`uniform sampler2D t, b; uniform vec2 px; uniform float tm, wh;
    vec3 aces(vec3 x){ x *= .72; return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14), 0.0, 1.0); } float h(vec2 p){ p = fract(p * vec2(443.897, 441.423)); p += dot(p, p.yx + 19.19); return fract((p.x + p.y) * p.x); }
    vec3 cv(vec3 c){ return c / (1.0 + max(c.r, max(c.g, c.b))); }
    void main(){ vec3 r = texture2D(t, vUv).rgb; vec3 n = cv(texture2D(t, vUv + vec2(px.x, 0.0)).rgb) + cv(texture2D(t, vUv - vec2(px.x, 0.0)).rgb) + cv(texture2D(t, vUv + vec2(0.0, px.y)).rgb) + cv(texture2D(t, vUv - vec2(0.0, px.y)).rgb);
      vec3 k = cv(r); k = clamp(k + (k - n * .25) * .18, 0.0, .985); r = k / (1.0 - max(k.r, max(k.g, k.b))); vec3 o = aces(r + texture2D(b, vUv).rgb + wh * vec3(1.0,.8,.55));
      float l = dot(o, vec3(.2126,.7152,.0722)); o = o * (1.0 + clamp(1.0 - l * 2.2, 0.0, 1.0) * vec3(-.10,.015,.09)) + clamp(l * 1.6 - .6, 0.0, 1.0) * vec3(.03, 0.0, -.04); l = dot(o, vec3(.2126,.7152,.0722)); o = clamp(l + (o - l) * 1.12, 0.0, 1.0);
      o = mix(o * 12.92, 1.055 * pow(max(o, 1e-6), vec3(1.0/2.4)) - .055, step(.0031308, o)); o = clamp((o - .45) * 1.12 + .45, 0.0, 1.0);
      vec2 v = vec2(vUv.x - .5, .53 - vUv.y) * vec2(.9, 1.0); o *= 1.0 - .32 * pow(clamp(length(v) / .62 - .45, 0.0, 1.0), 1.4); o += (h(gl_FragCoord.xy + tm) - .5) * .014; gl_FragColor = vec4(o, 1.0); }`, { t: { value: null }, b: { value: null }, px: { value: new THREE.Vector2() }, tm: { value: 0 }, wh: { value: 0 } });
  constructor(private r: THREE.WebGLRenderer) { const H = { type: THREE.HalfFloatType, depthBuffer: false }; this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }); for (let i = 0; i < 5; i++) { this.down.push(new THREE.WebGLRenderTarget(4, 4, H)); this.up.push(new THREE.WebGLRenderTarget(4, 4, H)); } this.q.frustumCulled = false; this.s.add(this.q); }
  size(w: number, h: number) { this.rt.setSize(w, h); for (let i = 0; i < 5; i++) { const a = Math.max(2, w >> (i + 2)), b = Math.max(2, h >> (i + 2)); this.down[i].setSize(a, b); this.up[i].setSize(a, b); } this.out.uniforms.px.value.set(1 / w, 1 / h); }
  private go(m: THREE.ShaderMaterial, to: THREE.WebGLRenderTarget | null) { this.q.material = m; this.r.setRenderTarget(to); this.r.render(this.s, this.c); }
  render(scene: THREE.Scene, cam: THREE.Camera, tm: number) {
    this.r.setRenderTarget(this.rt); this.r.render(scene, cam); let u = this.mB.uniforms; u.t.value = this.rt.texture; u.px.value.set(1 / this.rt.width, 1 / this.rt.height); this.go(this.mB, this.down[0]);
    for (let i = 1; i < 5; i++) { u = this.mD.uniforms; const s = this.down[i - 1]; u.t.value = s.texture; u.px.value.set(1 / s.width, 1 / s.height); this.go(this.mD, this.down[i]); }
    const W = [.10, .07, .05, .05, .075]; let low = this.down[4]; for (let i = 3; i >= 0; i--) { u = this.mU.uniforms; u.t.value = low.texture; u.b.value = this.down[i].texture; u.px.value.set(1 / low.width, 1 / low.height); u.kt.value = i === 3 ? W[4] : 1; u.kb.value = W[i]; this.go(this.mU, this.up[i]); low = this.up[i]; }
    u = this.out.uniforms; u.t.value = this.rt.texture; u.b.value = this.up[0].texture; u.tm.value = tm; this.go(this.out, null);
  }
  bytes() { const w = this.rt.width, h = this.rt.height; let n = w * h * 8 + w * h * 4 * (8 + 4); for (const t of [...this.down, ...this.up]) n += t.width * t.height * 8; return n; }
}
