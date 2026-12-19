import * as THREE from 'three';

// Effects pipeline flipbooks (tools/pipes/effects/atlas.py -> <id>_atlas.webp + <id>.fx.json): grid, fps, size in
// metres, pivot, blend, loop. Played as camera-facing cards (upright media turn about y only), in world time so Hold
// freezes them. Frames are premultiplied RGBA. Scattering media (steam, smoke, dust, snow) are lit: the frame is an
// albedo-like value times the scene's sun+sky irradiance / pi; emitters (fire, sparks, embers, lightning) are radiance in
// display units, scaled by `emit` (the caller passes 2^-EV so they sit at the same exposure as the frame they came from).
export type FxMeta = { id: string; kind: string; atlas: string; cols: number; rows: number; frames: number; fps: number; size_m: number[]; pivot?: string; blend?: string; loop?: boolean };
const EMITTERS = new Set(['fire', 'sparks', 'embers', 'lightning', 'explosion']);
const cache = new Map<string, Promise<{ meta: FxMeta; tex: THREE.Texture }>>();

export class Flipbook {
  mesh: THREE.Mesh; t = 0; private u: Record<string, THREE.IUniform>;
  constructor(public meta: FxMeta, tex: THREE.Texture, light: THREE.Color, pivotX = 0) {
    const [w, h] = meta.size_m.length ? meta.size_m : [1, 1]; const g = new THREE.PlaneGeometry(w, h);
    if ((meta.pivot ?? 'bottom_centre') === 'bottom_centre') g.translate(-pivotX, h / 2, 0);   // pivotX: a point on the card's base (m from centre) to stand on the ground point
    this.u = { tAtlas: { value: tex }, uGrid: { value: new THREE.Vector2(meta.cols, meta.rows) }, uFrame: { value: 0 }, uNext: { value: 1 }, uMix: { value: 0 }, uLight: { value: light }, uOpacity: { value: 1 } };
    const m = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, premultipliedAlpha: true, fog: false,
      blending: meta.blend === 'additive' ? THREE.AdditiveBlending : THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform sampler2D tAtlas; uniform vec2 uGrid; uniform float uFrame, uNext, uMix, uOpacity; uniform vec3 uLight; varying vec2 vUv;
        vec4 cell(float f) { vec2 c = vec2(mod(f, uGrid.x), floor(f / uGrid.x)); return texture2D(tAtlas, (c + vec2(vUv.x, 1.0 - vUv.y)) / uGrid); }   // row 0 = top of the atlas (flipY off)
        void main() { vec4 a = cell(uFrame), b = cell(uNext); vec4 c = mix(a, b, uMix);
          c.rgb = pow(max(c.rgb, 0.0), vec3(2.2)) * uLight; gl_FragColor = c * uOpacity; }` });
    m.side = THREE.DoubleSide; tex.flipY = false; this.u = m.uniforms;   // the material may hold its own copy
    this.mesh = new THREE.Mesh(g, m); this.mesh.frustumCulled = false;
    this.mesh.onBeforeRender = (_r, _s, cam) => { // face the camera about the vertical axis
      const p = new THREE.Vector3().setFromMatrixPosition(this.mesh.matrixWorld); this.mesh.rotation.set(0, Math.atan2(cam.position.x - p.x, cam.position.z - p.z), 0); this.mesh.updateMatrixWorld(); };
  }
  static async load(base: string, id: string, light: THREE.Color, pivotX = 0) {
    let p = cache.get(base + id);
    if (!p) { p = (async () => { const meta = (await (await fetch(base + id + '.fx.json')).json()) as FxMeta; const tex = await new THREE.TextureLoader().loadAsync(base + meta.atlas); tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; return { meta, tex }; })(); cache.set(base + id, p); }
    const { meta, tex } = await p; return new Flipbook(meta, tex, light, pivotX);
  }
  get done() { return this.meta.loop === false && this.t * this.meta.fps >= this.meta.frames; }
  play() { this.t = 0; }
  get emitter() { return EMITTERS.has(this.meta.kind); }
  set opacity(v: number) { this.u.uOpacity.value = v; this.mesh.visible = v > 0.003; }
  update(dt: number) {
    this.t += dt; const f = this.t * this.meta.fps, n = this.meta.frames; const loop = this.meta.loop !== false;
    const i = loop ? Math.floor(f) % n : Math.min(n - 1, Math.floor(f)); this.u.uFrame.value = i; this.u.uNext.value = loop ? (i + 1) % n : Math.min(n - 1, i + 1); this.u.uMix.value = f - Math.floor(f);
  }
}
