import * as THREE from 'three';
import type { Plate } from './gunplate';
import { Hush } from '../kitchen/sound';

/* Out of the kitchen door, on the first day. The door is a short film drawn from the same place, by the same light, as the street itself (lab/gunfights/place/walk.py): the leaf
   swings open, the eye walks out and rises to the spot the fight is seen from. Every picture carries its depth and where it was seen from, so the living men and guns already
   stand in it. The last picture IS the street, so nothing has to be cut. While the street loads, the closed door waits, with the sun in its cracks. */
interface Step { /** the eye */ e: [number, number, number]; /** looking down, degrees */ p: number; /** how wide it sees, degrees */ f: number }
interface Head { fps: number; asp: number; fov: number; path: Step[]; len: number[] }
export const WALK: { /** guns.ts calls it after it has set the camera, while nothing moves yet */ at: ((cam: THREE.PerspectiveCamera, plate: Plate | null) => void) | null; /** you are the eye until it rises; then you run in under it to the sandbags. How far short of them you still are, metres (99 = not in sight) */ short: () => number } = { at: null, short: () => 0 };
const RAD = Math.PI / 180, ease = (a: number, b: number, t: number) => { const k = Math.min(1, Math.max(0, (t - a) / (b - a))); return k * k * (3 - 2 * k); };

/** one file: the length of the head, the head, then each colour picture followed by its depth. They lie upside down, as a picture card wants them */
export async function readFilm<H extends { len: number[] }>(u: string) { const r = await fetch(u); if (!r.ok) throw new Error(`${u} ${r.status}`); const b = await r.blob(), n = new Uint32Array(await b.slice(0, 4).arrayBuffer())[0], head = JSON.parse(await b.slice(4, 4 + n).text()) as H; let at = 4 + n; return { head, pics: head.len.map((l) => b.slice(at, at += l, 'image/webp')) }; }

/** the packed page takes the browser's own picture opener away from three.js (lab/preview/day_shim.js) and keeps it under another name */
export const openPicture = (b: Blob) => ((window as unknown as { openPicture?: typeof createImageBitmap }).openPicture ?? window.createImageBitmap)(b);

export async function walkOut(parent: HTMLElement, ready: Promise<unknown>, /** walk: into the old street; out: into the one you fight up */ name = 'walk', dir = 'next/plate/'): Promise<void> {
  const side = innerWidth > innerHeight * 1.05 ? 'w' : 'u', door = document.createElement('div'), pic = document.createElement('img'); let film: { head: Head; pics: Blob[] };
  door.style.cssText = 'position:fixed;inset:0;z-index:50;background:#0d0906;overflow:hidden;transition:opacity .25s'; pic.style.cssText = 'width:100%;height:100%;object-fit:cover;display:block'; pic.alt = ''; pic.src = `${dir}door_${side}.webp`; door.append(pic); parent.append(door);
  const gone = () => { door.style.opacity = '0'; setTimeout(() => door.remove(), 300); };
  document.getElementById('load')?.remove();
  // no film is no reason not to play: then the door simply gives way to the street
  try { const f = readFilm<Head>(`${dir}${name}_${side}.bin`); f.catch(() => 0); await ready; film = await Promise.race([f, new Promise<never>((_, no) => setTimeout(() => no(new Error('late')), 8000))]); } catch { gone(); return; }
  const { head, pics } = film, N = head.path.length, got = new Map<number, [ImageBitmap, ImageBitmap] | null>(); let shown = -1, start = 0, first: Plate | null = null, kept: [THREE.Texture, THREE.Texture, THREE.Texture] | null = null, tail = -1;
  const need = (k: number) => { for (let i = k; i < Math.min(N, k + 6); i++) if (!got.has(i)) { got.set(i, null); void Promise.all([openPicture(pics[i * 2]), openPicture(pics[i * 2 + 1])]).then((b) => got.set(i, b)); } };
  const tex = (f: THREE.MagnificationTextureFilter) => { const t = new THREE.Texture(); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = t.magFilter = f; t.flipY = false; return t; }, C = tex(THREE.LinearFilter), Z = tex(THREE.NearestFilter), half = new THREE.DataTexture(new Uint8Array([115, 115, 115, 255]), 1, 1); half.needsUpdate = true;
  const X = new THREE.Vector3(), Y = new THREE.Vector3(), B = new THREE.Vector3(), hush = new Hush(); hush.wake(); need(0);
  (window as unknown as { __walk: unknown }).__walk = { /** for the photographs (lab/gunfights/walk.cjs) */ get shown() { return shown; } };
  WALK.short = () => 99;
  await new Promise<void>((over) => { WALK.at = (cam, plate) => {
    first ??= plate; if (!plate || plate !== first) { /* the phone was turned: the street is painted anew */ WALK.short = () => 0; over(); return; } const u = plate.mat.uniforms, now = performance.now() / 1000;
    if (tail >= 0) { /* the eye has arrived: the film melts into the still picture of the same view */ const k = .3 * (1 - ease(0, 0.4, now - tail)); u.uFilm.value = k; if (k <= 0) over(); return; }
    let want = start ? Math.min(N - 1, Math.floor((now - start) * head.fps)) : 0; while (want > shown && !got.get(want)) want--; /* a late picture is waited for */
    if (want > shown && want >= 0) { const b = got.get(want)!; for (const [i, o] of got) if (i < want && o) { o[0].close(); o[1].close(); got.set(i, null); } C.image = b[0]; Z.image = b[1]; C.needsUpdate = Z.needsUpdate = true; if (!start) { start = now + 0.35; hush.door(); setTimeout(gone, 60); } shown = want; need(want + 1); }
    if (shown < 0) return; if (!kept) kept = [u.tC.value, u.tZ.value, u.tS.value]; u.tC.value = C; u.tZ.value = Z; u.tS.value = half;
    const s = head.path[shown], t = shown / (N - 1), want0 = Math.tan(cam.fov * RAD / 2), end = want0 / Math.tan(head.fov * RAD / 2), cover = Math.min(end, head.asp / cam.aspect), k = cover + (end - cover) * ease(0.75, 1, t), h = Math.tan(s.f * RAD / 2), p = s.p * RAD;
    cam.position.set(...s.e); cam.lookAt(s.e[0], s.e[1] - Math.sin(p), s.e[2] + Math.cos(p)); cam.updateMatrixWorld(); cam.matrixWorld.extractBasis(X, Y, B); u.uX.value = X.clone().divideScalar(h * head.asp); u.uY.value = Y.clone().divideScalar(h); u.uF.value = B.clone().negate(); u.uE.value = cam.position.clone();
    const m = 1 / (h * k); cam.projectionMatrix.elements[5] = m; cam.projectionMatrix.elements[0] = m / cam.aspect; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    /* the still picture at the end of the way lends the film its sharpness wherever both see the same stones */ plate.beside(null, plate, 0, innerHeight * Math.min(3, devicePixelRatio) * m);
    if (shown === N - 1) { plate.mat.uniforms.uOn.value.set(0, 0); plate.aim(); [u.tC.value, u.tZ.value, u.tS.value] = kept; u.tFilm.value = C; u.uFilm.value = .3; cam.updateProjectionMatrix(); cam.position.copy(plate.eye); cam.lookAt(plate.look); cam.updateMatrixWorld(); tail = now; const there = now + 1.45; WALK.short = () => Math.max(0, (there - performance.now() / 1000) * 5.8); }
  }; });
  WALK.at = null; for (const o of got.values()) if (o) { o[0].close(); o[1].close(); } C.dispose(); Z.dispose(); half.dispose(); door.remove();
}
