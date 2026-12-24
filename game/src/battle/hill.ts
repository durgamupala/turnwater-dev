import * as THREE from 'three';
import type { BattleStage } from './stage';

/* The way up to the Wall, on the first day: over the crest behind your town, past the gun that fired at your window this morning, into your own trench.
   A film painted in the trench's own scene (tools/game/square/hill3.py). Its near ground stands in front of the living field, which is seen from the same moving eye:
   their city, the men and the airship behind the crest are already the fight. The last picture is the trench itself, so nothing is cut. */
interface Head { fps: number; /** the part of the tall picture it shows: left, top, width, height */ box: [number, number, number, number]; /** the eye x, y, z, its turn and tilt in degrees, how wide it sees, and how much lower on the tall picture its window lies */ path: [number, number, number, number, number, number, number][]; len: number[] }
const RAD = Math.PI / 180, MELT = .45, OPEN: [number, number] = [.37, .56], END = Math.tan(30 * RAD);
const ease = (a: number, b: number, t: number) => { const k = Math.min(1, Math.max(0, (t - a) / (b - a))); return k * k * (3 - 2 * k); };
/** the packed page takes the browser's own picture opener away from three.js and keeps it under another name (lab/preview/day_shim.js) */
const open = (b: Blob) => ((window as unknown as { openPicture?: typeof createImageBitmap }).openPicture ?? window.createImageBitmap)(b, { premultiplyAlpha: 'none' });

export class Hill {
  /** which picture stands on the screen, -1 = none yet */ shown = -1; t = 0; /** seconds since the last picture came */ tail = -1; private got = new Map<number, ImageBitmap | null>(); private tex = new THREE.Texture(); private u; private quad: THREE.Mesh; private home: { p: THREE.Vector3; r: THREE.Euler };
  static async load(st: BattleStage, dir = 'battle/') { const wide = innerWidth / innerHeight > 1.9, r = await fetch(`${dir}hill_${wide ? 'w' : 'u'}.bin`); if (!r.ok) throw new Error(String(r.status)); const b = await r.blob(), n = new Uint32Array(await b.slice(0, 4).arrayBuffer())[0], head = JSON.parse(await b.slice(4, 4 + n).text()) as Head; let at = 4 + n; const h = new Hill(st, head, head.len.map((l) => b.slice(at, at += l, 'image/webp'))); h.need(0); await h.first; return h; }
  private first: Promise<void>; private ok!: () => void;
  private constructor(private st: BattleStage, private head: Head, private pics: Blob[]) { this.first = new Promise((o) => (this.ok = o)); const t = this.tex; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.flipY = false; this.home = { p: st.cam.position.clone(), r: st.cam.rotation.clone() };
    this.u = { t: { value: t }, uV: { value: new THREE.Vector4() }, uB: { value: new THREE.Vector4(...head.box) }, uO: { value: 1 }, uA: { value: 1 } };
    const m = new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, uniforms: this.u, vertexShader: 'varying vec2 u; uniform vec4 uV, uB; void main(){ u = vec2(uv.x, 1.0 - uv.y); vec2 p = uB.xy + u * uB.zw, q = (p - uV.xy) / uV.zw; gl_Position = vec4(q.x * 2.0 - 1.0, 1.0 - q.y * 2.0, 0.0, 1.0); }', fragmentShader: 'varying vec2 u; uniform sampler2D t; uniform float uO, uA; void main(){ vec4 s = texture2D(t, u); /* the packing leaves squares in smooth sky and smoke: where the neighbours are nearly alike they are melted together */ vec2 e = vec2(1.0) / vec2(textureSize(t, 0)); vec3 m = s.rgb; float n = 1.0; for (int i = 0; i < 12; i++) { float a = float(i) * 2.4, r = 3.0 + float(i); vec3 q = texture2D(t, u + vec2(cos(a), sin(a)) * r * e).rgb, d = abs(q - s.rgb); float k = 1.0 - smoothstep(.02, .05, max(d.r, max(d.g, d.b))); m += q * k; n += k; } if (n > 9.0) s.rgb = mix(s.rgb, m / n, min(1.0, (n - 9.0) / 3.0)); gl_FragColor = vec4(6.0 * s.rgb * s.rgb, max(s.a, uO) * uA); }' });
    this.quad = st.add(new THREE.PlaneGeometry(2, 2), m); this.quad.frustumCulled = false; this.quad.renderOrder = 23; this.quad.visible = false; }
  private need(k: number) { for (let i = k; i < Math.min(this.pics.length, k + 6); i++) if (!this.got.has(i)) { this.got.set(i, null); void open(this.pics[i]).then((b) => { this.got.set(i, b); if (!i) this.ok(); }); } }
  /** seconds from its first picture to its last */ get length() { return (this.pics.length - 1) / this.head.fps; }
  /** true once the trench stands there alone */
  step(real: number, go: boolean) { const N = this.pics.length; if (this.tail >= 0) { this.tail += real; this.u.uA.value = 1 - ease(0, MELT, this.tail); if (this.tail < MELT) return false; this.done(); return true; }
    if (go && this.shown >= 0) this.t += real; let want = Math.min(N - 1, Math.floor(this.t * this.head.fps)); /* a late picture is waited for */ while (want > this.shown && !this.got.get(want)) want--; if (want > this.shown) { this.tex.image = this.got.get(want)!; this.tex.needsUpdate = true; for (const [i, o] of this.got) if (i < want && o) { o.close(); this.got.set(i, null); } this.shown = want; this.quad.visible = true; this.need(want + 1); } else this.t = Math.min(this.t, (this.shown + 1.5) / this.head.fps);
    this.u.uO.value = 1 - ease(OPEN[0], OPEN[1], this.shown / (N - 1)); if (this.shown === N - 1) this.tail = 0; return false; }
  /** after the stage has set its own eye: put it where this picture was seen from */
  pose() { if (this.shown < 0) return; const v = this.st.view, c = this.st.cam; this.u.uV.value.set(v.x0, v.y0, v.w, v.h); if (this.tail >= 0) { this.rest(); return; } const [x, y, z, yaw, tilt, fov, low] = this.head.path[this.shown], k = END / Math.tan(fov * RAD / 2); c.position.set(x, y, z); c.rotation.set(tilt * RAD, yaw * RAD, 0, 'YXZ'); c.updateMatrixWorld(); const e = c.projectionMatrix.elements; e[0] *= k; e[5] *= k; e[9] = (1 - 2 * (v.y0 + low) - v.h) / v.h; c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); }
  private rest() { const c = this.st.cam; c.position.copy(this.home.p); c.rotation.copy(this.home.r); c.updateMatrixWorld(); }
  done() { this.rest(); this.st.aim(); this.quad.removeFromParent(); (this.quad.material as THREE.Material).dispose(); this.tex.dispose(); for (const o of this.got.values()) o?.close(); this.got.clear(); }
}
