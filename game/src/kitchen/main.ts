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
/** plays a packed film into one texture, a few pictures ahead, at its own speed. A late picture is waited for, never skipped to black */
function player(f: Blob[], first?: WebGLTexture | null) {
  const N = f.length, live = first ?? room.tex(null), got = new Map<number, ImageBitmap | null>(); let shown = -1;
  const need = (k: number) => { for (let i = Math.max(0, k); i < Math.min(N, k + 7); i++) if (i > shown && !got.has(i)) { got.set(i, null); void bitmap(f[i]).then((b) => { if (i > shown) got.set(i, b); else b.close(); }); } };
  return { live, N, need, show(k: number) { k = Math.max(0, Math.min(N - 1, Math.floor(k))); need(k); let j = k; while (j > shown && !got.get(j)) j--; if (j > shown) { room.tex(got.get(j)!, live); shown = j; for (const [i, b] of got) if (i <= j) { b?.close(); got.delete(i); } } return shown; } };
}
const line = (who: string, text: string) => { say.innerHTML = ''; if (who) say.append(Object.assign(document.createElement('small'), { textContent: who })); say.append(text); say.classList.add('on'); }, quiet = () => say.classList.remove('on');
const button = (text: string) => new Promise<void>((r) => { go.textContent = text; go.classList.add('on'); go.addEventListener('pointerdown', () => { go.classList.remove('on'); r(); }, { once: true }); });
const tell = (m: object) => { if (window.parent !== window) window.parent.postMessage(m, '*'); };
let step: (t: number, dt: number) => void = () => {}, last = 0; const u = room.u;
function loop(now: number) { const t = now / 1000, dt = Math.min(.1, t - last); last = t; u.uT = t; step(t, dt); room.draw(); requestAnimationFrame(loop); }
const up = () => { cv.classList.add('on'); last = performance.now() / 1000; requestAnimationFrame(loop); tell({ town: 'ready' }); };

async function opening() {
  const pic = (n: string) => blob(`kitchen/${n}.webp`).then(bitmap), [idle, far, whole, close, back, win, gap, small, fire] = await Promise.all([film('kitchen/idle.bin').then((f) => Promise.all(f.map(bitmap))), pic('far'), pic('whole'), pic('close'), film('kitchen/back.bin'), pic('window'), pic('gap'), pic('small'), film('kitchen/blast.bin')]);
  const still = idle.map((i) => { const t = room.tex(i); i.close(); return t; }), F = room.tex(far), W = room.tex(whole), more = [room.tex(close), room.tex(win), room.tex(gap)], way = player(back), blast = player(fire), S = room.tex(small, null, true), FPS = 30; room.bind(still[0], still[0], F, ...more, blast.live, S); way.need(0);
  type Eye = { x: number; y: number; z: number }; const far0: Eye = { x: 0, y: 0, z: 1 }, hill: Eye = { x: .004, y: -.128, z: 2.36 }, book: Eye = { x: .115, y: .311, z: 2.65 }, near = { ...far0 }; if (room.wide) { hill.y = -.2; book.y = .355; }
  let phase: 'held' | 'back' | 'whole' = 'held', from = 0, born = 0, a = far0, b = far0, t0 = 0, len = 1, done = () => {}; const over = new Promise<void>((r) => { done = r; }); u.uKite = 1;
  /** the eye glides, and the finer picture of the place it goes to comes up on the way */ const glide = (to: Eye, s: number) => { a = { ...near }; b = to; t0 = performance.now() / 1000; len = s; return wait(s); };
  step = (t, dt) => {
    born ||= t; if (u.uRip >= 0) { u.uRip += dt; if (u.uRip > 1.6) u.uRip = -1; }
    if (u.uBoom < 0) room.fly = [188 + 3 * Math.sin(t * 1.7), 231 + 2 * Math.sin(t * 2.3 + 1), .3 + .16 * Math.sin(t * 2.1), 14];
    if (phase === 'held') { // the second strains to go on and cannot: the pieces creep and are pulled back
      const s = (.5 - .5 * Math.cos(t * 1.15)) * (still.length - 1.001), k = Math.floor(s); room.bind(still[k], still[k + 1], F); u.uMix = s - k; const age = t - born; u.uHint += ((age > 2.2 ? 1 : 0) - u.uHint) * Math.min(1, dt * 2.5); if (age > 4.5) { const [x, y] = room.toScreen(246, 276); hand.style.left = `${x}px`; hand.style.top = `${y}px`; hand.classList.add('on'); }
    } else if (phase === 'back') { u.uHint *= .8; const k = way.show((t - from) * FPS); room.bind(way.live, way.live, F); u.uMix = 0; u.uWhole = Math.min(1, Math.max(0, (k / way.N - .6) / .3)); room.cam.x = Math.sin(t * 71) * .0016 * (k / way.N); room.cam.y = Math.sin(t * 57) * .0012 * (k / way.N); if (t - from > way.N / FPS + .06) { phase = 'whole'; u.uHint = 0; room.bind(W, W, F); u.uWhole = 1; done(); }
    } else {
      const e = Math.min(1, Math.max(0, (t - t0) / len)), s = e * e * (3 - 2 * e), up = (e2: Eye) => (b === e2 ? Math.max(a === far0 || b !== a ? Math.min(1, Math.max(0, s * 2 - .6)) : 0, 0) : 0); near.x = a.x + (b.x - a.x) * s; near.y = a.y + (b.y - a.y) * s; near.z = 1 / (1 / a.z + (1 / b.z - 1 / a.z) * s); u.uPane = b === hill ? up(hill) : b === book ? 1 - Math.min(1, s * 3) : 0; u.uClose = up(book); let shake = 0;
      if (u.uBoom >= 0) { u.uBoom += dt; const q = u.uBoom; shake = q > .2 ? Math.exp(-(q - .2) * 3.2) : 0; blast.show(q < 1.8 ? q * 20 : 36 + (q - 1.8) * 6.5); u.uFire = Math.min(1, q * 14);
        // her kite: thrown up and away by the blast, then it comes down the hill, growing, and lies against the glass
        const v = Math.min(1, q / 2.9), g = v * v * (3 - 2 * v), land = Math.max(0, q - 2.9), rock = land > 0 ? .10 * Math.exp(-land * 3) * Math.cos(land * 13) : 0; room.fly = [188 + (207 - 188) * g - 34 * Math.sin(v * 3.14) + 9 * Math.sin(v * 11) * (1 - v), 231 + (398 - 231) * v ** 2.1 - 9 * Math.sin(Math.min(1, v * 3) * 3.14), .60 + rock + (1 - g) * 7.2, 14 + 57.2 * v ** 2.6]; u.uTorn = Math.min(1, v ** 4);
        if (room.wide && q > 1.1 && b === hill) hill.y += (-.05 - hill.y) * Math.min(1, dt * 2.2); } // a sideways phone is too low to hold hill and sill at once: the eye follows the kite down
      room.cam.x = near.x + Math.sin(t * 63) * .0042 * shake / near.z; room.cam.y = near.y + Math.sin(t * 47) * .0034 * shake / near.z; room.cam.z = near.z * (1 + .006 * shake);
    }
  }; up();
  // any touch on the shell or the gun throws it back. A touch anywhere else is seen, and points the way; the second one is taken as meant
  let other = 0; await new Promise<void>((r) => { const f = (e: PointerEvent) => { hush.wake(); const [x, y] = room.toPicture(e.clientX, e.clientY); room.tap = [x, y]; u.uRip = 0; const gun = Math.hypot(x - 225, y - 244) < 62, d = Math.abs((x - 180) * .515 - (y - 515) * .857), shell = d < 88 && x > 20 && x < 345 && y > 395 && y < 650; if (gun || shell || other++ > 0) { removeEventListener('pointerdown', f); r(); } else { born = Math.min(born, performance.now() / 1000 - 2.3); u.uHint = 1; } }; addEventListener('pointerdown', f); });
  hand.classList.remove('on'); phase = 'back'; from = performance.now() / 1000; hush.back(39 / FPS); navigator.vibrate?.(30); await over;
  // the room is whole. Out there somebody waves, with a kite; the shell is on its way home
  blast.need(0); await wait(.25); await glide(hill, 1.5); await wait(.55); u.uBoom = 0; hush.boom(.22); navigator.vibrate?.([0, 220, 60]); await wait(1.5); say.classList.add('top'); line('PIA', 'You threw it back.'); await wait(1.4); hush.tap(); await wait(.6); quiet(); await wait(1.3); hush.birds();
  // the eye goes down to what the child wrote that morning
  await glide(book, 1.9); await wait(2.6); say.classList.remove('top'); say.classList.add('high'); line('PIA', 'That was her kite.'); await wait(3); line('PIA', 'They are in our street now. Go!'); await button('OUT OF THE DOOR');
  beat('kitchen'); quiet(); /* the door, from inside: the street opens on this same picture (next/walkout.ts) */ const door = document.createElement('img'); door.src = `next/plate/door_${innerWidth > innerHeight * 1.05 ? 'w' : 'u'}.webp`; door.alt = ''; door.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .7s;z-index:40'; const seen = await door.decode().then(() => true, () => false); if (seen) { document.body.append(door); void door.offsetWidth; door.style.opacity = '1'; hush.tap(); await wait(.75); } else { cv.classList.remove('on'); await wait(.5); } if (Q.has('town')) tell({ town: 'go', to: 'street' }); else location.href = 'guns.html';
}

async function night() {
  const say_ = evening(), pic = (n: string) => blob(`kitchen/${n}.webp`).then(bitmap), [all, far, near, page] = await Promise.all([pic('evening'), pic('far'), pic('night_close'), pic(`page_${say_.page}`)]), P = room.tex(all); room.bind(P, P, room.tex(far), room.tex(near), room.tex(page)); u.uDusk = 1; u.uWhole = 1; u.uPage = 1; let dial = 0, talk = 0;
  // the eye rests on the room, or on the notebook
  const seat = { x: 0, y: 0, z: 1 }, book = { x: .115, y: room.wide ? .355 : .311, z: 2.65 }; let lean = 0, to = 0; const look = (on: boolean) => { to = on ? 1 : 0; return wait(1.5); };
  step = (t, dt) => { u.uDial += (dial * (.75 + (talk > t ? .5 * Math.abs(Math.sin(t * 13) * Math.sin(t * 7.3)) : .06 * Math.sin(t * 5))) - u.uDial) * Math.min(1, dt * 9); lean += Math.sign(to - lean) * Math.min(Math.abs(to - lean), dt / 1.4); const s = lean * lean * (3 - 2 * lean); room.cam.x = seat.x + (book.x - seat.x) * s; room.cam.y = seat.y + (book.y - seat.y) * s; room.cam.z = 1 / (1 + (1 / book.z - 1) * s); u.uClose = Math.min(1, Math.max(0, s * 2 - .6)); };
  up(); await wait(1.2); dial = .45; const [x, y] = room.toScreen(330, 352); hand.style.left = `${x}px`; hand.style.top = `${y}px`; const touch = () => new Promise<PointerEvent>((r) => addEventListener('pointerdown', r, { once: true }));
  // a tap on the notebook opens it, the next one puts it back; a tap anywhere else is the radio
  let read = false, kites = 0; for (;;) { const late = setTimeout(() => hand.classList.add('on'), 1800), e = await touch(), [px, py] = room.toPicture(e.clientX, e.clientY); clearTimeout(late); hand.classList.remove('on'); hush.wake(); if (px > 160 && px < 260 && py > 370 && py < 480) { line('PIA', kites++ ? 'She will come for it. I will leave the lamp on.' : 'I have not touched it. It smells of smoke.'); const mine = kites; void wait(3).then(() => { if (dial < 1 && mine === kites) quiet(); }); continue; } if (px < 160 || px > 335 || py < 725) break; read = true; await look(true); go.textContent = 'CLOSE'; go.classList.add('on'); await touch(); go.classList.remove('on'); await look(false); }
  hush.radio(true); dial = 1; await wait(1.1);
  for (const [who, text] of say_.lines) { line(who, text); const len = who === 'THE RADIO' ? hush.murmur(text) ?? 0 : 0; talk = performance.now() / 1000 + (len || 1.4); await Promise.race([wait(Math.max(len + 1.5, 1.6 + text.length * .055)), wait(.2).then(touch)]); }
  // last thing before bed: what she wrote about today, unless it has been read already
  hush.radio(false); dial = 0; quiet(); if (!read) { await wait(.5); await look(true); await wait(1.2); } await button('SLEEP'); say_.keep(); cv.classList.remove('on'); await wait(.6); if (Q.has('town')) goHome(); else location.reload();
}
for (const w of [600, 800]) void document.fonts.load(`${w} 25px Deadstill`).catch(() => {}); // the first line must not change its letters while it is read
void (Q.get('part') === 'evening' ? night() : opening());
