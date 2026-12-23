import * as THREE from 'three';
import { card, sheetMat } from './place';
/* DAY 2: MARSHAL DOVRIN AT THE BRIDGE. He has lived this morning before, so he says where you will strike and drops iron over it. Hit his own wagon, which he does not expect, and the iron comes up; for a moment the leg takes double. rules.ts decides, fight.ts shows it, this file holds his words and what is drawn for him. */
export const HE = 'MARSHAL DOVRIN', LINES = {
  start: 'You will aim for the middle leg. You always do.',
  iron: ['The leg. I know.', 'There. Again.', 'Every time, the leg.', 'I have seen this morning before.'],
  off: ['What? You never did that.', 'No. Not my wagon.', 'That is new.'],
  wait: 'Stop. You don\'t know what you are doing.',
  fell: 'No. That is not how it went.', lost: 'Just as I remember it.' };
export const PIA = ['PIA', 'There is a red kite on every wagon. The paint is old.'] as const;
/** the telegram that comes with the morning */
export const WIRE = { to: 'TO THE HOUSE WITH THE RADIO', text: ['PUT THE RADIO ON THE BRIDGE BEFORE MY TRAIN COMES', 'YOU WILL REFUSE', 'I KNOW WHERE YOU WILL STAND'], from: 'DOVRIN, MARSHAL' };
const tex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d')!); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.premultiplyAlpha = true; return t; };
/** three riveted plates on chains, w x h metres, that drop over the leg */
export function ironPlates(w: number, h: number) {
  const t = tex(256, 512, (g) => { g.clearRect(0, 0, 256, 512); for (const x of [40, 216]) { g.strokeStyle = '#15171a'; g.lineWidth = 7; g.setLineDash([11, 5]); g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 70); g.stroke(); } g.setLineDash([]);
    for (let i = 0; i < 3; i++) { const y = 56 + i * 150, H = 146, m = g.createLinearGradient(0, y, 256, y + H * .3); m.addColorStop(0, '#8d8171'); m.addColorStop(.22, '#6a655d'); m.addColorStop(.6, '#43443f'); m.addColorStop(1, '#25272a'); g.fillStyle = m; g.fillRect(4, y, 248, H); const v = g.createLinearGradient(0, y, 0, y + H); v.addColorStop(0, 'rgba(255,236,205,.38)'); v.addColorStop(.05, 'rgba(255,236,205,.05)'); v.addColorStop(.85, 'rgba(0,0,0,.12)'); v.addColorStop(1, 'rgba(0,0,0,.65)'); g.fillStyle = v; g.fillRect(4, y, 248, H);
      /* rust runs down from the rivets, and the plate is scratched */ for (let k = 0; k < 26; k++) { const x = 8 + Math.random() * 236, l = 14 + Math.random() * 70, r = g.createLinearGradient(0, y, 0, y + l); r.addColorStop(0, 'rgba(120,58,24,.42)'); r.addColorStop(1, 'rgba(120,58,24,0)'); g.fillStyle = r; g.fillRect(x, y + 8, 1.5 + Math.random() * 4, l); } g.strokeStyle = 'rgba(220,214,200,.16)'; g.lineWidth = 1; for (let k = 0; k < 16; k++) { const x = Math.random() * 240, q = y + Math.random() * H; g.beginPath(); g.moveTo(x, q); g.lineTo(x + 10 + Math.random() * 34, q + (Math.random() - .5) * 18); g.stroke(); }
      for (const q of [y + 15, y + H - 15]) for (let x = 20; x < 250; x += 31) { g.fillStyle = 'rgba(0,0,0,.6)'; g.beginPath(); g.arc(x + 2, q + 3, 7, 0, 7); g.fill(); const b = g.createRadialGradient(x - 2, q - 2, 0, x, q, 7); b.addColorStop(0, '#d8cbb4'); b.addColorStop(1, '#4c4a45'); g.fillStyle = b; g.beginPath(); g.arc(x, q, 6, 0, 7); g.fill(); } } });
  const m = card(w, h, 0, 1, sheetMat(t)); m.renderOrder = 3.5; m.visible = false; return m;
}
/** the red kite that comes up out of the gorge */
export function kite(s: number) {
  const t = tex(256, 512, (g) => { g.clearRect(0, 0, 256, 512); g.translate(128, 0); const f = (a: [number, number][], c: string) => { g.fillStyle = c; g.beginPath(); a.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath(); g.fill(); }; f([[0, 10], [0, 250], [-92, 96]], '#d8392a'); f([[0, 10], [92, 96], [0, 250]], '#a3231b'); f([[0, 10], [-92, 96], [0, 96]], '#ee5a40'); g.strokeStyle = 'rgba(60,20,10,.75)'; g.lineWidth = 3; g.beginPath(); g.moveTo(0, 10); g.lineTo(0, 250); g.moveTo(-92, 96); g.lineTo(92, 96); g.stroke(); g.lineWidth = 2; g.strokeStyle = 'rgba(240,230,210,.85)'; g.beginPath(); g.moveTo(0, 250); g.bezierCurveTo(50, 320, -50, 390, 14, 500); g.stroke(); for (const [x, y] of [[20, 300], [2, 352], [-14, 405], [0, 458]]) { f([[x, y], [x - 17, y - 9], [x - 17, y + 9]], '#e9e2cf'); f([[x, y], [x + 17, y - 9], [x + 17, y + 9]], '#cfc6b0'); } });
  const m = card(s, s * 2, 0, 1, sheetMat(t)); m.renderOrder = 5; m.visible = false; return m;
}
