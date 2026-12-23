import { Room } from './draw';
import { Hush } from './sound';
import { evening } from './evening';
import { beat, goHome } from '../town/save';
/* THE KITCHEN, one room used twice.
   kitchen.html?part=open      the first thing a new player sees: a shell hangs an inch from the eye; one tap throws the second back. Then the door, and the street.
   kitchen.html?part=evening   after the day's fights: the lamp, and the radio nobody remembers buying.
   ?town = opened from the square, which hears { town: 'ready' }, then { town: 'go', to: 'street' } or { town: 'home' }. Nothing is saved before the last line. */
const Q = new URLSearchParams(location.search), $ = <T extends Element = HTMLElement>(q: string) => document.querySelector(q) as unknown as T, cv = $<HTMLCanvasElement>('#c'), say = $('#say'), go = $('#go'), hand = $<SVGElement>('#hand');
const room = new Room(cv), hush = new Hush(), wait = (s: number) => new Promise<void>((r) => setTimeout(r, s * 1000)); addEventListener('resize', () => room.size());
const blob = async (u: string) => { const r = await fetch(u); if (!r.ok) throw new Error(`${u} ${r.status}`); return r.blob(); }, bitmap = (b: Blob) => createImageBitmap(b);
/** many small pictures in one file: how many, their lengths, then the pictures */
async function film(u: string) { const b = await blob(u), n = new Uint32Array(await b.slice(0, 4).arrayBuffer())[0], len = new Uint32Array(await b.slice(4, 4 + n * 4).arrayBuffer()); let at = 4 + n * 4; return [...len].map((l) => b.slice(at, at += l, 'image/webp')); }
const line = (who: string, text: string) => { say.innerHTML = ''; if (who) say.append(Object.assign(document.createElement('small'), { textContent: who })); say.append(text); say.classList.add('on'); }, quiet = () => say.classList.remove('on');
const button = (text: string) => new Promise<void>((r) => { go.textContent = text; go.classList.add('on'); go.addEventListener('pointerdown', () => { go.classList.remove('on'); r(); }, { once: true }); });
const tell = (m: object) => { if (window.parent !== window) window.parent.postMessage(m, '*'); };
let step: (t: number, dt: number) => void = () => {}, last = 0; const u = room.u;
function loop(now: number) { const t = now / 1000, dt = Math.min(.1, t - last); last = t; u.uT = t; step(t, dt); room.draw(); requestAnimationFrame(loop); }
const up = () => { cv.classList.add('on'); last = performance.now() / 1000; requestAnimationFrame(loop); tell({ town: 'ready' }); };

async function opening() {
  const [idle, far, whole, close, back] = await Promise.all([film('kitchen/idle.bin').then((f) => Promise.all(f.map(bitmap))), blob('kitchen/far.webp').then(bitmap), blob('kitchen/whole.webp').then(bitmap), blob('kitchen/close.webp').then(bitmap), film('kitchen/back.bin')]);
  const still = idle.map((i) => { const t = room.tex(i); i.close(); return t; }), F = room.tex(far), W = room.tex(whole), C = room.tex(close), live = room.tex(null), N = back.length, FPS = 30, ready: (ImageBitmap | undefined)[] = []; room.bind(still[0], still[0], F);
  const need = (k: number) => { for (let i = k; i < Math.min(N, k + 7); i++) if (!(i in ready)) { ready[i] = undefined; void bitmap(back[i]).then((b) => { ready[i] = b; }); } }; need(0);
  let phase: 'held' | 'back' | 'whole' = 'held', from = 0, shown = -1, born = 0, done = () => {}; const over = new Promise<void>((r) => { done = r; }); u.uKite = 1;
  step = (t, dt) => {
    born ||= t; if (u.uRip >= 0) { u.uRip += dt; if (u.uRip > 1.6) u.uRip = -1; }
    if (phase === 'held') { // the second strains to go on and cannot: the pieces creep and are pulled back
      const s = (.5 - .5 * Math.cos(t * 1.15)) * (still.length - 1.001), k = Math.floor(s); room.bind(still[k], still[k + 1], F); u.uMix = s - k; const age = t - born; u.uHint += ((age > 2.2 ? 1 : 0) - u.uHint) * Math.min(1, dt * 2.5); if (age > 4.5) { const [x, y] = room.toScreen(246, 276); hand.style.left = `${x}px`; hand.style.top = `${y}px`; hand.classList.add('on'); }
    } else if (phase === 'back') { u.uHint *= .8; const k = Math.max(0, Math.min(N - 1, Math.floor((t - from) * FPS))); need(k + 1); if (k !== shown && ready[k]) { room.tex(ready[k]!, live); room.bind(live, live, F); u.uMix = 0; shown = k; for (let i = 0; i < k; i++) { ready[i]?.close(); ready[i] = undefined; } } u.uWhole = Math.min(1, Math.max(0, (k / N - .6) / .3)); room.cam.x = Math.sin(t * 71) * .0016 * (k / N); room.cam.y = Math.sin(t * 57) * .0012 * (k / N); if (t - from > N / FPS + .06) { phase = 'whole'; u.uHint = 0; room.bind(W, W, F, C); u.uWhole = 1; done(); } }
    else if (u.uBoom >= 0) { u.uBoom += dt; const e = Math.exp(-Math.max(0, u.uBoom - .2) * 3.2) * (u.uBoom > .2 ? 1 : 0); room.cam.x = near.x + Math.sin(t * 63) * .0042 * e; room.cam.y = near.y + Math.sin(t * 47) * .0034 * e; room.cam.z = near.z + .006 * e; }
  };
  const near = { x: 0, y: 0, z: 1 }; up();
  // any touch on the shell or the gun throws it back. A touch anywhere else is seen, and points the way; the second one is taken as meant
  let other = 0; await new Promise<void>((r) => { const f = (e: PointerEvent) => { hush.wake(); const [x, y] = room.toPicture(e.clientX, e.clientY); room.tap = [x, y]; u.uRip = 0; const gun = Math.hypot(x - 225, y - 244) < 62, d = Math.abs((x - 180) * .515 - (y - 515) * .857), shell = d < 88 && x > 20 && x < 345 && y > 395 && y < 650; if (gun || shell || other++ > 0) { removeEventListener('pointerdown', f); r(); } else { born = Math.min(born, performance.now() / 1000 - 2.3); u.uHint = 1; } }; addEventListener('pointerdown', f); });
  hand.classList.remove('on'); phase = 'back'; from = performance.now() / 1000; hush.back(39 / FPS); navigator.vibrate?.(30); await over;
  await wait(1.05); u.uBoom = 0; hush.boom(.22); navigator.vibrate?.([0, 220, 60]); await wait(2.1); hush.birds();
  line('PIA', 'You threw it back.'); await wait(2.3); quiet(); await wait(.3);
  // the eye goes down to what the child drew that morning: the hill, the gun, and someone with a red kite
  const t0 = performance.now() / 1000, glide = step; step = (t, dt) => { const e = Math.min(1, (t - t0) / 2.3), s = e * e * (3 - 2 * e); near.x = .118 * s; near.y = (room.wide ? .355 : .292) * s; near.z = 1 + 1.5 * s; u.uClose = Math.min(1, Math.max(0, e * 2 - .6)); Object.assign(room.cam, near); glide(t, dt); };
  await wait(4.6); say.classList.add('high'); line('PIA', 'That was her kite.'); await wait(3); line('PIA', 'They are in our street now. Go!'); await button('OUT OF THE DOOR');
  beat('kitchen'); quiet(); cv.classList.remove('on'); await wait(.5); if (Q.has('town')) tell({ town: 'go', to: 'street' }); else location.href = 'guns.html';
}

async function night() {
  const [pic, far] = await Promise.all([blob('kitchen/evening.webp').then(bitmap), blob('kitchen/far.webp').then(bitmap)]), P = room.tex(pic); room.bind(P, P, room.tex(far)); u.uDusk = 1; u.uWhole = 1; let dial = 0, talk = 0; const say_ = evening();
  step = (t, dt) => { u.uDial += (dial * (.75 + (talk > t ? .5 * Math.abs(Math.sin(t * 13) * Math.sin(t * 7.3)) : .06 * Math.sin(t * 5))) - u.uDial) * Math.min(1, dt * 9); };
  up(); await wait(1.2); dial = .45; const [x, y] = room.toScreen(362, 345); hand.style.left = `${x}px`; hand.style.top = `${y}px`; const late = setTimeout(() => hand.classList.add('on'), 1800), touch = () => new Promise<void>((r) => addEventListener('pointerdown', () => r(), { once: true }));
  await touch(); clearTimeout(late); hand.classList.remove('on'); hush.wake(); hush.radio(true); dial = 1; await wait(1.1);
  for (const [who, text] of say_.lines) { line(who, text); const len = who === 'THE RADIO' ? hush.murmur(text) ?? 0 : 0; talk = performance.now() / 1000 + (len || 1.4); await Promise.race([wait(Math.max(len + 1.5, 1.6 + text.length * .055)), wait(.5).then(touch)]); }
  hush.radio(false); dial = 0; quiet(); await button('SLEEP'); say_.keep(); cv.classList.remove('on'); await wait(.6); if (Q.has('town')) goHome(); else location.reload();
}
for (const w of [600, 800]) void document.fonts.load(`${w} 25px Deadstill`).catch(() => {}); // the first line must not change its letters while it is read
void (Q.get('part') === 'evening' ? night() : opening());
