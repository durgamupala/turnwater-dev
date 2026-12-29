import * as THREE from 'three';
import type { Game } from '../../game';
import { alive } from '../../moves/things';
import { Chat, type Step } from './chat';
import { EndLine } from './glass';
import { PLACE, Radio } from './radio';
import { Stage, V } from './stage';
/* An evening at the kitchen table with the old signal radio: what is said before, then the knob until you have found her, then what is said with her, then black. S10 and both halves of S14 are this. */
export function night(g: Game, o: { before: Step[]; /** the needle stands on her already */ found?: boolean; /** the first time she is heard for half a word and gone again: so one turns back by oneself */ slips?: boolean; her: Step[]; after?: () => void; end: string; maia?: boolean }) {
  const s = new Stage(g, 'x_evening'), chat = new Chat(g), last = new EndLine(), at0 = V(12.4, 1.055, 10.72), radio = new Radio(g, s, at0, 0), ma = g.people.get('maia'); s.hard('radio_close', at0.x, at0.z, at0.y, [0.43, 0.28, 0.23], { kind: 'loose' }); for (const id of ['plate', 'plates', 'bowl', 'bowl1', 'bowl2', 'bowl3', 'bowl4', 'four_bowls', 'pan', 'pot_table']) { const q = g.find(id); if (q && q.name.match(/bowl|plate/)) q.visible = false; }
  const lamp = new THREE.PointLight(0xffc987, 5, 7, 1.6); lamp.position.set(12.4, 2.3, 10.6); if (!('lamp' in (g.places.get('kitchen') ?? {}))) g.world.add(lamp); const moon = g.find('small_moon'); void moon;
  if (ma && o.maia !== false) { const him = alive(ma); g.room('maia', -9); if (him) him.sitOn(13.12, 10.6, -Math.PI / 2, undefined, true, { x: 13.18, z: 10.6, yaw: -Math.PI / 2 }); else ma.move('sit'); }
  if (g.find('front_door')) { g.open('front_door', false, true); const e = g.edge.get('front_door'); if (e) e.off = false; } g.still = true; g.own = 1; g.eye.yaw = Math.PI; g.eye.pitch = -0.2; g.noSend = true; let at = 0, band = 0, helped = 0, slip = o.slips ? 0 : 9; chat.begin(o.before);
  const S = { over: false, phase: 'before' as 'before' | 'turn' | 'her' | 'black', next: undefined as undefined | `S${number}`,
    step: (dt: number) => { at += dt; const go = (p: typeof S.phase) => { S.phase = p; at = 0; }; g.own = 1; chat.step(dt); radio.step(dt, S.phase !== 'turn');
      if (S.phase === 'before' || S.phase === 'her') { /* you look at whoever speaks */ if (S.phase === 'before') { const T = g.talker === 'maia' && ma ? Math.atan2(ma.pos.x - g.you.pos.x, ma.pos.z - g.you.pos.z) : Math.PI, d = Math.atan2(Math.sin(T - g.eye.yaw), Math.cos(T - g.eye.yaw)); if (g.thumbs.idle > 0.8) g.eye.yaw += d * Math.min(1, dt * 3); } }
      if (S.phase === 'before' && chat.done) { radio.begin(); if (o.found) { radio.v = 0.68; go('her'); g.afar = at0; chat.begin(o.her); } else go('turn'); }
      else if (S.phase === 'turn') { /* the words stay as long as he looks for it; after a while Maia takes the knob and leaves him the last bit */ g.goal = radio.rest > 4 ? 'Slide your right thumb to turn the knob' : 'Find the voice'; if (at > 15 && !helped && radio.still === 0) { helped = 0.001; if (ma && o.maia !== false && !o.found) g.talk('S10.maia.8'); } { /* never long without a scrap of a voice, and louder on her side of the scale */ const c = at % 3; g.sound.keep('murmur', c > 2.1 && radio.reading < 0.3 ? 0.12 + 0.5 * Math.max(0, 1 - Math.abs(radio.v - PLACE.her) * 2) : 0); } if (helped > 0 && helped < 1.8) { helped += dt; const to = PLACE.her - 0.055; if (helped > 0.8) radio.v += (to - radio.v) * Math.min(1, dt * 4); if (helped >= 1.8) slip = 9, radio.there = true; } else if (helped >= 1.8 && at > 30) radio.v += (PLACE.her - radio.v) * Math.min(1, dt * 0.8); if (radio.reading > 0.7) { band += dt; if (band > 0.8) { g.afar = at0; g.talk('S10.names.1'); } } if (slip === 0 && Math.abs(radio.v - PLACE.her) < 0.04) { slip = 0.001; radio.there = false; g.afar = at0; g.talk('S10.nora.0'); } else if (slip > 0 && slip < 9) { slip += dt; if (slip > 1.1) { slip = 9; radio.there = true; } } if (radio.found) { g.goal = null; g.sound.keep('murmur', 0); g.sound.hush('x_names'); g.afar = at0; go('her'); chat.begin(o.her); } }
      else if (S.phase === 'her') { g.sound.keep('radio', 0.16); if (chat.done && at > 1) { g.sound.play('step', at0, 0.5); g.sound.keep('radio', 0); radio.end(); go('black'); o.after?.(); } }
      else if (S.phase === 'black') { g.dark = Math.min(1, at / 1.2); if (at > 2) last.show(o.end); if (at > 5) S.over = true; } },
    uses: () => chat.uses, things: () => s.list,
    robot: (_dt: number, r: { turn: (y: number) => boolean; lift: (s: 'left' | 'right') => void; down: (s: 'left' | 'right') => boolean }) => { chat.robot(); if (S.phase === 'turn' && radio.still < 0.05) r.turn(g.eye.yaw + (radio.v < PLACE.her ? -0.05 : 0.05)); else if (r.down('right')) r.lift('right'); },
    free: () => { g.sound.keep('murmur', 0); chat.free(); last.free(); radio.end(); g.sound.keep('radio', 0); g.world.remove(lamp); lamp.dispose(); g.afar = null; s.free(); } };
  return S;
}
