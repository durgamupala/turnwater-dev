import * as THREE from 'three';
import type { Use } from '../contract';
import type { Fingers, MakeScene } from '../game';
import { Answers, face, Fade, Later, near, Radio, snowfall, V } from './s15_kit';
/* S20, "SHE'S NINE". After whole_game/changes/s15_20.md. No goal. You fold the scarf while he speaks (a thumb slides down: one fold). ASK lights up, and you don't ask.
   "I only got one." lights up, and it comes out as something else. He goes. At home the snowball in the tin cup has become water. The knob: nobody has to touch it. */
export const make: MakeScene = (g) => {
  const he = g.people.get('x_general')!, you = g.you.pos, later = new Later(), fade = new Fade(g, 1.1), own: THREE.Object3D[] = [], radio = new Radio(g, 300, -300, true); g.room('x_general', -1); g.still = true;
  const flakes = snowfall(160, () => g.cam.position); g.world.add(flakes.o); own.push(flakes.o); const h = new THREE.HemisphereLight(0xffe9d8, 0x8894a4, 0.9); g.world.add(h); own.push(h);
  let at = 0, part: 'speak' | 'ask' | 'answer' | 'no' | 'away' | 'home' = 'speak', fold = 0, foldK = 0, pressed = false, turned = 0, bed = 0; const from = new Map<number, number>(), answers = new Answers(() => { pressed = true; });
  const hands: Record<'left' | 'right', THREE.Vector3 | null> = { left: null, right: null }; const S = { over: false, hands, get phase() { return part; }, get fold() { return fold; },
    step: (dt: number) => {
      at += dt; later.step(dt); fade.step(dt); flakes.step(dt);
      if (part !== 'home') { g.sound.keep('wind', 0.3); you.set(0, 0, 46); g.still = true; if (g.thumbs.idle > 1) face(g, he.pos, dt, 1.6, part === 'speak' || part === 'no' ? -0.3 : -0.12); g.own = 1; he.look(V(you.x, 1.62, you.z)); if (part !== 'away') { he.pos.set(0.3, 0, 48.1); he.yaw = Math.PI; }
        /* the scarf: each time a thumb slides down it is folded once more, twice at most */ for (const f of g.thumbs.fingers) { const y = from.get(f.id); if (y === undefined || f.y < y) from.set(f.id, f.y); else if (f.y - y > 55 && fold < 2) { fold++; from.set(f.id, 1e9); g.sound.play('cloth', you, 0.5); } } foldK += (fold - foldK) * Math.min(1, dt * 4); const c = Math.sin(g.you.yaw), k = Math.cos(g.you.yaw), p = V(you.x + c * 0.46, 1.2, you.z + k * 0.46), o = g.find('scarf')!, w = 0.5 / 2 ** Math.min(1, foldK), d = 1 / 2 ** Math.max(0, foldK - 1); o.position.copy(p); o.rotation.set(0.15, g.you.yaw, 0); o.scale.set(1 / 2 ** Math.min(1, foldK), 1 + foldK * 1.1, d); hands.left = V(p.x + k * w / 2, p.y - 0.03, p.z - c * w / 2); hands.right = V(p.x - k * w / 2, p.y - 0.03, p.z + c * w / 2); }
      if (part === 'speak') { if (at < 5 && !fold) g.goal = null; if (at > 1.8) g.talk('S20.x_general.1', 'S20.x_general.2'); if (at > 4 && g.quiet && g.said.has('S20.x_general.2')) go('ask'); }
      if (part === 'ask') { if (at > 9 && !pressed) pressed = true; if (pressed) { g.talk('S20.you.1', 'S20.you.2', 'S20.x_general.3'); if (at > 2 && g.quiet && g.said.has('S20.x_general.3')) { pressed = false; go('answer'); } } }
      if (part === 'answer') { if (at > 0.8 && !answers.on && !pressed) answers.show(['I only got one.']); if (at > 11 && !pressed) { answers.hide(); pressed = true; } if (pressed) { answers.hide(); go('no'); /* he looks at you hopefully; you look down */ } }
      if (part === 'no') { if (at < 2.4 && g.thumbs.idle > 0.3) g.eye.pitch += (-0.32 - g.eye.pitch) * Math.min(1, dt * 2); if (at > 2.2) g.talk('S20.you.3'); if (at > 6.5) g.talk('S20.you.4'); if (at > 8 && g.quiet && g.said.has('S20.you.4')) { go('away'); later.in(1.4, () => g.talk('S20.x_general.4')); } }
      if (part === 'away') { if (at > 4.6) { he.reach.left = null; he.reach.right = V(he.pos.x + Math.sin(he.yaw) * 0.22, 1.2, he.pos.z + Math.cos(he.yaw) * 0.22); g.go('x_general', he.pos.z < 51 ? 1.2 : 2.6, 90, 0.62, dt); he.look(V(he.pos.x, 1, 90)); } else he.look(V(you.x, 1.5, you.z)); if (at > 17 && !fade.on) fade.to(() => { g.find('scarf')!.position.y = -30; hands.left = hands.right = null; radio.enter(); g.sound.keep('wind', 0); part = 'home'; at = 0; }); }
      if (part === 'home') { g.sound.keep('hum', turned ? 0.35 : 0); radio.on(!!turned); if (g.thumbs.idle > 0.8) { /* first the cup, then the knob */ g.eye.yaw += ((at < 4.5 ? -0.3 : 0) - g.eye.yaw) * Math.min(1, dt * 1.6); g.eye.pitch += (-0.24 - g.eye.pitch) * Math.min(1, dt * 1.6); } if (turned) { turned += dt; if (turned > 1.4) g.talk('S20.x_radio.1'); if (turned > 6.5 && g.quiet) bed += dt; } else if (at > 16) bed += dt; if (bed) { g.dark = Math.min(1, bed * 0.45); if (g.dark >= 1) S.over = true; } }
    },
    uses: (): Use[] => [
      { id: 'x_general', deed: 'ASK', at: V(you.x, 1.4, you.z), reach: 9, on: () => part === 'ask' && at > 0.7 && !pressed, act: () => { pressed = true; at = 0; } },
      { id: 'knob', deed: 'TURN', at: V(you.x, you.y + 1.3, you.z), reach: 9, on: () => part === 'home' && at > 4 && !turned && !bed, act: () => { turned = 0.01; g.sound.play('close', undefined, 0.5); } } ],
    robot: (_dt: number, r: Fingers) => { const u = S.uses().find((q) => q.on()); if (answers.on && at > 2) { answers.take(0); return; } if (u && at > 2) { u.act(); return; } if (part === 'speak' && fold < 2 && at > 1) { if (!r.down('right')) r.press('right'); for (const f of g.thumbs.fingers) g.thumbs.move(f.id, f.x, f.y + 3, g.h.t); if (fold === 1 && from.size === 1 && at > 2.5) { r.lift('right'); from.clear(); } } else { r.lift('left'); r.lift('right'); } },
    free: () => { answers.hide(); for (const o of own) o.removeFromParent(); flakes.o.geometry.dispose(); (flakes.o.material as THREE.Material).dispose(); radio.free(); g.find('scarf')?.scale.setScalar(1); g.sound.keep('hum', 0); g.sound.keep('wind', 0); } };
  function go(p: typeof part) { part = p; at = 0; } void near; return S;
};
