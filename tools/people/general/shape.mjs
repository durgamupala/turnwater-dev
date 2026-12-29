// The General's shape out of foot/hero30.glb: broken broad nose, bigger ears, jowls, a heavy body. node shape.mjs IN OUT (pictures from /tmp/g)
import fs from 'fs'; import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'; await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const d = await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }).read(process.argv[2]), R = d.getRoot();
const rest = JSON.parse(fs.readFileSync('/tmp/g/rest.json')); // metres per point, same order
const g = (a, s) => Math.exp(-(a * a) / (2 * s * s)), step = (a, l, h) => { const t = Math.min(1, Math.max(0, (a - l) / (h - l))); return t * t * (3 - 2 * t); };
function move(name, [x, y, z]) { let dx = 0, dy = 0, dz = 0;
  if (name === 'man_head') { const f = step(z, .085, .105);
    const nose = f * g(x, .016) * step(y, 1.665, 1.674) * (1 - step(y, 1.703, 1.715)); dx += nose * (x * .30 + .0042 * g(y - 1.694, .007) - .0028 * g(y - 1.677, .007)); dz += nose * (.0030 * g(y - 1.696, .0065) + .0012 * g(y - 1.676, .006)); dy -= nose * .0018 * g(y - 1.675, .008);
    const ear = step(Math.abs(x), .071, .080) * g(y - 1.685, .022) * step(z, -.05, -.02); dx += Math.sign(x) * ear * .0045; dy += ear * (y - 1.688) * .16;
    const jow = g(Math.abs(x) - .046, .015) * g(y - 1.622, .015) * step(z, .0, .05); dx += Math.sign(x) * jow * .0050; dy -= jow * .0040; dz += jow * .001;
    const chin = g(x, .03) * g(y - 1.588, .012) * step(z, .02, .06); dy -= chin * .0028;
    const bag = g(Math.abs(x) - .031, .010) * g(y - 1.700, .0035) * step(z, .06, .08); dz += bag * .0013;
    const neck = step(1.585 - y, 0, .02); dx += neck * x * .05; dz += neck * z * .05; }
  if (name === 'man_coat') { const belly = g(y - 1.10, .16) * step(z, -.02, .10) * g(x, .13); dz += belly * .034; const trunk = Math.abs(x) < .24 ? step(y, .4, .7) * (1 - step(y, 1.30, 1.42)) : 0; dx += trunk * x * .055 * (1 - step(Math.abs(x), .19, .24)); }
  return [dx, dy, dz]; }
const done = new Set();
for (const m of R.listMeshes()) for (const p of m.listPrimitives()) { const a = p.getAttribute('POSITION'), name = m.getName(); if (done.has(a) || !rest[name]) { console.log('left', name); continue; } done.add(a); const X = rest[name], n = a.getCount(), A = a.getArray(), raw = (i) => [A[i * 3], A[i * 3 + 1], A[i * 3 + 2]];
  /* each axis: raw = k * metres + b; found by least squares over all three, the figure may lie turned in its file */ const M = [], T = Array.from({ length: 4 }, () => [0, 0, 0, 0]), U = Array.from({ length: 4 }, () => [0, 0, 0]); for (let i = 0; i < n; i++) { const v = [X[i * 3], X[i * 3 + 1], X[i * 3 + 2], 1], r = raw(i); for (let j = 0; j < 4; j++) { for (let k = 0; k < 4; k++) T[j][k] += v[j] * v[k]; for (let k = 0; k < 3; k++) U[j][k] += v[j] * r[k]; } }
  for (let c = 0; c < 4; c++) { let pv = c; for (let r = c; r < 4; r++) if (Math.abs(T[r][c]) > Math.abs(T[pv][c])) pv = r; [T[c], T[pv]] = [T[pv], T[c]]; [U[c], U[pv]] = [U[pv], U[c]]; for (let r = 0; r < 4; r++) if (r !== c) { const f = T[r][c] / T[c][c]; for (let k = 0; k < 4; k++) T[r][k] -= f * T[c][k]; for (let k = 0; k < 3; k++) U[r][k] -= f * U[c][k]; } } for (let c = 0; c < 4; c++) M.push(U[c].map((v) => v / T[c][c]));
  let err = 0, far = 0; for (let i = 0; i < n; i++) { const v = [X[i * 3], X[i * 3 + 1], X[i * 3 + 2]], e = move(name, v), r = raw(i); for (let k = 0; k < 3; k++) { err = Math.max(err, Math.abs(M[0][k] * v[0] + M[1][k] * v[1] + M[2][k] * v[2] + M[3][k] - r[k])); A[i * 3 + k] = Math.max(-32767, Math.min(32767, Math.round(r[k] + M[0][k] * e[0] + M[1][k] * e[1] + M[2][k] * e[2]))); } far = Math.max(far, Math.hypot(...e)); }
  a.setArray(A); console.log(name, n, 'fit error in steps', err.toFixed(1), 'scale', M[1].map((v) => v.toFixed(0)).join(), 'moved up to mm', (far * 1000).toFixed(1)); }
for (const m of R.listMaterials()) { const k = m.getName().replace(/^man_/, ''); if (fs.existsSync(`/tmp/g/${k}.ktx2`)) m.getBaseColorTexture().setImage(fs.readFileSync(`/tmp/g/${k}.ktx2`)); else console.log('no picture', m.getName()); if (fs.existsSync(`/tmp/g/${k}_n.ktx2`)) m.getNormalTexture().setImage(fs.readFileSync(`/tmp/g/${k}_n.ktx2`)); }
for (const a of R.listAnimations()) { a.listChannels().forEach((c) => c.dispose()); a.listSamplers().forEach((c) => c.dispose()); a.dispose(); }
const { prune } = await import('@gltf-transform/functions'); await d.transform(prune({ keepLeaves: true, keepAttributes: true, keepExtras: true }));
await new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }).write(process.argv[3], d); console.log(fs.statSync(process.argv[3]).size);
