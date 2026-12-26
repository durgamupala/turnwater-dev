import * as THREE from 'three';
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
/** how many pictures still wait for their full version */ export const waiting = () => NAMES.length ? [...small.values()].length : 0;
const pause = (ms: number) => new Promise((y) => setTimeout(y, ms));
/** `calm` = now nobody minds a few milliseconds */
export async function sharpen(gl: THREE.WebGLRenderer, calm: () => boolean) {
  if (!NAMES.length) return; const kt = new KTX2Loader().setTranscoderPath('basis/').setWorkerLimit(1).detectSupport(gl);
  for (const n of NAMES) {
    const l = small.get(n); if (!l) continue;
    try {
      const b = await (await fetch('full/' + n)).arrayBuffer(), t = await new Promise<THREE.CompressedTexture>((ok, no) => { void kt.parse(b, ok, no); }); while (!calm()) await pause(400);
      for (const o of l) { o.dispose(); o.image = t.image; o.mipmaps = t.mipmaps; o.needsUpdate = true; } small.delete(n);
    } catch (e) { console.warn('the small one stays', n, e); }
    await pause(120);
  }
  kt.dispose();
}
