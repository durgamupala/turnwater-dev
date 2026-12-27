import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
/* A short wait before the first step, the rest while you play. Pictures of places you reach later come first in a small version (the build
   leaves out their largest sizes, lab/preview/mips.mjs, and names them in window.__late); their full version is put in its place, one at a time. */
const NAMES = (window as unknown as { __late?: string[] }).__late ?? [], small = new Map<string, THREE.CompressedTexture[]>();
if (NAMES.length) {
  const P = KTX2Loader.prototype, was = P.load;
  P.load = function (this: KTX2Loader, url: string, ok: (t: THREE.CompressedTexture) => void, ...rest: [((e: ProgressEvent) => void)?, ((e: unknown) => void)?]) {
    const name = NAMES.find((n) => url === n || url.endsWith('/' + n)); return was.call(this, url, (t: THREE.CompressedTexture) => { if (name) { const l = small.get(name); if (l) l.push(t); else small.set(name, [t]); } ok(t); }, ...rest);
  } as typeof was;
}
/* One unpacker for the whole page: every loader that asks for its own gets this one, so there are two workers and not twenty. */
let gpu: THREE.WebGLRenderer | null = null, one: KTX2Loader | null = null;
const unpacker = () => { if (!one) { one = new KTX2Loader().setTranscoderPath('basis/').setWorkerLimit(2); real.call(one, gpu!); one.init(); } return one; };
const real = KTX2Loader.prototype.detectSupport;
type Inside = { workerPool: unknown; transcoderPending: unknown; dispose: () => void };
KTX2Loader.prototype.detectSupport = function (this: KTX2Loader, r: THREE.WebGLRenderer) { gpu ??= r; real.call(this, r); const a = unpacker() as unknown as Inside, b = this as unknown as Inside; b.workerPool = a.workerPool; b.transcoderPending = a.transcoderPending; b.dispose = () => { /* the shared one stays until the end */ }; return this; } as typeof real;
/** before anything loads */ export const packed = (r: THREE.WebGLRenderer) => { gpu = r; };
/* A packed picture is needed in ordinary memory only until the graphics chip has it. Copies of a texture share its pieces, so they are let go when no copy still waits that would need an upload of its own. */
type Piece = { data: ArrayBufferView | null; width: number; height: number }; interface Kin { all: Set<WeakRef<THREE.Texture>>; up: WeakSet<THREE.Texture>; name: string; gone: boolean }
const kin = new WeakMap<object, Kin>(), sort = (t: THREE.Texture) => [t.wrapS, t.wrapT, t.magFilter, t.minFilter, t.anisotropy, t.colorSpace].join(); /** what was let go, bytes, and what was asked for again */ export const freed = { bytes: 0, missed: [] as string[] };
/** uploaded, but a copy nobody will ever draw (the loader's own) was still there: asked again now and then */ const wait = new Set<() => boolean>(); setInterval(() => { for (const f of wait) if (f()) wait.delete(f); }, 4000);
function mine(t: THREE.Texture, name = '') {
  const m = t.mipmaps as unknown as Piece[]; if (!m?.length || !ArrayBuffer.isView(m[0].data)) return; let k = kin.get(m[0]); if (!k) kin.set(m[0], k = { all: new Set(), up: new WeakSet(), name, gone: false }); const K = k; K.all.add(new WeakRef(t));
  const then = t.onUpdate as ((x: THREE.Texture) => void) | null; t.onUpdate = ((x: THREE.Texture) => { then?.(x); K.up.add(t); if (!drop(sort(t))) wait.add(drop); }) as typeof t.onUpdate;
  const drop = (key = sort(t)) => { if (K.gone) return true; for (const r of K.all) { const o = r.deref(); if (o && !K.up.has(o) && sort(o) !== key) return false; }
    K.gone = true; for (const q of m) { freed.bytes += q.data!.byteLength; const n = q.data!.byteLength; Object.defineProperty(q, 'data', { configurable: true, get: () => { freed.missed.push(K.name || t.name); console.error('picture needed again', K.name, t.name); return new Uint8Array(n); }, set: (v) => { Object.defineProperty(q, 'data', { value: v, writable: true, configurable: true }); } }); } return true; };
}
{ const T = THREE.Texture.prototype, copy = T.copy; T.copy = function (this: THREE.Texture, o: THREE.Texture) { copy.call(this, o); if ((o as THREE.CompressedTexture).isCompressedTexture && kin.has((o.mipmaps as unknown as object[])?.[0] ?? {})) mine(this); return this; } as typeof copy;
  const P = KTX2Loader.prototype as unknown as { parse: (b: ArrayBuffer, ok: (t: THREE.CompressedTexture) => void, no: (e: unknown) => void) => unknown }, parse = P.parse; P.parse = function (b, ok, no) { return parse.call(this, b, (t) => { mine(t); ok(t); }, no); }; }
/* Pictures the build has packed for the graphics chip (tools/game/small_pictures.mjs, named in window.__small): a phone keeps them packed, an ordinary picture is unpacked to four bytes a point. */
const SMALL = new Set((window as unknown as { __small?: string[] }).__small ?? []);
if (SMALL.size) {
  const L = THREE.TextureLoader.prototype, plain = L.load, had = new Map<string, Promise<THREE.CompressedTexture>>(); // asked for by several places: one picture for all
  L.load = function (this: THREE.TextureLoader, url: string, ok?: (t: THREE.Texture<HTMLImageElement>) => void, going?: (e: ProgressEvent) => void, no?: (e: unknown) => void) {
    if (!SMALL.has(url)) return plain.call(this, url, ok, going, no); const t = new THREE.Texture() as THREE.Texture<HTMLImageElement> & { isCompressedTexture?: boolean }; /* its smaller sizes come with it: whoever sets this later must not have them made again */ Object.defineProperty(t, 'generateMipmaps', { get: () => false, set: () => { /* no */ } });
    let q = had.get(url); if (!q) had.set(url, q = unpacker().loadAsync(url.replace(/webp$/, 'ktx2'))); q.then((c) => { t.source = c.source as unknown as typeof t.source; t.isCompressedTexture = true; t.mipmaps = c.mipmaps as typeof t.mipmaps; t.format = c.format as unknown as THREE.PixelFormat; t.type = c.type; if (c.mipmaps!.length < 2 && t.minFilter !== THREE.NearestFilter) t.minFilter = THREE.LinearFilter; mine(t, url); t.needsUpdate = true; ok?.(t); }).catch((e) => { had.delete(url); if (no) no(e); else console.warn(url, e); }); void going; return t;
  } as typeof plain;
  const G = GLTFLoader.prototype, parse = G.parse; G.parse = function (this: GLTFLoader, ...a: Parameters<typeof parse>) { if (!(this as unknown as { ktx2Loader: unknown }).ktx2Loader && gpu) this.setKTX2Loader(unpacker()); return parse.apply(this, a); };
}
/** how many pictures still wait for their full version */ export const waiting = () => NAMES.length ? [...small.values()].length : 0;
const pause = (ms: number) => new Promise((y) => setTimeout(y, ms));
/** nobody plays yet: no need to go gently */ export const rush = { on: false };
/** Pictures of what has not been seen yet go to the graphics chip one after the other. Left alone, a whole street of them (85 MB) goes in the one moment the door opens, and the game stands still. */
export async function warm(gl: THREE.WebGLRenderer, root: THREE.Object3D) {
  const has = gl.properties as unknown as { get: (t: object) => { __webglTexture?: unknown; uniforms?: Record<string, { value: unknown }> } }, all = new Set<THREE.Texture>(), take = (t: unknown) => { const x = t as THREE.Texture | null; if (x?.isTexture && !(x as unknown as { isRenderTargetTexture?: boolean }).isRenderTargetTexture && !(x as unknown as { isVideoTexture?: boolean }).isVideoTexture && x.version > 0) all.add(x); };
  root.traverse((o) => { const m = (o as THREE.Mesh).material; if (m) for (const q of Array.isArray(m) ? m : [m]) { for (const v of Object.values(q)) take(v); /* and what was put into its program by hand (the baked light of the walls) */ for (const l of [(q as THREE.ShaderMaterial).uniforms, has.get(q).uniforms]) for (const u of Object.values(l ?? {})) for (const v of [u?.value].flat()) take(v); } }); let n = 0;
  for (const t of all) { if (has.get(t).__webglTexture !== undefined) continue; const i = t.image as { width?: number; complete?: boolean } | null; if (!i || i.complete === false) continue; gl.initTexture(t); n++; await pause(rush.on ? 0 : 70); } return n;
}
/** `calm` = now nobody minds a few milliseconds */
export async function sharpen(gl: THREE.WebGLRenderer, calm: () => boolean) {
  if (!NAMES.length) return; const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl);
  for (const n of NAMES) {
    const l = small.get(n); if (!l) continue;
    try {
      const b = await (await fetch('full/' + n)).arrayBuffer(), t = await new Promise<THREE.CompressedTexture>((ok, no) => { void kt.parse(b, ok, no); }); while (!calm()) await pause(400);
      for (const o of l) { o.dispose(); o.image = t.image; o.mipmaps = t.mipmaps; mine(o, n); o.needsUpdate = true; } /* the loader's own is never drawn: nobody has to wait for it */ { const K = kin.get((t.mipmaps as unknown as object[])[0]); for (const r of K?.all ?? []) if (r.deref() === t) K!.all.delete(r); } /* now, not all together when the door opens */ for (const o of l) gl.initTexture(o); small.delete(n);
    } catch (e) { console.warn('the small one stays', n, e); }
    await pause(120);
  }
  kt.dispose();
}
