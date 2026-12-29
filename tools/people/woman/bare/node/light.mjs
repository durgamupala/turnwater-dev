// light.mjs: the same body with far fewer triangles for phones (build.mjs with LIGHT=1). Every point that stays is one of the old ones, so weights, bend shapes and face shapes stay true;
// what a triangle does in the bends counts as much as its place, so folds keep their triangles and flat cloth gives them up. Must run before the points are packed.
import { compactPrimitive } from '@gltf-transform/functions'; import { MeshoptSimplifier } from 'meshoptimizer';
const WANT = { top_edge: 700, top: 5200, 'shorts_': 60, shorts: 3400, skin: 4000, socks: 400, lace: 36, tongue: 260, head: 11500, eyes: 700, teeth: 2400, lash: 1240, tie: 160, hair_cap: 6000, hair: 2600, hands: 5500, boot_l: 1100, boot_r: 1100, shoe_l: 900, shoe_r: 900, sole_l: 340, sole_r: 340, knit_toprib: 700, knit_top: 6500, trousers_sweat: 6000, trousers_rib: 700, seam: 220, mid: 60, hem: 260 };
export async function lighten(d, share = 1) { await MeshoptSimplifier.ready; let was = 0, now = 0;
for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
  const name = m.getName().replace('woman_', ''), key = Object.keys(WANT).find((k) => name === k) ?? Object.keys(WANT).find((k) => name.includes(k)), P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), U = p.getAttribute('TEXCOORD_0'), n = P.getCount(), I = new Uint32Array(p.getIndices().getArray()), want = Math.min(I.length, Math.round((WANT[key] ?? I.length / 3) * +share) * 3); was += I.length / 3;
  if (want >= I.length) { now += I.length / 3; continue; }
  const pos = new Float32Array(n * 3), e = []; for (let i = 0; i < n; i++) pos.set(P.getElement(i, e), i * 3);
  const T = p.listTargets().map((t) => t.getAttribute('POSITION')).filter(Boolean).map((a) => { const v = new Float32Array(n * 3); let s = 0; for (let i = 0; i < n; i++) { a.getElement(i, e); v.set(e, i * 3); s += e[0] ** 2 + e[1] ** 2 + e[2] ** 2; } return [s, v]; }).sort((a, b) => b[0] - a[0]);
  // up to eight movements: the strongest, but spread over the list so that not all of them are of one joint
  const pick = []; for (const t of T) { if (pick.length === 8) break; if (pick.every((q) => { let ab = 0; for (let i = 0; i < n * 3; i++) ab += q[1][i] * t[1][i]; return ab / Math.sqrt(q[0] * t[0] + 1e-30) < 0.85; })) pick.push(t); }
  const S = 5 + pick.length * 3, A = new Float32Array(n * S), size = Math.hypot(...P.getMax([]).map((x, i) => x - P.getMin([])[i])), w = [0.25, 0.25, 0.25, 0.3, 0.3, ...pick.flatMap(() => [0.8, 0.8, 0.8].map((x) => x / size))]; // places count in the size of the part
  for (let i = 0; i < n; i++) { if (N) A.set(N.getElement(i, e).slice(0, 3), i * S); if (U) A.set(U.getElement(i, e).slice(0, 2), i * S + 3); pick.forEach(([, v], k) => A.set(v.subarray(i * 3, i * 3 + 3), i * S + 5 + k * 3)); }
  // the edges of the lids and the lips meet other parts: there every point stays
  let lock = null; if (name === 'head') { const nm = m.getExtras().targetNames ?? [], a = p.listTargets().map((t) => t.getAttribute('POSITION')); lock = new Uint8Array(n); nm.forEach((k, q) => { if (!/^blink/.test(k) || !a[q]) return; for (let i = 0; i < n; i++) { a[q].getElement(i, e); if (Math.hypot(...e) > 0.0009) lock[i] = 1; } }); console.log('points of the lids kept', lock.reduce((s, x) => s + x, 0)); }
  const [J, err] = MeshoptSimplifier.simplifyWithAttributes(I, pos, 3, A, S, w.map((x) => x * (name.startsWith('hair') ? 0.3 : 0.12)), lock, want, 1, name === 'hair_cap' || name === 'hair' ? ['Prune'] : ['LockBorder']);
  p.setIndices(d.createAccessor().setType('SCALAR').setArray(J).setBuffer(d.getRoot().listBuffers()[0])); compactPrimitive(p); now += J.length / 3; console.log(name, I.length / 3, '->', J.length / 3, 'off', (err * size * 1000).toFixed(1), 'points', p.getAttribute('POSITION').getCount());
}
console.log('triangles', was, '->', now); }
