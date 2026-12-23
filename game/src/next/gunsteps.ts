import * as THREE from 'three';
import { box, cyl, join, part } from './geo';
import * as K from '../ui/battlecanvas';
import type { Hud } from './gunshud';
import { STEP } from './gunsim';
import type { PlanBox } from './gunplan';
import type { Progress } from './gunstown';

/* New things that arrive day by day, the same day for every player. Each comes with a card: what it does for you, and what the enemy does with his. */
type G = THREE.BufferGeometry; export type New = keyof typeof STEP; const GOLD = '#ffc44d', GREEN = '#7ee08a', RED = '#ff8372', INK = 'rgba(14,16,20,.95)';
const CARD: Record<New, [name: string, you: [string, string], they: [string, string]]> = {
  balloon: ['A balloon', ['Your man up there sees behind cover.', 'Your rifle can hit men who hide.'], ['Theirs calls shells down on you.', 'Shoot it, or send its shell back.']],
  breech: ['Faster rifles', ['All your rifles load', 'in half the time.'], ['Their riflemen shoot twice.', 'Stay behind the wall for both.']],
  medics: ['Field medics', ['A medic picks up your fallen men.', 'Nobody has to leave his gun.'], ['Theirs do the same,', 'so more of them keep coming.']],
};
/** the newest thing they have not been told about yet */ export const news = (p: Progress, day: number): New | '' => (Object.keys(STEP) as New[]).filter((k) => STEP[k] <= day && !p.told.includes(k)).pop() ?? '';
/** once told, the older ones count as told too */ export function told(p: Progress, day: number) { p.told = (Object.keys(STEP) as New[]).filter((k) => STEP[k] <= day); }

/** the basket hangs at 0; front to +z */
export function balloonGeo(col: number, band: number): G {
  const g: G[] = [part(new THREE.SphereGeometry(1.7, 20, 14), col, { p: [0, 4.1, 0], s: [1, 1.12, 1] }), part(cyl(1.72, 1.72, 0.42, 20), band, { p: [0, 4.1, 0] }), part(cyl(0.95, 0.4, 0.9, 14), col, { p: [0, 2.15, 0] }), part(box(0.95, 0.65, 0.95), 0x7a5836, { p: [0, 0.1, 0] }), part(box(1.05, 0.1, 1.05), 0x4a3320, { p: [0, 0.45, 0] })];
  for (const x of [-0.42, 0.42]) for (const z of [-0.42, 0.42]) g.push(part(box(0.04, 1.4, 0.04), 0x2a2420, { p: [x, 1.12, z] })); return join(g.map((x) => (x.index ? x.toNonIndexed() : x)));
}
/** a rifle, a balloon or a red cross: the picture on the card */
export function newCard(h: Hud, k: New): PlanBox[] {
  const g = h.g, hh = 470, /* held sideways the card is drawn smaller, to fit */ z0 = Math.min(1, (h.H - 14) / hh), W = h.W / z0, H = h.H / z0, [name, you, they] = CARD[k], w = Math.min(W - 36, 440), x = (W - w) / 2, y = Math.max(z0 < 1 ? 0 : 20, (H - hh) / 2); g.fillStyle = 'rgba(6,8,12,.6)'; g.fillRect(0, 0, h.W, h.H); g.save(); g.scale(z0, z0); h.panel(x, y, w, hh, 'navy', true);
  h.text('New today, for every town', W / 2, y + 30, 17, '#cfd6de'); h.text(name, W / 2, y + 62, 32, GOLD);
  if (k === 'medics') { g.fillStyle = '#fff'; g.beginPath(); g.arc(W / 2, y + 140, 44, 0, 7); g.fill(); g.fillStyle = '#d8352a'; g.fillRect(W / 2 - 9, y + 110, 18, 60); g.fillRect(W / 2 - 30, y + 131, 60, 18); } else { const p = h.news[k]; if (p) { const z = Math.min(230 / p.width, 124 / p.height); g.drawImage(p, W / 2 - p.width * z / 2, y + 146 - p.height * z / 2, p.width * z, p.height * z); } }
  ([['YOU', you, GREEN], ['THEY', they, RED]] as const).forEach(([who, l, c], i) => { const yy = y + 224 + i * 80; g.fillStyle = 'rgba(255,255,255,.08)'; h.rr(x + 12, yy, w - 24, 70, 12); g.fill(); h.text(who, x + 26, yy + 35, 19, c, 'left'); h.text(l[0], x + 84, yy + 24, 17, '#fff', 'left'); h.text(l[1], x + 84, yy + 47, 17, '#fff', 'left'); });
  const b = { x: W / 2 - 95, y: y + hh - 72, w: 190, h: 56, act: 'ok' as const }; K.button(g, b, 'GOOD'); g.restore(); return [{ ...b, x: b.x * z0, y: b.y * z0, w: b.w * z0, h: b.h * z0 }];
}
