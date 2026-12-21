import { kick } from '../juice';
import * as THREE from 'three';
import { loadModel, type Model } from '../assets';
import type { Terrain } from '../world/terrain';
import type { Camp } from '../world/camp';
import { CAMP } from '../world/camp';
import { makeFade, Dust } from './forgetting';

// Chapter 6 "First Fires" (launch cut of the beat sheet's 30 minutes). The camera lifts from the camp to the sky and the game
// changes genre: you grow the band's camp into a settlement before the first snow, but you never pick a building from a menu.
// You mark a NEED on the ground (warmth, shelter, food) and the band answers it with what suits that place: a stone fire
// ring or a wood store for warmth; a hide tent on open ground, a windbreak by the woods; a fish rack near the river, a meat
// rack away from it. Each first-of-its-kind pops a FIRST card. Two work groups build at once (three if you take in the
// family that arrives); the last good day asks you to choose shelter or food; then the snow comes and the camp is tested.
// Everything built is a frozen pipeline model, brought in with chapter 5's fade run backwards (warm edge).
type Need = 'warmth' | 'shelter' | 'food';
type Job = { need: Need; id: string; at: THREE.Vector3; yaw: number; ring: THREE.Mesh; state: 'wait' | 'build' | 'done'; k: number; m?: Model; fade?: ReturnType<typeof makeFade> };
const COL: Record<Need, THREE.Color> = { warmth: new THREE.Color(1.0, 0.45, 0.12), shelter: new THREE.Color(0.85, 0.7, 0.45), food: new THREE.Color(0.45, 0.8, 0.3) };
const CSS: Record<Need, string> = { warmth: '#ff9a4a', shelter: '#e9cf9a', food: '#9fdc7a' };
const LABEL: Record<Need, string> = { warmth: 'WARMTH', shelter: 'SHELTER', food: 'FOOD' };
const FIRST: Record<string, [string, string]> = {
  stone_fire_pit: ['FIRE RING', 'River stones in a ring keep the fire out of the grass.'],
  wood_store: ['WOOD STORE', 'Dry wood stacked under bark. Fire that lasts the night.'],
  hide_tent: ['HIDE TENT', 'Hides sewn over poles. Nobody showed them how.'],
  windbreak_brush: ['BRUSH WINDBREAK', 'Brush woven between stakes. The wind breaks on it.'],
  windbreak_hide: ['HIDE WINDBREAK', 'A hide stretched on poles turns the wind.'],
  drying_rack_fish: ['FISH RACK', 'Fish split and hung in the air keep through winter.'],
  drying_rack: ['MEAT RACK', 'Meat cut thin and hung dries hard and keeps.'],
};
const CLOCK = 105;     // s of world time to the first snow
const BUILD_S = 13;    // s per thing per work group
const WARM = new THREE.Color(1.8, 0.75, 0.12), GOLD = new THREE.Color(0.22, 0.14, 0.05);

export class FirstFiresChapter {
  group = new THREE.Group(); jobs: Job[] = []; need: Need = 'shelter'; clock = CLOCK; phase: 'crane' | 'build' | 'card' | 'snow' | 'done' = 'crane';
  family: boolean | null = null; lastDay: 'shelter' | 'food' | null = null; foodBonus = 0; outcome = '';
  /** strategy camera: focus point on the ground, distance, yaw; the crane shot blends from the camp to it */
  F = new THREE.Vector3(CAMP.x, 0, CAMP.z); D = 48; yaw = 0.6; private pitch = 0.62; private crane = 0; private craneT0 = 0; private craneFrom = { eye: new THREE.Vector3(), at: new THREE.Vector3() };
  camera: THREE.PerspectiveCamera | null = null; private dust = new Dust(); private t = 0; private occupied: THREE.Vector3[] = []; private seen = new Set<string>();
  private ui = document.createElement('div'); private hud = document.createElement('div'); private hudKey = ''; private first = document.createElement('div'); private firstT = 0;
  private msg = document.createElement('div'); private msgT = 0; private chips: Record<Need, HTMLButtonElement> = {} as any; private snow: THREE.Points | null = null; private snowK = 0; private endT = -1;
  constructor(private terrain: Terrain, private ev: () => number, private fog: THREE.FogExp2 | null) {}

  get groups() { return this.family ? 3 : 2; }
  get target(): Record<Need, number> { return { warmth: 2, shelter: this.family ? 6 : 4, food: this.family ? 4 : 3 }; }
  count(n: Need) { return this.jobs.filter((j) => j.need === n && j.state === 'done').length + (n === 'food' ? this.foodBonus : 0); }

  static async load(terrain: Terrain, ev: () => number, camp: Camp | null, fog: THREE.FogExp2 | null) {
    const c = new FirstFiresChapter(terrain, ev, fog);
    for (const m of camp?.models ?? []) c.occupied.push(m.root.position.clone());
    // warm the model cache so the first build doesn't hitch
    await Promise.all(Object.keys(FIRST).map((id) => loadModel(id).catch(() => null)));
    c.group.add(c.dust.points);
    // the crane shot starts where you stood at the end of chapter 5: inside the camp, eye height, looking at the hearth
    const sx = CAMP.x + 9, sz = CAMP.z + 5; c.craneFrom.eye.set(sx, terrain.heightAt(sx, sz) + 1.6, sz); c.craneFrom.at.set(CAMP.x, terrain.heightAt(CAMP.x, CAMP.z) + 0.6, CAMP.z);
    c.F.y = terrain.heightAt(c.F.x, c.F.z);
    // look in from the side with the fewest trees between the camera and the camp (and no river right under the lens)
    let best = 1e9; for (let a = 0; a < 24; a++) { const y = a / 24 * 6.283; let w = 0;
      for (let d = 6; d <= 46; d += 4) { const x = CAMP.x + Math.sin(y) * d, z = CAMP.z + Math.cos(y) * d; w += terrain.coverAt(x, z).woods + (terrain.waterAt(x, z) > terrain.heightAt(x, z) - 0.1 ? 0.5 : 0); }
      if (w < best) { best = w; c.yaw = y; } }
    c.buildUi();
    const q = new URLSearchParams(location.search); if (q.has('nocrane')) { c.crane = 1; c.phase = 'build'; }
    if (q.has('clock')) c.clock = Number(q.get('clock'));
    return c;
  }
  private buildUi() {
    const css = (el: HTMLElement, s: Partial<CSSStyleDeclaration>) => Object.assign(el.style, s);
    css(this.hud, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
    css(this.msg, { position: 'fixed', left: '6%', right: '6%', top: 'max(24%, calc(env(safe-area-inset-top) + 165px))', textAlign: 'center', color: '#fff2d8', font: '600 18px system-ui', letterSpacing: '.08em', textShadow: '0 0 14px #000, 0 1px 4px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
    css(this.first, { position: 'fixed', left: '50%', top: 'max(34%, calc(env(safe-area-inset-top) + 215px))', transform: 'translate(-50%,-20px)', padding: '10px 18px 12px', borderRadius: '14px', background: 'rgba(14,12,9,.72)', border: '1px solid rgba(255,214,140,.55)',
      color: '#fff3dc', font: '500 13px system-ui', textAlign: 'center', pointerEvents: 'none', opacity: '0', transition: 'opacity .4s, transform .4s', zIndex: '6', width: 'min(80vw, 330px)', boxShadow: '0 6px 30px rgba(0,0,0,.5)' });
    css(this.ui, { position: 'fixed', left: '0', right: '0', bottom: 'calc(env(safe-area-inset-bottom, 0px) + 18px)', display: 'flex', justifyContent: 'center', gap: '10px', zIndex: '5', opacity: '0', transition: 'opacity .6s', pointerEvents: 'none' });
    for (const n of ['warmth', 'shelter', 'food'] as Need[]) { const b = document.createElement('button'); b.textContent = LABEL[n];
      css(b, { minWidth: '96px', height: '52px', borderRadius: '26px', border: `2px solid ${CSS[n]}`, background: 'rgba(14,12,9,.55)', color: '#fff3dc', font: '650 13px system-ui', letterSpacing: '.12em', touchAction: 'none' });
      b.addEventListener('pointerdown', (e) => { e.stopPropagation(); this.need = n; this.chipStyle(); }); this.chips[n] = b; this.ui.append(b); }
    document.body.append(this.hud, this.msg, this.first, this.ui); this.chipStyle();
  }
  private chipStyle() { for (const n of Object.keys(this.chips) as Need[]) { const b = this.chips[n], on = n === this.need; b.style.background = on ? CSS[n] : 'rgba(14,12,9,.55)'; b.style.color = on ? '#1b1307' : '#fff3dc'; b.style.transform = on ? 'scale(1.06)' : 'none'; } }
  private say(s: string, secs = 2.6) { this.msg.textContent = s; this.msg.style.opacity = '1'; this.msgT = secs; }

  // ---- input: one finger pans, two fingers pinch, a short tap marks the selected need (world.ts forwards canvas events)
  private ptrs = new Map<number, { x: number; y: number; x0: number; y0: number; t0: number }>(); private pinch0 = 0; private D0 = 0;
  down(e: PointerEvent) { this.ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t0: e.timeStamp });
    if (this.ptrs.size === 2) { const [a, b] = [...this.ptrs.values()]; this.pinch0 = Math.hypot(a.x - b.x, a.y - b.y); this.D0 = this.D; } }
  move(e: PointerEvent) { const p = this.ptrs.get(e.pointerId); if (!p || this.crane < 1) return;
    if (this.ptrs.size >= 2) { p.x = e.clientX; p.y = e.clientY; const [a, b] = [...this.ptrs.values()]; const d = Math.hypot(a.x - b.x, a.y - b.y); if (this.pinch0 > 10) this.D = THREE.MathUtils.clamp(this.D0 * this.pinch0 / Math.max(10, d), 24, 140); return; }
    const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; const k = this.D * 0.0021;
    // drag moves the ground with the finger: right = (cos yaw, -sin yaw), forward (away from the camera) = (-sin yaw, -cos yaw)
    const rx = Math.cos(this.yaw), rz = -Math.sin(this.yaw), fx = -Math.sin(this.yaw), fz = -Math.cos(this.yaw);
    this.F.x += -dx * k * rx + dy * k * fx; this.F.z += -dx * k * rz + dy * k * fz;
    const lim = 240, ox = this.F.x - CAMP.x, oz = this.F.z - CAMP.z, l = Math.hypot(ox, oz); if (l > lim) { this.F.x = CAMP.x + ox / l * lim; this.F.z = CAMP.z + oz / l * lim; } }
  up(e: PointerEvent, ray: (x: number, y: number) => THREE.Ray) { const p = this.ptrs.get(e.pointerId); this.ptrs.delete(e.pointerId); if (!p) return;
    if (this.ptrs.size === 0 && e.timeStamp - p.t0 < 600 && Math.hypot(e.clientX - p.x0, e.clientY - p.y0) < 14) this.tap(ray(e.clientX, e.clientY)); }
  wheel(dy: number) { this.D = THREE.MathUtils.clamp(this.D * (1 + dy * 0.001), 24, 140); }

  private ground(r: THREE.Ray) { const p = r.origin.clone(), d = r.direction.clone().multiplyScalar(0.5);
    for (let i = 0; i < 1200; i++) { p.add(d); if (p.y < this.terrain.heightAt(p.x, p.z)) return p; } return null; }
  private wet(x: number, z: number) { return this.terrain.waterAt(x, z) > this.terrain.heightAt(x, z) - 0.1; }
  private nearWater(x: number, z: number, r: number) { for (let a = 0; a < 12; a++) for (const d of [r * 0.35, r * 0.7, r]) if (this.wet(x + Math.cos(a / 12 * 6.283) * d, z + Math.sin(a / 12 * 6.283) * d)) return true; return false; }
  private slope(x: number, z: number) { return 1 - this.terrain.normalAt(x, z).y; }
  /** what the band makes for this need at this place */
  private answer(n: Need, x: number, z: number): string {
    if (n === 'warmth') return this.jobs.some((j) => j.need === 'warmth' && j.id === 'stone_fire_pit' && Math.hypot(j.at.x - x, j.at.z - z) < 14) ? 'wood_store' : 'stone_fire_pit';
    if (n === 'shelter') { const w = this.terrain.coverAt(x, z).woods; if (w > 0.3 || this.slope(x, z) > 0.16) return this.jobs.filter((j) => /windbreak/.test(j.id)).length % 2 ? 'windbreak_hide' : 'windbreak_brush'; return 'hide_tent'; }
    return this.nearWater(x, z, 22) ? 'drying_rack_fish' : 'drying_rack';
  }
  /** a free spot for a new thing near p: dry, not steep, not in thick woods, 4.5 m from anything already there */
  private spot(p: THREE.Vector3): THREE.Vector3 | null {
    for (let ring = 0; ring <= 6; ring++) for (let a = 0; a < (ring ? 10 : 1); a++) { const x = p.x + Math.cos(a / 10 * 6.283 + ring) * ring * 1.2, z = p.z + Math.sin(a / 10 * 6.283 + ring) * ring * 1.2;
      if (this.wet(x, z) || this.nearWater(x, z, 2.5) || this.slope(x, z) > 0.2 || this.terrain.coverAt(x, z).woods > 0.45) continue;
      if (this.occupied.some((o) => Math.hypot(o.x - x, o.z - z) < 4.5)) continue; return new THREE.Vector3(x, this.terrain.heightAt(x, z), z); }
    return null; }
  tap(r: THREE.Ray) {
    if (this.phase !== 'build') return; const g = this.ground(r); if (!g) return;
    const at = this.spot(g); if (!at) { this.say('NO ROOM THERE: TOO WET, STEEP OR CROWDED', 2); return; }
    if (Math.hypot(at.x - CAMP.x, at.z - CAMP.z) > 160) { this.say('TOO FAR FROM CAMP. NOBODY WILL BUILD OUT THERE', 2.2); return; }
    const id = this.answer(this.need, at.x, at.z); this.occupied.push(at);
    const ring = new THREE.Mesh(new THREE.RingGeometry(2.4, 2.9, 48), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.8, depthWrite: false, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.position.copy(at).add(new THREE.Vector3(0, 0.25, 0)); ring.renderOrder = 2; this.group.add(ring);
    const yaw = Math.atan2(CAMP.x - at.x, CAMP.z - at.z);   // doors and open sides toward the hearth
    this.jobs.push({ need: this.need, id, at, yaw, ring, state: 'wait', k: 0 });
    dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'need_marked', need: this.need } }));
  }
  private async start(j: Job) {
    j.state = 'build'; const m = await loadModel(j.id); const g = m.root; g.rotation.y = j.yaw;
    const hw = Math.max(m.size.x, m.size.z) / 2; let gy = -Infinity; for (const [dx, dz] of [[0, 0], [hw, 0], [-hw, 0], [0, hw], [0, -hw]]) gy = Math.max(gy, this.terrain.heightAt(j.at.x + dx * 0.7, j.at.z + dz * 0.7));
    const planted = /windbreak|rack|wood_store/.test(j.id); g.position.set(j.at.x, planted ? gy : gy - m.box.min.y - Math.min(0.04, hw * 0.05), j.at.z); g.updateMatrixWorld(true);
    j.m = m; j.fade = makeFade(m, WARM); j.fade.u.cut.value = 1; g.traverse((o) => { o.castShadow = false; }); this.group.add(g);
  }

  private showFirst(id: string) { if (this.seen.has(id)) return; this.seen.add(id); const [name, line] = FIRST[id];
    this.first.innerHTML = `<div style="font:700 11px system-ui;letter-spacing:.38em;color:#ffd890">FIRST</div><div style="font:750 19px system-ui;letter-spacing:.06em;margin:3px 0 4px">${name}</div><div style="opacity:.85">${line}</div>`;
    this.first.style.opacity = '1'; this.first.style.transform = 'translate(-50%,0)'; this.firstT = 3.4; kick(0.3, 'rgba(255,214,140,.35)'); }

  /** a story choice card (the shell's pause is not used: the clock simply waits while it is up) */
  private card(title: string, body: string, a: [string, string], b: [string, string], pick: (first: boolean) => void) {
    this.phase = 'card'; const o = document.createElement('div');
    Object.assign(o.style, { position: 'fixed', inset: '0', zIndex: '40', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', padding: '28px', textAlign: 'center',
      background: 'radial-gradient(ellipse at 50% 55%,rgba(6,8,11,.6),rgba(6,8,11,.86))', color: '#f6eedf', font: '500 16px system-ui', opacity: '0', transition: 'opacity .5s' });
    const btn = (t: [string, string], pri: boolean) => `<button style="display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:62px;width:min(86vw,360px);margin-top:12px;border-radius:16px;border:${pri ? '0' : '1px solid rgba(255,240,215,.35)'};background:${pri ? 'linear-gradient(180deg,#f3d79a,#d9a952)' : 'rgba(20,18,14,.6)'};color:${pri ? '#1b1307' : '#f6eedf'};font:650 15px system-ui"><b style="letter-spacing:.08em">${t[0]}</b><span style="font-size:12px;opacity:.75;margin-top:3px">${t[1]}</span></button>`;
    o.innerHTML = `<div style="font:700 26px system-ui;margin-bottom:10px">${title}</div><div style="max-width:26em;line-height:1.5;opacity:.92;margin-bottom:16px">${body}</div>${btn(a, true)}${btn(b, false)}`;
    o.addEventListener('pointerdown', (e) => e.stopPropagation());
    const bs = o.querySelectorAll('button'); bs[0].addEventListener('click', () => go(true)); bs[1].addEventListener('click', () => go(false));
    const go = (f: boolean) => { o.style.opacity = '0'; setTimeout(() => o.remove(), 500); this.phase = 'build'; pick(f); };
    document.body.append(o); requestAnimationFrame(() => { o.style.opacity = '1'; });
  }
  private familyAsked = false; private dayAsked = false;

  update(dt: number, dtReal: number) {
    this.t += dtReal; const e = Math.pow(2, -this.ev());
    if (this.msgT > 0 && (this.msgT -= dtReal) <= 0) this.msg.style.opacity = '0';
    if (this.firstT > 0 && (this.firstT -= dtReal) <= 0) { this.first.style.opacity = '0'; this.first.style.transform = 'translate(-50%,-20px)'; }
    if (this.phase === 'crane') { const now = performance.now(); this.craneT0 ||= now; this.crane = Math.min(1, Math.max(this.crane + dtReal / 5.5, (now - this.craneT0) / 5500));   /* wall-clock: a slow device still gets its HUD 5.5 s in */ if (this.crane >= 1) { this.phase = 'build'; this.say('MARK WHAT THE BAND NEEDS. THEY WILL WORK OUT HOW', 3.4); } }
    this.ui.style.opacity = this.phase === 'build' || this.phase === 'card' ? '1' : '0'; this.ui.style.pointerEvents = this.phase === 'build' ? 'auto' : 'none';
    if (this.phase === 'build') {
      this.clock = Math.max(0, this.clock - dt);
      if (!this.familyAsked && this.clock < CLOCK - 38) { this.familyAsked = true;
        this.card('Strangers at the edge of camp', 'A second family has walked down the valley: two adults, three children, an old man. They have seen your fire. They ask to stay the winter.',
          ['TAKE THEM IN', 'a third work group, but more to shelter and feed'], ['TURN THEM AWAY', 'fewer mouths. They walk on into the cold'], (f) => { this.family = f; this.say(f ? 'THEY STAY. MORE HANDS, MORE NEEDS' : 'THEY WALK ON', 2.6); }); }
      else if (!this.dayAsked && this.clock < 40) { this.dayAsked = true;
        this.card('The last good day', 'The sky to the north has gone white. Tomorrow the snow comes. Today everyone can work on one thing.',
          ['FINISH THE SHELTERS', 'every shelter still building goes up twice as fast'], ['GATHER FOOD', 'two more stores of nuts and roots, now'], (f) => { this.lastDay = f ? 'shelter' : 'food'; if (!f) { this.foodBonus = 2; this.showFirst('drying_rack'); } }); }
      if (this.clock <= 0) { this.phase = 'snow'; this.startSnow(); }
    }
    // work groups: the oldest marked needs are built first, a few at a time
    const building = this.jobs.filter((j) => j.state === 'build').length;
    if (this.phase === 'build') { let active = building; for (const j of this.jobs) if (j.state === 'wait' && active < this.groups) { active++; void this.start(j); } }
    for (const j of this.jobs) {
      const rm = j.ring.material as THREE.MeshBasicMaterial; rm.color.copy(COL[j.need]).multiplyScalar(e * 0.9);
      if (j.state === 'wait') rm.opacity = 0.35 + 0.15 * Math.sin(this.t * 3);
      else if (j.state === 'build' && j.fade && this.phase !== 'card') {
        const fast = this.lastDay === 'shelter' && j.need === 'shelter' ? 2 : 1, before = j.fade.u.cut.value;
        j.k = Math.min(1, j.k + dt * fast / BUILD_S); j.fade.u.cut.value = 1 - j.k; j.fade.E.value = e; rm.opacity = 0.55 + 0.35 * Math.sin(this.t * 6);
        let n = 0; const lo = j.fade.u.cut.value * 1.06 - 0.02, hi = before * 1.06 - 0.02;
        for (let k = 0; k < j.fade.th.length && n < 30; k++) { const th = j.fade.th[k]; if (th >= lo && th < hi && Math.random() < 0.5) { this.dust.emit(new THREE.Vector3(j.fade.pts[k * 3], j.fade.pts[k * 3 + 1], j.fade.pts[k * 3 + 2]), GOLD, 0.6); n++; } }
        if (j.k >= 1) { j.state = 'done'; j.m!.root.traverse((o) => { o.castShadow = true; }); this.showFirst(j.id); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'built', what: j.id } })); } }
      else if (j.state === 'done') { rm.opacity = Math.max(0, rm.opacity - dtReal * 0.8); if (j.fade) j.fade.E.value = e; }
    }
    this.dust.update(dt + dtReal * 0.1, this.t); this.dust.mat.uniforms.e.value = e; this.dust.mat.uniforms.px.value = innerHeight * (window.devicePixelRatio || 1);
    this.updateSnow(dtReal, e);
    // HUD: the winter clock and each need against what the band needs to get through
    const T = this.target, mm = Math.floor(this.clock / 60), ss = Math.floor(this.clock % 60);
    const key = `${this.phase}${mm}${ss}${this.count('warmth')}${this.count('shelter')}${this.count('food')}${this.family}`;
    this.hud.style.opacity = this.phase === 'crane' ? '0' : '1';
    if (key !== this.hudKey) { this.hudKey = key; const row = (n: Need) => { const c = this.count(n), ok = c >= T[n]; return `<span style="color:${CSS[n]}">${ok ? '◆' : '◇'} ${LABEL[n].toLowerCase()}</span> ${Math.min(c, T[n])}/${T[n]}`; };
      this.hud.innerHTML = `FIRST FIRES<br><span style="font-size:17px;letter-spacing:.04em">${this.phase === 'snow' || this.phase === 'done' ? 'FIRST SNOW' : `<span style="color:${this.clock < 30 ? '#ff6a50' : 'inherit'}">FIRST SNOW IN ${mm}:${String(ss).padStart(2, '0')}</span>`}</span><br>` + (['warmth', 'shelter', 'food'] as Need[]).map(row).join('<br>'); }
    if (this.endT >= 0 && this.endT < 1e8 && (this.endT += dtReal) > 7) { this.endT = 1e9; dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch6', outcome: this.outcome } })); }
  }
  private startSnow() {
    const N = 9000, P = new Float32Array(N * 3); for (let i = 0; i < N; i++) P.set([(Math.random() - 0.5) * 90, Math.random() * 50, (Math.random() - 0.5) * 90], i * 3);
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(P, 3));
    const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { e: { value: 1 }, k: { value: 0 }, t: { value: 0 }, c: { value: new THREE.Vector3() }, px: { value: 800 } },
      vertexShader: `uniform float t, px; uniform vec3 c; varying float vA; void main(){ vec3 p = position; p.y = mod(p.y - t * 1.6, 50.0); p.x += sin(t * 0.7 + position.z) * 1.5;
        p.xz = mod(p.xz - c.xz + 45.0, 90.0) - 45.0 + c.xz; p.y += c.y - 35.0; vec4 mv = modelViewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * mv; gl_PointSize = clamp(px * 0.09 / -mv.z, 1.5, 12.0); vA = 1.0; }`,
      fragmentShader: `uniform float e, k; void main(){ vec2 d = gl_PointCoord - 0.5; float r = dot(d, d) * 4.0; if (r > 1.0) discard; gl_FragColor = vec4(vec3(0.9, 0.93, 1.0) * e * 1.1, (1.0 - r) * k); }` });
    this.snow = new THREE.Points(geo, mat); this.snow.frustumCulled = false; this.snow.renderOrder = 4; this.group.add(this.snow);
    // the test: what the band built against what it needs
    const T = this.target, short = (['warmth', 'shelter', 'food'] as Need[]).filter((n) => this.count(n) < T[n]);
    this.outcome = (short.length ? short.join('+') : 'held') + (this.family ? '-joined' : '-alone');
    this.say(short.length ? `THE CAMP IS SHORT OF ${short.map((n) => LABEL[n]).join(' AND ')}` : 'THE CAMP HOLDS', 5);
    kick(0.2); this.endT = 0; dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'first_snow' } }));
  }
  private updateSnow(dtReal: number, e: number) { if (!this.snow) return; this.snowK = Math.min(1, this.snowK + dtReal / 3); const u = (this.snow.material as THREE.ShaderMaterial).uniforms;
    u.k.value = this.snowK; u.e.value = e; u.t.value += dtReal; u.c.value.copy(this.camera?.position ?? this.F); u.px.value = innerHeight * (window.devicePixelRatio || 1);
    { const U = (this.terrain.material.userData as any).U; if (U?.uSnow) U.uSnow.value = 0.8 * this.snowK; }   // snow settles on the open ground
    if (this.fog) { this.fog.density = THREE.MathUtils.lerp(1 / 9000, 1 / 260, this.snowK);
      if (!this.fog0) this.fog0 = this.fog.color.clone(); const g = (this.fog0.r + this.fog0.g + this.fog0.b) / 3 * 1.25; this.fog.color.copy(this.fog0).lerp(new THREE.Color(g * 0.97, g, g * 1.04), this.snowK); } }
  private fog0: THREE.Color | null = null;

  /** camera for this frame: the crane shot, then the strategy view */
  frame(camera: THREE.PerspectiveCamera) {
    this.F.y += (this.terrain.heightAt(this.F.x, this.F.z) - this.F.y) * 0.2;
    const cp = Math.cos(this.pitch), eye = new THREE.Vector3(this.F.x + Math.sin(this.yaw) * cp * this.D, this.F.y + Math.sin(this.pitch) * this.D, this.F.z + Math.cos(this.yaw) * cp * this.D);
    eye.y = Math.max(eye.y, this.terrain.heightAt(eye.x, eye.z) + 4);
    const u = this.crane, s = u * u * (3 - 2 * u), s2 = Math.min(1, s * 1.15);
    const at = this.craneFrom.at.clone().lerp(this.F, s2), from = this.craneFrom.eye.clone();
    // an arc, not a straight line: up first, then out
    const pos = from.clone().lerp(eye, s); pos.y += Math.sin(s * Math.PI) * 8;
    camera.position.copy(pos); camera.lookAt(at);
    return at;
  }
}
