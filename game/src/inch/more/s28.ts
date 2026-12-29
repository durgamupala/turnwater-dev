import * as THREE from 'three';
import type { Use } from '../contract';
import type { Fingers, MakeScene } from '../game';
import { lob, type Flyer } from '../hands';
import { CHAIR, CHEST, Choices, HIS, Splinter, hut, sit } from './hut21';
import { Stage, V, camera, clamp, noSendButton, see } from './stage21';
/* Let go. One hand is missing for three nights. The first you are alone and must not fall asleep, the second you play, the third Adam stands in the door */
type Phase = 'take' | 'soup' | 'itch' | 'sleepy' | 'kite' | 'play' | 'adam' | 'dare' | 'sits' | 'morning' | 'end';
/** what keeps you awake: she asks, you answer; each answer brings the light back */ const TALE: [string, string[]][] = [['S28.x_nora.2', ['S28.you.1', 'S28.you.2']], ['S28.x_nora.3', ['S28.you.3', 'S28.you.4']], ['S28.x_nora.4', ['S28.you.5', 'S28.you.6']]];
const STAND = V(-1.45, 0, -0.35), SLEEP = 15;
export const make: MakeScene = (g) => {
  const s = new Stage(g, 'hut'), h = hut(g, s, true), sp = new Splinter(g, h), ch = new Choices(g), ad = g.people.get('adam')!; sit(g); g.own = 1; g.noSend = true; g.eye.yaw = -0.5; g.eye.pitch = -0.5; let at = 0, spoons = 0, tale = 0, dim = 0, black = 1, told = '', dared = false, loose = 0; const said: string[] = []; h.door(0.05); ad.root.visible = false; ad.pos.set(0, 0, -7); noSendButton('left', true);
  const toy = (id: string, G: THREE.BufferGeometry, c: number) => { const m = new THREE.Mesh(G, s.mat(c)); m.name = id; m.castShadow = true; m.visible = false; s.root.add(m); return m; }, spoonG = new THREE.CapsuleGeometry(0.008, 0.13, 4, 8), TOYS = [toy('toy_spoon', spoonG, 0xb9b3a4), toy('toy_slipper', new THREE.CapsuleGeometry(0.045, 0.13, 5, 12).scale(1, 1, 0.6).rotateX(Math.PI / 2), 0x7f6a86), toy('toy_roll', new THREE.SphereGeometry(0.055, 14, 10).scale(1.25, 0.8, 1), 0xb5793d)];
  { const b = new THREE.Mesh(new THREE.SphereGeometry(0.024, 12, 8).scale(1, 0.4, 1.4), TOYS[0].material); b.position.y = 0.085; b.rotation.x = Math.PI / 2; TOYS[0].add(b); } const lantern = new THREE.PointLight(0xffc27a, 0, 7, 1.7); s.root.add(lantern);
  /* the game with the spoon */ const P = { f: null as Flyer | null, i: 0, rally: 0, you: 0, papa: 0, wait: 1.2, his: false, count: 0, laughed: false, kept: 0 };
  /* at 'Let go' nobody does it for you: two seconds, then his hand closes over yours, without a word */ sp.onSlip = () => { if (S.phase === 'dare' || S.phase === 'adam') { dared = true; loose = 2; g.sound.hush(); g.say('S28.x_nora.12'); ad.look(CHEST); at = Math.min(at, 6); } else if (S.phase !== 'take') g.say(sp.slips % 2 ? 'S27.x_nora.5' : 'S27.x_nora.6'); };
  const S = { over: false, phase: 'take' as Phase, P, get dim() { return dim; },
    step: (dt: number) => {
      const go = (p: Phase, dark = false) => { S.phase = p; at = 0; if (dark) black = 1.6; }; at += dt; s.step(dt); sp.offer(true); sp.step(dt); g.sound.keep('fire', 0.22, V(1.75, 0.6, -1.7)); const mine = sp.mine, hisHand = !mine && !((loose -= dt) > 0); if (mine) loose = 0; h.iron.position.z += loose > 0 ? 0.002 * (2 - loose) : 0; g.pull = mine ? 0.12 + dim * 0.4 : 0; black = Math.max(0, black - dt * 0.8); dim = Math.max(0, dim); g.dark = Math.max(clamp(black), dim * 0.93);
      if (S.phase !== 'play') { h.his.pos.set(HIS.x, 0, HIS.z); h.his.yaw = HIS.yaw; h.his.move('sit'); h.his.look(mine ? V(-0.3, 0.2, 1.4) : CHEST); } h.step(g.t, { his: hisHand, nod: 0, pull: g.pull }); h.nora.look(S.phase === 'adam' || S.phase === 'dare' || S.phase === 'sits' ? ad.pos.clone().setY(1.5) : S.phase === 'play' ? V(h.his.pos.x, 1.4, h.his.pos.z) : g.you.pos.clone().setY(1.25)); lantern.position.set(ad.pos.x + 0.3, 0.9, ad.pos.z + 0.2);
      if (!mine && S.phase !== 'take') { /* everything waits till you have it again */ g.goal = 'Hold it'; if (S.phase !== 'dare' && S.phase !== 'adam') { at -= dt; if (P.f && P.f.state !== 'gone') { /* the toy waits as well */ } return; } } else if (S.phase !== 'take') g.goal = null;
      if (S.phase === 'take') { g.goal = 'Hold it'; if (mine && at > 0.6) { g.goal = null; go('soup'); } }
      /* FIRST NIGHT */
      else if (S.phase === 'soup') { see(g, 0.12, 0.9, 1.75, dt, 1.4); g.goal = 'Eat with the other hand'; if (spoons >= 3) { g.goal = null; g.talk('S28.x_nora.1'); if (at > 2 && g.quiet) go('itch'); } }
      else if (S.phase === 'itch') { see(g, 0, 0.95, 2.2, dt, 1.5); if (at > 0.6) g.talk('S28.you.7'); if (at > 2.5) g.talk('S28.x_nora.5', 'S28.x_nora.6'); if (at > 4 && g.quiet) { go('sleepy'); } }
      else if (S.phase === 'sleepy') { see(g, 0, 0.95, 2.2, dt, 1); dim = Math.min(1, dim + dt / SLEEP); const q = TALE[tale]; if (!q) { dim = Math.max(0, dim - dt * 1.4); if (g.quiet && at > 1) go('kite'); } else if (told !== q[0]) { if (g.quiet) { told = q[0]; g.talk(q[0]); } } else if (g.quiet && !ch.now.length) { ch.show(q[1]); g.goal = 'Stay awake'; }
        if (dim > 0.5 && dim - dt / SLEEP <= 0.5) g.say('S28.x_nora.25'); if (dim >= 1) { /* asleep: he wakes at once and has it. The same question again */ g.sound.play('chair'); g.say('S28.x_general.1'); dim = 0; black = 1.4; ch.show([]); told = ''; sp.f.state = 'fly'; const L = g.h.hand.left; L.has = null; L.finger = -1; sp.mine = false; } }
      else if (S.phase === 'kite') { dim = Math.max(0, dim - dt); if (at > 0.4) g.talk('S28.x_nora.7', 'S28.you.8', 'S28.x_nora.8'); if (at > 3 && g.quiet) { go('play', true); g.noSend = false; } }
      /* SECOND NIGHT */
      else if (S.phase === 'play') play(dt, go);
      /* THIRD NIGHT */
      else if (S.phase === 'adam') { h.door(clamp(at / 1.2)); ad.root.visible = true; lantern.intensity = 9; if (at < dt * 2) g.sound.play('door_open', V(0, 1, -2.9)); see(g, ad.pos.x, 1.45, ad.pos.z, dt, 1.8); if (at > 1) g.go('adam', 0.1, -1.95, 1.1, dt, 0.1); if (at > 5) { g.talk('S28.adam.1', 'S28.you.9', 'S28.adam.2'); ad.look(CHEST); if (at > 7 && g.quiet) go('dare'); } }
      else if (S.phase === 'dare') { /* nothing on the screen, nobody comes nearer. The thumb is on it */ see(g, ad.pos.x, 1.45, ad.pos.z, dt, 1.2); g.goal = null; if (mine) { if (at > 5) g.sound.keep('breath', 0.4, V(ad.pos.x, 1.5, ad.pos.z)); if (at > (dared ? 3.5 : 12)) g.talk('S28.x_nora.9'); if (at > 14 && g.quiet) go('sits'); } }
      else if (S.phase === 'sits') { ad.move('kneel'); lantern.position.y = 0.4; if (at > 1.8) g.talk('S28.adam.3', 'S28.x_nora.10', 'S28.adam.4', 'S28.x_nora.11'); if (at > 4 && g.quiet) go('morning', true); }
      else if (S.phase === 'morning') { h.lamp.color.set(0xdfe6ee); if (at < 6) see(g, 0, 0.95, 2.2, dt, 1.4); if (at > 2) g.talk('S28.adam.5'); if (at > 3 && g.said.has('S28.adam.5') && g.quiet) g.talk('S28.x_nora.13', 'S28.x_general.3'); if (g.said.has('S28.x_general.3') && g.quiet) { spoons += dt; if (spoons > 6.5) g.talk('S28.adam.6'); see(g, ad.pos.x, 0.9, ad.pos.z, dt, 1); if (g.said.has('S28.adam.6') && g.quiet && spoons > 8) go('end'); } }
      else if (S.phase === 'end') { g.dark = clamp(at / 1.2); if (at > 1.6) S.over = true; }
    },
    uses: (): Use[] => [{ id: 'soup_bowl', deed: 'EAT', at: V(0.27, 0.95, 1.5), reach: 99, on: () => S.phase === 'soup' && spoons < 3 && sp.mine && at > 1.6, act: () => { spoons++; at = 0; g.sound.play(spoons === 2 ? 'spill' : 'eat'); if (spoons === 2) g.talk('S28.x_nora.15'); } }], things: () => s.list,
    robot: (_dt: number, r: Fingers) => { if (!sp.mine && !r.down('left')) r.press('left'); else if (!sp.mine) r.lift('left'); const u = S.uses()[0]; if (u.on() && at > 2) u.act(); if (ch.now.length && at > 1) ch.take(ch.now[0]); if (S.phase === 'play' && P.f) { if (g.h.hand.right.has) { if (P.kept > 1.1) r.flick('right'); } else if (r.down('right')) r.lift('right'); else if (g.h.glow('right') >= 1 && P.f.t > 0.25) r.press('right'); } },
    free: () => { ch.free(); noSendButton('left', false); g.h.targets = []; g.led = false; s.free(); } };
  ch.pick = (l) => { said.push(l); g.talk(l); dim = Math.max(0, dim - 0.75); tale++; at = 0; };
  function play(dt: number, go: (p: Phase, dark?: boolean) => void) {
    const H = h.his; if (at < 0.2) H.move('stand'); H.pos.copy(STAND); H.yaw = Math.atan2(g.you.pos.x - STAND.x, g.you.pos.z - STAND.z); H.look(P.f && P.f.state !== 'gone' ? V(P.f.p.x, P.f.p.y, P.f.p.z) : V(g.you.pos.x, 1.2, g.you.pos.z)); see(g, STAND.x, 1.2, STAND.z, dt, 1.6); const c = { x: STAND.x, y: 1.3, z: STAND.z }; g.h.targets = [{ id: 'x_general', p: c, r: 0.4 }];
    if (at < 6 && !g.said.has('S28.x_nora.17')) { g.talk('S28.x_nora.16', 'S28.x_nora.17'); return; } if (!g.quiet && !P.f) return; if (Math.max(P.you, P.papa) >= 3) { g.talk(P.you > P.papa ? 'S28.x_nora.21' : 'S28.x_nora.22'); if (g.quiet && (P.wait -= dt) < -2) { if (P.f) g.h.drop(P.f); for (const m of TOYS) m.visible = false; g.noSend = true; g.goal = null; go('adam', true); } return; }
    g.goal = 'Catch it and send it back'; const f = P.f;
    if (!f) { if ((P.wait -= dt) < 0) { const i = P.i++ % 3; for (const [j, m] of TOYS.entries()) m.visible = i === j; const hand = H.hand('right'); P.f = g.h.add(TOYS[i].name, hand, V(), 'x_general', { r: 0.05, side: 'right' }); P.rally = 0; toss(P.f); H.move('throw', { once: true }); } return; }
    if (f.state === 'held') { P.kept += dt; if (P.kept > 3.2 && P.kept - dt <= 3.2) g.say('S28.x_nora.18'); return; } P.kept = 0;
    if (f.by === 'you' && !P.his && !f.done && Math.hypot(f.p.x - c.x, f.p.z - c.z) < 1.5) H.reach.right = V(f.p.x, clamp(f.p.y, 0.7, 1.75), f.p.z);
    if (P.his) { /* he has it, one hand, and back it comes */ const q = H.hand('right'); f.p = { x: q.x, y: q.y, z: q.z }; f.v = { x: 0, y: 0, z: 0 }; if ((P.wait -= dt) < 0) { P.his = false; toss(f); H.move('throw', { once: true }); } return; }
    if (f.by === 'you' && !f.done && Math.hypot(f.p.x - c.x, f.p.z - c.z) < 0.55) { P.rally++; const sum = P.you + P.papa, laugh = !P.laughed && sum >= 2, hard = Math.hypot(f.v.x, f.v.z) / 9; if (laugh) { P.laughed = true; H.move('laugh'); g.sound.hush(); g.say('S28.x_general.2'); point(true, true); } else if (Math.random() < 0.1 + 0.3 * clamp(hard - 0.6) + P.rally * 0.1) point(true); else { f.by = 'x_general'; P.his = true; P.wait = Math.max(0.28, 0.75 - P.rally * 0.08); g.sound.play('catch', V(c.x, c.y, c.z), 0.6); H.move('stand'); } return; }
    if (f.done || f.state === 'rest') point(f.by === 'you' ? false : false);
  }
  function toss(f: Flyer) { f.state = 'fly'; f.t = 0; f.done = false; f.side = 'right'; f.hand = null; f.by = 'x_general'; { /* out of his hand */ const q = h.his.hand('right'); f.p = { x: q.x, y: Math.max(0.9, q.y), z: q.z }; } f.v = lob(f.p, { x: g.you.pos.x - 0.1, y: 1.15, z: g.you.pos.z - 0.1 }, 3.4 + P.rally * 0.55 + (P.you + P.papa) * 0.25, f.g); g.sound.play('throw', V(f.p.x, f.p.y, f.p.z), 0.7); }
  function point(you: boolean, laugh = false) { const f = P.f!; if (you) P.you++; else P.papa++; f.done = true; if (you) { f.by = 'x'; f.v = { x: 0.3, y: 0.6, z: 0.2 }; } const q = f; setTimeout(() => undefined, 0); g.sound.play('ball_floor', V(f.p.x, 0.1, f.p.z), 0.6); P.f = null; P.wait = 1.5; q.never = true; q.t = 20; if (!laugh) g.say(you ? (P.you === 2 && !P.laughed ? 'S28.x_nora.23' : 'S28.x_nora.19') : 'S28.x_nora.20'); else g.talk('S28.x_nora.24'); }
  void camera; void CHAIR; return S;
};
