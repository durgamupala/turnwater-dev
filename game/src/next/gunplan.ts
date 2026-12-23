import * as THREE from 'three';
import { box, cyl, join, part } from './geo';
import { gable } from './fields';
import { fieldGunGeo } from './gunsprops';
import type { Hud } from './gunshud';
import { KITS, PAD_Z, SIDES, type Kit } from './gunsim';
import { jobIcon } from './gunsmap';
import type { Progress } from './gunstown';

/* What your people build in front of your wall, and the moment before a fight when you say what stands where. One of each: with three places and four things, one stays home. */
type G = THREE.BufferGeometry; type P2 = { x: number; y: number }; type To = (x: number, y: number, z: number) => P2; const wood = 0x6a4a2e, GOLD = '#ffc44d', GREEN = '#7ee08a', INK = 'rgba(14,16,20,.93)', RED = '#ff8372';
export const KIT: Record<Kit, [name: string, does: string, more: string]> = { look: ['Lookout', 'Shoots men who run at you on his side', 'Shoots faster'], wire: ['Barbed wire', 'Slows everyone who runs through it', 'Slower and wider'], post: ['Old cannon', 'Fires at crowds on its side', 'Fires more often'], soup: ['Soup tent', 'Heals the man behind it', 'Heals more often'] };
export const COST = [3, 4, 6]; const SOUP_YAW = Math.PI / 2;
export const canBuy = (p: Progress, k: Kit) => p.own[k] < 3 && p.wood >= COST[p.own[k]];
/** put it there. What stood there moves to where this one came from */
export function place(p: Progress, k: Kit, side: number): boolean { if (!p.own[k]) { if (!canBuy(p, k)) return false; p.wood -= COST[0]; p.own[k] = 1; } const from = p.at.indexOf(k), was = p.at[side]; p.at[side] = k; if (from >= 0 && from !== side) p.at[from] = was; return true; }
export function improve(p: Progress, k: Kit): boolean { if (!p.own[k] || !canBuy(p, k)) return false; p.wood -= COST[p.own[k]]; p.own[k]++; return true; }
export const builtOf = (p: Progress) => p.at.flatMap((k, side) => (k ? [{ k, lv: p.own[k], side }] : []));

/** front to +z, middle at 0 */
export function kitGeo(k: Kit, lv: number): G {
  const g: G[] = []; if (k === 'look') { const h = deck(lv); for (const x of [-0.62, 0.62]) for (const z of [-0.62, 0.62]) g.push(part(box(0.13, h, 0.13), wood, { p: [x, h / 2, z] })); g.push(part(box(1.6, 0.12, 1.6), 0x7a5836, { p: [0, h, 0] })); for (const s of [-1, 1]) g.push(part(box(0.07, h * 0.9, 0.07), 0x5a3d25, { p: [s * 0.62, h / 2, 0], r: [0.85, 0, 0] }), part(box(0.08, 0.6, 1.6), 0x5a3d25, { p: [s * 0.76, h + 0.32, 0] })); g.push(part(box(1.6, 0.6, 0.08), 0x5a3d25, { p: [0, h + 0.32, 0.76] })); if (lv > 1) for (let i = 0; i < 4; i++) g.push(part(new THREE.SphereGeometry(0.5, 8, 6), [0xa8966c, 0x96855e][i % 2], { p: [(i - 1.5) * 0.42, h + 0.7, 0.72], s: [0.5, 0.3, 0.42] })); if (lv > 2) g.push(part(box(1.5, 0.5, 0.06), 0x5c646c, { p: [0, h + 0.35, 0.84] }), part(box(0.45, 0.28, 0.04), 0x3f6fb5, { p: [-0.98, h + 1.25, -0.7] }), part(box(0.05, 1.5, 0.05), wood, { p: [-0.74, h + 0.7, -0.7] })); }
  else if (k === 'wire') for (let r = 0; r < lv; r++) { const z = (r - (lv - 1) / 2) * 0.95; for (const x of [-1.5, -0.5, 0.5, 1.5]) for (const a of [-0.75, 0.75]) g.push(part(box(0.1, 1.35, 0.1), 0x8a6a48, { p: [x, 0.48, z], r: [a, 0, 0] })); g.push(part(cyl(0.045, 0.045, 3.3, 6), wood, { p: [0, 0.5, z], r: [0, 0, Math.PI / 2] })); for (let i = 0; i < 9; i++) g.push(part(new THREE.TorusGeometry(0.4, 0.022, 4, 14), 0x9aa2a8, { p: [-1.5 + i * 0.375, 0.55, z], r: [0, Math.PI / 2 + 0.35 * (i % 2 ? 1 : -1), 0] })); }
  else if (k === 'post') { g.push(fieldGunGeo().scale(1.05, 1.05, 1.05)); const bag = new THREE.SphereGeometry(0.5, 8, 6); for (let r = 0; r < lv; r++) for (let i = 0; i < 5 - (r % 2); i++) g.push(part(bag, [0xa8966c, 0x96855e][i % 2], { p: [(i - (4 - (r % 2)) / 2) * 0.6, 0.17 + r * 0.29, 1.35], s: [0.68, 0.36, 0.5] })); }
  else { const w = 2 + lv * 0.3; g.push(part(gable(2.4, 1.9 + lv * 0.15, w, 0.1), 0xe9e2d0, { p: [0, 0.05, 0], r: [0, SOUP_YAW, 0] })); for (const s of [-1, 1]) g.push(part(box(0.24, 0.8, 0.05), 0xc23b2c, { p: [0, 0.75, s * (w / 2 + 0.13)] }), part(box(0.8, 0.24, 0.05), 0xc23b2c, { p: [0, 0.75, s * (w / 2 + 0.135)] })); for (let i = 0; i < lv; i++) g.push(part(cyl(0.3, 0.24, 0.42, 12), 0x2b2e32, { p: [w / 2 + 0.35 + (i % 2) * 0.1, 0.5, 0.7 - i * 0.7] }), part(cyl(0.26, 0.26, 0.03, 12), 0xc9963c, { p: [w / 2 + 0.35 + (i % 2) * 0.1, 0.71, 0.7 - i * 0.7] })); }
  return join(g.map((x) => (x.index ? x.toNonIndexed() : x)));
}
/** how high the lookout stands */ export const deck = (lv: number) => 1.7 + lv * 0.25;

export interface PlanBox { x: number; y: number; w: number; h: number; kit?: Kit; act?: 'go' | 'up' | 'ok' }
export const freshKit = (p: Progress): Kit | '' => KITS.find((k) => p.own[k] && !p.at.includes(k) && p.at.includes('')) ?? KITS.find((k) => !p.own[k] && canBuy(p, k) && p.at.includes('')) ?? '';
/** the screen before a fight. sel is the thing in your hand; returns what can be touched, the three places are found by the caller */
export function plan(h: Hud, p: Progress, to: To, title: string, job: Parameters<typeof jobIcon>[1], sides: number[], sel: Kit | '', u: number, busy: boolean): PlanBox[] {
  const g = h.g, { W, H, t } = h, o: PlanBox[] = [], top = H - 292, first = !p.at.some(Boolean);
  g.fillStyle = INK; h.rr(12, 14, W - 24, 58, 14); g.fill(); jobIcon(h, job, 46, 43, 1.25); h.text(title, 82, 33, 21, '#fff', 'left'); h.text(job === 'night' ? 'This is where they will come from' : 'Their scouts were seen. Get ready', 82, 56, 15, '#cfd6de', 'left');
  // how many on which side: a wide arrow for many, a thin one for few
  const most = sides.indexOf(Math.max(...sides)); SIDES.forEach((x, i) => { const k = sides[i], big = i === most, a = to(x * 1.1, 0, 27), b = to(x, 0, 12.5), w = 7 + 44 * k, m = ((t * 0.7) % 1) * 12; g.fillStyle = big ? 'rgba(255,74,53,.85)' : 'rgba(255,131,114,.6)'; g.strokeStyle = 'rgba(0,0,0,.45)'; g.lineWidth = 2; g.beginPath(); g.moveTo(a.x - w * 0.32, a.y); g.lineTo(a.x + w * 0.32, a.y); g.lineTo(b.x + w * 0.5, b.y - 26 + m); g.lineTo(b.x + w, b.y - 26 + m); g.lineTo(b.x, b.y + m); g.lineTo(b.x - w, b.y - 26 + m); g.lineTo(b.x - w * 0.5, b.y - 26 + m); g.closePath(); g.stroke(); g.fill(); const n = big ? 5 : k > 0.15 ? 2 : 1; for (let j = 0; j < n; j++) h.man(a.x + (j - (n - 1) / 2) * 11, a.y - 14, 1.1, big ? '#ff5a45' : '#ffb0a4'); if (big) h.text('MOST OF THEM', Math.min(W - 70, Math.max(70, a.x)), a.y - 36, 17, RED); });
  // the three places
  SIDES.forEach((x, i) => { const c = to(x, 0.05, PAD_Z), r = Math.abs(to(x + 1.9, 0.05, PAD_Z).x - c.x), here = p.at[i], mine = sel && here === sel; g.strokeStyle = mine ? GOLD : sel ? '#fff' : 'rgba(255,255,255,.7)'; g.lineWidth = mine ? 4 : 3; g.setLineDash(here ? [] : [8, 6]); g.lineDashOffset = -t * 14; g.beginPath(); g.ellipse(c.x, c.y, r, r * 0.42, 0, 0, 7); if (sel && !mine) { g.fillStyle = `rgba(255,196,77,${0.16 + 0.1 * Math.sin(t * 5)})`; g.fill(); } g.stroke(); g.setLineDash([]); if (!here) h.text('+', c.x, c.y, 30, sel ? GOLD : '#fff'); });
  // what you have and what it does
  g.fillStyle = INK; h.rr(0, top, W, H - top + 20, 18); g.fill(); { g.fillStyle = '#a8794a'; for (const e of [0, 1, 2]) { g.beginPath(); g.roundRect(20 + e * 3, top + 13 + e * 7, 30, 6, 3); g.fill(); } h.text(`${p.wood}`, 64, top + 24, 26, GOLD, 'left'); h.text('wood', 66 + (p.wood > 9 ? 27 : 14), top + 26, 16, '#cfd6de', 'left'); }
  const say = !sel ? (first ? 'Pick one to build' : 'Move them, or make them stronger') : !p.own[sel] ? 'Now touch a place in the street' : !p.at.includes(sel) ? 'Touch a place for it' : 'Touch another place to move it'; h.text(say, W - 18, top + 25, 17, '#fff', 'right');
  const w = (W - 40) / 4; KITS.forEach((k, i) => { const b = { x: 8 + i * (w + 8), y: top + 48, w, h: 118, kit: k }, lv = p.own[k], on = sel === k, can = lv > 0 || canBuy(p, k); o.push(b); g.globalAlpha = can ? 1 : 0.5; g.fillStyle = on ? 'rgba(74,56,18,1)' : 'rgba(255,255,255,.08)'; h.rr(b.x, b.y, w, b.h, 12); g.fill(); g.strokeStyle = on ? GOLD : 'rgba(255,255,255,.25)'; g.lineWidth = on ? 3.5 : 1.5; g.stroke(); const pic = h.kits[k]; if (pic) { const z = Math.min((w - 10) / pic.width, 58 / pic.height); g.drawImage(pic, b.x + w / 2 - pic.width * z / 2, b.y + 34 - pic.height * z / 2, pic.width * z, pic.height * z); } h.text(KIT[k][0], b.x + w / 2, b.y + 76, 15); if (lv && !p.at.includes(k)) h.text('at home', b.x + w / 2, b.y + 13, 14, GOLD); if (lv) for (let j = 0; j < 3; j++) { g.fillStyle = j < lv ? GREEN : 'rgba(255,255,255,.2)'; g.beginPath(); g.roundRect(b.x + w / 2 - 25 + j * 18, b.y + 93, 14, 9, 3); g.fill(); } else h.text(`${COST[0]} wood`, b.x + w / 2, b.y + 98, 16, canBuy(p, k) ? GOLD : '#aab2ba'); g.globalAlpha = 1; });
  const y = top + 176; if (sel) { h.text(KIT[sel][1], 14, y + 9, 16, '#fff', 'left'); }
  const lv = sel ? p.own[sel] : 0, up = sel && lv > 0 && lv < 3; if (up) { const b = { x: 10, y: y + 28, w: W / 2 - 16, h: 62, act: 'up' as const }, can = canBuy(p, sel); o.push(b); g.globalAlpha = can ? 1 : 0.5; g.fillStyle = 'rgba(40,74,48,1)'; h.rr(b.x, b.y, b.w, b.h, 14); g.fill(); g.strokeStyle = GREEN; g.lineWidth = 2.5; g.stroke(); h.text(`Stronger: ${COST[lv]} wood`, b.x + b.w / 2, b.y + 21, 18, '#fff'); h.text(KIT[sel][2], b.x + b.w / 2, b.y + 44, 15, GREEN); g.globalAlpha = 1; }
  { const b = up ? { x: W / 2 + 4, y: y + 28, w: W / 2 - 14, h: 62 } : { x: 40, y: y + 28, w: W - 80, h: 62 }; o.push({ ...b, act: 'go' }); g.fillStyle = GOLD; h.rr(b.x, b.y, b.w, b.h, 14); g.fill(); g.font = '800 25px BC, sans-serif'; g.fillStyle = '#20180a'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('TO THE FIGHT', b.x + b.w / 2, b.y + 32); }
  // the first time a finger shows both touches
  if (first && u > 1.2 && !busy) { if (!sel) { const b = o[0]; h.finger({ x: b.x + b.w / 2, y: b.y + 40 }); } else h.finger(to(SIDES[most], 0.05, PAD_Z)); } return o;
}
/** after the fight: what each of them did, and the wood you carry home */
export function report(h: Hud, works: { k: Kit; did: number }[], gain: [string, number][], y: number) {
  const g = h.g, W = h.W, n = works.length; if (n) { const w = Math.min(112, (W - 40) / n); works.forEach((k, i) => { const x = W / 2 + (i - (n - 1) / 2) * (w + 6); g.fillStyle = 'rgba(255,255,255,.1)'; h.rr(x - w / 2, y, w, 82, 12); g.fill(); const pic = h.kits[k.k]; if (pic) { const z = Math.min(56 / pic.width, 40 / pic.height); g.drawImage(pic, x - pic.width * z / 2, y + 24 - pic.height * z / 2, pic.width * z, pic.height * z); } h.text({ look: `stopped ${k.did}`, wire: `slowed ${k.did}`, post: `stopped ${k.did}`, soup: `healed ${k.did}` }[k.k], x, y + 62, 17, k.did ? GREEN : '#cfd6de'); }); }
  const y2 = y + (n ? 106 : 20); h.text(`+${gain.reduce((a, q) => a + q[1], 0)} wood`, W / 2, y2, 27, GOLD); if (gain.length > 1) h.text(gain.slice(1).map((q) => `${q[0]} +${q[1]}`).join('    '), W / 2, y2 + 25, 16, '#cfd6de');
}
