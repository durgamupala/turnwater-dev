import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
// Re-texturing harness: render a model in a grid of known views, let an image model redraw that one picture, project it back.
// window.retex.views(id) -> {beauty, shade, base} PNGs (2 x 2 grid); window.retex.bake(gridPng) -> new albedo PNG in the model's own UVs.
const S = 512, G = 2; const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.outputColorSpace = THREE.SRGBColorSpace;
let root: THREE.Group, meshes: THREE.Mesh[] = [], cams: THREE.OrthographicCamera[] = [], R = 1; const scene = new THREE.Scene();
const all = () => cams.map((c, i) => ({ c, x: (i % G), y: G - 1 - Math.floor(i / G) }));
let envT: THREE.Texture | null = null;
// a plain overcast dome, so metals have something to mirror (without it they render black and the image model repaints them)
function env() { if (!envT) { const e = new THREE.Scene(); e.add(new THREE.Mesh(new THREE.SphereGeometry(5, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader: 'varying float h; void main(){ h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'varying float h; void main(){ gl_FragColor = vec4(mix(vec3(0.35, 0.33, 0.30), vec3(1.6), smoothstep(-0.15, 0.5, h)), 1.0); }' }))); envT = new THREE.PMREMGenerator(r).fromScene(e).texture; } return envT; }
async function views(id: string, yaws = [35, 125, 215, 305], elevs = [14, 14, 14, 14], bg = 0xb8b8b8) {
  const man = await (await fetch('/freeze/manifest.json')).json(); const g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/freeze/' + man.items[id].file);
  scene.clear(); root = g.scene; scene.add(root); meshes = [];
  root.traverse((o) => { if (/_LOD[12]$/.test(o.name)) o.visible = false; const m = o as THREE.Mesh; if (m.isMesh) { let v = true; for (let p: THREE.Object3D | null = m; p; p = p.parent) if (!p.visible) v = false; if (v) meshes.push(m); } });
  root.updateMatrixWorld(true); const b = new THREE.Box3(); meshes.forEach((m) => b.expandByObject(m, true)); const c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3()); R = s.length() / 2;
  cams = yaws.map((y, i) => { const a = y * Math.PI / 180, e = elevs[i] * Math.PI / 180, d = new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)); const k = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, R * 6); k.position.copy(c).addScaledVector(d, R * 3); k.lookAt(c); k.updateMatrixWorld(true);
    let hx = 0, hy = 0; const v = new THREE.Vector3(); for (let j = 0; j < 8; j++) { v.set(j & 1 ? b.max.x : b.min.x, j & 2 ? b.max.y : b.min.y, j & 4 ? b.max.z : b.min.z).applyMatrix4(k.matrixWorldInverse); hx = Math.max(hx, Math.abs(v.x)); hy = Math.max(hy, Math.abs(v.y)); }
    const h = Math.max(hx, hy) * 1.04; k.left = -h; k.right = h; k.top = h; k.bottom = -h; k.updateProjectionMatrix(); return k; });
  // overcast light: a sky dome only, brighter from above
  scene.background = new THREE.Color(bg); scene.environment = env(); scene.environmentIntensity = 0.55; const hemi = new THREE.HemisphereLight(0xffffff, 0x6a6258, 1.2); scene.add(hemi); const dl = new THREE.DirectionalLight(0xffffff, 1.0); dl.position.set(0.3, 1, 0.2); scene.add(dl);
  const shot = () => { r.setSize(S * G, S * G); r.setScissorTest(true); for (const { c: k, x, y } of all()) { r.setViewport(x * S, y * S, S, S); r.setScissor(x * S, y * S, S, S); r.render(scene, k); } r.setScissorTest(false); return r.domElement.toDataURL('image/png'); };
  const beauty = shot(); const keep = meshes.map((m) => m.material);
  meshes.forEach((m) => { const o = m.material as THREE.MeshStandardMaterial; if (o.alphaTest > 0) m.visible = false; m.material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, alphaMap: null, map: null, normalMap: o.normalMap, normalScale: o.normalScale }); }); const shade = shot();
  meshes.forEach((m, i) => { const o = keep[i] as THREE.MeshStandardMaterial; m.material = new THREE.MeshBasicMaterial({ map: o.map, color: o.color, vertexColors: o.vertexColors, alphaTest: o.alphaTest, side: o.side }); }); meshes.forEach((m) => { m.visible = true; }); const base = shot();
  meshes.forEach((m, i) => { m.material = keep[i]; }); (window as any).__keep = keep; return { beauty, shade, base, size: s.toArray() };
}
// gen: the redrawn grid with the light already divided out (an albedo grid), same layout
async function bake(gen: string, N = 2048, pow = 3) {
  const keep = (window as any).__keep as THREE.MeshStandardMaterial[], out: Record<string, any> = {};
  for (const mt of new Set(keep)) if (mt.map && !mt.transparent && !(mt.alphaTest > 0) && !/eye|lid|locks|glass|leaf|leaves/i.test(mt.name) && ownUv(meshes.filter((_, i) => keep[i] === mt))) out[mt.name] = await bakeOne(gen, N, pow, mt, meshes.filter((_, i) => keep[i] === mt));
  return out;
}
// a tiling texture (UVs outside 0..1) has no texel of its own per surface point: it needs a new unwrap before it can be painted
function ownUv(ms: THREE.Mesh[]) { for (const m of ms) { const u = m.geometry.getAttribute('uv'); if (!u) return false; for (let i = 0; i < u.count; i += 7) if (Math.min(u.getX(i), u.getY(i)) < -0.02 || Math.max(u.getX(i), u.getY(i)) > 1.02) return false; } return true; }
async function bakeOne(gen: string, N: number, pow: number, target: THREE.MeshStandardMaterial, own: THREE.Mesh[]) {
  const t = await new THREE.TextureLoader().loadAsync(gen); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter;
  const acc = new THREE.WebGLRenderTarget(N, N, { type: THREE.FloatType, depthBuffer: false });
  const vis = meshes.map((m) => m.visible); meshes.forEach((m) => { m.visible = own.includes(m); });
  r.setRenderTarget(acc); r.setClearColor(0, 0); r.clear(); r.autoClear = false;
  for (const [i, { c, x, y }] of all().entries()) {
    const d = new THREE.WebGLRenderTarget(1024, 1024, { depthTexture: new THREE.DepthTexture(1024, 1024, THREE.FloatType) }); r.autoClear = true; r.setRenderTarget(d); r.render(scene, c); r.autoClear = false;
    const vp = new THREE.Matrix4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse), dir = new THREE.Vector3(); c.getWorldDirection(dir).negate();
    const mt = new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor,
      uniforms: { t: { value: t }, d: { value: d.depthTexture }, vp: { value: vp }, dir: { value: dir }, o: { value: new THREE.Vector2(x, y) }, off: { value: new THREE.Vector2() } },
      vertexShader: `#include <common>
#include <skinning_pars_vertex>
uniform mat4 vp; uniform vec2 off; varying vec4 q; varying vec3 n; void main(){ vec3 objectNormal = normal; vec3 transformed = position;
#include <skinbase_vertex>
#include <skinnormal_vertex>
#include <skinning_vertex>
vec4 w = modelMatrix * vec4(transformed, 1.0); q = vp * w; n = normalize(mat3(modelMatrix) * objectNormal); gl_Position = vec4((uv.x + off.x) * 2.0 - 1.0, 1.0 - (uv.y + off.y) * 2.0, 0.0, 1.0); }`,
      fragmentShader: `uniform sampler2D t, d; uniform vec2 o; uniform vec3 dir; varying vec4 q; varying vec3 n; void main(){ vec3 p = q.xyz * 0.5 + 0.5; if (min(p.x, p.y) < 0.0 || max(p.x, p.y) > 1.0) discard;
        float z = 0.0; for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) z += step(p.z, texture2D(d, p.xy + vec2(a, b) / 1024.0).x + 0.004); float w = pow(max(dot(normalize(n), dir), 0.0), ${pow.toFixed(1)}) * smoothstep(6.5, 9.0, z); if (w < 0.004) discard;
        gl_FragColor = vec4(texture2D(t, (o + clamp(p.xy, 0.002, 0.998)) / ${G}.0).rgb * w, w); }` });
    r.setRenderTarget(acc); const was = meshes.map((m) => m.material); meshes.forEach((m) => { m.material = mt; m.frustumCulled = false; }); const bg = scene.background; scene.background = null; r.render(scene, c); scene.background = bg; meshes.forEach((m, j) => { m.material = was[j]; }); d.dispose(); void i;
  }
  const px = new Float32Array(N * N * 4); r.readRenderTargetPixels(acc, 0, 0, N, N, px); r.setRenderTarget(null); r.autoClear = true; meshes.forEach((m, i) => { m.visible = vis[i]; });
  // composite over the original albedo, unseen texels keep the original (scaled to the new mean colour where both exist)
  const im = target.map!.image as ImageBitmap; const cv = document.createElement('canvas'); cv.width = cv.height = N; const cx = cv.getContext('2d')!; cx.drawImage(im, 0, 0, N, N); const od = cx.getImageData(0, 0, N, N), O = od.data;
  const lin = (v: number) => Math.pow(v / 255, 2.2), enc = (v: number) => 255 * Math.pow(Math.max(0, Math.min(1, v)), 1 / 2.2); const a = [0, 0, 0], b = [0, 0, 0]; let seen = 0, used = 0;
  // acc row 0 = bottom of the target; the vertex shader puts v = 0 (the image's top row in glTF) at the target's top
  const at = (x: number, y: number) => ((N - 1 - y) * N + x) * 4;
  for (let i = 0; i < N * N; i++) { const j = at(i % N, (i / N) | 0), w = px[j + 3]; if (w > 0.05) { seen++; for (let k = 0; k < 3; k++) { a[k] += px[j + k] / w; b[k] += lin(O[i * 4 + k]); } } } const g = a.map((v, k) => v / Math.max(b[k], 1e-6));
  for (let i = 0; i < N * N; i++) { const j = at(i % N, (i / N) | 0), w = px[j + 3], m = Math.min(1, w / 0.25); for (let k = 0; k < 3; k++) O[i * 4 + k] = enc((w > 0 ? px[j + k] / w : 0) * m + lin(O[i * 4 + k]) * g[k] * (1 - m)); if (w > 0) used++; }
  cx.putImageData(od, 0, 0); return { png: cv.toDataURL('image/jpeg', 0.93), seen: seen / N / N, gain: g.map((x, k) => x / Math.max(target.color.toArray()[k], 1e-3)) };
}
(window as any).retex = { views, bake }; (window as any).__ready = 'retex';
