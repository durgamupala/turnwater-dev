import * as THREE from 'three';
import type { Look } from '../look';
import { loadModel } from '../assets';
import { TimePowers } from '../opening/uninvent';
import { choices } from '../ui/flow';
import { kick } from '../juice';
import { makeStage, C } from './stage';
import { Station, Root, cityInv, glow, dissolvable, MEND, CUT, type Front } from './remake';
import { audio } from '../audio/audio';

// ERA VIII, HIGHWARD RETURNS: "The Remaking". The prologue, replayed at dusk with the player's history in it.
//   ?view=returns (or ?s=e8)   &nostory skips the story card; &e8=w2|bridge|choice jumps to a beat (tests, captures)
// Beats (3-4 min): 1 the same city at the end of the same day, every station's root glowing down to the valley.
// 2 the cut starts again (locomotive -> cart); new verb REMAKE: hold time, tap the thing, the dissolve runs backwards
// and a line names its root in the player's own history (tw.choices). 3 everything is cut at once, faster; only two can
// be remade: the player picks. 4 the Unturner cuts the bridge; held, the player chooses UNDO THE FALL (the bridge
// remakes, the city holds, the first thing they chose to remake loses its root) or LET IT FALL (the city falls, every
// root stays). Ends with tw:complete { id: 'e8', outcome: 'undo' | 'fall' }.

type Name = 'rail' | 'kitchen' | 'phone' | 'flight';
const CHAIN: Record<Name, string[]> = {
  rail: ['era4_locomotive', 'era2_cart'],
  kitchen: ['coffee_machine', 'kettle'],
  phone: ['smartphone', 'desk_telephone'],
  flight: ['era7_lightjet', 'era6_biplane', 'era5_glider', 'paper_glider'],
};
const LABEL: Record<Name, string[]> = { rail: ['LOCOMOTIVE', 'CART'], kitchen: ['COFFEE MACHINE', 'KETTLE'], phone: ['PHONE', 'DESK TELEPHONE'], flight: ['LIGHT JET', 'BIPLANE', 'GLIDER', 'PAPER GLIDER'] };

// each station's root in the player's own history (earlier chapters' choices; neutral when a chapter was not played)
function roots(): Record<Name, { root: string; ago: string; lost: string }> {
  const c = choices();
  const tinder = ({ dry_moss: 'the ember on the moss', bird_nest: 'the ember in the bird\u2019s nest', wood_shavings: 'the ember in the wood shavings' } as Record<string, string>)[c.ch2];
  const bolt = ({ wood_store: 'the wood store the lightning set burning all night', clay_pit: 'the bowls the lightning baked hard in the clay pit', 'old tree': 'the old tree the lightning lit for the whole valley' } as Record<string, string>)[c.ch4];
  return {
    rail: tinder ? { root: tinder + ' you chose', ago: 'nine thousand years ago', lost: tinder } : { root: 'the first ember anyone kept alive', ago: 'nine thousand years ago', lost: 'the first kept ember' },
    kitchen: bolt ? { root: bolt, ago: 'nine thousand years ago', lost: bolt.replace(/ the lightning .*$/, '') } : { root: 'the first pot anyone set over a fire', ago: 'eight thousand years ago', lost: 'the first pot over a fire' },
    phone: c.e7 ? { root: 'the signal your people sent from orbit', ago: 'a lifetime ago', lost: 'the first signal from orbit' } : { root: 'a wire strung between two towns', ago: 'three hundred years ago', lost: 'the first wire between two towns' },
    flight: c.e6 ? { root: 'the jet your people flew when nobody else would', ago: 'a lifetime ago', lost: 'the first jet flight' } : { root: 'a paper glider a child threw off a roof', ago: 'four hundred years ago', lost: 'the first paper glider' },
  };
}
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export async function makeReturns(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search); const shot = q.has('shot');
  // the spawn: island A's east mouth between the two towers, facing down the deck road to the glass bridge and island B
  // (the prologue faced the locomotive from the north rim; this time the whole choice and the bridge share one view)
  const SP = new THREE.Vector2(C.x + 16, C.z), F0 = new THREE.Vector2(1, 0), L0 = new THREE.Vector2(0, -1);
  const sight = (f: number, l: number) => new THREE.Vector2(SP.x + F0.x * f + L0.x * l, SP.y + F0.y * f + L0.y * l);
  const LOCO = sight(13.5, 1.6);
  const st = await makeStage(renderer, look, { time: 'dusk', at: [16, 0], face: [-90, -2.5] });
  const { scene, camera, city } = st; city.updateMatrixWorld(true); cityInv.value.copy(city.matrixWorld).invert();
  const R = roots();

  // ---- stations (all in front of the spawn, so a portrait phone sees the whole choice without turning) ----
  const PLACE: Record<Name, { at: THREE.Vector2; yaw: number; on?: string }> = {
    rail: { at: LOCO.clone(), yaw: 1.3 },
    phone: { at: sight(3.3, -0.75), yaw: 2.2, on: 'dining_table' },
    kitchen: { at: sight(5.8, 1.15), yaw: -1.2, on: 'dining_table' },
    flight: { at: sight(27, -4.6), yaw: 2.3 },
  };
  const stations = new Map<Name, Station>(); const rootOf = new Map<Name, Root>();
  const addStation = async (n: Name) => {
    const p = PLACE[n]; const s = await Station.load(n, CHAIN[n], LABEL[n]); let y = st.deckAt(p.at.x, p.at.y);
    if (p.on) { try { const b = await loadModel(p.on); b.root.position.set(p.at.x, y - b.box.min.y, p.at.y); b.root.rotation.y = p.yaw; city.add(b.root); st.shadows.register(b.root); city.updateMatrixWorld(true);
      const off = n === 'phone' ? [0.18, 0.12] : [0.12, -0.15]; p.at.x += off[0]; p.at.y += off[1];
      const top = new THREE.Raycaster(new THREE.Vector3(p.at.x, y + 3, p.at.y).applyMatrix4(city.matrixWorld), new THREE.Vector3(0, -1, 0)).intersectObject(b.root, true)[0]; y = top ? city.worldToLocal(top.point.clone()).y : y + b.box.max.y - b.box.min.y; } catch { /* stands on the deck */ } }
    s.group.position.set(p.at.x, y, p.at.y); s.group.rotation.y = p.yaw; city.add(s.group); st.shadows.register(s.group); city.updateMatrixWorld(true);
    stations.set(n, s); const r = makeRoot(n, s); rootOf.set(n, r); city.add(r.mesh);
    if (q.has('dbg')) console.log('station', n, s.models.map((m) => m.size.toArray().map((v) => v.toFixed(2)).join('x')).join(' | '));
  };
  // a root: along the deck from the station to the nearest rim, over the edge, down to the camp in the valley 2 km below
  const midW = st.midW; const valleyY = midW.y - 2000;
  const ENDS: Record<Name, [number, number]> = { rail: [-14, 6], kitchen: [10, 14], phone: [4, -12], flight: [-6, -20] };
  function makeRoot(n: Name, s: Station) {
    const p = s.group.position; const a = ({ rail: 1.2, kitchen: 1.5, phone: 1.8, flight: 2.1 } as Record<Name, number>)[n]; const dir = new THREE.Vector2(Math.cos(a), Math.sin(a));   // out over the south rim, where the opening shot sees them const dir = new THREE.Vector2(Math.cos(a), Math.sin(a));
    // (on the deck itself a root read as a grey rod lying on the asphalt, and Hold's grey wash drains it: the deck stays clean)
    let last = new THREE.Vector3(p.x, 370, p.z);
    for (let d = 2; d < 160; d += 1) { const x = p.x + dir.x * d, z = p.z + dir.y * d; const y = deckY(x, z); if (y === null) break; last = new THREE.Vector3(x, y, z); }
    const out = new THREE.Vector3(dir.x, 0, dir.y); const pts: THREE.Vector3[] = [];
    pts.push(last.clone().addScaledVector(out, 3).add(new THREE.Vector3(0, -1.2, 0)), last.clone().addScaledVector(out, 9).add(new THREE.Vector3(0, -14, 0)), last.clone().addScaledVector(out, 26).add(new THREE.Vector3(0, -80, 0)), last.clone().addScaledVector(out, 50).add(new THREE.Vector3(0, -220, 0)));
    const end = new THREE.Vector3(midW.x + ENDS[n][0], valleyY, midW.z + ENDS[n][1]);
    for (const k of [0.25, 0.55, 0.85]) { const m = pts[pts.length - 1].clone().lerp(end, k); m.x += Math.sin(k * 9 + n.length) * 30 * (1 - k); m.z += Math.cos(k * 7 + n.length) * 30 * (1 - k); pts.push(m); }
    pts.push(end);
    return new Root(pts, 0.55, 8);
  }
  const rcD = new THREE.Raycaster(); rcD.firstHitOnly = true;
  function deckY(x: number, z: number) { const w = new THREE.Vector3(x, 600, z).applyMatrix4(city.matrixWorld); rcD.set(w, new THREE.Vector3(0, -1, 0)); rcD.far = 400;
    const isl = city.children.filter((o) => o.name === 'hw_district_island'); const h = rcD.intersectObjects(isl, true)[0]; return h ? city.worldToLocal(h.point.clone()).y : null; }
  await addStation('rail');
  const later = (async () => { if (!q.has('e8now') && !shot) await new Promise<void>((r) => { const f = () => ((window as any).__ready ? r() : setTimeout(f, 200)); f(); });
    for (const n of ['phone', 'kitchen', 'flight'] as Name[]) { try { await addStation(n); } catch (e) { console.warn('e8: station skipped', n, (e as Error).message); } } })();
  if (shot || q.has('e8now')) { await later; await st.streamIn; }

  // ---- the bridge's own front (cut from the middle outward, remade from the rims back in) ----
  let brF: Front | null = null; const brMid = st.bridgePos.x + (20.5 + 143.5) / 2, brHalf = (143.5 - 20.5) / 2;
  const bridgeReady = () => { if (brF || !st.bridge) return !!brF; brF = { uOn: { value: 0 }, uSide: { value: 1 }, uFront: { value: -0.15 }, uA: { value: brMid }, uB: { value: brHalf }, uMid: { value: 1 }, uNs: { value: 0.35 }, uAx: { value: new THREE.Vector3(1, 0, 0) }, uCol: { value: CUT.clone() }, uEw: { value: 0.006 } };   // a thin edge: a 2 m band burnt the glass deck white
    dissolvable(st.bridge.root, brF); st.shadows.register(st.bridge.root); return true; };

  // ---- HUD (safe-area aware: nothing under the notch or the home bar) ----
  const css = document.createElement('style'); css.textContent = `
  .e8hud{position:fixed;left:calc(var(--sa-l,0px) + 16px);top:calc(var(--sa-t,0px) + 14px);right:calc(var(--sa-r,0px) + 76px);color:#f4ecd8;font:600 13.5px system-ui;line-height:1.6;text-shadow:0 1px 4px #000;pointer-events:none;z-index:5}
  .e8hud b{display:block;font-size:11.5px;letter-spacing:.24em;color:#e9c98f;margin-bottom:2px}
  .e8line{position:fixed;left:calc(var(--sa-l,0px) + 7%);right:calc(var(--sa-r,0px) + 7%);top:calc(var(--sa-t,0px) + 21%);text-align:center;color:#ffe9c0;font:600 18px/1.38 system-ui;text-shadow:0 0 14px #000,0 1px 4px #000;pointer-events:none;opacity:0;transition:opacity .5s;z-index:5}
  .e8line i{font-style:normal;color:#bfe3ff}
  .e8hold{position:fixed;right:calc(var(--sa-r,0px) + 24px);bottom:calc(var(--sa-b,0px) + 26px);width:78px;height:78px;border-radius:50%;border:2px solid rgba(255,255,255,.7);background:rgba(20,30,40,.38);color:#fff;font:650 15px system-ui;z-index:6;touch-action:none;-webkit-user-select:none;user-select:none;transition:box-shadow .3s,border-color .3s}
  .e8hold.on{border-color:#bfe3ff;box-shadow:0 0 0 6px rgba(150,205,255,.18),0 0 26px rgba(150,205,255,.55)}
  .e8hold.ask{animation:e8p 1s ease-in-out infinite}
  @keyframes e8p{50%{box-shadow:0 0 0 12px rgba(255,233,192,.0),0 0 30px rgba(255,220,160,.8);border-color:#ffe9c0}}
  .e8pin{position:fixed;left:0;top:0;transform:translate(-50%,-100%);display:none;flex-direction:column;align-items:center;gap:3px;color:#ffe9c0;font:650 11px system-ui;letter-spacing:.14em;text-shadow:0 0 8px #000;z-index:5;pointer-events:none;white-space:nowrap;border:0;background:none;padding:0}
  .e8pin .o{width:30px;height:30px;border-radius:50%;border:2px solid rgba(255,190,120,.85);box-shadow:0 0 14px rgba(255,150,60,.6)}
  .e8pin.go{pointer-events:auto;touch-action:none;color:#dff1ff}
  .e8pin.go .o{width:46px;height:46px;border-color:#cfeaff;background:radial-gradient(circle,rgba(170,215,255,.35),rgba(120,180,255,.08));box-shadow:0 0 18px rgba(140,200,255,.8);animation:e8q 1.1s ease-in-out infinite}
  @keyframes e8q{50%{transform:scale(1.12)}}
  .e8pin.go .o::after{content:'REMAKE';display:block;margin-top:52px;font-size:11.5px;letter-spacing:.18em}
  .e8ch{position:fixed;left:calc(var(--sa-l,0px) + 18px);right:calc(var(--sa-r,0px) + 18px);bottom:calc(var(--sa-b,0px) + 22px);display:flex;gap:12px;justify-content:center;z-index:7;opacity:0;transform:translateY(12px);transition:opacity .6s,transform .6s;pointer-events:none}
  .e8ch.on{opacity:1;transform:none;pointer-events:auto}
  .e8ch button{flex:1;max-width:340px;min-height:92px;border-radius:18px;padding:12px 14px;display:flex;flex-direction:column;justify-content:center;gap:6px;text-align:left;font:500 13.5px/1.35 system-ui;color:#efe6d4;border:1px solid rgba(255,236,200,.22);background:rgba(10,14,20,.72);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
  .e8ch button b{font:750 15px system-ui;letter-spacing:.14em;color:#fff6e4}
  .e8ch button.u{border-color:rgba(170,215,255,.55);box-shadow:0 0 22px rgba(120,180,255,.22)} .e8ch button.u b{color:#d6edff}
  .e8ch button.f{border-color:rgba(255,200,140,.45)} .e8ch button.f b{color:#ffe3bd}
  @media (orientation:portrait){.e8ch{flex-direction:column;align-items:stretch}.e8ch button{max-width:none;min-height:80px}}
  @media (orientation:landscape) and (max-height:500px){.e8line{top:auto;bottom:calc(var(--sa-b,0px) + 26px);font-size:16.5px;left:calc(var(--sa-l,0px) + 22%);right:calc(var(--sa-r,0px) + 22%)}.e8hud{font-size:12.5px;line-height:1.5}.e8line.up{top:calc(var(--sa-t,0px) + 20%);bottom:auto}.e8ch{left:18%;right:18%}.e8ch button{min-height:76px}}
  html.calm .e8hold.ask,html.calm .e8pin.go .o{animation:none}`;
  document.head.append(css);
  const el = (cls: string, tag = 'div') => { const d = document.createElement(tag); d.className = cls; return d; };
  const hud = el('e8hud'), line = el('e8line'), holdBtn = el('e8hold', 'button') as HTMLButtonElement, choice = el('e8ch');
  holdBtn.textContent = 'Hold'; holdBtn.id = 'holdBtn';
  const pins = new Map<Name, HTMLElement>();
  if (!shot || q.has('hud')) document.body.append(hud, line, holdBtn, choice);

  // ---- time: Hold (pointer-tracked, so a second finger tapping REMAKE does not let go of time) ----
  const powers = new TimePowers(); let holdId: number | null = null, keyHold = false, autoHold = 0, locked = false;
  holdBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); holdId = e.pointerId; try { holdBtn.setPointerCapture(e.pointerId); } catch { /* */ } });
  const letGo = (e: PointerEvent) => { if (e.pointerId === holdId) holdId = null; };
  addEventListener('pointerup', letGo); addEventListener('pointercancel', letGo);
  addEventListener('keydown', (e) => { if (e.code === 'Space' || e.code === 'KeyH') keyHold = true; }); addEventListener('keyup', (e) => { if (e.code === 'Space' || e.code === 'KeyH') keyHold = false; });
  const playerHolding = () => holdId !== null || keyHold || q.has('hold');

  // ---- story lines ----
  let lineT = 0; const say = (t: string, sec = 4.2) => { line.innerHTML = t; line.style.opacity = '1'; lineT = sec; };

  // ---- the chapter's beats ----
  type Phase = 'intro' | 'w1' | 'w2' | 'w2end' | 'walk' | 'bridge' | 'choice' | 'undo' | 'fall' | 'end';
  let phase: Phase = 'intro', pt = 0, t = 0, tReal = 0;
  const go = (p: Phase) => { phase = p; pt = 0; hudKey = ''; };
  let left2 = 2; const saved: Name[] = [], savedW1: Name[] = []; let cutQ: { n: Name; at: number }[] = []; let w2T = 0;
  let glideFrom: THREE.Vector3 | null = null; let cost: Name | null = null, allSaid = false, lastRemake = -9; let fallV = 0, sink = 0, faded = false;

  const remake = (n: Name) => {
    const s = stations.get(n); if (!s || s.gone || !(phase === 'w1' || phase === 'w2' || phase === 'w2end')) return false;
    if (phase !== 'w1' && (left2 <= 0 || saved.includes(n))) return false;
    if (!s.remake()) return false;
    if (!playerHolding()) autoHold = Math.max(autoHold, 1.6);   // a lone tap holds time for the remaking (one-thumb play)
    const r = R[n]; say(`Remade. Its root: ${r.root}, ${r.ago}.`, 5); rootOf.get(n)!.pulse();
    kick(0.25, 'rgba(170,215,255,.35)'); void audio.sfx('power_echo', { bus: 'power', gain: 0.6, rate: 0.8 });
    if (phase === 'w1') savedW1.push(n); else { saved.push(n); left2--; }
    hudKey = ''; lastRemake = tReal; return true;
  };
  for (const n of ['rail', 'phone', 'kitchen', 'flight'] as Name[]) {
    const p = el('e8pin', 'button'); p.innerHTML = '<span class="n"></span><span class="o"></span>'; pins.set(n, p); if (!shot || q.has('hud')) document.body.append(p);
    p.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); remake(n); });
  }
  // tap the thing itself (or near it) also remakes
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(); let downAt: { x: number; y: number; id: number; t: number } | null = null;
  renderer.domElement.addEventListener('pointerdown', (e) => { downAt = { x: e.clientX, y: e.clientY, id: e.pointerId, t: performance.now() }; });
  renderer.domElement.addEventListener('pointerup', (e) => { if (!downAt || downAt.id !== e.pointerId || Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 12 || performance.now() - downAt.t > 400) return; downAt = null;
    ndc.set(e.clientX / innerWidth * 2 - 1, -e.clientY / innerHeight * 2 + 1); ray.setFromCamera(ndc, camera);
    let best: Name | null = null, bd = 1e9; for (const [n, s] of stations) { if (!s.cut || s.gone) continue; const hit = ray.intersectObject(s.group, true).find((h) => h.object.visible); if (hit && hit.distance < bd) { bd = hit.distance; best = n; } }
    if (best) remake(best); });

  let hudKey = '';
  const drawHud = () => { const key = `${phase}${left2}${savedW1.length}${saved.length}`; if (key === hudKey) return; hudKey = key;
    const mk = (done: boolean, s: string) => `${done ? '\u25c6' : '\u25c7'} ${s}`;
    let h = '<b>HIGHWARD \u00b7 THE DAY IT FELL</b>';
    if (phase === 'intro') h = '';
    else if (phase === 'w1') h += [mk(phase === 'w1' && (stations.get('rail')?.cut ?? false), 'watch the locomotive'), mk(savedW1.length > 0, 'HOLD, then tap it to REMAKE')].join('<br>');
    else if (phase === 'w2' || phase === 'w2end') h += [mk(left2 === 0, `remake what matters most \u00b7 ${left2} left`), mk(false, 'let the rest go')].join('<br>');
    else if (phase === 'walk') h += mk(false, 'reach the glass bridge');
    else if (phase === 'bridge') h += mk(false, 'HOLD the fall');
    else if (phase === 'choice') h += mk(true, 'HOLD the fall') + '<br>' + mk(false, 'choose');
    else h = '';
    hud.innerHTML = h; };

  // pins: over each thing that is being cut or has been cut; while it can be remade, a tappable REMAKE ring
  const pv = new THREE.Vector3();
  const brPin = el('e8pin'); if (!shot || q.has('hud')) document.body.append(brPin);
  const drawPins = () => {
    if (phase === 'walk' && !st.brBox.isEmpty() && st.cine === null) { const a = new THREE.Vector3(C.x + 100, 366, C.z).applyMatrix4(city.matrixWorld); const d = Math.hypot(a.x - st.pos.x, a.z - st.pos.z);
      a.project(camera); const behind = a.z > 1; const sx = behind ? -Math.sign(a.x || 1) : a.x; const edge = behind || Math.abs(sx) > 0.7; const mx = 1 - 90 / innerWidth;
      brPin.style.display = 'flex'; brPin.style.left = `${(THREE.MathUtils.clamp(sx, -mx, mx) * 0.5 + 0.5) * innerWidth}px`; brPin.style.top = `${(-THREE.MathUtils.clamp(behind ? 0.2 : a.y, -0.4, 0.5) * 0.5 + 0.5) * innerHeight}px`;
      brPin.innerHTML = `<span>${edge && sx < 0 ? '\u2039 ' : ''}GLASS BRIDGE${edge && sx > 0 ? ' \u203a' : ''}</span><span style="opacity:.8;letter-spacing:.08em">${Math.max(0, Math.round(d / 5) * 5)} m</span>`; } else brPin.style.display = 'none';
    for (const [n, p] of pins) { const s = stations.get(n);
      const live = !!s && (phase === 'w1' || phase === 'w2' || phase === 'w2end') && s.cut && !s.gone && st.cine === null;
      const can = live && (phase === 'w1' || (left2 > 0 && !saved.includes(n))) && !s!.remaking;
      if (!live) { p.style.display = 'none'; continue; }
      { const bb = new THREE.Box3().setFromObject(s!.models[s!.anim && !s!.remaking ? s!.anim.b : s!.step].root); bb.getCenter(pv); pv.y = bb.max.y + 0.3; } pv.project(camera); const behind = pv.z > 1; if (behind) { p.style.display = 'none'; continue; }
      const mx = 1 - 110 / innerWidth; const x = THREE.MathUtils.clamp(pv.x, -mx, mx), y = THREE.MathUtils.clamp(pv.y, -0.5, 0.55);
      p.style.display = 'flex'; p.style.left = `${(x * 0.5 + 0.5) * innerWidth}px`; p.style.top = `${(-y * 0.5 + 0.5) * innerHeight}px`;
      p.classList.toggle('go', can); (p.firstChild as HTMLElement).textContent = s!.remaking ? 'REMAKING' : LABEL[n][Math.min(s!.step + (s!.anim && !s!.remaking ? 1 : 0), LABEL[n].length - 1)] ?? ''; }
  };

  // intro: from out beside the island, low, the roots hanging into the dusk, up and in onto the deck (6.5 s, tap skips)
  // intro: out past the south-west rim at deck height, island A's keel and its four roots falling away into the dusk;
  // in over the rim and round the south-east corner of the south tower onto the deck (path checked clear of both towers)
  const wide0 = new THREE.Vector3(C.x - 120, 400, C.z + 190), wideC = new THREE.Vector3(C.x + 45, 392, C.z + 50);
  const look0 = new THREE.Vector3(C.x + 10, 330, C.z + 40), lookL = new THREE.Vector3(LOCO.x + 10, 371, LOCO.y);
  const introFix = q.get('e8intro'); let introAcc = 0; let intro = introFix ? 0 : shot || q.has('at') || q.has('look') || q.has('nointro') || q.has('e8') ? 1 : 0, introT0 = 0, lastU = 0;
  if (!shot) addEventListener('pointerdown', () => { if (intro > 0.15) intro = 1; }, { once: false });
  const bez = (a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, u: number) => a.clone().multiplyScalar((1 - u) ** 2).addScaledVector(b, 2 * u * (1 - u)).addScaledVector(c, u * u);
  const toW = (v: THREE.Vector3) => v.clone().applyMatrix4(city.matrixWorld);
  let camYaw0 = 0, camPitch0 = 0;

  // debug / test hooks
  const dbg = { rootOf, city, st, toBridgeHead: () => { const p = new THREE.Vector3(C.x + 103, 361.05 + st.eye, C.z).applyMatrix4(city.matrixWorld); st.pos.copy(p); }, get phase() { return phase; }, get intro() { return intro; }, stations, powers, remake, saved, savedW1, get left() { return left2; }, choose: (o: 'undo' | 'fall') => decide(o), jump: (p: Phase) => jump(p), get cost() { return cost; } };
  (window as any).__e8 = dbg;
  function jump(p: Phase) { intro = 1; if (p === 'w2') { go('w1'); stations.get('rail')?.unmake(0.01); stations.get('rail')?.update(1); remake('rail'); stations.get('rail')?.update(5); startW2(); }
    else if (p === 'bridge' || p === 'choice') { go('w2end'); pt = 99; } }
  function onBridge() { if (st.brBox.isEmpty()) return false; const p = st.pos.clone(); p.y -= st.eye - 0.3; return st.brBox.containsPoint(p) && city.worldToLocal(p).x > C.x + 99; }
  function toBridge() { go('bridge'); camYaw0 = st.ctl.yaw; camPitch0 = st.ctl.pitch; st.walk = false; glideFrom = null; }
  function startW2() { go('w2'); w2T = 0; let k = 0.4; cutQ = [];
    for (const n of ['flight', 'kitchen', 'phone', 'rail'] as Name[]) { const s = stations.get(n); if (!s) continue; for (let i = s.step; i < s.models.length - 1; i++) { cutQ.push({ n, at: k }); k += 1.5; } }
    cutQ.sort((a, b) => a.at - b.at); say('Now all of it at once, faster than before. You can only remake <i>two</i>. Choose.', 5.5); kick(0.4); }
  function decide(o: 'undo' | 'fall') {
    if (phase !== 'choice') return; choice.classList.remove('on'); locked = false; void audio.sfx(o === 'undo' ? 'power_echo' : 'power_release', { bus: 'power', gain: 0.8 });
    if (o === 'undo') { go('undo'); if (brF) { brF.uCol.value.copy(MEND); } cost = saved[0] ?? savedW1[0] ?? 'rail'; kick(0.5, 'rgba(170,215,255,.45)'); }
    else { go('fall'); kick(0.8, '#ffd9a0'); }
  }

  if (q.get('e8')) void later.then(() => st.streamIn).then(() => jump(q.get('e8') as Phase));
  (window as any).__viewReady = 'returns';
  const speed = Number(q.get('e8x') ?? 1);
  function update(dtReal: number) {
    dtReal *= speed;
    tReal += dtReal; pt += dtReal;
    // Hold: the player's own hold, a tap's short hold for its remaking, and the locked moment of the final choice
    autoHold = Math.max(0, autoHold - dtReal); const holding = playerHolding() || autoHold > 0 || locked;
    powers.holding = holding; powers.update(dtReal); look.hold = 1 - powers.scale; holdBtn.classList.toggle('on', holding);
    const dt = dtReal * powers.scale; t += dt;
    city.updateMatrixWorld(true); cityInv.value.copy(city.matrixWorld).invert();
    // the cut runs on held time, the remaking on the player's (real) time
    for (const s of stations.values()) s.update(s.remaking || s.gone ? dtReal : dt);
    for (const [n, r] of rootOf) { r.target = phase === 'intro' ? 1 : 0.6; r.update(dtReal, tReal); }

    // ---- beats ----
    if (phase === 'intro') {
      if (intro >= 1) go('w1');
    } else if (phase === 'w1') {
      const rail = stations.get('rail');
      if (pt > 1.2 && pt - dtReal <= 1.2) say('The same day. The same hour it fell. This time you can see its roots.', 4.5);
      if (rail && !rail.cut && savedW1.length === 0 && pt > (q.has('e8fast') ? 0.5 : 4.5) && !holding) { rail.unmake(2.6); kick(0.35); say('It begins again. The locomotive is turning back into the cart it came from.', 3.6); }
      if (rail && rail.cut && !savedW1.length && pt > 9 && lineT < 0.5) say(holding ? 'Now tap it. <i>Remake</i> it from its root.' : 'Press and hold <i>HOLD</i>. Then tap the cart to remake it.', 4);
      holdBtn.classList.toggle('ask', !!rail?.cut && !savedW1.length && !holding);
      if (savedW1.length && rail && !rail.busy && lineT < 1.2) { if (stations.size === 4) startW2(); }
    } else if (phase === 'w2') {
      w2T += dt; for (const c of cutQ) if (c.at >= 0 && w2T >= c.at) { const s = stations.get(c.n)!; if (saved.includes(c.n) || s.remaking) { c.at = -1; continue; } if (s.unmake(1.6)) { c.at = -1; kick(0.3); } }
      cutQ = cutQ.filter((c) => c.at >= 0);
      if (!cutQ.length && [...stations.values()].every((s) => !s.busy)) go('w2end');
      holdBtn.classList.remove('ask');
      if (left2 === 0 && !allSaid && lineT < 0.5) { say('That is all you can pull back. Let the rest go.', 3.5); allSaid = true; }
    } else if (phase === 'w2end') {
      if (pt > 1.5 && pt - dtReal <= 1.5 && left2 > 0) say(left2 === 2 ? 'Everything is cut. You can still remake two. Tap them.' : 'You can still remake one more.', 4);
      if ((left2 <= 0 && pt > 3.5 && tReal - lastRemake > 3.5) || pt > 16) { if (q.get('e8') === 'bridge') toBridge(); else { go('walk'); say('The Unturner is going for the glass bridge. Get there first.', 4.5); } }
    } else if (phase === 'walk') {
      // the prologue's walk, again: down the deck road past what was saved and what was lost, onto the bridge
      if (onBridge() || pt > 75) toBridge();
      if (pt > 40 && pt - dtReal <= 40) say('Run. Push the stick all the way.', 3);
    } else if (phase === 'bridge') {
      // the Unturner reaches the bridge: the view is carried down the deck road to the bridge head (3.2 s), the deck cuts
      // from the middle, the city starts to drop
      const c = new THREE.Vector3(brMid, 368, st.bridgePos.z - 5.9).applyMatrix4(city.matrixWorld);
      const u = Math.min(1, pt / 3.2), e = u * u * (3 - 2 * u);
      if (pt - dtReal < 3.2) { const from = glideFrom ??= st.pos.clone(); const swoop = Math.min(12, from.distanceTo(new THREE.Vector3(C.x + 108, 0, C.z).applyMatrix4(city.matrixWorld).setY(from.y)) * 0.15); const to = new THREE.Vector3(C.x + 108, 0, C.z + 0.6).applyMatrix4(city.matrixWorld); to.y = city.position.y + 361.05 + st.eye;   // on the bridge deck, past the pylon: where the prologue's fall began
        st.pos.x = from.x + (to.x - from.x) * e; st.pos.z = from.z + (to.z - from.z) * e; st.pos.y = from.y + (to.y - from.y) * e + Math.pow(Math.sin(Math.PI * e), 0.6) * swoop; }   // a swoop: up over the stations, down onto the bridge
      const d = c.clone().sub(st.pos); const yawT = Math.atan2(-d.x, -d.z), pitchT = Math.atan2(d.y, Math.hypot(d.x, d.z)) + 0.02;
      let dy = yawT - camYaw0; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); st.ctl.yaw = camYaw0 + dy * e; st.ctl.pitch = camPitch0 + (pitchT - camPitch0) * e;
      if (pt > 0.3 && pt - dtReal <= 0.3) say('Then the Unturner reached the bridge. This is where it fell.', 3.6);
      if (bridgeReady() && pt > 2.6) { brF!.uOn.value = 1; brF!.uCol.value.copy(CUT); brF!.uFront.value = Math.min(0.62, Math.max(0, brF!.uFront.value) + dtReal * 0.5); if (pt - dtReal <= 2.6) { kick(0.9, 'rgba(255,190,120,.35)'); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: c.x, y: c.y, z: c.z } })); } }
      if (pt > 3.6) { sink += dt * Math.min(3, (pt - 3.6) * 1.4); if (pt - dtReal <= 3.6) say('HOLD.', 3); holdBtn.classList.toggle('ask', !holding); }
      if ((pt > 3.8 && holding && (brF?.uFront.value ?? 1) > 0.55) || pt > 10) { locked = true; go('choice'); holdBtn.classList.remove('ask'); }
    } else if (phase === 'choice') {
      if (pt > 0.6 && !choice.classList.contains('on') && !choice.dataset.set) {
        const c = cost ?? saved[0] ?? savedW1[0] ?? 'rail'; const r = R[c]; choice.dataset.set = '1';
        choice.innerHTML = `<button class="u" data-o="undo"><b>UNDO THE FALL</b><span>The bridge remakes and Highward holds. It costs ${r.lost}: gone from your people\u2019s history.</span></button><button class="f" data-o="fall"><b>LET IT FALL</b><span>Highward falls. Everything your people made stays theirs.</span></button>`;
        choice.querySelectorAll('button').forEach((b) => b.addEventListener('pointerdown', (e) => { e.stopPropagation(); }));
        choice.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => decide(b.dataset.o as 'undo' | 'fall')));
        choice.classList.add('on'); say('Held. The city hangs on what you choose.', 60);
      }
    } else if (phase === 'undo') {
      // the bridge remakes from the rims inward, the city rises back, then the price: the chosen root is cut
      if (brF) brF.uFront.value = Math.max(-0.15, brF.uFront.value - dtReal * 0.18);
      sink = Math.max(0, sink - dtReal * 1.2);
      if (pt > 0.4 && pt - dtReal <= 0.4) say('The bridge remakes itself. Highward holds.', 3.4);
      if (pt > 3.6 && pt - dtReal <= 3.6) { locked = false; kick(0.3, '#fff3e0');
        // a cut back to the deck: the thing they chose to save first goes, root and all
        const s = stations.get(cost!); if (s) { const w = s.group.getWorldPosition(new THREE.Vector3()); const back = new THREE.Vector3(C.x + 16, 0, C.z).applyMatrix4(city.matrixWorld); const dir = w.clone().sub(back).setY(0).normalize();
          const at = w.clone().addScaledVector(dir, -Math.max(3.5, s.models[s.step].size.length() * 0.7)); at.y = 2.2 + city.position.y + st.deckAt(...([at.clone().applyMatrix4(cityInv.value)].map((v) => [v.x, v.z])[0] as [number, number])) + st.eye; st.pos.copy(at);
          const d = w.clone().sub(at); st.ctl.yaw = Math.atan2(-d.x, -d.z); st.ctl.pitch = Math.atan2(d.y + s.models[s.step].size.y * 0.4 - 0.2, Math.hypot(d.x, d.z)); }
        say(`The price: ${R[cost!].lost} never happened.`, 4.5); }
      if (pt > 4.4 && pt - dtReal <= 4.4) { stations.get(cost!)?.vanish(); rootOf.get(cost!)?.cutOff(); }
      if (pt > 8.5 && !faded) { faded = true; dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['Highward holds.', `${cap(R[cost!].lost)} is gone from your people\u2019s history.`, 'Something else will grow where it stood.'], ms: 1600 } }));
        addEventListener('tw:faded', () => { go('end'); dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e8', outcome: 'undo' } })); }, { once: true }); if (shot) dispatchEvent(new Event('tw:faded')); }
    } else if (phase === 'fall') {
      if (brF) brF.uFront.value = Math.min(1.2, brF.uFront.value + dtReal * 0.35);
      if (pt < 0.8) { st.camera.position.y += 0; } else { fallV += 9.8 * dtReal; sink += fallV * dtReal; st.ctl.pitch += (-0.9 - st.ctl.pitch) * Math.min(1, dtReal * 1.2); }
      if (pt > 0.2 && pt - dtReal <= 0.2) say('You let go.', 2.5);
      if (pt > 2.2 && !faded) { faded = true; dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['Highward fell.', 'Everything your people made is still theirs.', 'Some things have to fall to be remade.'], ms: 1600 } }));
        addEventListener('tw:faded', () => { go('end'); dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'e8', outcome: 'fall' } })); }, { once: true }); if (shot) dispatchEvent(new Event('tw:faded')); }
    }
    // the sinking city: the whole frame drops (city and walker together), the valley stays put
    const baseY = (city.userData.y0 ??= city.position.y); const dropped = baseY - sink - city.position.y; city.position.y = baseY - sink; st.pos.y += dropped;

    // ---- camera ----
    st.cine = null;
    if (intro < 1) {
      { const nowT = performance.now(); if (!introT0) introT0 = nowT; else if (nowT - lastU > 1500) introT0 += nowT - lastU; lastU = nowT; }
      introAcc += dtReal; intro = introFix ? Number(introFix) : Math.min(1, Math.max(introAcc / 7, (performance.now() - introT0) / 7000)); const u = intro * intro * (3 - 2 * intro);
      st.cine = (cam) => { const end = st.pos.clone(); const p = bez(toW(wide0), toW(wideC), end, u); cam.position.copy(p);
        const ahead = end.clone().add(new THREE.Vector3(0, 0, -30).applyEuler(new THREE.Euler(st.ctl.pitch, st.ctl.yaw, 0, 'YXZ')));
        cam.lookAt(bez(toW(look0), toW(lookL), ahead, Math.min(1, u * 1.15))); };
      if (intro > 0.05 && intro - dtReal / 7 <= 0.05) say('Highward. The day it fell.', 3.2);
    }
    st.update(dtReal, t, holding);
    if ((lineT -= dtReal) < 0) line.style.opacity = '0';
    line.classList.toggle('up', phase === 'choice'); drawHud(); drawPins(); holdBtn.style.display = phase === 'intro' || phase === 'choice' || phase === 'undo' || phase === 'fall' || phase === 'end' ? 'none' : '';
    glow.value = Math.pow(2, -look.exposureEv);
  }
  return { scene, camera, update };
}
