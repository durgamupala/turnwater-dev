import * as THREE from 'three';
import { Flipbook } from '../fx';
import type { Model } from '../assets';
import { FireVolume } from './fireVolume';

// The camp's lit fire, built into the frozen stone_fire_pit scan: a bed of ash and live coals, four charred logs leaning
// in (bark crazed into char "alligator" blocks whose cracks glow), the flame (filmed fire, public/fx/campfire.fx.json,
// keyed off a night shot; a shader flame stands in while that atlas loads), rising sparks and the fire's own light.
//
// Light and glow follow the game's display-relative rule (colour x 2^-EV), but with partial adaptation: a real fire is
// a fixed radiance, so it reads hot and bright at dusk and night and paler, but still clearly burning, at noon.
// `level` 0..1 is how much is burning (0 = cold pit, nothing drawn; ch2 grows it from the caught ember over ~2.5 s).

const VOLUME = true;   /* ray-marched 3D flame + puff smoke (fireVolume.ts); false = the filmed cards */
const rnd = (() => { let s = 7; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();

// charred bark: voronoi blocks (dark, slightly glossy) parted by cracks; the cracks carry the glow map
function charTextures(w = 256, h = 512, blocks = 170) {
  const pts: [number, number][] = []; for (let i = 0; i < blocks; i++) pts.push([rnd() * w, rnd() * h * 1.0]);
  const col = new Uint8Array(w * h * 4), glow = new Uint8Array(w * h * 4), hgt = new Float32Array(w * h), nrm = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let d1 = 1e9, d2 = 1e9, id = 0;
    for (let i = 0; i < pts.length; i++) { // wrap in x (round log) and stretch blocks along the grain (y)
      let dx = Math.abs(x - pts[i][0]); dx = Math.min(dx, w - dx); const dy = (y - pts[i][1]) * 0.4; const d = dx * dx + dy * dy;
      if (d < d1) { d2 = d1; d1 = d; id = i; } else if (d < d2) d2 = d; }
    const edge = Math.sqrt(d2) - Math.sqrt(d1); const crack = Math.max(0, 1 - edge / 3.2);
    const along0 = y / h, hb = (id * 37 % 11) / 11; hgt[y * w + x] = Math.min(1, edge / 4) * (0.8 + 0.2 * hb);   // blocks domed, cracks deep
    // blocks burn to grey-white ash toward the end in the fire; out at the cool end the bark is still brown under the char
    const ash = along0 > 0.55 && hb > 1.25 - along0 * 0.75 ? Math.min(1, (along0 - 0.55) / 0.25) : 0, bark = along0 < 0.22 && hb > 0.45 ? 1 - along0 / 0.22 : 0;
    const grain = 0.85 + 0.15 * Math.sin(x * 0.9 + Math.sin(y * 0.05) * 3);
    const v = ((20 + 14 * hb) * (1 - ash) + (62 + 22 * hb) * ash) * grain * (1 - crack * 0.7), o = (y * w + x) * 4;
    col[o] = v + bark * 38; col[o + 1] = v * 0.97 + bark * 24; col[o + 2] = v * 0.93 + bark * 12; col[o + 3] = 255;
    const along = Math.max(0, Math.min(1, (along0 - 0.6) / 0.38)); const live = (id * 53 % 7) / 7 > 0.45 ? 1 : 0.15; const g = Math.pow(crack, 2.2) * along * along * live * 255; glow[o] = g; glow[o + 1] = g; glow[o + 2] = g; glow[o + 3] = 255;
  }
  const t = (a: Uint8Array, srgb: boolean) => { const x = new THREE.DataTexture(a, w, h); x.wrapS = x.wrapT = THREE.RepeatWrapping; x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; x.magFilter = THREE.LinearFilter; x.minFilter = THREE.LinearMipmapLinearFilter; x.generateMipmaps = true; x.needsUpdate = true; return x; };
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {   // tangent-space normal from the block height (cracks ~5 mm deep)
    const H = (xx: number, yy: number) => hgt[((yy + h) % h) * w + ((xx + w) % w)];
    const dx = (H(x + 1, y) - H(x - 1, y)) * 2.2, dy = (H(x, y + 1) - H(x, y - 1)) * 2.2, l = Math.hypot(dx, dy, 1), o = (y * w + x) * 4;
    nrm[o] = (-dx / l * 0.5 + 0.5) * 255; nrm[o + 1] = (-dy / l * 0.5 + 0.5) * 255; nrm[o + 2] = (1 / l * 0.5 + 0.5) * 255; nrm[o + 3] = 255; }
  return { map: t(col, true), glow: t(glow, false), normal: t(nrm, false) };
}

// ash bed: pale grey ash, black charcoal crumbs, live coals as a broken noise field that thickens toward the centre
function vnoise(seed: number) { const H = (x: number, y: number) => { const v = Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453; return v - Math.floor(v); };
  const n = (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), w = g * g * (3 - 2 * g);
    return (H(i, j) * (1 - u) + H(i + 1, j) * u) * (1 - w) + (H(i, j + 1) * (1 - u) + H(i + 1, j + 1) * u) * w; };
  return (x: number, y: number, oct = 4) => { let s = 0, a = 0.5, f = 1; for (let o = 0; o < oct; o++) { s += a * n(x * f, y * f); f *= 2.03; a *= 0.5; } return s / (1 - Math.pow(0.5, oct)); }; }
function bedTextures(n = 384) {
  const col = new Uint8Array(n * n * 4), glow = new Uint8Array(n * n * 4); const A = vnoise(1), B = vnoise(2), C = vnoise(3);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const u = x / n, v = y / n, r = Math.hypot(u - 0.5, v - 0.5) * 2; const o = (y * n + x) * 4;
    const ash = A(u * 7, v * 7), grain = B(u * 120, v * 120, 2), lump = C(u * 26, v * 26, 3);
    // grey wood ash, darker charcoal toward the burning centre, fine grit everywhere (no blotches)
    // radial: glowing coals under the fire -> black char -> grey-white ash toward the stones, with a ragged boundary
    const rr = r + (ash - 0.5) * 0.3 + (A(u * 2.5 + 9, v * 2.5) - 0.5) * 0.45;   // char edge wanders: no round vignette
    const charc = Math.min(1, Math.max(0, (0.4 - rr) / 0.14 + (C(u * 9 + 4, v * 9, 3) - 0.5) * 2.6)) * 0.9;   // char in broken patches mixed into the ash
    let c = (0.27 + 0.36 * (ash - 0.5) + 0.12 * (lump - 0.5)) * (1 - charc) + (0.035 + 0.04 * lump) * charc; c *= 0.8 + 0.4 * grain;
    const hot = Math.min(1, Math.max(0, (0.6 - rr) / 0.25)); const ember = C(u * 30 + 3, v * 30, 4); const vein = 1 - Math.min(1, Math.abs(ember - 0.5) / 0.06); const patch = Math.min(1, Math.max(0, (lump - 0.38) / 0.18));
    const g = Math.min(1, Math.max(0, (0.45 - rr) / 0.2)) * patch * vein * vein * (0.6 + 0.4 * grain);   // coals glow in clustered patches under the logs, brightest along their cracks   // coals glow in grains between black charcoal
    const rim = Math.min(1, Math.max(0, (r - 0.86) / 0.14)); c *= 1 - rim * 0.3 * (0.5 + A(u * 11, v * 11));   // soot where the bed meets the stones
    const a = r > 1 ? 0 : 255 * Math.min(1, (1 - r) / 0.08);
    col[o] = Math.min(255, c * 255); col[o + 1] = Math.min(255, c * 255 * 1.02); col[o + 2] = c * 255 * 0.84; col[o + 3] = a;   // wood ash: neutral-warm grey (the grade pulls greys toward lilac)
    glow[o] = glow[o + 1] = glow[o + 2] = Math.min(255, g * 255); glow[o + 3] = 255;
  }
  const t = (a: Uint8Array, srgb: boolean) => { const x = new THREE.DataTexture(a, n, n); x.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; x.magFilter = THREE.LinearFilter; x.minFilter = THREE.LinearMipmapLinearFilter; x.generateMipmaps = true; x.needsUpdate = true; return x; };
  return { map: t(col, true), glow: t(glow, false) };
}

// scorched soil round the pit: bare dark earth and trodden ash fading out into the grass (breaks the stones' clean edge)
function scorchTexture(n = 256) {
  const col = new Uint8Array(n * n * 4); const A = vnoise(7), B = vnoise(8);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const u = x / n, v = y / n, r = Math.hypot(u - 0.5, v - 0.5) * 2, o = (y * n + x) * 4;
    const edge = 0.72 + 0.5 * (A(u * 4, v * 4) - 0.5) * 2 + 0.15 * (A(u * 13 + 2, v * 13, 3) - 0.5); const k = Math.max(0, Math.min(1, (edge - r) / 0.3));
    const c = 0.16 + 0.1 * B(u * 60, v * 60, 3) + 0.25 * Math.max(0, A(u * 14 + 3, v * 14, 3) - 0.5);   // dark soil with a little grey ash
    const hole = Math.max(0, Math.min(1, (r - 0.44) / 0.06));   // open over the pit itself (the ash bed is inside it)
    col[o] = c * 255 * 1.05; col[o + 1] = c * 255 * 0.92; col[o + 2] = c * 255 * 0.8; col[o + 3] = Math.min(1, k * 1.4) * hole * Math.max(0, Math.min(1, (B(u * 7 + 5, v * 7, 3) - 0.3) * 2.2)) * 190;   // patchy: trodden ash and bare soil with grass showing through
  }
  const t = new THREE.DataTexture(col, n, n); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}

// one charred log: tapered, bent, knobbly cylinder; v runs 0 (outer end) -> 1 (end in the fire)
function logGeometry(len: number, r0: number, r1: number) {
  const g = new THREE.CylinderGeometry(1, 1, len, 14, 18, false); g.rotateZ(Math.PI / 2);   // along x
  const p = g.attributes.position as THREE.BufferAttribute, uv = g.attributes.uv as THREE.BufferAttribute; const bend = (rnd() - 0.5) * 0.06, ph = rnd() * 9, h1 = 1 + Math.floor(rnd() * 3), h2 = 3 + Math.floor(rnd() * 4), sk = 0.6 + rnd() * 0.7;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i); const t = x / len + 0.5;           // 0..1 along
    const cap = Math.abs(Math.abs(x) - len / 2) < 1e-4 && Math.hypot(y, z) < 0.999;
    let r = r0 + (r1 - r0) * t; const a = Math.atan2(z, y);
    r *= 1 + 0.07 * Math.sin(a * 3 + ph + t * 5) * Math.sin(t * 17 + ph) + 0.04 * Math.sin(a * 7 + t * 31);
    if (t > 0.82) r *= 1 - Math.pow((t - 0.82) / 0.18, 2) * 0.45;                          // the burnt end thins and rounds
    const k = cap ? Math.hypot(y, z) : 1;
    // outer end broken, not sawn: a torn, splintered end (wood snapped or hacked with a stone tool)
    const brk = t < 0.02 ? -r0 * sk * Math.max(0, 0.2 + 0.6 * Math.sin(a * h1 + ph) + 0.4 * Math.sin(a * h2 + ph * 2) + 0.25 * Math.sin(a * 11 + ph) + 0.5 * Math.cos(a) * (sk - 1)) * (cap ? 1.45 - 0.45 * k : 1) : 0;   /* end face bulges out a little: torn wood, never a hollow pipe */
    p.setXYZ(i, x + brk, y * r * k + Math.sin(t * Math.PI) * bend * len, z * r * k);
    uv.setXY(i, cap ? 0.5 + y * 0.15 : a / 6.283 + 0.5, cap ? (t > 0.5 ? 0.97 : 0.3) : t);   // end grain: outer cut cool, burnt end hot
  }
  g.computeVertexNormals(); return g;
}

// stand-in flame while the filmed atlas streams in: noise tongues on a camera-facing card, blackbody ramp
const FLAME_VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }`;
const FLAME_FS = `uniform float uT, uEmit, uLevel, uSeed; varying vec2 vUv;
  float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
  float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
  float fbm(vec2 p){ float s=0., a=.5; for(int i=0;i<5;i++){ s+=a*n(p); p=p*2.03+vec2(1.7,9.2); a*=.5; } return s; }
  void main(){ float t = uT + uSeed * 13.; vec2 uv = vec2((vUv.x-.5)*2., vUv.y);
    // buoyant turbulence: the whole flame sways low down and tears into tongues higher up
    float d1 = fbm(vec2(uv.x*1.3 + uSeed, uv.y*1.8 - t*1.5)), d2 = fbm(vec2(uv.x*3.1 + 5., uv.y*3.6 - t*2.9));
    vec2 p = uv + vec2((d1-.5)*.75*uv.y + (d2-.5)*.2, (d2-.5)*.18);
    float y = clamp(p.y, 0., 1.); float width = .78*pow(1.-y, .8);
    float body = 1. - smoothstep(width*.25, width, abs(p.x));
    float tong = fbm(vec2(p.x*4.2 + uSeed*3., p.y*2.6 - t*3.4));
    float f = body*(.45 + .95*tong) - y*1.05 + .32 - (1.-uLevel)*.7;
    f = clamp(f*2.1, 0., 1.) * smoothstep(0., .07, vUv.y);
    vec3 c = mix(vec3(.55,.06,.0), vec3(1.,.3,.03), smoothstep(.0,.35,f)); c = mix(c, vec3(1.,.62,.2), smoothstep(.3,.7,f)); c = mix(c, vec3(1.,.9,.7), smoothstep(.7,1.,f));
    gl_FragColor = vec4(c * f * f * uEmit * 2.6, 0.); }`;

// the coal heap under the fire: a low lumpy mound of charcoal, grey ash skin on the cooler lumps, orange glowing
// cracks between them (hotter toward the middle), all in its own shader so it is real relief, not a painted disc
function coalMound(c: THREE.Vector3, glowU: { value: number }) {
  const R = 0.26, geo = new THREE.RingGeometry(0.002, R, 64, 16).rotateX(-Math.PI / 2); const P = geo.attributes.position as THREE.BufferAttribute; const N = vnoise(21);
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), z = P.getZ(i), r = Math.hypot(x, z) / R;
    P.setY(i, 0.034 * Math.pow(Math.min(1, (1 - r) * 2.5), 0.8) + 0.06 * Math.pow(Math.max(0, 1 - r), 1.2) * (0.6 + 0.8 * N(x * 9 + 3, z * 9)) + 0.018 * (N(x * 40, z * 40, 2) - 0.5) * (1 - r)); }
  geo.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95, emissive: 0xffffff, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  m.onBeforeCompile = (sh) => { sh.uniforms.uGlow = glowU;
    sh.vertexShader = 'varying vec3 vC;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vC = position;');
    sh.fragmentShader = `uniform float uGlow; varying vec3 vC;
      vec2 hh(vec2 p){ p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3))); return fract(sin(p) * 43758.5453); }
      vec3 cell(vec2 p){ vec2 i = floor(p), f = fract(p); float d1 = 9., d2 = 9.; float id = 0.;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++){ vec2 g = vec2(x, y), o = hh(i + g); float d = length(g + o - f); if (d < d1){ d2 = d1; d1 = d; id = hh(i + g + 7.).x; } else if (d < d2) d2 = d; }
        return vec3(d1, d2 - d1, id); }
      ` + sh.fragmentShader
      .replace('#include <color_fragment>', `#include <color_fragment>
        float rr = length(vC.xz) / ${R.toFixed(3)}; vec2 wp = vC.xz * 34. + vec2(sin(vC.z * 95. + sin(vC.x * 60.)), cos(vC.x * 85. + sin(vC.z * 70.))) * .45; vec3 cl = cell(wp); vec3 cs = cell(vC.xz * 140. + 3.);
        float ashy = 0.;   // grey ash skin on cooler lumps
        diffuseColor.rgb = mix(vec3(.035, .032, .03) * (.7 + .6 * cs.z), vec3(.24, .235, .225) * (.8 + .4 * cs.z), ashy * smoothstep(.0, .25, cl.y));
        diffuseColor.rgb = vec3(.03, .028, .026) * (.6 + 1.2 * cl.z * cs.z) * (1. - .5 * smoothstep(.0, .06, cl.y) * 0.);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.2, .195, .185) * (.8 + .4 * cs.z), smoothstep(.8, 1.05, rr + (cs.z - .5) * .25));   /* coals thin out into the ash */`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        float crack = 1. - smoothstep(.0, .28, cl.y); float fine = 1. - smoothstep(.0, .18, cs.y);
        float hot = pow(clamp(1. - rr * 1.15, 0., 1.), 1.3) * (.55 + .45 * cl.z);
        totalEmissiveRadiance = vec3(1., .26, .03) * uGlow * hot * (crack * crack * 2.2 + fine * .6 + .1) * (1. - ashy);`); };
  const mesh = new THREE.Mesh(geo, m); mesh.position.copy(c); mesh.receiveShadow = true; return mesh;
}

export class Campfire {
  group = new THREE.Group(); private body = new THREE.Group(); level = 1; private target = 1; private t = 0;
  private light = new THREE.PointLight(0xff8840, 0, 16, 2);   // hung ~1.6 m up (the flame is a tall source): keeps the ash under it from blowing out while the grass 3-4 m out still gets a warm pool
  private glowU = { value: 1 }; private logMats: THREE.MeshStandardMaterial[] = []; private bedMat!: THREE.MeshStandardMaterial;
  private flames: Flipbook[] = []; private standIn: THREE.Mesh; private standU = { uT: { value: 0 }, uEmit: { value: 1 }, uLevel: { value: 1 } }; private standIns: THREE.Mesh[] = [];
  private sparks: THREE.Points; private sp: { p: THREE.Vector3; v: THREE.Vector3; life: number; age: number }[] = [];
  vol!: FireVolume; private emit = 1; private occ = { value: 0 }; private smokeU = { uT: { value: 0 }, uA: { value: 0 }, uCol: { value: new THREE.Color() } };
  /** ground point inside the pit (on the ash) and the inner radius of the stone ring */
  constructor(public base: THREE.Vector3, public inner: number, groundY = base.y, groundAt?: (x: number, z: number) => number) {
    this.group.position.copy(base); this.group.add(this.body); const g = this.body;   // the light stays in the scene when cold (no shader recompile when it lights)
    // ash + coal bed: lumpy, sunk in the middle and banked up against the stones' inner faces (a hollow, not a plate)
    const lumpN = vnoise(11);
    const bt = bedTextures(); const bedR = inner * 1.12; const bed = new THREE.RingGeometry(0.002, bedR, 64, 22); bed.rotateX(-Math.PI / 2);   // runs in under the stones: no gap
    { const p = bed.attributes.position as THREE.BufferAttribute; for (let i = 0; i < p.count; i++) { const r = Math.hypot(p.getX(i), p.getZ(i)) / bedR; const L = lumpN(p.getX(i) * 9, p.getZ(i) * 9, 3); const heap = 0.085 * Math.exp(-Math.pow(Math.hypot(p.getX(i), p.getZ(i)) / (inner * 0.38), 2)); p.setY(i, heap + 0.07 * Math.pow(Math.max(0, (r - 0.55) / 0.45), 1.6) + 0.03 * (L - 0.5) * Math.min(1, r * 2.5)); } bed.computeVertexNormals(); }
    this.bedMat = new THREE.MeshStandardMaterial({ map: bt.map, roughness: 1, transparent: true, alphaTest: 0.02, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, emissive: 0xffffff, emissiveMap: bt.glow });
    this.glowing(this.bedMat, new THREE.Color(1.0, 0.28, 0.04), 0.6);
    const bedM = new THREE.Mesh(bed, this.bedMat); bedM.receiveShadow = true; g.add(bedM);
    { const R = inner * 2.2, geo = new THREE.RingGeometry(inner * 0.9, R, 64, 10).rotateX(-Math.PI / 2); const P = geo.attributes.position as THREE.BufferAttribute;
      // draped on the real ground (the meadow is not flat: a flat disc hung in the air on the low side)
      for (let i = 0; i < P.count; i++) P.setY(i, (groundAt ? groundAt(base.x + P.getX(i), base.z + P.getZ(i)) : groundY) - base.y + 0.012);
      geo.computeVertexNormals();
      const sc = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: scorchTexture(), transparent: true, depthWrite: false, roughness: 1, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
      sc.receiveShadow = true; sc.renderOrder = -1; this.group.add(sc); }   // stays when the fire is out
    // four logs leaning in to a point a little off-centre, ends buried in the coals
    const ct = charTextures();
    // loose charcoal and coals: small broken lumps on the bed, the ones near the middle glowing
    { const N = 170, geo = new THREE.DodecahedronGeometry(1, 0); const mat = new THREE.MeshStandardMaterial({ color: 0x2b2826, roughness: 0.9, emissive: 0xffffff });
      mat.onBeforeCompile = (sh) => { sh.uniforms.uGlow = this.glowU; sh.vertexShader = 'attribute float heat; varying float vHeat; varying vec3 vP;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vHeat = heat; vP = position * 3.7 + vec3(heat * 31.);');
        sh.fragmentShader = 'uniform float uGlow; varying float vHeat; varying vec3 vP;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n float cr = sin(vP.x * 2.1 + sin(vP.y * 3.3)) * sin(vP.y * 2.7 + sin(vP.z * 2.9)) * sin(vP.z * 2.3 + sin(vP.x * 3.1)); float ck = pow(max(0., 1. - abs(cr) * 4.), 2.);\n totalEmissiveRadiance = vec3(.9, .2, .03) * 1.4 * vHeat * vHeat * uGlow * (0.08 + 0.92 * ck);'); };   /* dark charcoal with glowing cracks, not orange pebbles */
      const im = new THREE.InstancedMesh(geo, mat, N); const heat = new Float32Array(N); const M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
      for (let i = 0; i < N; i++) { const wide = i >= 90, a = rnd() * 6.283, r = wide ? (0.25 + 0.65 * Math.sqrt(rnd())) * inner : Math.pow(rnd(), 1.2) * inner * 0.42, s = wide ? 0.004 + rnd() * rnd() * 0.012 : 0.01 + rnd() * rnd() * 0.026;   /* the rest lie scattered over the ash, cold */
        q.setFromEuler(e.set(rnd() * 6, rnd() * 6, rnd() * 6)); M.compose(new THREE.Vector3(Math.cos(a) * r, 0.004 + s * (0.5 + rnd() * 0.6) * (1 - r / inner), Math.sin(a) * r), q, new THREE.Vector3(s * (1.1 + rnd() * 1.2), s * (0.35 + rnd() * 0.3), s * (0.8 + rnd())));
        im.setMatrixAt(i, M); heat[i] = !wide && r < inner * 0.35 && rnd() < 0.6 ? 0.4 + rnd() * 0.6 : 0; }
      geo.setAttribute('heat', new THREE.InstancedBufferAttribute(heat, 1)); im.castShadow = true; im.receiveShadow = true; g.add(im); }
    // a "star" fire: six logs laid radially, burnt ends pushed together under the flame (that part is in the filmed
    // flame's own wood), cooler outer ends lying out on the ash toward the stones, each a different girth and bend
    const n = 8; const ends: THREE.Vector3[] = []; const caps: { a: THREE.Vector3; b: THREE.Vector3; r: number }[] = [];
    for (let i = 0; i < n; i++) {
      const a = (i / n) * 6.283 + (rnd() - 0.5) * 1.3, r0 = 0.018 + rnd() * 0.05;
      const O = new THREE.Vector3(Math.cos(a) * inner * (0.45 + rnd() * 0.37), 0.035 + r0 * 0.8, Math.sin(a) * inner * (0.62 + rnd() * 0.2));   // outer end on the ash
      const fallen = i >= 5, ia = a + (fallen ? 2.6 + rnd() * 1.0 : 2.2 + rnd() * 2), ir = fallen ? 0.12 + rnd() * 0.15 : 0.02 + rnd() * 0.07;
      /* a part-collapsed teepee: five leaning in to a rough apex, the rest fallen flat across the coals */
      const I = new THREE.Vector3(Math.cos(ia) * ir, fallen ? 0.04 + r0 : 0.16 + rnd() * 0.16, Math.sin(ia) * ir);   // ends cross and overlap, not one hub                           // burnt end under the flame
      ends.push(I.clone()); caps.push({ a: O.clone(), b: I.clone(), r: r0 * 1.3 }); const len = O.distanceTo(I), geo = logGeometry(len, r0, r0 * 0.75), dir = I.clone().sub(O).normalize();
      const m = new THREE.MeshStandardMaterial({ map: ct.map.clone(), normalMap: ct.normal, normalScale: new THREE.Vector2(0.7, 0.7), roughness: 0.72, metalness: 0, emissive: 0xffffff, emissiveMap: ct.glow });
      m.map!.offset.set(rnd(), 0); m.map!.needsUpdate = true; this.glowing(m, new THREE.Color(1.0, 0.3, 0.05), 0.35); m.color.setRGB(1, 0.92, 0.82);   /* warm the bark (the grade pulls it magenta) */ this.logMats.push(m);
      const log = new THREE.Mesh(geo, m); log.castShadow = true; log.receiveShadow = true;
      log.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), dir); log.rotateX(rnd() * 6.28);
      log.position.copy(O).addScaledVector(dir, len / 2); g.add(log);
    }
    // the burning heart: a mound of coals under the crossing, the flame volume rooted in it and in the log ends
    const c = ends.reduce((m, e) => m.add(e), new THREE.Vector3()).multiplyScalar(1 / ends.length); c.y = 0;
    /* coalMound(c, this.glowU) read as a plate: the coals are the charcoal chunks between the logs instead */
    const near = ends.map((e) => e.clone()).sort((x, y) => x.distanceTo(c) - y.distanceTo(c));
    const roots = [new THREE.Vector4(c.x, 0.03, c.z, 0.95), ...near.slice(0, 3).map((e, k) => new THREE.Vector4(e.x * 0.35 + c.x * 0.65, 0.04, e.z * 0.35 + c.z * 0.65, [0.85, 0.75, 0.65][k]))];
    this.vol = new FireVolume(roots, caps, new THREE.Vector3(c.x, c.z, 0.0001), 0.82); g.add(this.vol.group);
    // (old) stand-in card flame, only without the volume
    for (let k = 0; k < (VOLUME ? 0 : 3); k++) {
      const sm = new THREE.ShaderMaterial({ uniforms: { ...this.standU, uSeed: { value: k * 1.7 } }, vertexShader: FLAME_VS, fragmentShader: FLAME_FS, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, premultipliedAlpha: true, fog: false });
      const sg = new THREE.PlaneGeometry(inner * (1.5 - k * 0.25), inner * (2.1 - k * 0.3)); sg.translate((k - 1) * inner * 0.18, inner * (1.05 - k * 0.15), 0);
      const m = new THREE.Mesh(sg, sm); m.position.y = 0.03; m.renderOrder = 2; this.facing(m); g.add(m); this.standIns.push(m);
    }
    this.standIn = this.standIns[0];
    // (old) smoke card, only without the volume
    if (!VOLUME) { const sm = new THREE.ShaderMaterial({ uniforms: this.smokeU, transparent: true, depthWrite: false, fog: false, vertexShader: FLAME_VS,
        fragmentShader: `uniform float uT, uA; uniform vec3 uCol; varying vec2 vUv;
          float h(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
          float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x), mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x), f.y); }
          float fbm(vec2 p){ float s=0., a=.5; for(int i=0;i<5;i++){ s+=a*n(p); p=p*2.03+vec2(1.7,9.2); a*=.5; } return s; }
          void main(){ float y = vUv.y; float lean = .12*y*y + (fbm(vec2(y*1.6 - uT*.3, 3.))-.5)*.5*y + sin(uT*.4 + y*3.)*.04*y;
            float x = (vUv.x - .5 - lean) / (.03 + .32*y);
            float d = fbm(vec2(x*1.3 + 7., y*3.2 - uT*.55)) * fbm(vec2(x*2.7 - 3., y*6.5 - uT*1.1)) * 1.9; float col = exp(-x*x*2.5) * smoothstep(.0,.12,y) * (1.-smoothstep(.2,.85,y));
            float a = clamp(col * (d*2.2-.75), 0., 1.) * uA; gl_FragColor = vec4(uCol * (.85 + .3*d), a); }` });
      const g2 = new THREE.PlaneGeometry(2.4, 3.0); g2.translate(0, 1.6, 0); const m = new THREE.Mesh(g2, sm); m.renderOrder = 3; this.facing(m); g.add(m); }
    // sparks
    const N = 40; const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); pg.setAttribute('heat', new THREE.BufferAttribute(new Float32Array(N), 1));
    for (let i = 0; i < N; i++) this.sp.push({ p: new THREE.Vector3(), v: new THREE.Vector3(), life: 0, age: 9 });
    const pm = new THREE.ShaderMaterial({ uniforms: { uEmit: { value: 1 }, uPx: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, premultipliedAlpha: true, fog: false,
      vertexShader: `attribute float heat; varying float vH; uniform float uPx; void main(){ vH = heat; vec4 mv = modelViewMatrix * vec4(position,1.); gl_Position = projectionMatrix * mv; gl_PointSize = max(1.0, uPx * 0.012 / -mv.z); }`,
      fragmentShader: `varying float vH; uniform float uEmit; void main(){ vec2 d = gl_PointCoord - .5; float a = smoothstep(.5, .1, length(d)); if (vH <= 0.) discard; gl_FragColor = vec4(vec3(1., .55, .18) * vH * a * uEmit * 2.5, 0.); }` });
    this.sparks = new THREE.Points(pg, pm); this.sparks.frustumCulled = false; g.add(this.sparks);
    this.light.position.set(0, 0.7, 0); this.group.add(this.light);
  }
  private facing(o: THREE.Object3D) { o.onBeforeRender = (_r, _s, cam) => { const p = new THREE.Vector3().setFromMatrixPosition(o.matrixWorld); o.rotation.set(0, Math.atan2(cam.position.x - p.x, cam.position.z - p.z), 0); o.updateMatrixWorld(); }; }
  // emissive x shared flicker x display-relative exposure
  private glowing(m: THREE.MeshStandardMaterial, c: THREE.Color, k: number) {
    m.emissive.copy(c).multiplyScalar(k); const u = this.glowU;
    m.onBeforeCompile = (sh) => { sh.uniforms.uGlow = u; sh.fragmentShader = 'uniform float uGlow;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance *= uGlow * (totalEmissiveRadiance.r > 0. ? 1. : 1.);'); };
  }
  /** swap the logs onto the baked bark-to-char textures (tools/game/log_texture.py; streamed after the scene is up) */
  private async loadLogTex(base: string) {
    const L = new THREE.TextureLoader(); const [c, n, gl] = await Promise.all(['col', 'nrm', 'glow'].map((k) => L.loadAsync(base + `campfire_log_${k}.webp`)));
    c.colorSpace = THREE.SRGBColorSpace; n.colorSpace = gl.colorSpace = THREE.NoColorSpace;
    for (const t of [c, n, gl]) { t.wrapS = THREE.RepeatWrapping; t.anisotropy = 4; t.flipY = false; }   // row 0 = the cool outer end (v = 0)
    for (const m of this.logMats) { m.map = c; m.normalMap = n; m.normalScale.set(1, 1); m.emissiveMap = gl; m.roughness = 0.85; m.needsUpdate = true; }
  }
  /** pick up the filmed flame (two cards from one atlas, offset in time and mirrored so no loop or tongue repeats side by side) */
  async loadFilm(base = 'fx/') {
    this.loadLogTex(base).catch((e) => console.warn('campfire: log textures', (e as Error).message));
    try {
      if (VOLUME) return true;
      const a = await Flipbook.load(base, 'campfire', new THREE.Color(1, 1, 1)), b = await Flipbook.load(base, 'campfire', new THREE.Color(1, 1, 1));
      b.t = a.meta.frames / a.meta.fps * 0.5; b.mesh.scale.set(-0.72, 0.68, 1); a.mesh.scale.set(0.88, 0.85, 1); b.mesh.position.set(0.05, 0.06, -0.04); a.mesh.position.set(0, 0.07, 0);
      for (const f of [a, b]) { f.mesh.userData.s0 = f.mesh.scale.clone();
        // by day an additive flame washes out to a milky blob over bright grass: let the flame partly cover what is behind
        // it (alpha from its own brightness, uOcc 0 at night .. ~0.7 at noon), so the tongues keep their contrast
        const m = f.mesh.material as THREE.ShaderMaterial; m.uniforms.uOcc = this.occ; m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor;
        m.fragmentShader = 'uniform float uOcc;\n' + m.fragmentShader.replace('gl_FragColor = c * uOpacity;', 'float lum = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c.rgb, clamp(lum * 3.0, 0., 1.) * uOcc) * uOpacity;'); m.needsUpdate = true; }
      for (const f of [a, b]) { this.body.add(f.mesh); this.flames.push(f); }
      for (const m of this.standIns) m.visible = false; return true;
    } catch (e) { console.warn('campfire: no film atlas, shader flame stays', (e as Error).message); return false; }
  }
  /** 0 = cold, 1 = full; `grow` seconds to get there */
  set(level: number, grow = 0) { this.target = level; if (grow <= 0) this.level = level; this.growRate = grow > 0 ? 1 / grow : 1e9; }
  private growRate = 1e9;
  /** ev = the frame's exposure EV (look.exposureEv); nightEv sets where the fire reads at full strength */
  skyEv = 0; dark = 1;
  update(dt: number, ev: number, camera: THREE.Camera, px = 1000, skyEv = 10) {
    this.skyEv = skyEv;
    this.t += dt; const lv = this.level += Math.sign(this.target - this.level) * Math.min(Math.abs(this.target - this.level), dt * this.growRate);
    this.body.visible = lv > 0.002;
    if (!this.body.visible) { this.light.intensity = 0; return; }
    // display-relative with partial adaptation: at noon (ev ~ -1) the fire sits ~2.5x dimmer on screen than at dusk (ev ~ 4)
    const rel = Math.pow(2, -ev) * Math.pow(2, 0.2 * (Math.min(ev, 6) - 4)); this.emit = rel;
    const t = this.t, fl = 0.82 + 0.1 * Math.sin(t * 11.3) * Math.sin(t * 4.7 + 1) + 0.08 * Math.sin(t * 23.1 + Math.sin(t * 3.1) * 2);
    this.glowU.value = rel * fl * Math.min(1, lv * 1.6);
    // the flame grows up from the coals as the fire takes (height first lags width: a new fire is low and wide)
    const grow = Math.min(1, lv * 1.1);
    for (const f of this.flames) { f.update(dt); (f.mesh.material as THREE.ShaderMaterial).uniforms.uLight.value.setScalar(1.35 * rel * Math.min(1, lv * 1.3) * (0.5 + 0.5 * this.dark)); /* paler, thinner by day */ const s0 = f.mesh.userData.s0 as THREE.Vector3;
      f.mesh.scale.set(s0.x * (0.5 + 0.5 * grow), s0.y * Math.max(0.04, grow * grow), 1); f.mesh.visible = lv > 0.03; }
    this.standU.uT.value = t; this.standU.uEmit.value = rel; this.standU.uLevel.value = lv;
    // light: the flame centre wanders a few cm with the flicker (moving shadows are most of what sells a fire)
    // fire light only matters once the sky dims: off at noon (no orange cast on the stones by day), full by night
    this.dark = Math.pow(Math.min(1, Math.max(0, (skyEv + 0.6) / 2.0)), 0.7); this.occ.value = 0.45;
    this.smokeU.uT.value = t; this.smokeU.uA.value = (0.12 + 0.28 * (1 - this.dark)) * Math.min(1, lv * 1.5); this.smokeU.uCol.value.setScalar(0.5 * Math.pow(2, -ev) * (0.25 + 0.75 * (1 - this.dark)));
    this.light.intensity = 7 * rel * (0.01 + 0.99 * this.dark) * fl * lv;   // one light only: every lit material in view pays per light on a phone
    this.vol.update(dt, t, lv, 1.35 * rel * Math.min(1, lv * 1.3) * (0.42 + 0.58 * this.dark), this.occ.value, this.dark, ev, camera);
    this.light.position.set(Math.sin(t * 3.3) * 0.04, 0.7 + Math.sin(t * 5.1) * 0.05, Math.cos(t * 2.7) * 0.04);
    // sparks: a few at a time, lofted by the plume, cooling as they climb
    const pos = this.sparks.geometry.attributes.position as THREE.BufferAttribute, heat = this.sparks.geometry.attributes.heat as THREE.BufferAttribute;
    this.sp.forEach((s, i) => {
      s.age += dt; if (s.age > s.life) { if (rnd() < dt * 3.5 * lv) { s.age = 0; s.life = 0.6 + rnd() * 1.6; s.p.set((rnd() - 0.5) * 0.3, 0.15 + rnd() * 0.25, (rnd() - 0.5) * 0.3); s.v.set((rnd() - 0.5) * 0.4, 1.2 + rnd() * 1.6, (rnd() - 0.5) * 0.4); } else { heat.setX(i, 0); return; } }
      s.v.x += (Math.sin(t * 7 + i) * 0.9) * dt; s.v.z += Math.cos(t * 6 + i * 1.7) * 0.9 * dt; s.v.y -= s.v.y * 0.6 * dt; s.p.addScaledVector(s.v, dt);
      pos.setXYZ(i, s.p.x, s.p.y, s.p.z); const u = s.age / s.life; heat.setX(i, (1 - u) * (1 - u) * (0.6 + 0.4 * Math.sin(t * 40 + i)));
    });
    pos.needsUpdate = heat.needsUpdate = true; const pu = (this.sparks.material as THREE.ShaderMaterial).uniforms; pu.uEmit.value = rel * this.dark; pu.uPx.value = px;   // sparks only read once the light falls
    void camera;
  }

  /** set the fire into the frozen pit: the ash level is found by a ray down the pit's centre */
  static inPit(pit: Model, groundY?: number, groundMid?: number, groundAt?: (x: number, z: number) => number) {
    const c = new THREE.Box3().setFromObject(pit.root).getCenter(new THREE.Vector3()); const size = new THREE.Box3().setFromObject(pit.root).getSize(new THREE.Vector3());
    const ray = new THREE.Raycaster(new THREE.Vector3(c.x, c.y + 2, c.z), new THREE.Vector3(0, -1, 0)); const hit = ray.intersectObject(pit.root, true)[0];
    const y = Math.max(hit ? hit.point.y : c.y, (groundMid ?? -1e9) + 0.03);   // +3 cm: the terrain mesh between its vertices sits above heightAt samples   // the ash sits on whichever is higher: the scan's floor or the terrain inside the ring
    return new Campfire(new THREE.Vector3(c.x, y, c.z), Math.min(size.x, size.z) * 0.3, groundY ?? y, groundAt);
  }
}
