import { battleKit } from '../ui/battlekit';
import { begin, canBuild, finish, has, load, put, ready, SITES, TOP, total, type Save, type Site } from './save';
/* YOUR SQUARE (square.html): what you won stands here, you choose one thing to build, one thing is waiting.
   The place is painted by Blender once for evening and once for morning (tools/game/square), with every building in its own layer, so a phone only moves pictures.
   ?shot stops the small movements. __sq is for tests. */
type Light = 'eve' | 'dawn'; type Box = [x: number, y: number, w: number, h: number]; interface Pack { size: [number, number]; patch: Record<string, Box>; at: Record<Site | 'gun' | 'fire' | 'smoke' | 'muzzle', [number, number]>; /** where each stands on the ground */ site: Record<Site, [number, number]> }
const Q = new URLSearchParams(location.search), DIR = 'town/', $ = (id: string) => document.getElementById(id)!, el = (tag: string, cls = '', html = '') => { const e = document.createElement(tag); if (cls) e.className = cls; e.innerHTML = html; return e; };
const kit = battleKit(document.body); kit.live(false); const ui = kit.el, wait = (s: number) => new Promise<void>((r) => setTimeout(r, s * 1000));
export const NAMES: Record<Site, { name: string; gives: string; made: string }> = {
  forge: { name: 'GUN WORKS', gives: 'Your cannon loads faster', made: 'Your cannon loads faster now' },
  tower: { name: 'WATCHTOWER', gives: 'Town guns fire for you', made: 'The town\'s guns fire for you now' },
  kitchen: { name: 'SOUP KITCHEN', gives: 'More men on your line', made: 'More men stand on your line now' } };

// ---------- sound: the battle's own recordings, after the first touch
const ctx = { a: null as AudioContext | null, b: new Map<string, Promise<AudioBuffer>>() };
const wake = () => { try { ctx.a ??= new AudioContext(); void ctx.a.resume(); } catch { /* silent phone */ } };
addEventListener('pointerdown', wake, true); addEventListener('pointerup', wake, true);
function play(n: string, vol = .6, rate = 1, after = 0) { const a = ctx.a; if (!a) return; if (!ctx.b.has(n)) ctx.b.set(n, fetch(`next/arms_sfx/${n}.mp3`).then((r) => r.arrayBuffer()).then((d) => a.decodeAudioData(d))); ctx.b.get(n)!.then((b) => { const s = a.createBufferSource(), g = a.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g).connect(a.destination); s.start(a.currentTime + after); }).catch(() => undefined); }
const hammer = () => { for (let i = 0; i < 6; i++) play(`wood_${1 + i % 4}`, .5, .9 + Math.random() * .3, i * .17); }, clank = () => { play('metal_1', .5); play('earth_1', .6, .8, .1); };

// ---------- the place
const P = (await (await fetch(DIR + 'pack.json')).json()) as Pack, place = $('place'), layer = {} as Record<Light, HTMLElement>, pics = new Map<string, HTMLImageElement>(); let light: Light = 'eve';
const pic = (src: string) => new Promise<HTMLImageElement>((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error(src)); i.src = DIR + src; });
async function ground(l: Light) { if (layer[l]) return; const d = el('div', 'l'); layer[l] = d; d.style.opacity = '0'; d.append(await pic(`base_${l}.webp`)); place.insertBefore(d, fx); }
/** far things first: the order they cover each other. The people are drawn again with the cannon, so their shadows fall on it */ const ORDER = ['forge', 'tower', 'kitchen', 'folk', 'gun'];
const wanted = (s: Save) => [...SITES.filter((k) => s.job?.site === k || s.built[k]).map((k) => (s.job?.site === k ? `${k}job` : `${k}${s.built[k]}`)), has(s, 'cannon') && !hideGun ? 'gun' : 'folk'].filter((n) => P.patch[n]);
let hideGun = false;
/** shows exactly these buildings in this light; what is new fades in */
async function dress(s: Save, l = light) { await ground(l); const names = wanted(s); await Promise.all(names.map(async (n) => { const key = n + '_' + l; if (pics.has(key)) return; const i = await pic(key + '.webp'), [x, y, w, h] = P.patch[n]; pics.set(key, i); i.className = 'p'; i.style.cssText = `left:${x * 100}%;top:${y * 100}%;width:${w * 100}%;height:${h * 100}%;opacity:0;z-index:${ORDER.findIndex((o) => n.startsWith(o)) + 1}`; layer[l].append(i); void i.offsetWidth; }));
  for (const [key, i] of pics) { const at = key.lastIndexOf('_'); if (key.slice(at + 1) === l) i.style.opacity = names.includes(key.slice(0, at)) ? '1' : '0'; } }
async function sky(l: Light, s: Save) { await dress(s, l); light = l; for (const k of ['eve', 'dawn'] as const) if (layer[k]) layer[k].style.opacity = k === l ? '1' : '0'; }
const fx = el('canvas') as HTMLCanvasElement; fx.id = 'fx'; place.append(fx); const g = fx.getContext('2d')!; let W = 0, H = 0;
function fit() { const [w, h] = P.size, k = Math.max(innerHeight / h, innerWidth / w); W = w * k; H = h * k; Object.assign(place.style, { width: W + 'px', height: H + 'px', marginLeft: -W / 2 + 'px' }); fx.width = W; fx.height = H; tags(); }
/** a point of the picture on the screen */ const scr = ([x, y]: [number, number]) => ({ x: innerWidth / 2 - W / 2 + x * W, y: y * H });

// ---------- small things that move: smoke, sparks, the fire's light, dust when something lands
interface Bit { x: number; y: number; vx: number; vy: number; r: number; g: number; t: number; life: number; c: string; a: number } let bits: Bit[] = [], shake = 0, flash = 0;
const puff = (p: [number, number], n: number, o: { v?: number; r?: number; c?: string; life?: number; a?: number; up?: number } = {}) => { for (let i = 0; i < n; i++) { const a = Math.random() * 6.28, v = (o.v ?? 40) * Math.random(); bits.push({ x: p[0] * W, y: p[1] * H, vx: Math.cos(a) * v, vy: Math.sin(a) * v * .45 - (o.up ?? 10), r: (o.r ?? 9) * (.6 + Math.random() * .7), g: (o.r ?? 9) * 1.1, t: 0, life: (o.life ?? 1.3) * (.7 + Math.random() * .6), c: o.c ?? '196,172,140', a: o.a ?? .34 }); } };
let last = performance.now(), smokeT = 0, S = load();
function frame(now: number) { const dt = Math.min(.05, (now - last) / 1000); last = now; smokeT += dt; if (smokeT > .22) { smokeT = 0; if (S.built.forge) puff(P.at.smoke, 1, { v: 3, r: 5, up: 17, life: 4, a: .20, c: light === 'eve' ? '120,92,70' : '150,150,150' }); if (S.built.kitchen) puff(P.at.fire, 1, { v: 4, r: 3, up: 13, life: 2.6, a: .16, c: '210,200,185' }); }
  g.clearRect(0, 0, fx.width, fx.height); bits = bits.filter((b) => (b.t += dt) < b.life); for (const b of bits) { const k = b.t / b.life; b.x += (b.vx + 4) * dt; b.y += b.vy * dt; b.vx *= 1 - dt * 1.6; b.vy *= 1 - dt * .5; const r = b.r + b.g * k * 1.6, q = g.createRadialGradient(b.x, b.y, 0, b.x, b.y, r); q.addColorStop(0, `rgba(${b.c},${b.a * Math.min(1, k * 8) * (1 - k)})`); q.addColorStop(1, `rgba(${b.c},0)`); g.fillStyle = q; g.fillRect(b.x - r, b.y - r, r * 2, r * 2); }
  if (S.built.kitchen) glow(P.at.fire, 26 + 5 * Math.sin(now / 90) + 4 * Math.sin(now / 37), .34); if (flash > 0) { glow(P.at.muzzle, 150, flash); flash -= dt * 6; }
  shake *= Math.exp(-dt * 5); place.style.transform = `translate(${Math.sin(now / 21) * shake}px,${Math.cos(now / 17) * shake}px) scale(${(1.012 + .006 * Math.sin(now / 4300)).toFixed(4)})`; if (!Q.has('shot')) requestAnimationFrame(frame); }
const glow = (p: [number, number], r: number, a: number) => { g.globalCompositeOperation = 'lighter'; const x = p[0] * W, y = p[1] * H, q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(255,150,50,${a})`); q.addColorStop(1, 'rgba(255,110,20,0)'); g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2); g.globalCompositeOperation = 'source-over'; };

// ---------- words and buttons
const head = el('div'); head.id = 'head'; const low = el('div'); low.id = 'low'; const pins = el('div'); ui.append(pins, head, low); let busy = true;
const when = (t: number) => { const d = new Date(t), n = new Date(), hm = d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }); return d.getDate() === n.getDate() ? hm : `${hm} tomorrow`; }, fightsLeft = (n: number) => (n === 1 ? '1 more fight' : `${n} more fights`);
function tags() { pins.innerHTML = ''; if (busy) return; for (const k of SITES) { const lv = S.built[k], job = S.job?.site === k, open = job && ready(S), t = el('div', 'tag' + (open ? ' go' : job ? ' work' : '')), { x, y } = scr(job ? [P.at[k][0], P.patch[k + 'job'][1]] : P.at[k]); if (!lv && !job) continue; t.innerHTML = open ? '<b>TAP TO OPEN</b>' : job ? `<b><i style="--k:${1 - S.job!.fights / S.job!.of}"></i>BUILDING</b>` : `<b>${NAMES[k].name}</b><small>${[1, 2, 3].map((i) => `<i class="${i <= lv ? 'on' : ''}"></i>`).join('')}</small>`; Object.assign(t.style, { left: Math.min(innerWidth - 62, Math.max(62, x)) + 'px', top: y + 'px' }); t.addEventListener('pointerdown', () => { if (open) void opening(); else if (!job) kit.say(NAMES[k].name, NAMES[k].made, 'gold', 1.6); }); pins.append(t); }
  if (has(S, 'cannon')) { const { x, y } = scr(P.at.gun), t = el('div', 'tag'); t.style.cssText = `left:${x}px;top:${y + 76}px;width:150px;height:92px;padding:0`; t.className = 'hit'; t.style.position = 'absolute'; t.style.transform = 'translate(-50%,-100%)'; t.style.pointerEvents = 'auto'; t.addEventListener('pointerdown', () => salute()); pins.append(t); } }
const go = (to: 'wall' | 'street') => { if (parent !== window) parent.postMessage({ town: 'go', to }, '*'); else location.href = `${to}/index.html?town`; };
const btn = (t: string, f: () => void, two = false) => { const b = el('button', 'bk-btn' + (two ? ' two' : ''), t); b.addEventListener('click', f, { once: true }); return b; };
/** where to next: always there, unless there is something to choose first */
function roads(title: string, text: string) { low.innerHTML = `<h2>${title}</h2><p>${text}</p>`; const r = el('div'); r.id = 'go2'; r.append(btn('THE WALL', () => go('wall')), btn('THE STREET', () => go('street'))); low.append(r); }
let lastShot = 0; function salute() { if (performance.now() - lastShot < 900) return; lastShot = performance.now(); play(`cannon_${1 + Math.floor(Math.random() * 3)}`, .8); flash = 1; shake = 7; puff(P.at.muzzle, 16, { v: 70, r: 11, c: '225,215,200', life: 1.8, a: .5 }); puff(P.at.gun, 6, { v: 50, r: 9 }); }

// ---------- the visit, in order: what you won, what is ready, what to build, where next
function choose() { head.innerHTML = `YOUR SQUARE<small>${total(S)} ${total(S) === 1 ? 'fight' : 'fights'} so far</small>`; const free = SITES.filter((k) => canBuild(S, k)); if (!free.length) { roads('YOUR SQUARE IS FINISHED', 'Hold it.'); return; }
  low.innerHTML = '<h2>BUILD ONE THING TONIGHT</h2>'; const c = el('div'); c.id = 'cards'; for (const k of SITES) { const lv = S.built[k], full = lv >= TOP, b = el('button', 'card' + (full ? ' full' : ''), `<img alt="" src="${DIR}card_${k}.webp"><b>${NAMES[k].name}</b><span>${lv && !full ? 'Even better: ' + NAMES[k].gives.toLowerCase() : NAMES[k].gives}</span><em>${full ? 'FINISHED' : lv ? `LEVEL ${lv + 1}` : 'BUILD'}</em>`); if (!full) b.addEventListener('click', () => void build(k), { once: true }); c.append(b); } low.append(c); }
async function build(k: Site) { if (busy) return; busy = true; S = begin(k); low.innerHTML = ''; hammer(); for (let i = 0; i < 4; i++) setTimeout(() => puff(P.site[k], 10, { v: 55, r: 12 }), i * 220); await sky('eve', S); await wait(.9); busy = false; tags(); waiting(); }
function waiting() { const j = S.job!, n = NAMES[j.site].name; head.innerHTML = 'YOUR SQUARE<small>The work goes on while you are away</small>'; roads(`${n} IS GOING UP`, `Ready after <b>${fightsLeft(j.fights)}</b>, or by itself at <b>${when(j.ready)}</b>`); }
async function opening() { if (busy) return; busy = true; pins.innerHTML = ''; low.innerHTML = ''; const k = finish(); S = load(); if (!k) { busy = false; next(); return; } hammer(); shake = 5; for (let i = 0; i < 3; i++) puff(P.site[k], 14, { v: 80, r: 15, a: .5 }); await dress(S); play('hurrah_1', .5, 1, .2); play('bell_2', .4, 1, .1); kit.say(S.built[k] > 1 ? `${NAMES[k].name} ${S.built[k]}` : NAMES[k].name, NAMES[k].made, 'gold', 2.2); await wait(2.3); busy = false; tags(); choose(); }
function next() { tags(); if (S.job && ready(S)) { head.innerHTML = 'GOOD MORNING<small>They worked all night</small>'; low.innerHTML = `<h2>${NAMES[S.job.site].name} IS READY</h2><p>Tap it to open it</p>`; } else if (S.job) waiting(); else if (!total(S)) { head.innerHTML = 'YOUR SQUARE'; low.innerHTML = '<h2>THEY ARE AT THE WALL</h2><p>They brought a cannon. Win, and it stands on this stone step.</p>'; low.append(btn('HOLD THE WALL', () => go('wall'))); } else choose(); }
async function arrive() { const news = S.log.filter((r) => r.at > S.seen), won = news.some((r) => r.guns > 0), dawn = !!S.job && ready(S); hideGun = won && has(S, 'cannon') === news.reduce((a, r) => a + r.guns, 0); await sky(dawn && !won ? 'dawn' : 'eve', S); document.body.classList.add('here'); parent.postMessage({ town: 'ready' }, '*');
  put({ ...S, seen: Date.now() }); S = load(); await wait(.7);
  if (won) { const first = hideGun; hideGun = false; await dress(S); clank(); shake = 9; puff(P.at.gun, 26, { v: 90, r: 14, a: .5 }); kit.say(first ? 'THEIR CANNON IS YOURS' : `${has(S, 'cannon')} CANNONS TAKEN`, first ? 'It stands in your square now' : '', 'gold', 2.2); await wait(2.4); }
  else if (news.length) { const r = news[news.length - 1]; if (r.note || !r.won) { kit.say(r.won ? 'WELL FOUGHT' : 'STILL STANDING', r.note || 'They did not get in', r.won ? 'gold' : 'ice', 1.8); await wait(2); } }
  if (dawn && light !== 'dawn') { await sky('dawn', S); await wait(1.2); } busy = false; next(); }
addEventListener('resize', fit); fit(); requestAnimationFrame(frame); Object.assign(window, { __sq: { frame, get S() { return S; }, get busy() { return busy; }, salute, get light() { return light; } } });
void arrive().then(() => Object.assign(window, { __ready: 1 }));
