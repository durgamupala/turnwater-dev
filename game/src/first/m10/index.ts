import { homes } from '../m1/calm';
import { fewer } from '../fewer';
import { plain } from '../plain';
import { near } from '../near';
import { chosen, far } from '../../foot/weigh';
import { lite } from '../lite';
import { signs } from '../around';
import { CHAT } from './chat';
import * as THREE from 'three';
import { OUTDOORS } from '../../inch/places/light';
import type { Kit, Mission, Stage } from '../missions';
import { setMood } from '../mood';
import type { Town } from '../town';
import type { Siege } from '../wall';
import { NightLook } from './look';
import { rules } from './rules';
import { MORNING, NIGHT } from './sky';
/* Mission 10 plays in the town of mission 1. It borrows the street as it stands, sets it to its first state when it begins, and gives it back when it leaves. */
const TOWN = ['siege', 'town_life', 'shops'];
export const mission: Mission = { n: 10, name: 'The lit window', first: 'p_10_post', sky: NIGHT, async make(k: Kit) { const { S, world, scene, view, film } = k, M = rules(S, k), first = () => (window as never as { first?: { m1: { town: Town | null; siege: Siege }; yaw: number; pitch: number; set(y: number, p: number): void } }).first, look = new NightLook(M, S, view, world); look.load(); let gate = 'whole', dawn = false, inTown = false; (window as never as { m10: unknown }).m10 = M;
  const light = () => { film.sun.color.setRGB(0.62, 0.77, 1); film.all.intensity = dawn ? 1.1 : 0.5; view.air = dawn ? 0.35 : 0.085; view.lit(dawn ? [0.8, 0.55, 0.38] : [0.10, 0.13, 0.19]); if (dawn) film.sun.color.setRGB(1, 0.74, 0.5); };
  const start = S.start.bind(S); S.start = (p) => { const on = String(p).startsWith('p_10_'); if (on) { const m = first()?.m1; if (m) { M.town = m.town; M.siege = m.siege; } if (p === 'p_10_post') { world.mend(); M.town?.mend(); for (const g of Object.values(view.works)) g!.removeFromParent(); view.works = {}; S.works = {}; gate = 'whole'; S.postern.want = 0; world.standUp(false); } } start(p); if (on) first()?.set(S.you.yaw, S.you.pitch); };
  const stage: Stage = { group: look.group, light, update(dt) { world.root.visible = true; for (const c of scene.children) if (TOWN.includes(c.name)) c.visible = true; inTown = true;
    if (M.gate !== gate) { gate = M.gate; if (gate === 'down') { if (!world.open) world.blow(); world.gateSolid.off = true; if (view.works.gate) view.works.gate.visible = false; } if (gate === 'shut') { if (world.open) { if (!view.works.gate) view.build('gate', true); view.works.gate!.visible = true; } for (const s of S.solids.list) if (s.id === 'gate') s.off = false; } }
    const d = M.light === 'dawn'; if (d !== dawn) { dawn = d; OUTDOORS.S6 = d ? MORNING : NIGHT; film.set('S6'); setMood(film); light(); } if (M.turn) { first()?.set(M.turn.yaw, M.turn.pitch); M.turn = null; } look.update(dt * S.slow); },
    leave() { view.air = 1; view.lit(null); dawn = false; if (inTown) { M.clean(S); world.mend(); M.town?.mend(); for (const g of Object.values(view.works)) g!.removeFromParent(); view.works = {}; S.works = {}; } gate = 'whole'; M.light = 'dark'; } };
  return stage; } };
/* people by the way, names over the signs, doors that answer */ { const make = mission.make.bind(mission); mission.make = async (k: Kit) => { const o = await make(k), S = k.S; { /* at night half the grass is as thick */ const t = (k.film as never as { scene: { getObjectByName(n: string): { userData: { share?: number } } | undefined } }).scene.getObjectByName('turf'); let goods = 0; const up = o.update; o.update = (dt: number) => { if (goods < 200 && goods++ % 20 === 0) { /* small goods inside houses are not drawn from the far end of the street. Here, since the rooms behind the lane are built after the mission */ (k.film as never as { scene: THREE.Scene }).scene.traverse((q) => { if (/^(yard_things|thing_ground|counter|brass|good_|find_|photo_front)/.test(q.name) && (q as THREE.Mesh).isMesh && !chosen(q)) far(q as THREE.Mesh, { to: /^(yard|thing)/.test(q.name) ? 16 : 26, cast: q.castShadow ? 14 : undefined }); }); } if (t) t.userData.share = S.phase.startsWith('p_10_') ? 0.35 : 1; up?.call(o, dt); }; } const town = await lite((k.film as never as { scene: THREE.Scene }).scene, { not: /crowd|hand/, seen: true, shade: true }); const light = await lite(o.group, { shade: true }), up = o.update; o.update = (dt: number) => { up?.call(o, dt); const c = (window as never as { first?: { cam: { position: never } } }).first?.cam; if (c) { light.update(c.position); town.update(c.position); }; }; near(S, 'p_10_', CHAT, ['p_10_who', 'p_10_lies', 'p_10_recipe', 'p_10_zora']); /* fewer shells and attackers, houses safe */ fewer(S, 'p_10_', { own: ['', 'rush', 'creep'], homes: homes(() => (window as never as { first?: { m1: { town: null } } }).first?.m1.town ?? null), over: (p) => /trap|follow|end/.test(p), search: /trap/ }); plain(S, 10); signs(S, 'p_10_', [[/wall/, 'The wall'], [/ladder/, 'Ladder'], [/gate/, 'Away'], [/door/, 'Their door'], [/Zora/, 'Zora'], [/window/, 'Attic'], [/Follow/, 'Her'], [/Talk/, 'Talk'], [/notebook/, 'The reader']]); return o; }; }
