import * as THREE from 'three';
/* What a picture costs the processor of a phone before the graphics chip even begins: the places of 1,900 things, and one order for each thing and each shadow. */
const plain = THREE.Object3D.prototype.updateMatrixWorld;
/** Places everything that can be seen and leaves out what is hidden with all it holds: as soon as it is shown again, it is placed again */
function put(o: THREE.Object3D, force: boolean) {
  if (o.updateMatrixWorld !== plain) { o.updateMatrixWorld(force); return; }
  if (o.matrixAutoUpdate) o.updateMatrix(); if (o.matrixWorldNeedsUpdate || force) { if (o.matrixWorldAutoUpdate) { if (o.parent) o.matrixWorld.multiplyMatrices(o.parent.matrixWorld, o.matrix); else o.matrixWorld.copy(o.matrix); } o.matrixWorldNeedsUpdate = false; force = true; }
  for (const c of o.children) if (c.visible) put(c, force);
}
interface Caster { o: THREE.Mesh; c: THREE.Vector3; r: number; t: number }
export class Thrift {
  /** how far a shadow is kept, in sizes of the thing: a crate's to the end of the street, a cup's to the next door */ static REACH = [26, 22, 16, 11, 8, 6]; private casters: Caster[] = []; private known = new WeakSet<THREE.Object3D>(); private n = 0; lite = 0;
  constructor(private scene: THREE.Scene, /** chooses by distance itself */ private own: (o: THREE.Object3D) => boolean) { scene.updateMatrixWorld = function (this: THREE.Scene, force?: boolean) { if (force) { plain.call(this, true); return; } put2(this); }; const put2 = (s: THREE.Scene) => { if (s.matrixAutoUpdate) s.updateMatrix(); s.matrixWorld.copy(s.matrix); s.matrixWorldNeedsUpdate = false; for (const c of s.children) if (c.visible) put(c, false); }; }
  /** after something new was loaded: who throws a shadow, and how large he is. What moves (`t`) is measured again */
  look() {
    this.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh || this.known.has(o)) return; this.known.add(o);
      /* a clear thing with two sides was drawn twice, back and front, and its program looked up again each time; hair needs that, a pane, a mark on the ground and a beam of light do not */ for (const q of Array.isArray(m.material) ? m.material : [m.material]) if (q.transparent && q.side === THREE.DoubleSide && !/hair/.test(q.name)) q.forceSinglePass = true;
      if (!m.castShadow || (m as THREE.SkinnedMesh).isSkinnedMesh || (m as THREE.InstancedMesh).isInstancedMesh || !m.frustumCulled || this.own(o)) return; if (!m.geometry.boundingSphere) m.geometry.computeBoundingSphere(); this.casters.push({ o: m, c: new THREE.Vector3(), r: 0, t: -1 }); });
  }
  private s = new THREE.Sphere();
  step(eye: THREE.Vector3) {
    /* a tenth of them in each picture */ const k = this.n++ % 10, F = Thrift.REACH[this.lite]; for (let i = k; i < this.casters.length; i += 10) { const q = this.casters[i]; if (!q.o.parent) continue; this.s.copy(q.o.geometry.boundingSphere!).applyMatrix4(q.o.matrixWorld); q.o.castShadow = this.s.center.distanceTo(eye) - this.s.radius < 9 + this.s.radius * F; }
  }
}
/* The shadows of the town stand still, those of people move. The town's were drawn anew for every picture: half a million triangles and a hundred orders, more than half of all.
   Now they are drawn once into a map of their own, whenever the light's window has moved on or something in the street has changed; each picture begins with a copy of it and adds who moves. */
const STILL = 5, MOVES = 6;
interface Known { o: THREE.Mesh; moves: boolean; only: boolean; seen: boolean | null; k: number }
export class Shade {
  private list: Known[] = []; private known = new WeakSet<THREE.Object3D>(); private stale = true; private key = ''; private n = 0; private tex: WebGLTexture | null = null; private fb: WebGLFramebuffer | null = null; private size = 0; on = true; /** how often the town's was drawn */ drawn = 0;
  constructor(private gl: THREE.WebGLRenderer, private scene: THREE.Scene, private sun: THREE.DirectionalLight) {
    const sm = gl.shadowMap as unknown as { render: (l: THREE.Light[], s: THREE.Scene, c: THREE.Camera) => void; needsUpdate: boolean }, all = sm.render, clear = gl.clear, me = this, c = sun.shadow.camera;
    sm.render = function (l, s, cam) {
      if (!sm.needsUpdate) return; if (l.includes(sun) && !sun.shadow.map) slimShadow(sun); if (!me.on || !l.includes(sun)) { me.sort(); c.layers.set(STILL); all.call(this, l, s, cam); return; }
      const e = c.projectionMatrix.elements, p = sun.position, q = sun.target.position, key = [e[0], e[10], e[14], p.x, p.y, p.z, q.x, q.y, q.z, sun.shadow.mapSize.x].map((v) => v.toFixed(4)).join(); if (key !== me.key) { me.key = key; me.stale = true; }
      if (me.stale) { me.sort(); c.layers.set(STILL); all.call(this, l, s, cam); me.keep(); me.stale = false; me.drawn++; sm.needsUpdate = true; }
      for (const t of me.list) if (t.moves) { if (t.o.castShadow && (t.only || t.o.layers.isEnabled(0))) t.o.layers.enable(MOVES); else t.o.layers.disable(MOVES); }
      c.layers.set(MOVES); let first = true; gl.clear = function (...a: Parameters<typeof clear>) { if (first) { first = false; me.lay(); } else clear.apply(gl, a); }; try { all.call(this, l, s, cam); } finally { gl.clear = clear; }
    };
  }
  /** something new stands in the street, or something is gone */ again() { this.stale = true; }
  look() { this.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh || this.known.has(o)) return; this.known.add(o); /* what only throws a shadow is no order in the picture itself */ this.list.push({ o: m, moves: !!(m as THREE.SkinnedMesh).isSkinnedMesh || !!(m as THREE.InstancedMesh).isInstancedMesh && !m.frustumCulled || !!m.customDepthMaterial || !!(m.geometry as THREE.InstancedBufferGeometry).isInstancedBufferGeometry, only: this.on && o.name === 'shade' && o.layers.isEnabled(0), seen: null, k: NaN }); }); for (const t of this.list) if (t.only) t.o.layers.disable(0); this.stale = true; }
  /** a tenth of all things in each picture: who has moved belongs to the moving ones from now on; who came or went, the town's shadow is drawn again */
  step() { for (let i = this.n++ % 10; i < this.list.length; i += 10) { const t = this.list[i]; if (t.moves) continue; const e = t.o.matrixWorld.elements, k = e[12] + 3.1 * e[13] + 7.3 * e[14] + 11.7 * e[0] + 5.9 * e[2] + 2.3 * e[5]; let s = true, o: THREE.Object3D | null = t.o; for (; o; o = o.parent) { if (!o.visible) { s = false; break; } if (o === this.scene) break; } if (!o) s = false; if (s !== t.seen) { if (t.o.castShadow && t.seen !== null) this.stale = true; t.seen = s; } if (s) { if (Math.abs(k - t.k) > 1e-4) { t.moves = true; if (t.o.castShadow) this.stale = true; } t.k = k; } } }
  private sort() { for (const t of this.list) { if ((!t.moves || !this.on) && t.o.castShadow && (t.only || t.o.layers.isEnabled(0))) t.o.layers.enable(STILL); else t.o.layers.disable(STILL); } }
  private fbOf() { return (this.gl.properties as unknown as { get(o: object): { __webglFramebuffer: WebGLFramebuffer } }).get(this.sun.shadow.map!).__webglFramebuffer; }
  /* past three.js, which remembers what is bound: afterwards the same is bound again (`back`) */ private copy(from: WebGLFramebuffer, to: WebGLFramebuffer, back: WebGLFramebuffer | null) { const g = this.gl.getContext() as WebGL2RenderingContext, s = this.size; g.bindFramebuffer(g.READ_FRAMEBUFFER, from); g.bindFramebuffer(g.DRAW_FRAMEBUFFER, to); g.disable(g.SCISSOR_TEST); g.blitFramebuffer(0, 0, s, s, 0, 0, s, s, g.DEPTH_BUFFER_BIT, g.NEAREST); g.bindFramebuffer(g.FRAMEBUFFER, back); }
  private keep() {
    const g = this.gl.getContext() as WebGL2RenderingContext, s = this.sun.shadow.map!.width, was = g.getParameter(g.FRAMEBUFFER_BINDING) as WebGLFramebuffer | null, st = this.gl.state as unknown as { bindTexture(t: number, x: WebGLTexture | null): void };
    if (s !== this.size) { if (this.tex) { g.deleteTexture(this.tex); g.deleteFramebuffer(this.fb); } this.size = s; this.tex = g.createTexture(); st.bindTexture(g.TEXTURE_2D, this.tex); g.texStorage2D(g.TEXTURE_2D, 1, g.DEPTH_COMPONENT24, s, s); this.fb = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, this.fb); g.framebufferTexture2D(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, g.TEXTURE_2D, this.tex, 0); g.drawBuffers([g.NONE]); g.readBuffer(g.NONE); if (g.checkFramebufferStatus(g.FRAMEBUFFER) !== g.FRAMEBUFFER_COMPLETE) this.on = false; while (g.getError()) { /* older ones */ } this.copy(this.fbOf(), this.fb!, was); /* a phone that cannot copy it draws all shadows as before */ if (g.getError()) { this.on = false; console.warn('shadows are not kept'); } }
    else this.copy(this.fbOf(), this.fb!, was);
  }
  private lay() { const to = this.fbOf(); this.copy(this.fb!, to, to); }
}
/** far things that nobody touches: once the graphics chip has their points, the page's own copy of them is let go */
export function onlyOnChip<T extends THREE.Object3D>(o: T): T {
  const free = function (this: THREE.BufferAttribute) { this.array = new (this.array.constructor as Uint8ArrayConstructor)(0); };
  o.traverse((x) => { const g = (x as THREE.Mesh).geometry; if (!g) return; if (!g.boundingSphere) g.computeBoundingSphere(); if (!g.boundingBox) g.computeBoundingBox(); for (const a of [...Object.values(g.attributes), g.index]) if (a && (a as THREE.BufferAttribute).isBufferAttribute && !(a as THREE.InstancedBufferAttribute).isInstancedBufferAttribute) (a as THREE.BufferAttribute).onUpload(free); });
  return o;
}
/** The sun's shadow lies in a picture of depth; three.js keeps a coloured one of the same size beside it that nobody looks at. Here that one has one byte a point instead of four: 9 MB less. Made just before it is drawn for the first time: the chip complains about one that is still empty. */
function slimShadow(sun: THREE.DirectionalLight) {
  const s = sun.shadow.mapSize.x, m = new THREE.WebGLRenderTarget(s, s, { format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), d = new THREE.DepthTexture(s, s, THREE.UnsignedIntType);
  d.name = '.shadowMap'; d.format = THREE.DepthFormat; d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; m.depthTexture = d; sun.shadow.map = m; sun.shadow.camera.updateProjectionMatrix();
}
