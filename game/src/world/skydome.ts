import * as THREE from 'three';

// The sky as the camera sees it. The light probe stays the pipeline's 256x128 world HDR (right for lighting), but drawn
// as the backdrop that HDR is ~0.7 texels per degree: clouds smear and stars become 20-30 px blobs on a phone. The same
// captures ship as 4096x1024 graded upper-hemisphere photos (public/sky/sky_<time>.webp, 11 px/deg, sharp stars); the
// dome draws those, brought back to the HDR's scene radiance (per-sky scale measured against the HDR at load, so the
// exposure maths is unchanged), with a per-time-of-day gain (look.ts skyLook: how a photographer holds a dusk or night sky).
// Upper hemisphere only: below the horizon the terrain covers it; the last row repeats.
export interface DomeSky { tex: THREE.Texture; k: THREE.Vector3 }

const cache = new Map<string, Promise<DomeSky>>();
const coarse = () => typeof matchMedia !== 'undefined' && matchMedia('(pointer: coarse)').matches;

/** radiance scale of a graded sky webp, per channel (the grade is also ~10% more saturated than the HDR): median of
 *  HDR / webp linear over the unclipped upper sky */
function scaleTo(hdr: THREE.DataTexture, px: Uint8ClampedArray, W: number, H: number) {
  const im = hdr.image as { data: Uint16Array; width: number; height: number }; const r: number[][] = [[], [], []];
  const lin = (v: number) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const hx = Math.floor((x + 0.5) / W * im.width), hy = Math.floor((y + 0.5) / H * im.height / 2); const i = (hy * im.width + hx) * 4, j = (y * W + x) * 4;
    const w = [lin(px[j]), lin(px[j + 1]), lin(px[j + 2])];
    if (Math.max(...w) > 0.85 || 0.2126 * w[0] + 0.7152 * w[1] + 0.0722 * w[2] < 0.01) continue;
    for (let c = 0; c < 3; c++) if (w[c] > 1e-3) r[c].push(THREE.DataUtils.fromHalfFloat(im.data[i + c]) / w[c]);
  }
  const med = (a: number[]) => { a.sort((p, q) => p - q); return a.length ? a[a.length >> 1] : 1; };
  return new THREE.Vector3(med(r[0]), med(r[1]), med(r[2]));
}

export function loadDomeSky(base: string, name: string, hdr: THREE.DataTexture): Promise<DomeSky> {
  let p = cache.get(name);
  if (!p) {
    p = (async () => {
      const img = new Image(); img.src = base + `sky/sky_${name}.webp`; await img.decode();
      // phones: 2048 x 512 (still ~5.7 px/deg, ~19 MB less GPU memory per sky)
      const W = coarse() ? Math.min(2048, img.width) : img.width, H = Math.round(img.height * W / img.width);
      let src: TexImageSource = img;
      if (W !== img.width) { const c = document.createElement('canvas'); c.width = W; c.height = H; c.getContext('2d')!.drawImage(img, 0, 0, W, H); src = c; }
      const s = document.createElement('canvas'); s.width = 128; s.height = 32; const g = s.getContext('2d', { willReadFrequently: true })!; g.drawImage(img, 0, 0, 128, 32);
      const k = scaleTo(hdr, g.getImageData(0, 0, 128, 32).data, 128, 32);
      const tex = new THREE.Texture(src as any); tex.colorSpace = THREE.SRGBColorSpace; tex.wrapS = THREE.RepeatWrapping; tex.wrapT = THREE.ClampToEdgeWrapping;
      tex.generateMipmaps = false; tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.needsUpdate = true;   // magnified on every screen: no mips needed
      return { tex, k };
    })();
    cache.set(name, p);
  }
  return p;
}

/** free a sky the day has moved past (each is 4-16 MB of texture) */
export function releaseDomeSky(name: string) {
  const p = cache.get(name); if (!p) return; cache.delete(name); p.then((s) => s.tex.dispose()).catch(() => {});
}

export class SkyDome {
  readonly mesh: THREE.Mesh;
  readonly u = {
    tA: { value: null as THREE.Texture | null }, tB: { value: null as THREE.Texture | null }, uT: { value: 0 }, uYawA: { value: 0 }, uYawB: { value: 0 },
    uKA: { value: new THREE.Vector3(1, 1, 1) }, uKB: { value: new THREE.Vector3(1, 1, 1) }, uGain: { value: 1 },
    // storm deck: the sky overhead darkens by uDeck (0 = none) toward the zenith, as under a real storm cell
    uDeck: { value: 0 },
  };
  constructor() {
    this.mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32), new THREE.ShaderMaterial({
      uniforms: this.u, side: THREE.BackSide, depthWrite: false, depthTest: true, toneMapped: false, fog: false,
      vertexShader: /* glsl */ `varying vec3 vDir; void main(){ vDir = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }`,
      fragmentShader: /* glsl */ `uniform sampler2D tA, tB; uniform float uT, uYawA, uYawB, uGain, uDeck; uniform vec3 uKA, uKB; varying vec3 vDir;
        void main(){
          vec3 d = normalize(vDir); float s = clamp(d.y, 0.0, 1.0);
          // three's equirect convention (u = atan(z, x) / 2pi + 0.5), v over the upper hemisphere only (top row = zenith)
          float u = atan(d.z, d.x) * 0.15915494 + 0.5, v = clamp(asin(s) / 1.5707963, 0.003, 0.999);
          vec3 a = texture2D(tA, vec2(u - uYawA, v)).rgb * uKA, b = texture2D(tB, vec2(u - uYawB, v)).rgb * uKB;
          vec3 c = mix(a, b, uT) * uGain;
          c *= 1.0 - uDeck * smoothstep(0.04, 0.75, s);
          gl_FragColor = vec4(c, 1.0); }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 1e6;   // last of the opaques: only the pixels nothing else covered
    this.mesh.name = 'skydome';
  }
  set(a: DomeSky, b: DomeSky, t: number, yawA = 0, yawB = 0) {
    const u = this.u; u.tA.value = a.tex; u.tB.value = b.tex; u.uKA.value.copy(a.k); u.uKB.value.copy(b.k); u.uT.value = t; u.uYawA.value = yawA; u.uYawB.value = yawB;
  }
}
