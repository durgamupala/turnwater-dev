import * as THREE from 'three';
/* MANY SMALL THINGS, ONE DRAWING. A phone pays for every drawing call, however small the box is, and once more for its shadow.
   Here all plain things of a scene that have the same stuff are drawn as one mesh. The things themselves stay where they are, on layer 31, for the
   story and for the checks: whoever moves, turns, hides, recolours or takes away one of them finds it drawn so in the next picture.
   What gets another shape or stuff later is given back and drawn by itself again. */
interface One { o: THREE.Mesh; at: number; n: number; geo: THREE.BufferGeometry; mat: THREE.Material; key: string; seen: boolean; m: Float32Array; c: number; v: number; free: boolean }
interface Heap { key: string; mesh: THREE.Mesh; own: THREE.Material | null; l: One[]; tint: boolean; lo: number; hi: number }
const USED = new Set(['position', 'normal', 'uv']), M = new THREE.Matrix4(), N = new THREE.Matrix3(), P = new THREE.Vector3(), noCompile = THREE.Material.prototype.onBeforeCompile;
const PICS = ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'lightMap', 'emissiveMap', 'bumpMap', 'alphaMap', 'envMap', 'displacementMap'] as const;
/** the pictures on it, '' when it has none */ const pics = (a: THREE.MeshStandardMaterial) => { let k = ''; for (const n of PICS) { const t = a[n]; if (t) k += n + t.uuid + (n === 'normalMap' ? a.normalScale.x + ',' + a.normalScale.y : n === 'bumpMap' ? a.bumpScale : ''); } return k; };
/** such stuffs differ only in their paint, and the paint can go into the corners */
const plain = (a: THREE.MeshStandardMaterial) => a.type === 'MeshStandardMaterial' && !a.vertexColors;
/** asked once a picture for each stuff */ const known = new Map<THREE.Material, string>(), stuff = (a: THREE.MeshStandardMaterial) => { let k = known.get(a); if (k === undefined) known.set(a, k = plain(a) ? `${pics(a)}|${a.roughness}|${a.metalness}|${a.side}|${a.flatShading}|${a.fog}|${a.envMapIntensity}|${a.emissive.getHex() && a.emissiveIntensity ? a.emissive.getHex() + '*' + a.emissiveIntensity : ''}` : a.uuid); return k; };
const kind = (o: THREE.Mesh, a: THREE.MeshStandardMaterial) => (o.castShadow ? 's' : '-') + (o.receiveShadow ? 'r' : '-') + stuff(a), HIDDEN = 0x80000000;
function fits(o: THREE.Mesh): boolean {
  const a = o.material as THREE.MeshStandardMaterial, g = o.geometry; if (!o.isMesh || Array.isArray(a) || o.layers.mask !== 1 || o.renderOrder || o.userData.copy || o.userData.alone || o.customDepthMaterial || o.onBeforeRender !== THREE.Object3D.prototype.onBeforeRender || (o as THREE.SkinnedMesh).isSkinnedMesh || (o as THREE.InstancedMesh).isInstancedMesh || (o as THREE.BatchedMesh).isBatchedMesh) return false;
  if (a.transparent || a.opacity < 1 || a.alphaTest || !a.visible || !a.depthWrite || !a.depthTest || a.onBeforeCompile !== noCompile || !(a.type === 'MeshStandardMaterial' || a.type === 'MeshBasicMaterial' || a.type === 'MeshLambertMaterial') || a.vertexColors) return false;
  const p = g.attributes.position as THREE.BufferAttribute | undefined; if (!p || !g.attributes.normal || p.count > 1600 || Object.keys(g.morphAttributes).length || g.drawRange.start || g.drawRange.count !== Infinity) return false;
  for (const k in g.attributes) { const q = g.attributes[k]; if ((q as unknown as { isInterleavedBufferAttribute?: boolean }).isInterleavedBufferAttribute || !USED.has(k)) return false; } return !!g.attributes.uv || plain(a) && !pics(a);
}
export class Joined {
  private heaps: Heap[] = []; private of = new Map<THREE.Mesh, [Heap, One]>(); private seenNow = new Set<THREE.Mesh>(); private loose = 0;
  /** `leave`: roots that are not looked into (people, the hills) */ constructor(private scene: THREE.Scene, private leave: () => Set<THREE.Object3D>) {}
  /** `dark`: nobody sees it, so what came since can be taken in too */ step(dark = false) {
    known.clear(); this.look(); this.calm = this.loose === this.was ? this.calm + 1 : 0; this.was = this.loose; /* late pictures came, or the story built something: taken in while it is dark, or when nothing more comes */ if (this.loose >= 12 && this.few !== this.loose && (dark || this.calm > 40)) { this.clear(); this.look(); this.build(); this.look(); this.few = this.loose; }
    for (const h of this.heaps) this.put(h);
  }
  /** so many cannot be joined with anything */ private few = 0;
  start() { this.clear(); known.clear(); this.look(); this.build(); this.look(); this.few = this.loose; for (const h of this.heaps) this.put(h); }
  private fresh: THREE.Mesh[] = []; private calm = 0; private was = 0;
  /** who is there, and to be seen */ private look() {
    const S = this.seenNow, no = this.leave(); S.clear(); this.fresh.length = 0; const go = (o: THREE.Object3D) => { if (!o.visible || (o as THREE.Light).isLight) return; const m = o as THREE.Mesh; if (m.isMesh) { if (this.of.has(m)) S.add(m); else if (fits(m)) this.fresh.push(m); } for (const c of o.children) go(c); };
    for (const o of this.scene.children) if (!no.has(o) && o.visible) { o.updateWorldMatrix(false, true); go(o); } this.loose = this.fresh.length;
  }
  private build() {
    const by = new Map<string, THREE.Mesh[]>(); for (const o of this.fresh) { const k = kind(o, o.material as THREE.MeshStandardMaterial); (by.get(k) ?? by.set(k, []).get(k)!).push(o); }
    for (const [key, l] of by) { if (l.length < 3) continue; let n = 0, e = 0; for (const o of l) { n += o.geometry.attributes.position.count; e += o.geometry.index?.count ?? o.geometry.attributes.position.count; }
      const a = l[0].material as THREE.MeshStandardMaterial, tint = plain(a), uv = !tint || !!pics(a), g = new THREE.BufferGeometry(), I = n > 65535 ? new Uint32Array(e) : new Uint16Array(e); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); if (tint) g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); if (uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
      let own: THREE.MeshStandardMaterial | null = null; if (tint) { own = a.clone(); own.color.set(0xffffff); own.vertexColors = true; } const mesh = new THREE.Mesh(g, own ?? a); mesh.name = 'joined'; mesh.userData.copy = true; mesh.castShadow = l[0].castShadow; mesh.receiveShadow = l[0].receiveShadow; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false;
      const h: Heap = { key, mesh, own, l: [], tint, lo: Infinity, hi: 0 }; let at = 0, i = 0; for (const o of l) { const G = o.geometry, c = G.attributes.position.count, X = G.index; if (X) for (let k = 0; k < X.count; k++) I[i++] = at + X.getX(k); else for (let k = 0; k < c; k++) I[i++] = at + k; if (uv) { const u = G.attributes.uv; for (let k = 0; k < c; k++) (g.attributes.uv.array as Float32Array).set([u.getX(k), u.getY(k)], (at + k) * 2); }
        const q: One = { o, at, n: c, geo: G, mat: o.material as THREE.Material, key, seen: false, m: new Float32Array(16), c: -1, v: (G.attributes.position as THREE.BufferAttribute).version, free: false }; h.l.push(q); this.of.set(o, [h, q]); o.layers.set(31); at += c; }
      g.setIndex(new THREE.BufferAttribute(I, 1)); for (const k of ['position', 'normal', 'color']) (g.attributes[k] as THREE.BufferAttribute | undefined)?.setUsage(THREE.DynamicDrawUsage); this.heaps.push(h); this.scene.add(mesh); }
  }
  /** what has changed since the last picture is written anew */ private put(h: Heap) {
    const g = h.mesh.geometry, A = g.attributes.position as THREE.BufferAttribute, B = g.attributes.normal as THREE.BufferAttribute, C = g.attributes.color as THREE.BufferAttribute | undefined; h.lo = Infinity; h.hi = 0; let paint = false, any = false;
    for (const q of h.l) { if (q.free) continue; const o = q.o, p = o.geometry.attributes.position as THREE.BufferAttribute;
      /* another shape, another stuff: it is drawn by itself from now on */ if (o.layers.mask !== HIDDEN || o.geometry !== q.geo || p.version !== q.v || Array.isArray(o.material) || kind(o, o.material as THREE.MeshStandardMaterial) !== q.key) { q.free = true; if (o.layers.mask === HIDDEN) o.layers.set(0); this.of.delete(o); this.none(q, A); this.mark(h, q); continue; }
      const seen = this.seenNow.has(o); any ||= seen; if (!seen) { if (q.seen) { q.seen = false; this.none(q, A); this.mark(h, q); } continue; }
      const E = o.matrixWorld.elements; let same = q.seen; if (same) for (let i = 0; i < 16; i++) if (Math.abs(q.m[i] - E[i]) > 1e-6 * Math.max(1, Math.abs(E[i]))) { same = false; break; }
      if (!same) { q.seen = true; q.m.set(E); M.copy(o.matrixWorld); N.getNormalMatrix(M); const nn = o.geometry.attributes.normal; for (let k = 0; k < q.n; k++) { P.fromBufferAttribute(p, k).applyMatrix4(M).toArray(A.array, (q.at + k) * 3); P.fromBufferAttribute(nn, k).applyMatrix3(N).normalize().toArray(B.array, (q.at + k) * 3); } this.mark(h, q); }
      if (C) { const c = (o.material as THREE.MeshStandardMaterial).color, x = c.r * 7919 + c.g * 104729 + c.b * 1299709; if (x !== q.c) { q.c = x; q.mat = o.material as THREE.Material; for (let k = 0; k < q.n; k++) c.toArray(C.array, (q.at + k) * 3); this.mark(h, q); paint = true; } } }
    h.mesh.visible = any; if (h.hi > h.lo) for (const a of [A, B, ...(paint && C ? [C] : [])]) { a.clearUpdateRanges(); a.addUpdateRange(h.lo * 3, (h.hi - h.lo) * 3); a.needsUpdate = true; }
  }
  private mark(h: Heap, q: One) { h.lo = Math.min(h.lo, q.at); h.hi = Math.max(h.hi, q.at + q.n); }
  /** all its corners in one point: nothing to draw */ private none(q: One, A: THREE.BufferAttribute) { (A.array as Float32Array).fill(0, q.at * 3, (q.at + q.n) * 3); }
  clear() { for (const h of this.heaps) { for (const q of h.l) if (!q.free) q.o.layers.set(0); h.mesh.removeFromParent(); h.mesh.geometry.dispose(); h.own?.dispose(); } this.heaps.length = 0; this.of.clear(); }
}
