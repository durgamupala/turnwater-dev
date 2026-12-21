import * as THREE from 'three';
import { kick } from '../juice';
import { loadModel } from '../assets';
import type { Terrain } from '../world/terrain';
import type { DayCycle } from '../world/daycycle';
import { CAMP } from '../world/camp';

// Chapter "Ripple" (id ch3; played after the storm, mission doc ch3 adapted for launch 21 Dec). The storm gave the band
// its first fire. You hold a Ripple stone: set it on one of three places the band could carry that fire (the river bend,
// the open plain, the high ground) and watch fifty years play out in about a minute: the sun streaks round, the camp
// grows from frozen pipeline models, the year counts up with what happens. Then Keep that future or Rewind and try
// another (three stones). What the storm taught them (tw.choices.ch4: wood_store / clay_pit / old_tree) carries in:
// it adds its own invention, beat and models to every future. Keep fires tw:complete {id:'ch3', outcome: site}.
export type Site = 'river' | 'plain' | 'high';
export type Storm = 'wood_store' | 'clay_pit' | 'old_tree';
const NAMES: Record<Site, string> = { river: 'RIVER BEND', plain: 'OPEN PLAIN', high: 'HIGH GROUND' };
const YEARS = 50, SECS = 36;   // fifty years in about half a minute (FAST = x4)
// goats are PRELAUNCH (mid/far only, launch calls 20 Dec): they graze 30 m+ out, beyond the 19 m camera orbit

/** what the storm in chapter 4 left the band with (saved by the story flow); ?storm= overrides for tests */
export function stormChoice(): { kind: Storm; played: boolean } {
  const q = new URLSearchParams(location.search).get('storm');
  if (q === 'wood_store' || q === 'clay_pit' || q === 'old_tree') return { kind: q, played: true };
  try { const c = JSON.parse(localStorage.getItem('tw.choices') ?? '{}').ch4; if (c === 'wood_store' || c === 'clay_pit' || c === 'old_tree') return { kind: c, played: true }; } catch { /* private mode */ }
  return { kind: 'old_tree', played: false };
}

/** the three places, found on the real landform (flat, dry, open ground; one by the water, one high, one far from both) */
export function rippleSites(T: Terrain) {
  const flat = (x: number, z: number, r: number) => { let lo = 1e9, hi = -1e9; for (let a = 0; a < 8; a++) { const h = T.heightAt(x + Math.cos(a * 0.785) * r, z + Math.sin(a * 0.785) * r); lo = Math.min(lo, h); hi = Math.max(hi, h); } return hi - lo; };
  const wet = (x: number, z: number) => T.waterAt(x, z) > -Infinity;
  const woods = (x: number, z: number, r: number) => { let w = T.coverAt(x, z).woods; for (let a = 0; a < 6; a++) w = Math.max(w, T.coverAt(x + Math.cos(a * 1.047) * r, z + Math.sin(a * 1.047) * r).woods); return w; };
  const nearWater = (x: number, z: number) => { let best = 1e9; for (let d = 6; d <= 40; d += 3) for (let a = 0; a < 16; a++) { const px = x + Math.cos(a * 0.3927) * d, pz = z + Math.sin(a * 0.3927) * d; if (wet(px, pz)) { best = Math.min(best, d); } } return best; };
  type C = { x: number; z: number; y: number; fl: number; w: number; wd: number };
  const cand: C[] = [], lim = T.half - 60;
  for (let d = 55; d <= 420; d += 15) for (let a = 0; a < 48; a++) {
    const x = CAMP.x + Math.cos(a / 48 * 6.283) * d, z = CAMP.z + Math.sin(a / 48 * 6.283) * d;
    if (Math.abs(x) > lim || Math.abs(z) > lim || wet(x, z)) continue;
    const fl = flat(x, z, 9); if (fl > 2.2) continue; const w = woods(x, z, 10); if (w > 0.25) continue;
    cand.push({ x, z, y: T.heightAt(x, z), fl, w, wd: nearWater(x, z) });
  }
  const far = (c: C, from: C[]) => from.every((o) => Math.hypot(c.x - o.x, c.z - o.z) > 90);
  const pick = (score: (c: C) => number, taken: C[]) => cand.filter((c) => far(c, taken)).reduce<C | null>((b, c) => (!b || score(c) < score(b) ? c : b), null);
  const taken: C[] = [];
  const river = pick((c) => (c.wd > 22 || c.wd < 9 ? 50 : 0) + (c.fl > 1.6 ? 50 : 0) + c.fl * 3 + c.w * 10 + Math.hypot(c.x - CAMP.x, c.z - CAMP.z) * 0.02, taken)!; taken.push(river);
  const high = pick((c) => -c.y + c.fl * 4 + c.w * 10 + (c.wd < 30 ? 20 : 0), taken)!;   // in the Tweed valley: a shelf ~75 m above the floor, ~350 m west taken.push(high);
  const plain = pick((c) => (c.fl > 1.6 ? 50 : 0) + c.fl * 6 + c.w * 20 - Math.min(c.wd, 80) * 0.1 + Math.abs(c.y - river.y) * 0.3 + Math.hypot(c.x - CAMP.x, c.z - CAMP.z) * 0.02, taken)!;
  const v = (c: C) => new THREE.Vector3(c.x, c.y, c.z);
  // the water's edge nearest the river site (for traps and the dugout)
  let edge = v(river), bd = 1e9; for (let d = 6; d <= 30; d += 1.5) for (let a = 0; a < 32; a++) { const px = river.x + Math.cos(a / 32 * 6.283) * d, pz = river.z + Math.sin(a / 32 * 6.283) * d; if (wet(px, pz) && d < bd) { bd = d; edge = new THREE.Vector3(px, T.heightAt(px, pz), pz); } }
  return { river: v(river), plain: v(plain), high: v(high), edge };
}

interface Beat { year: number; line?: string; put?: [string, number, number, number?][]; drop?: number; shake?: boolean }   // put: [id, angle, dist, yaw] around the site
interface Future { beats: Beat[]; title: string; people: number; invented: string[]; ama: string }

function future(site: Site, storm: Storm): Future {
  const base: Record<Site, Future> = {
    river: { title: 'The people of the bend', people: 41, invented: ['woven fish traps', 'fish smoked to last the winter'],
      ama: 'Ama lived to fifty-eight. When she was old, she told the children about a walker who came out of the storm.',
      beats: [
        { year: 0, line: 'Year 0. The fire is carried down to the river bend.', put: [['stone_fire_pit', 0, 0], ['hide_tent', 2.4, 6.5]] },
        { year: 4, line: 'Year 4. Fish hang in the smoke and keep for days.', put: [['drying_rack_fish', 1.2, 6.5]] },
        { year: 9, line: 'Year 9. Ama weaves a basket the fish swim into and cannot leave.', put: [['fish_trap', 0, -1], ['reed_basket', 0.6, 2.6]] },
        { year: 15, line: 'Year 15. More children than the band has ever had.', put: [['hide_tent', 3.6, 7.5]] },
        { year: 21, line: 'Year 21. A log hollowed by fire carries two across.', put: [['era1_dugout_oak', 5, -1]] },
        { year: 28, put: [['fish_trap', -3.5, -1], ['drying_rack_fish', 0.2, 7.5]] },
        { year: 34, line: 'Year 34. The river rises in the night. A tent is lost; the fire is not.', drop: 1, shake: true },
        { year: 40, line: 'Year 40. They rebuild on higher posts, further from the water.', put: [['hide_tent', 4.8, 8]] },
        { year: 47, line: 'Year 47. Other bands come down the river to trade for smoked fish.', put: [['reed_basket', 0.9, 3.1], ['water_skin', -0.5, 2.4]] },
      ] },
    plain: { title: 'The herders of the plain', people: 52, invented: ['herding goats', 'windbreaks against the open wind'],
      ama: 'Ama lived to sixty-three. When she was old, she still counted the herd every dusk, and told the children about the walker.',
      beats: [
        { year: 0, line: 'Year 0. The fire is carried out onto the open plain.', put: [['stone_fire_pit', 0, 0], ['hide_tent', 2.4, 6.5]] },
        { year: 3, line: 'Year 3. The wind out here never stops. They learn to break it.', put: [['windbreak_hide', 0.3, 7.5]] },
        { year: 9, line: 'Year 9. A young goat follows the smoke home, and stays.', put: [['wild_goat', -1.4, 30]] },
        { year: 15, line: 'Year 15. Goats that stay are milk that stays.', put: [['wild_goat', -1.15, 33], ['hide_tent', 3.6, 7.5], ['windbreak_brush', 1.0, 8.5]] },
        { year: 22, line: 'Year 22. The first herd: nobody hunts on an empty belly again.', put: [['wild_goat', -1.65, 31], ['wild_goat', -1.3, 36]] },
        { year: 29, line: 'Year 29. Wild seed, ground between stones, makes a food that keeps.', put: [['quern', 0.5, 2.4]] },
        { year: 36, line: 'Year 36. A hard winter. The herd carries them through it.', shake: true, put: [['drying_rack', 1.9, 8]] },
        { year: 43, line: 'Year 43. The camp is too big to move. It becomes a place.', put: [['hide_tent', 4.8, 8], ['reed_basket', 1.3, 3]] },
      ] },
    high: { title: 'The watchers on the high ground', people: 34, invented: ['the fire drill: fire made by hand', 'signal fires'],
      ama: 'Ama lived to sixty-six. She was the first to make fire with her own hands, and she told the children about the walker.',
      beats: [
        { year: 0, line: 'Year 0. The fire is carried up to the high ground.', put: [['stone_fire_pit', 0, 0], ['hide_tent', 2.4, 6.5]] },
        { year: 4, line: 'Year 4. Cold up here. Every hand keeps the fire.', put: [['windbreak_brush', 0.4, 7.5]] },
        { year: 10, line: 'Year 10. From the top they see smoke: another band, far off.', put: [['hide_tent', 3.6, 7.5]] },
        { year: 17, line: 'Year 17. Stone is better up here. The knapping never stops.', put: [['knapping_kit', 1.2, 5.5]] },
        { year: 25, line: 'Year 25. A fire lit on the edge answers the far smoke. They are not alone.', put: [['windbreak_hide', -0.6, 8]] },
        { year: 33, line: 'Year 33. Ama spins a stick on wood until it smokes. Fire, made by hand.', put: [['era1_pump_drill', 0.8, 2.4]], shake: true },
        { year: 41, line: 'Year 41. Fire can never be lost again.', put: [['hide_tent', 4.8, 8]] },
        { year: 47, put: [['reed_basket', 1.0, 3], ['water_skin', -0.6, 2.3]] },
      ] },
  };
  const f = base[site];
  const add: Record<Storm, { beat: Beat; invented: string }> = {
    wood_store: { invented: 'a woodpile cut before every winter', beat: { year: 6, line: 'Year 6. The storm burned their winter wood. Never again: a store is cut every autumn.', put: [['wood_store', -0.5, 9]] } },
    clay_pit: { invented: 'fire carried in baked clay', beat: { year: 6, line: 'Year 6. Embers travel in the baked bowls. A move never loses the fire.', put: [['clay_bowl_fired', 0.2, 1.6], ['clay_bowl_fired', 2.4, 1.7], ['clay_bowl_fired', 4.4, 1.6]] } },
    old_tree: { invented: 'fire keepers, day and night', beat: { year: 6, line: 'Year 6. They remember the burning tree. Someone guards the fire every night, and leaves it gifts.', put: [['offering_stone', -2.2, 6]] } },
  };
  const a = add[storm];
  return { ...f, invented: [a.invented, ...f.invented], beats: [...f.beats, a.beat].sort((x, y) => x.year - y.year) };
}

type Phase = 'choose' | 'lapse' | 'result' | 'kept';
export class RippleChapter {
  group = new THREE.Group(); camera: THREE.Camera | null = null; phase: Phase = 'choose'; site: Site | null = null; stones = 3; tried: Site[] = [];
  sites: Record<Site, THREE.Vector3>; edge: THREE.Vector3; storm = stormChoice(); fast = false;
  private year = 0; private beatI = 0; private built: { obj: THREE.Object3D; t: number; s: number }[] = []; private t = 0; private orbit = 0;
  private fire = new THREE.PointLight(0xff9a50, 0, 28, 2); private pins: HTMLDivElement[] = []; private hud = document.createElement('div'); private hudKey = '';
  private yearEl = document.createElement('div'); private lineEl = document.createElement('div'); private fastBtn = document.createElement('button'); private card = document.createElement('div');
  private dayK = { speed: 0, quant: 48, hour: 0 }; private ringEls: THREE.Mesh[] = [];
  constructor(private terrain: Terrain, private day: DayCycle | null, private ev: () => number) {
    const s = rippleSites(terrain); this.sites = { river: s.river, plain: s.plain, high: s.high }; this.edge = s.edge;
  }
  static async load(terrain: Terrain, day: DayCycle | null, ev: () => number) {
    const c = new RippleChapter(terrain, day, ev); c.group.add(c.fire);
    addEventListener('tw:stay', () => { if (c.phase === 'kept') c.released = true; });
    // models used by every future, warmed so the first beats don't hitch
    await Promise.all(['stone_fire_pit', 'hide_tent'].map((id) => loadModel(id).catch(() => null)));
    const css = (e: HTMLElement, s: Partial<CSSStyleDeclaration>) => Object.assign(e.style, s);
    css(c.hud, { position: 'fixed', left: 'calc(16px + env(safe-area-inset-left))', top: 'calc(14px + env(safe-area-inset-top))', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6', maxWidth: '70vw' });
    css(c.yearEl, { position: 'fixed', left: '0', right: '0', bottom: 'calc(24% + env(safe-area-inset-bottom))', textAlign: 'center', color: '#ffe7b8', font: '750 34px system-ui', letterSpacing: '.18em', textShadow: '0 2px 18px #000, 0 0 2px #000', pointerEvents: 'none', zIndex: '5', opacity: '0', transition: 'opacity .4s' });
    css(c.lineEl, { position: 'fixed', left: '7vw', right: '7vw', bottom: 'calc(13% + env(safe-area-inset-bottom))', textAlign: 'center', color: '#f6eedf', font: '560 16px/1.45 system-ui', textShadow: '0 2px 12px #000, 0 0 3px #000', pointerEvents: 'none', zIndex: '5', opacity: '0', transition: 'opacity .35s' });
    c.fastBtn.textContent = 'FAST';
    css(c.fastBtn, { position: 'fixed', right: 'calc(12px + env(safe-area-inset-right))', top: 'calc(70px + env(safe-area-inset-top))', width: '58px', height: '58px', borderRadius: '50%', border: '2px solid rgba(255,220,150,0.8)', background: 'rgba(40,30,10,0.35)', color: '#ffe9c0', font: '650 12px system-ui', zIndex: '5', touchAction: 'none', display: 'none' });
    c.fastBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); c.fast = !c.fast; c.fastBtn.style.background = c.fast ? 'rgba(200,150,60,0.55)' : 'rgba(40,30,10,0.35)'; });
    css(c.card, { position: 'fixed', left: '50%', top: '50%', transform: 'translate(-50%,-50%)', width: 'min(88vw,400px)', maxHeight: '84vh', overflow: 'auto', boxSizing: 'border-box', padding: '22px 20px 18px', borderRadius: '20px',
      background: 'rgba(10,12,14,.78)', border: '1px solid rgba(255,230,190,.22)', color: '#efe6d4', font: '15px/1.45 system-ui', textAlign: 'center', zIndex: '12', display: 'none', WebkitBackdropFilter: 'blur(10px)', backdropFilter: 'blur(10px)' } as any);
    c.card.addEventListener('pointerdown', (e) => e.stopPropagation());
    // story / end cards (flow.ts .fl) sit over the scene while the loop is paused: hide the chapter's own HUD under them in CSS
    const st = document.createElement('style'); st.textContent = 'body:has(.fl) .rp{visibility:hidden!important}'; document.head.append(st);
    for (const e of [c.hud, c.yearEl, c.lineEl, c.fastBtn]) e.classList.add('rp');
    c.hud.style.visibility = 'hidden'; document.body.append(c.hud, c.yearEl, c.lineEl, c.fastBtn, c.card);
    for (const k of ['river', 'plain', 'high'] as Site[]) {
      const d = document.createElement('div'); d.dataset.site = k; d.className = 'rp';
      css(d, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe9c0', font: '650 13px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000, 0 0 3px #000', zIndex: '6', whiteSpace: 'nowrap', touchAction: 'none', padding: '14px 14px 22px', cursor: 'pointer' });
      d.innerHTML = `<span></span><i style="position:absolute;left:50%;bottom:0;width:1px;height:16px;background:rgba(255,233,192,.85)"></i>`;
      d.addEventListener('pointerdown', (e) => { e.stopPropagation(); c.choose(k); });
      document.body.append(d); c.pins.push(d);
      // a soft gold ring on the ground marks each place
      const ring = new THREE.Mesh(new THREE.RingGeometry(8, 9.2, 64), new THREE.MeshBasicMaterial({ color: new THREE.Color(2, 1.4, 0.6), transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      ring.rotation.x = -Math.PI / 2; ring.position.copy(c.sites[k]).add(new THREE.Vector3(0, 0.25, 0)); ring.userData.site = k; c.group.add(ring); c.ringEls.push(ring);
    }
    if (day) { c.dayK = { speed: day.speed, quant: day.quant, hour: day.hour }; day.hour = 16.5; day.update(0, true); }   // after the storm: a clear late afternoon
    return c;
  }

  /** set the Ripple stone on a place and run its fifty years */
  choose(k: Site) {
    if (this.phase !== 'choose' || this.stones <= 0) return; this.site = k; this.stones--; this.tried.push(k);
    this.gen++; this.phase = 'lapse'; this.year = 0; this.beatI = 0; this.t = 0; this.orbit = 0; kick(0.35, 'rgba(255,225,170,.5)');
    dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'ripple_stone', kind: k, x: this.sites[k].x, y: this.sites[k].y, z: this.sites[k].z } }));
    if (this.day) { this.day.speed = 24 / 5.4; this.day.quant = 8; }   // a day every 5.4 s, light re-filtered 8x per sky key
    this.fastBtn.style.display = 'block';
  }
  private async put(id: string, a: number, d: number, yaw?: number) {
    const S = this.sites[this.site!]; let x = S.x + Math.cos(a) * d, z = S.z + Math.sin(a) * d;
    if (d < 0) { const n = new THREE.Vector2(this.edge.x - S.x, this.edge.z - S.z).normalize(); x = this.edge.x - n.y * a - n.x * 0.6; z = this.edge.z + n.x * a - n.y * 0.6; }   // negative distance: on the water's edge, a = metres along the bank (traps, dugout)
    const gen = this.gen; this.pending++;
    const m = await loadModel(id).catch((e) => { console.warn('ripple: skip', id, e.message); return null; }); this.pending--;
    if (!m || this.phase === 'choose' || gen !== this.gen) return;   // a model from a future that was rewound in the meantime stays out
    const g = (m.root.clone(true) as THREE.Object3D); g.rotation.y = yaw ?? (d < 0 ? Math.atan2(S.x - x, S.z - z) + Math.PI / 2 : Math.atan2(S.x - x, S.z - z));
    const hw = Math.max(m.size.x, m.size.z) / 2; let gy = -Infinity;
    for (const [dx, dz] of [[0, 0], [hw, 0], [-hw, 0], [0, hw], [0, -hw]]) gy = Math.max(gy, this.terrain.heightAt(x + dx * 0.7, z + dz * 0.7));
    const planted = /windbreak|drying_rack|knapping/.test(id);
    g.userData.id = id; g.position.set(x, planted ? gy : gy - m.box.min.y - Math.min(0.04, hw * 0.05), z); g.scale.setScalar(0.001);
    if (m.gltf.animations.length) { const mx = new THREE.AnimationMixer(g); const clip = m.gltf.animations.find((c) => /graze|eat|idle/i.test(c.name)) ?? m.gltf.animations[0]; mx.clipAction(clip).play(); g.userData.mixer = mx; }
    g.traverse((o) => { if ((o as THREE.SkinnedMesh).isSkinnedMesh) o.frustumCulled = false; });
    this.group.add(g); this.built.push({ obj: g, t: 0, s: 1 }); if (id === 'stone_fire_pit') this.fire.position.set(x, gy + 1.6, z);
  }
  private say(line?: string) { if (!line) return; this.lineEl.textContent = line.replace(/^Year \d+\.\s*/, ''); this.lineEl.style.opacity = '1'; }
  private clear() { for (const b of this.built) { this.group.remove(b.obj); } this.built = []; this.fire.intensity = 0; }

  private showResult() {
    const f = future(this.site!, this.storm.kind); this.phase = 'result'; this.fastBtn.style.display = 'none'; this.yearEl.style.opacity = '0'; this.lineEl.style.opacity = '0';
    if (this.day) { this.day.speed = 0; this.day.quant = this.dayK.quant; this.day.hour = 17.2; this.day.update(0, true); }   // fifty years on, in the low gold light
    const left = this.stones, others = (['river', 'plain', 'high'] as Site[]).filter((s) => !this.tried.includes(s));
    const btn = 'display:flex;align-items:center;justify-content:center;width:100%;min-height:52px;border-radius:15px;font:650 15px system-ui;margin-top:10px;';
    this.card.innerHTML = `<div style="font:650 11.5px system-ui;letter-spacing:.38em;color:#e9b866">FIFTY YEARS ON \u00b7 ${NAMES[this.site!]}</div>
      <h2 style="margin:10px 0 4px;font:750 24px/1.2 system-ui;color:#fff6e4">${f.title}</h2>
      <div style="margin:10px 0;display:flex;justify-content:center;gap:22px"><div><b style="font:750 26px system-ui;color:#ffe7b8">${f.people}</b><div style="font-size:12px;opacity:.7">people</div></div>
        <div><b style="font:750 26px system-ui;color:#ffe7b8">${f.invented.length}</b><div style="font-size:12px;opacity:.7">things learned</div></div></div>
      <div style="text-align:left;margin:6px 4px 10px">${f.invented.map((i) => `<div>\u25c6 ${i}</div>`).join('')}</div>
      <p style="margin:8px 0 6px;color:#e8dfcd">${f.ama}</p>
      ${this.storm.played ? '' : '<p style="margin:4px 0;font-size:13px;opacity:.65">Play The Spark first and your storm choice changes every future.</p>'}
      <button data-a="keep" style="${btn}border:0;color:#1b1307;background:linear-gradient(180deg,#f3cf86,#d9a54a)">KEEP THIS FUTURE</button>
      ${left > 0 && others.length ? `<button data-a="rewind" style="${btn}border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.07);color:#efe6d4">Rewind \u00b7 ${left} stone${left > 1 ? 's' : ''} left</button>` : ''}`;
    this.card.style.display = 'block';
    this.card.querySelector('[data-a=keep]')!.addEventListener('click', () => this.keep());
    this.card.querySelector('[data-a=rewind]')?.addEventListener('click', () => this.rewind());
  }
  rewind() { if (this.phase !== 'result') return; this.card.style.display = 'none'; this.clear(); this.phase = 'choose'; this.site = null; kick(0.5, 'rgba(200,220,255,.55)');
    dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'ripple_rewind' } }));
    if (this.day) { this.day.speed = this.dayK.speed; this.day.hour = 16.5; this.day.update(0, true); } }
  keep() { if (this.phase !== 'result') return; this.card.style.display = 'none'; this.phase = 'kept'; for (const p of this.pins) p.style.display = 'none'; this.hudKey = '';
    if (this.day) { this.day.speed = this.dayK.speed; this.day.hour = 18.2; }
    setTimeout(() => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch3', outcome: this.site } })), 1600); }   // story flow (src/ui/flow.ts)
  /** after Keep the orbit holds behind the end card; Stay here (shell fires tw:stay) hands the player back on foot */
  released = false;
  /** model loads in flight, and which future they belong to (tests wait for pending = 0) */
  pending = 0; private gen = 0;
  /** where to stand after Stay here: 14 m out from the fire, on the bearing nearest 'from' whose sight line to the fire is clear */
  standPoint(from: THREE.Vector2) {
    const S = this.sites[this.site ?? 'plain'], a0 = Math.atan2(from.y - S.z, from.x - S.x); let best = new THREE.Vector2(S.x + Math.cos(a0) * 14, S.z + Math.sin(a0) * 14);
    for (let k = 0; k < 24; k++) { const a = a0 + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 0.26, p = new THREE.Vector2(S.x + Math.cos(a) * 14, S.z + Math.sin(a) * 14);
      const seg = new THREE.Line3(new THREE.Vector3(p.x, 0, p.y), new THREE.Vector3(S.x, 0, S.z)), q = new THREE.Vector3();
      const blocked = this.built.some((b) => b.s && /tent|rack|windbreak|wood_store|dugout/.test(b.obj.userData.id) && seg.closestPointToPoint(new THREE.Vector3(b.obj.position.x, 0, b.obj.position.z), true, q).distanceTo(new THREE.Vector3(b.obj.position.x, 0, b.obj.position.z)) < 3.2);
      if (!blocked) { best = p; break; } }
    return best;
  }
  /** bottom of the objective list on screen (its band, measured, so safe areas and font sizes count) */
  private hudBottom() { const r = this.hud.getBoundingClientRect(); return r.height ? r.bottom : 120; }
  /** test hook: run the current lapse to its end */
  finish() { if (this.phase === 'lapse') { this.t = SECS; } }

  update(dt: number, dtReal: number) {
    const e = Math.pow(2, -this.ev());
    const card = !!document.querySelector('.fl') || !(window as any).__ready; this.hud.style.visibility = card || this.phase !== 'choose' ? 'hidden' : 'visible';   // the objective list is for choosing; the year counter carries the lapse   // nothing over the story card (it opens at ready)
    if (this.phase === 'lapse' && this.site) {
      this.t += dtReal * (this.fast ? 4 : 1); this.year = Math.min(YEARS, (this.t / SECS) * YEARS);
      const f = future(this.site, this.storm.kind);
      while (this.beatI < f.beats.length && f.beats[this.beatI].year <= this.year) { const b = f.beats[this.beatI++];
        for (const [id, a, d, y] of b.put ?? []) void this.put(id, a, d, y);
        if (b.drop) { const tents = this.built.filter((x) => x.obj.userData.id === 'hide_tent' && x.s); const t = tents.pop() ?? this.built.find((x) => x.obj.position.distanceTo(this.sites[this.site!]) > 5); if (t) t.s = 0; }
        if (b.shake) kick(0.45); this.say(b.line); }
      this.yearEl.textContent = `YEAR ${Math.floor(this.year)}`; this.yearEl.style.opacity = '1';
      if (this.day) { this.day.speed = 24 / (this.fast ? 1.35 : 5.4); if (this.day.hour > 19.7 || this.day.hour < 6.4) { this.day.hour = 6.4; this.day.update(0, true); } }   // sunset cuts to sunrise: night and the dim dawn read near-black on phones
      if (this.year >= YEARS) this.showResult();
    }
    // models grow in (and a lost one shrinks away); animals graze
    for (const b of this.built) { b.t = Math.min(1, b.t + dtReal * 1.6); const k = b.s ? 1 - Math.pow(1 - b.t, 3) : Math.max(0.001, 1 - b.t);
      if (!b.s && b.t >= 1) b.obj.visible = false; b.obj.scale.setScalar(b.s ? Math.max(0.001, k) : k); (b.obj.userData.mixer as THREE.AnimationMixer | undefined)?.update(dt); }
    // the hearth glows when the light goes (display-relative, so exposure can't blow it out)
    const night = this.day ? THREE.MathUtils.clamp(1 - (this.day.hour > 6 && this.day.hour < 18.5 ? 1 : this.day.hour >= 18.5 && this.day.hour < 20.5 ? (20.5 - this.day.hour) / 2 : this.day.hour >= 5 && this.day.hour <= 6 ? this.day.hour - 5 : 0), 0, 1) : 1;
    this.fire.intensity = this.site && this.phase !== 'choose' && this.built.length ? 200 * (1 + 0.12 * Math.sin(this.t * 9)) * e * (0.15 + 0.85 * night) : 0;
    for (const r of this.ringEls) { const on = this.phase === 'choose' && !this.tried.includes(r.userData.site); r.visible = on || (this.phase === 'lapse' && r.userData.site === this.site && this.year < 2);
      (r.material as THREE.MeshBasicMaterial).color.setRGB(2 * e, 1.4 * e, 0.6 * e); (r.material as THREE.MeshBasicMaterial).opacity = 0.45 + 0.2 * Math.sin(performance.now() / 300);
      if (this.camera) r.scale.setScalar(this.phase === 'choose' ? Math.max(1, this.camera.position.distanceTo(r.position) / 160) : 1); }
    // pins over the three places while choosing (tried ones dimmed); at screen edges with an arrow when off view
    if (this.camera) (['river', 'plain', 'high'] as Site[]).forEach((k, i) => { const pin = this.pins[i];
      if (this.phase !== 'choose' || card) { pin.style.display = 'none'; return; }
      const p = this.sites[k].clone().add(new THREE.Vector3(0, 3, 0)).project(this.camera!); const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.7, cx = THREE.MathUtils.clamp(sx, -0.7, 0.7);
      pin.style.display = 'block'; pin.style.left = `${(cx * 0.5 + 0.5) * innerWidth}px`; pin.style.top = `${(-THREE.MathUtils.clamp(behind ? 0.1 : p.y, -0.55, 0.62) * 0.5 + 0.5) * innerHeight}px`;
      const tried = this.tried.includes(k); pin.style.opacity = tried ? '0.45' : '1';
      (pin.firstChild as HTMLElement).textContent = (edge && sx < 0 ? '\u2039 ' : '') + NAMES[k] + (tried ? ' \u2713' : '') + (edge && sx > 0 ? ' \u203a' : ''); });
    { const placed: [number, number][] = []; for (const pin of this.pins) { if (pin.style.display === 'none') continue; const x = parseFloat(pin.style.left); let y = parseFloat(pin.style.top);
      // labels stay below the objective list (top safe area + ~120 px; landscape put HIGH GROUND on it): too high = step down, not up
      const minY = this.hudBottom() + 46;   // pin y is the label's bottom edge (label ~40 px tall)
      y = Math.max(y, minY); for (let k = 0; k < 4 && placed.some(([px, py]) => Math.abs(px - x) < 120 && Math.abs(py - y) < 26); k++) y += y - 28 < minY ? 28 : -28;
      pin.style.top = `${y}px`; placed.push([x, y]); } }
    const step = this.phase === 'choose' ? 0 : this.phase === 'lapse' ? 1 : this.phase === 'result' ? 2 : 3, key = `${step}${this.stones}`;
    if (key !== this.hudKey) { this.hudKey = key; const mk = (i: number, t: string) => `${step > i ? '\u25c6' : '\u25c7'} ${t}`;
      this.hud.innerHTML = `RIPPLE \u00b7 ${'\u25cf'.repeat(this.stones)}${'\u25cb'.repeat(3 - this.stones)}<br>` + [mk(0, 'tap where the band carries the fire'), mk(1, 'watch fifty years'), mk(2, 'keep that future, or rewind')].join('<br>'); }
  }

  /** the chapter's own camera: a high view over all three places while choosing, a slow orbit over the chosen one while years pass.
   *  Returns false once a future is kept (the player walks again). */
  drive(cam: THREE.PerspectiveCamera, dtReal: number) {
    if (this.phase === 'kept' && this.released) return false;
    const T = this.terrain, P = Object.values(this.sites);
    if (this.phase === 'choose') {
      const C = P.reduce((m, p) => m.clone().add(p), new THREE.Vector3()).multiplyScalar(1 / 3);
      // from the camp side, back off until all three places sit inside the (portrait-narrow) view
      const dir = new THREE.Vector3(CAMP.x - C.x, 0, CAMP.z - C.z); if (dir.lengthSq() < 1) dir.set(1, 0, 0); dir.normalize();
      this.orbit += dtReal * 0.012; dir.applyAxisAngle(new THREE.Vector3(0, 1, 0), Math.sin(this.orbit) * 0.25);
      const hf = Math.atan(Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)) * cam.aspect) * 0.78; let D = 120;
      for (; D < 900; D += 20) { const e = C.clone().addScaledVector(dir, D); const fwd = C.clone().sub(e).setY(0).normalize();
        if (P.every((p) => { const v = p.clone().sub(e).setY(0); const ang = Math.atan2(fwd.x * v.z - fwd.z * v.x, fwd.dot(v)); return Math.abs(ang) < hf; })) break; }
      const eye = C.clone().addScaledVector(dir, D); eye.y = Math.max(T.heightAt(eye.x, eye.z) + 30, C.y + D * 0.42);
      cam.position.copy(eye); cam.lookAt(C.x, C.y, C.z); return true;
    }
    const S = this.sites[this.site!]; this.orbit += dtReal * (this.phase === 'lapse' ? (this.fast ? 0.18 : 0.07) : 0.03);
    const r = 19, x = S.x + Math.cos(this.orbit + 0.6) * r, z = S.z + Math.sin(this.orbit + 0.6) * r;
    cam.position.set(x, Math.max(S.y + 7.5, T.heightAt(x, z) + 3), z); cam.lookAt(S.x, S.y + 1.2, S.z); return true;
  }
}
