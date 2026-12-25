import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { seeded } from '../next/cine';

/* The pictures on the trade signs that hang over the shops: painted by hand on boards, for people who cannot all read. The boards and their
   irons are part of the baked street (sign() in town.py); this lays the paint on both faces. Drawn here, no two shops alike. */
/** where town.py hangs them: s, w */
const AT: [number, number][] = [[3.28, 6.16], [23.89, 6.0], [43.0, 6.16], [57.7, 6.22], [4.8, -5.84], [27.8, -6.0], [47.75, -5.95], [60.4, -6.0], [67.33, -5.84]], UP = 2.86;
type C = CanvasRenderingContext2D; const W = 192, H = 256;
const TRADES: ((g: C) => void)[] = [
  (g) => { /* a tankard with its foam */ g.beginPath(); g.moveTo(58, 104); g.lineTo(64, 200); g.quadraticCurveTo(92, 210, 120, 200); g.lineTo(126, 104); g.closePath(); g.fill(); g.lineWidth = 11; g.beginPath(); g.arc(128, 146, 26, -1.45, 1.5); g.stroke(); g.fillStyle = '#e9dfc4'; for (const [x, y, r] of [[62, 98, 15], [82, 88, 18], [104, 90, 17], [122, 99, 14], [92, 100, 18]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } },
  (g) => { /* a key */ g.lineWidth = 13; g.beginPath(); g.arc(96, 82, 27, 0, 7); g.stroke(); g.fillRect(89, 108, 14, 104); g.fillRect(100, 176, 30, 12); g.fillRect(100, 198, 24, 13); g.fillRect(82, 112, 28, 9); },
  (g) => { /* a pair of shears */ g.lineWidth = 9; for (const e of [-1, 1]) { g.save(); g.translate(96, 140); g.rotate(e * 0.24); g.beginPath(); g.moveTo(-8, 8); g.lineTo(0, -88); g.lineTo(9, 8); g.closePath(); g.fill(); g.beginPath(); g.ellipse(e * -7, 45, 17, 27, 0, 0, 7); g.stroke(); g.restore(); } g.fillStyle = '#2b2118'; g.beginPath(); g.arc(96, 138, 5, 0, 7); g.fill(); },
  (g) => { /* a clock */ g.beginPath(); g.arc(96, 128, 58, 0, 7); g.fill(); g.fillStyle = '#e6dcc0'; g.beginPath(); g.arc(96, 128, 47, 0, 7); g.fill(); g.strokeStyle = '#2b2118'; g.lineCap = 'round'; for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; g.lineWidth = i % 3 ? 2.5 : 5; g.beginPath(); g.moveTo(96 + Math.cos(a) * 36, 128 + Math.sin(a) * 36); g.lineTo(96 + Math.cos(a) * 42, 128 + Math.sin(a) * 42); g.stroke(); } g.lineWidth = 6; g.beginPath(); g.moveTo(96, 128); g.lineTo(76, 112); g.stroke(); g.lineWidth = 4; g.beginPath(); g.moveTo(96, 128); g.lineTo(108, 96); g.stroke(); },
  (g) => { /* a boot */ g.beginPath(); g.moveTo(66, 60); g.lineTo(112, 58); g.quadraticCurveTo(108, 110, 114, 144); g.quadraticCurveTo(152, 156, 156, 186); g.lineTo(62, 188); g.quadraticCurveTo(70, 120, 66, 60); g.fill(); g.fillRect(60, 191, 98, 9); g.fillRect(60, 198, 28, 12); g.strokeStyle = '#2b2118'; g.lineWidth = 3; for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(92, 80 + i * 15); g.lineTo(112 + i * 1.5, 76 + i * 15); g.stroke(); } },
  (g) => { /* a fish */ g.beginPath(); g.moveTo(26, 130); g.quadraticCurveTo(70, 82, 134, 124); g.lineTo(166, 98); g.quadraticCurveTo(156, 130, 168, 162); g.lineTo(134, 137); g.quadraticCurveTo(70, 178, 26, 130); g.fill(); g.strokeStyle = '#2b2118'; g.lineWidth = 2.4; for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(58 + i * 19, 130, 16, -0.85, 0.85); g.stroke(); } g.fillStyle = '#2b2118'; g.beginPath(); g.arc(44, 124, 4.5, 0, 7); g.fill(); },
  (g) => { /* a candle in its stick */ g.fillStyle = '#e6dcc0'; g.fillRect(84, 94, 24, 82); const f = g.createRadialGradient(96, 74, 2, 96, 70, 26); f.addColorStop(0, '#fff2c0'); f.addColorStop(1, '#c98a2c'); g.fillStyle = f; g.beginPath(); g.moveTo(96, 42); g.quadraticCurveTo(116, 74, 96, 90); g.quadraticCurveTo(76, 74, 96, 42); g.fill(); g.fillStyle = '#b98a3a'; g.fillRect(76, 172, 40, 12); g.beginPath(); g.ellipse(96, 196, 48, 14, 0, 0, 7); g.fill(); g.lineWidth = 7; g.strokeStyle = '#b98a3a'; g.beginPath(); g.arc(146, 190, 13, 0, 7); g.stroke(); },
  (g) => { /* a horseshoe */ g.lineWidth = 25; g.beginPath(); g.arc(96, 118, 43, Math.PI * 0.83, Math.PI * 2.17); g.lineTo(122, 190); g.moveTo(58, 143); g.lineTo(70, 190); g.stroke(); g.fillStyle = '#2b2118'; for (let i = 0; i < 7; i++) { const a = Math.PI * (0.9 + i * 0.2); g.save(); g.translate(96 + Math.cos(a) * 43, 118 + Math.sin(a) * 43); g.rotate(a); g.fillRect(-4, -2.5, 8, 5); g.restore(); } },
];
const GROUND = ['#2e4238', '#28384c', '#4c3826', '#38423a', '#54492f', '#2c4650', '#3a3430', '#34472f'];
/** all of them on one sheet: ground colour, a gilt line round the edge, the picture with a dark edge below it, then seventy years of weather */
function sheet(): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = W * 4; c.height = H * 2; const g = c.getContext('2d')!, r = seeded(19);
  TRADES.forEach((draw, i) => {
    g.save(); g.translate((i % 4) * W, (i >> 2) * H); g.beginPath(); g.rect(0, 0, W, H); g.clip(); g.fillStyle = GROUND[i]; g.fillRect(0, 0, W, H); for (let k = 0; k < 3; k++) { g.fillStyle = `rgba(${k % 2 ? '255,240,210' : '0,0,0'},${0.05 + 0.05 * r()})`; g.fillRect(k * W / 3, 0, W / 3, H); }
    g.strokeStyle = '#a58446'; g.lineWidth = 4; g.strokeRect(13, 13, W - 26, H - 26); const gilt = g.createLinearGradient(40, 40, 150, 220); gilt.addColorStop(0, '#e2c078'); gilt.addColorStop(0.5, '#c29648'); gilt.addColorStop(1, '#8a642c');
    g.fillStyle = g.strokeStyle = gilt; g.shadowColor = 'rgba(10,8,5,.8)'; g.shadowOffsetX = 3; g.shadowOffsetY = 4; g.shadowBlur = 2; draw(g); g.shadowColor = 'transparent';
    for (let k = 0; k < 900; k++) { const x = r() * W, y = r() * H, edge = Math.min(x, y, W - x, H - y) < 26 ? 2.4 : 1; g.fillStyle = r() < 0.55 ? `rgba(112,96,74,${0.28 * r() * edge})` : `rgba(18,14,10,${0.22 * r()})`; g.fillRect(x, y, 1 + 2.4 * r() * edge, 2 + 13 * r()); } /* flaked along the grain, most at the edges */
    for (let k = 0; k < 7; k++) { const x = 16 + r() * (W - 32), l = g.createLinearGradient(0, 18, 0, 60 + 170 * r()); l.addColorStop(0, 'rgba(22,17,12,.34)'); l.addColorStop(1, 'rgba(22,17,12,0)'); g.fillStyle = l; g.fillRect(x, 16, 3 + 7 * r(), H); } for (const x of [W / 3, 2 * W / 3]) { g.fillStyle = 'rgba(10,8,6,.55)'; g.fillRect(x, 0, 1.6, H); } g.restore(); });
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
export function signs(wx: (s: number) => number, wz: (w: number) => number, y: number): THREE.Mesh {
  const gs: THREE.BufferGeometry[] = []; AT.forEach(([s, w], n) => { const i = n % TRADES.length; for (const e of [-1, 1]) { const p = new THREE.PlaneGeometry(0.455, 0.615), uv = p.getAttribute('uv') as THREE.BufferAttribute; for (let k = 0; k < uv.count; k++) uv.setXY(k, ((i % 4) + uv.getX(k)) / 4, 1 - ((i >> 2) + 1 - uv.getY(k)) / 2); p.rotateY(e * Math.PI / 2); p.translate(wx(s) + e * 0.0425, y + UP, wz(w)); gs.push(p); } });
  const m = new THREE.Mesh(mergeGeometries(gs)!, new THREE.MeshStandardMaterial({ map: sheet(), roughness: 0.62, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 })); m.name = 'signs'; m.receiveShadow = true; return m;
}
