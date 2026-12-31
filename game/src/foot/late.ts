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
/** The phone closed the page by itself last time (inch/crash.ts): pictures of 1024 points and more come without their largest size, a quarter of the memory */ const THIN = (() => { try { return new URLSearchParams(location.search).has('thin') || localStorage.getItem('inch.thin') === '1'; } catch { return false; } })();
function thin(t: THREE.CompressedTexture) { const m = t.mipmaps as unknown as Piece[]; if (!m || m.length < 3 || Math.max(m[0].width, m[0].height) < 1024) return; m.shift(); Object.assign(t.image, { width: m[0].width, height: m[0].height }); }
/* A packed picture is needed in ordinary memory only until the graphics chip has it. Copies of a texture share its pieces, so they are let go when no copy still waits that would need an upload of its own. */
type Piece = { data: ArrayBufferView | null; width: number; height: number }; interface Kin { all: Set<WeakRef<THREE.Texture>>; up: WeakSet<THREE.Texture>; name: string; gone: boolean }
const kin = new WeakMap<object, Kin>(), sort = (t: THREE.Texture) => [t.wrapS, t.wrapT, t.magFilter, t.minFilter, t.anisotropy, t.colorSpace].join(); /** what was let go, bytes, and what was asked for again */ export const freed = { bytes: 0, missed: [] as string[] };
/** uploaded, but a copy nobody will ever draw (the loader's own) was still there: asked again now and then */ const wait = new Set<() => boolean>(); setInterval(() => { for (const f of wait) if (f()) wait.delete(f); }, 4000);
function mine(t: THREE.Texture, name = '') {
  const m = t.mipmaps as unknown as Piece[]; if (!m?.length || !ArrayBuffer.isView(m[0].data)) return; let k = kin.get(m[0]); if (!k) kin.set(m[0], k = { all: new Set(), up: new WeakSet(), name, gone: false }); const K = k; K.all.add(new WeakRef(t));
  const then = t.onUpdate as ((x: THREE.Texture) => void) | null; t.onUpdate = ((x: THREE.Texture) => { then?.(x); K.up.add(t); if (!drop(sort(t))) wait.add(drop); }) as typeof t.onUpdate;
  const drop = (key = sort(t)) => { if (K.gone) return true; for (const r of K.all) { const o = r.deref(); if (o && !K.up.has(o) && sort(o) !== key) return false; }
    K.gone = true; for (const q of m) { freed.bytes += q.data!.byteLength; const n = q.data!.byteLength; Object.defineProperty(q, 'data', { configurable: true, get: () => { freed.missed.push(K.name || t.name || `${(t as { from?: string }).from ?? ''} ${m[0].width}x${m[0].height}`); console.error('picture needed again', freed.missed.at(-1)); return new Uint8Array(n); }, set: (v) => { Object.defineProperty(q, 'data', { value: v, writable: true, configurable: true }); } }); } return true; };
}
{ const T = THREE.Texture.prototype, copy = T.copy; T.copy = function (this: THREE.Texture, o: THREE.Texture) { copy.call(this, o); if ((o as THREE.CompressedTexture).isCompressedTexture && kin.has((o.mipmaps as unknown as object[])?.[0] ?? {})) { mine(this); (this as { copied?: boolean }).copied = true; early(this); } return this; } as typeof copy;
  const P = KTX2Loader.prototype as unknown as { parse: (b: ArrayBuffer, ok: (t: THREE.CompressedTexture) => void, no: (e: unknown) => void) => unknown }, parse = P.parse; P.parse = function (b, ok, no) { return parse.call(this, b, (t) => { if (THIN) thin(t); mine(t); ok(t); early(t); }, no); }; }
/* A place asks for all its pictures at once, and until it was drawn they all lay in ordinary memory: 260 MB in the street, the moment in which a phone gives up. So each goes to the graphics chip as soon as it is unpacked and its owner has had a moment to say how it repeats. What the owner says later is told to the chip by settled() */
const ups = new Set<WeakRef<THREE.Texture>>(), sent = new Map<THREE.Texture, string>(), NO_EARLY = new URLSearchParams(location.search).has('lateup');
/** their owners read them as other colours than the file says, some time later: they wait for the first drawing */ const COLOUR = /kitchen\/view_|town\/\w+_nor|_eyes|hand_nrm/;
let busy = 0; const queue: (() => void)[] = [];
{ const P = KTX2Loader.prototype, was = P.load; P.load = function (this: KTX2Loader, url: string, ok: (t: THREE.CompressedTexture) => void, ...rest: [((e: ProgressEvent) => void)?, ((e: unknown) => void)?]) { const [going, no] = rest; /* four at a time: a whole street asked for at once lay unfolded in memory, waiting for the two unpackers */ const done = () => { busy--; queue.shift()?.(); }, run = () => { busy++; was.call(this, url, (t: THREE.CompressedTexture) => { done(); (t as { from?: string }).from = url; ok(t); }, going, (e) => { done(); no?.(e); }); }; if (busy < 4) run(); else queue.push(run); } as typeof was; }
function early(t: THREE.Texture) { if (NO_EARLY || !gpu) return; setTimeout(() => { if (COLOUR.test((t as { from?: string }).from ?? t.name)) return; const m = t.mipmaps as unknown as object[], K = m?.length ? kin.get(m[0]) : null; if (!K || K.gone || K.up.has(t) || t.version < 1) return; /* a copy that repeats otherwise is the one that is drawn */ if (!(t as { copied?: boolean }).copied && [...K.all].some((r) => { const o = r.deref(); return o && o !== t && sort(o) !== sort(t); })) return; gpu!.initTexture(t); sent.set(t, sort(t)); ups.add(new WeakRef(t)); }, 40); }
/** a part of the story is over. Owners give back what they see; the bakery's upstairs and half its shelves are sent up but never drawn, so nobody gives them back: 60 MB. Only these, for hills, skin and bodies are kept by their owners from part to part */ export function over() { for (const r of ups) { const t = r.deref() as (THREE.Texture & { from?: string }) | undefined; if (t && !/^foot\/(bakery|things)\//.test(t.from ?? '')) continue; t?.dispose(); ups.delete(r); } sent.clear(); }
/** what lies on the chip through early(), largest first (for the checks) */ export const lying = () => [...ups].map((r) => r.deref()).filter((t) => !!t).map((t) => { const i = t.image as { width: number; height: number; depth?: number }; return `${i.width}x${i.height}x${i.depth ?? 1} ${(t as { from?: string }).from ?? t.name}`; });
/** everything has come and nothing was drawn yet: whoever repeats otherwise than when he was sent up is put right without a new upload */
export function settled() {
  if (!gpu) return 0; const g = gpu.getContext() as WebGL2RenderingContext, U = new Map<number, number>([[THREE.RepeatWrapping, g.REPEAT], [THREE.ClampToEdgeWrapping, g.CLAMP_TO_EDGE], [THREE.MirroredRepeatWrapping, g.MIRRORED_REPEAT], [THREE.NearestFilter, g.NEAREST], [THREE.NearestMipmapNearestFilter, g.NEAREST_MIPMAP_NEAREST], [THREE.NearestMipmapLinearFilter, g.NEAREST_MIPMAP_LINEAR], [THREE.LinearFilter, g.LINEAR], [THREE.LinearMipmapNearestFilter, g.LINEAR_MIPMAP_NEAREST], [THREE.LinearMipmapLinearFilter, g.LINEAR_MIPMAP_LINEAR]]), E = g.getExtension('EXT_texture_filter_anisotropic'); let n = 0;
  for (const [t, was] of sent) { const is = sort(t); if (is === was) continue; const w = (gpu.properties.get(t) as { __webglTexture?: WebGLTexture }).__webglTexture; if (!w) { sent.delete(t); continue; } if (is.split(',')[5] !== was.split(',')[5]) console.error('a picture changed its colours after it was sent up: name it in COLOUR of late.ts', (t as { from?: string }).from, t.name);
    const k = (t as { isCompressedArrayTexture?: boolean }).isCompressedArrayTexture ? g.TEXTURE_2D_ARRAY : g.TEXTURE_2D; gpu.state.bindTexture(k, w); g.texParameteri(k, g.TEXTURE_WRAP_S, U.get(t.wrapS)!); g.texParameteri(k, g.TEXTURE_WRAP_T, U.get(t.wrapT)!); g.texParameteri(k, g.TEXTURE_MAG_FILTER, U.get(t.magFilter)!); g.texParameteri(k, g.TEXTURE_MIN_FILTER, U.get(t.minFilter)!); if (E) g.texParameterf(k, E.TEXTURE_MAX_ANISOTROPY_EXT, Math.max(1, Math.min(t.anisotropy, gpu.capabilities.getMaxAnisotropy()))); n++; }
  gpu.state.unbindTexture(); sent.clear(); return n;
}
/* The faces' shapes (86 of them, for every point) are laid by the engine into one picture of full numbers: 45 MB on the chip for three people, and once more in ordinary memory for as long as they live. Half numbers do: a shape moves a point by centimetres, and they keep a hundredth of a millimetre of that. And what the chip has goes from ordinary memory. */
{ const T = THREE.Texture.prototype, own = Object.getOwnPropertyDescriptor(T, 'needsUpdate')!, half = THREE.DataUtils.toHalfFloat; Object.defineProperty(THREE.DataArrayTexture.prototype, 'needsUpdate', { configurable: true, get: () => undefined, set(this: THREE.DataArrayTexture, on: boolean) {
  const im = this.image as unknown as { data: Float32Array | null; width: number; height: number; depth: number }; if (on && this.type === THREE.FloatType && this.format === THREE.RGBAFormat && this.magFilter === THREE.NearestFilter && !this.onUpdate && im.data instanceof Float32Array) { let full: Float32Array | null = im.data, small: Uint16Array | null = null; this.type = THREE.HalfFloatType;
    /* it's filled only after this: so it is made small when the chip asks for it */ const w = { width: im.width, height: im.height, depth: im.depth, get data() { if (!small && full) { const n = full.length; small = new Uint16Array(n); let far = 0; for (let i = 0; i < n; i++) { const v = full[i]; if (v !== 0) { small[i] = half(v); const a = v < 0 ? -v : v; if (a > far) far = a; } } full = null; if (far > 2.5) console.error('shapes that are not small steps lose their fineness', far); } return small; } }; this.source.data = w as never; this.onUpdate = (() => { freed.bytes += small?.byteLength ?? 0; small = full = null; }) as never; } own.set!.call(this, on); } }); }
/* Pictures the build has packed for the graphics chip (tools/game/small_pictures.mjs, named in window.__small): a phone keeps them packed, an ordinary picture is unpacked to four bytes a point. */
const SMALL = new Set((window as unknown as { __small?: string[] }).__small ?? []);
if (SMALL.size) {
  const L = THREE.TextureLoader.prototype, plain = L.load, had = new Map<string, Promise<THREE.CompressedTexture>>(); // asked for by several places: one picture for all
  L.load = function (this: THREE.TextureLoader, url: string, ok?: (t: THREE.Texture<HTMLImageElement>) => void, going?: (e: ProgressEvent) => void, no?: (e: unknown) => void) {
    if (!SMALL.has(url)) return plain.call(this, url, ok, going, no); const t = new THREE.Texture() as THREE.Texture<HTMLImageElement> & { isCompressedTexture?: boolean }; /* its smaller sizes come with it: whoever sets this later must not have them made again */ Object.defineProperty(t, 'generateMipmaps', { get: () => false, set: () => { /* no */ } });
    let q = had.get(url); if (!q) had.set(url, q = unpacker().loadAsync(url.replace(/webp$/, 'ktx2'))); q.then((c) => { t.source = c.source as unknown as typeof t.source; t.isCompressedTexture = true; t.mipmaps = c.mipmaps as typeof t.mipmaps; t.format = c.format as unknown as THREE.PixelFormat; t.type = c.type; if (c.mipmaps!.length < 2 && t.minFilter !== THREE.NearestFilter) t.minFilter = THREE.LinearFilter; mine(t, url); t.needsUpdate = true; ok?.(t); early(t); }).catch((e) => { had.delete(url); if (no) no(e); else console.warn(url, e); }); void going; return t;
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
/* The sun's shadow is read from its depth alone, yet the engine keeps a coloured picture of the same size beside it: 13 to 17 MB for nothing. One byte a point is the least the chip takes */
{ const S = Object.getPrototypeOf((THREE as unknown as { DirectionalLightShadow: { prototype: object } }).DirectionalLightShadow?.prototype ?? Object.getPrototypeOf(new THREE.DirectionalLight().shadow)) as object, at = new WeakMap<object, THREE.WebGLRenderTarget | null>(); Object.defineProperty(S, 'map', { configurable: true, get(this: object) { return at.get(this) ?? null; }, set(this: object, v: THREE.WebGLRenderTarget | null) { if (v && v.texture.type === THREE.UnsignedByteType && v.texture.format === THREE.RGBAFormat) v.texture.format = THREE.RedFormat; at.set(this, v); } }); }
