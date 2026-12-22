// Story flow between scenes (engagement review, 20 Dec): every chapter opens on a short story card (why you are here,
// what is at stake) and ends on a completion card (what your choice did, what comes next, one tap into the next
// chapter). Progress is kept in localStorage so Continue on the title goes to the next unplayed chapter, and choices
// are kept for later chapters (tw.choices). Game code only fires events, so views never import the front end:
//   dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'ch4', outcome: 'clay_pit' } }))
//   dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['...'], ms: 2600 } }))   // white-out with text (falls)
import { SCENES } from './scenes';
import { local } from './settings';

type Story = { intro: string[]; next: string | null; done: string; end: (o?: string) => { title: string; body: string } };
export const STORY: Record<string, Story> = {
  highward: {
    intro: ['Veyra. The year Highward was finished.', 'Everything in this city stands on something older: a train on a cart, a jet on a paper glider.',
      'Tonight someone is cutting those threads. What he cuts comes back hollow, and it is coming for you.'],
    next: 'f1', done: 'Prologue complete',
    end: (o) => ({ title: 'The oldest thread', body: (/^kept/.test(o ?? '') ? 'You hurt him. Nobody ever has. ' : '') + 'The Unturner cut the thread all the others grow from: fire. Highward fell out of time, and you fell with it, nine thousand years down to the same valley.' }),
  },
  f1: {
    intro: ['Nine thousand years before Highward.', 'You landed in the valley where fire began. The band has one ember, and the Unturner\u2019s Hollow want it.',
      'They are people unmade from history. Time is your weapon.'],
    next: 'timeline', done: 'Rift 1 complete',
    end: (o) => { const [r, loops, secs, stars] = (o ?? 'lost-0-0-0').split('-'), n = Number(loops), grade = '\u2605'.repeat(Number(stars)) + '\u2606'.repeat(3 - Number(stars));
      const clock = (x: number) => `${Math.floor(x / 60)}:${String(x % 60).padStart(2, '0')}`;
      let best = Number(local.get('f1_best') ?? 0); if (r === 'kept' && (!best || Number(secs) < best)) { best = Number(secs); local.set('f1_best', String(best)); }
      const how = `${grade}  ${clock(Number(secs))}${best && r === 'kept' ? ` (best ${clock(best)})` : ''}, ${n === 0 ? 'no lives lost' : `${n} ${n === 1 ? 'life' : 'lives'} looped`}. `;
      return r === 'kept' ? { title: 'The fire held', body: how + (n ? 'Your past lives fought beside you, and the Hollow broke on all of you at once. ' : 'You held them alone. ') + 'The band never saw you, but tonight they sleep warm, and tomorrow they will try to make fire of their own.' }
        : { title: 'The Hollow took the fire', body: how + 'The ember went out in the dark between moments. This valley faces its first winter cold. Time can still be turned: try again.' }; },
  },
  b1: {
    intro: ['The band has fire now. All of Veyra can see it.', 'The Unturner has stopped sending hunters. Tonight he has sent a host.',
      'Light the torches. Stand in the line. Every life you ever lost is standing with you.'],
    next: 'timeline', done: 'Era I complete',
    end: (o) => { const [r, loops, secs, stars, standing, army, echoes, right, asked] = (o ?? 'lost-0-0-0-1-20-0-0-0').split('-'), n = Number(loops), e = Number(echoes);
      const how = `${'\u2605'.repeat(Number(stars))}${'\u2606'.repeat(3 - Number(stars))}  ${Math.floor(Number(secs) / 60)}:${String(Number(secs) % 60).padStart(2, '0')}, ${n === 0 ? 'time never looped' : `time looped ${n === 1 ? 'once' : `${n} times`}`}. `;
      const led = e ? `${e} of your past lives stood in this battle. ` : 'None of your past lives stood with you yet: win fights to leave Echoes, and they will join this line. ';
      return r === 'kept' ? { title: 'The torches held', body: how + `${led}${standing} of ${army} still stand. You read ${right} of his ${asked} attacks right.` }
        : { title: 'The torches went out', body: how + led + 'Watch what they are about to do: hold against a charge, charge the throwers, fall back from a slam.' }; },
  },
  ch1: {
    intro: ['Nine thousand years before Highward.', 'The same valley. No city, no roads, no fire. Winter is coming and the band sleeps cold.',
      'Highward\u2019s roots still reach down here. Find where fire can begin before the Unturner does.'],
    next: 'ch2', done: 'Chapter 1 complete',
    end: () => ({ title: 'Two roots of fire', body: 'The struck tree and the sparking stream. Fire is possible here. Nobody has learned to keep it yet.' }),
  },
  ch2: {
    intro: ['Nobody on Veyra has made fire on purpose.', 'At the knapping stone, sparks fly every time flint meets flint. Every one dies on cold ground.',
      'Freeze one in the air. Give it something to fall on.'],
    next: 'ch4', done: 'Chapter 2 complete',
    end: (o) => ({ title: 'One breath of fire', body: `The ember glowed on the ${({ dry_moss: 'moss', bird_nest: 'nest', wood_shavings: 'shavings' } as Record<string, string>)[o ?? ''] ?? 'tinder'} and died. It was enough: someone at the stone saw it, and will try again.` }),
  },
  ch4: {
    intro: ['The green storm.', 'Lightning has only ever taken from the band. Tonight you choose where it lands.',
      'Each choice teaches the valley something different. There is no right answer, and the valley will remember.'],
    next: 'ch5', done: 'Chapter 3 complete',
    end: (o) => o === 'wood_store' ? { title: 'Fire that lasts', body: 'The wood store caught and burned all night. The band has its first lasting fire, and no winter fuel left. They will have to go out and find more.' }
      : o === 'clay_pit' ? { title: 'The bowls came out hard', body: 'The fire in the clay pit was dead by morning, but the bowls had baked hard as stone. The band can carry water now.' }
      : { title: 'The old tree burned', body: 'The old tree went up like a torch and lit the whole valley. Everyone saw what fire can do. Now they are afraid of it, and they want it.' },
  },
  ch5: {
    intro: ['The first frost.', 'The band has fire now, and its first tools. Tonight they begin to vanish. Not stolen: forgotten. The Unturner is cutting what they have learned.',
      'He stands outside time, so Hold only slows him. While time is held, tap what is fading to keep it.'],
    next: 'ch6', done: 'Chapter 4 complete',
    end: (o) => { const [c, n] = (o ?? 'none-0').split('-'), kept = `You kept ${n} of the 6 things he cut first. `,
      glass = ' By the cold hearth he left something behind: a sliver of glass, still warm, with a child\u2019s handprint in it. Nobody on Veyra will make glass for thousands of years.';
      return c === 'blades' ? { title: 'The songs are gone', body: kept + 'The band can still make blades, but nobody remembers the old songs. The flute lies by the fire and nobody knows what it is for.' + glass }
        : c === 'songs' ? { title: 'The blades are gone', body: kept + 'The flute still plays and the band still sings, but nobody remembers how to knap a blade. They will have to learn it again, the slow way.' + glass }
        : { title: 'Both forgotten', body: kept + 'The last cut took the knapping stones and the flute together. The band is quieter now, and its hands are empty.' + glass }; },
  },
  ch6: {
    intro: ['The first snow is coming.', 'For the first time, see the band from above. They need warmth, shelter and food to get through the winter.',
      'You never tell them what to build. Mark what they need, and watch them work out how.'],
    next: 'ch7', done: 'Chapter 5 complete',
    end: (o) => { const [short, fam] = (o ?? 'held-alone').split('-'), joined = fam === 'joined';
      const famLine = joined ? ' Two families wintered as one band, the biggest the valley has ever seen.' : ' The family you turned away was never seen again.';
      const orbit = ' From orbit tonight, Veyra is dark except for one small light: yours.';
      if (short === 'held') return { title: 'The camp holds', body: 'Snow on every roof, smoke from every fire, food enough for the dark months.' + famLine + orbit };
      const lack = short.split('+').map((n) => ({ warmth: 'warmth', shelter: 'shelter', food: 'food' } as Record<string, string>)[n] ?? n).join(' and ');
      return { title: 'A hard winter', body: `The camp ran short of ${lack}. Some of the band will not see the spring, and the ones who do will build differently next time.` + famLine + orbit }; },
  },
  ch7: {
    intro: ['The end of the first winter.', 'A storm is coming up the valley, the kind the band has no word for yet. It will tear the camp apart.',
      'Hold stops the world, and the rain with it. Catch what the wind takes.'],
    next: 'ch8', done: 'Chapter 6 complete',
    end: (o) => { const [c, kept, lost] = (o ?? 'stay-0-0').split('-'), tally = `${kept} ${kept === '1' ? 'thing' : 'things'} pegged down, ${lost} lost to the wind. `,
      seam = ' In the morning, where the storm tore the riverbank open, a seam of green stone shows through. Nobody knows yet what it is.';
      return c === 'move' ? { title: 'The camp on the ridge', body: tally + 'They carried everything up to the ridge in the dark. By dawn the meadow where the tents had stood was flattened, and the band was dry.' + seam }
        : { title: Number(lost) > Number(kept) ? 'The storm took its share' : 'They held the camp', body: tally + 'The band stayed and fought the wind for every pole and hide. The stores came through the night, and so did they.' + seam }; },
  },
  ch8: {
    intro: ['The night after the storm.', 'Ama, who keeps the band\u2019s fire, found a green stone where the storm tore the riverbank open. She thinks it is only pretty. It is copper ore.',
      'Copper runs at 1085 degrees, and a wood fire never gets that hot. You can\u2019t tell her. Hold time, and put things where she will find them.'],
    next: 'ch3', done: 'Chapter 7 complete',
    end: (o) => { const [r] = (o ?? 'cold').split('-');
      return r === 'bead' ? { title: 'The first metal', body: 'Ama tipped a bead of copper out of the bowl, no bigger than a seed, and wore it on a cord for the rest of her life. Nobody on Veyra had made metal before. It will be a hundred years before anyone makes a knife of it, but the band will never forget how green fire looks.' }
        : { title: 'Only a stone', body: 'The coals went grey before the stone gave anything up. Ama kept it anyway, because it was pretty. Years later her children went looking for the seam it came from.' }; },
  },
  ch3: {
    intro: ['Winter has passed. The band kept its fire, and some of what it nearly forgot.', 'Where they carry that fire now decides who they become.',
      'You hold a Ripple stone. Set it down, and watch fifty years happen.'],
    next: 'valley', done: 'Chapter 8 complete',
    end: (o) => ({ title: o === 'river' ? 'The people of the bend' : o === 'high' ? 'The watchers on the high ground' : 'The herders of the plain',
      body: 'This is the future you kept. Fifty years of fire, and a band that remembers a walker who came out of the storm.' }),
  },
  e4: {
    intro: ['Thousands of years after Ama.', 'The same valley. Kingdoms, clocks, and today the first steam train, built on one woman\u2019s gears: an idea no history ever had.',
      'The Unturner is cutting the line. You cannot save both the train and the idea. Choose where the idea hides.'],
    next: null, done: 'Era IV \u00b7 The Hidden Idea',
    end: (o) => o === 'past' ? { title: 'Hidden in the past', body: 'The idea sank into the valley\u2019s oldest ground, back toward Ama\u2019s fire. The line was never cut: the train ran on. But the gears are no longer hers. Every age after Ama grew up with them, and nobody remembers who first thought of them.' }
      : { title: 'Hidden in the future', body: 'The idea rose to Highward, thousands of years ahead, where the Unturner was not looking. The line came apart into the old cart road, and the train stood still as three carts. The idea survives, but this age will wait a long time for steam.' },
  },
  e5: {
    intro: ['The age of bright wire.', 'The same valley, thousands of years on. Wires hum in the towns; on the east crest stands a machine nobody has flown.',
      'The Unturner is cutting the threads of this age. Fly her before her thread is cut.'],
    next: null, done: 'Era V \u00b7 The Unbuilt Machine',
    end: (o) => o === 'daring' ? { title: 'She rode the wind', body: 'The long wings flew, and the valley saw a person ride the air on purpose. The daring design is the one they will copy. It will break bones before it teaches them.' }
      : { title: 'A short, safe hop', body: 'The short wings came down gently in the meadow. Nobody was hurt, and nobody was amazed. The machine will be improved slowly and carefully, and flight will take a generation longer to come.' },
  },
};
const LAUNCH_END = 'The Night of Torches is coming. The Unturner wants the future you kept. Add Turnwater to your Home Screen to be first in.';
const LAST = 'ch3';   // the last story chapter in this build (Ripple): its end card offers the valley walk

const done = () => new Set((local.get('done') ?? '').split(',').filter(Boolean));
export const isDone = (id: string) => done().has(id);
export function choices(): Record<string, string> { try { return JSON.parse(local.get('choices') ?? '{}'); } catch { return {}; } }
/** where Continue goes: the first scene in story order not yet finished (the valley once every chapter is done) */
// Season 0 (22 Dec): after the two fights, Continue goes to the timeline, where tonight's Daily Rift and the streak live
// (the old walking chapters stay reachable from chapter select only)
export function nextScene(): string { for (const id of ['highward', 'f1']) if (!isDone(id)) return id; return 'timeline'; }

const css = `
.fl{position:fixed;inset:0;z-index:45;display:flex;flex-direction:column;justify-content:center;align-items:center;padding:calc(var(--sa-t) + 24px) calc(28px + var(--sa-r)) calc(var(--sa-b) + 24px) calc(28px + var(--sa-l));
  background:radial-gradient(ellipse at 50% 55%,rgba(6,8,11,.72),rgba(6,8,11,.93));opacity:0;transition:opacity .6s;text-align:center;pointer-events:auto}
.fl.on{opacity:1}
.fl .k{font-size:11.5px;font-weight:650;letter-spacing:.42em;text-indent:.42em;text-transform:uppercase;color:var(--gold)}
.fl .l{max-width:30em;margin:14px 0 0;font-size:clamp(17px,4.6vw,22px);line-height:1.45;font-weight:560;color:#f6eedf;text-shadow:0 2px 16px #000;opacity:0;transform:translateY(8px);transition:opacity .9s,transform .9s}
.fl .l.on{opacity:1;transform:none}
.fl .l.first{font-size:clamp(22px,6vw,30px);font-weight:700;letter-spacing:.02em}
.fl .tap{position:absolute;bottom:calc(var(--sa-b) + 26px);left:0;right:0;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;color:rgba(255,240,215,.55);opacity:0;transition:opacity .6s}
.fl .tap.on{opacity:1}
.fl h2{margin:10px 0 0;font-size:clamp(26px,7vw,36px);font-weight:750;color:#fff6e4;text-shadow:0 2px 18px #000}
.fl p{max-width:28em;margin:14px 0 0;font-size:16px;line-height:1.5;color:#e8dfcd}
.fl .n{max-width:26em;margin-top:14px;font-size:14.5px;line-height:1.45;color:#d8ccb4}
.fl .b{display:flex;flex-direction:column;gap:10px;width:min(88vw,380px);margin-top:26px}
.fl .b a,.fl .b button{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:56px;border-radius:16px;text-decoration:none;font-size:15px;font-weight:650;border:1px solid var(--line);background:var(--glass);color:var(--ink)}
.fl .b a.pri{color:#1b1307;background:linear-gradient(180deg,var(--gold2),var(--gold));border:0}
.fl .b a.pri b{font-size:16px;letter-spacing:.12em;text-transform:uppercase}.fl .b a.pri span{font-size:12px;opacity:.72;margin-top:2px}
.fl.white{background:#fff;transition:opacity 1.2s}.fl.white .l{color:#1d1a14;text-shadow:none}
#flShade{position:fixed;left:0;right:0;top:0;height:calc(var(--sa-t) + 190px);z-index:4;pointer-events:none;background:linear-gradient(180deg,rgba(0,0,0,.6) 0%,rgba(0,0,0,.42) 55%,rgba(0,0,0,0))}
`;
let styled = false;
function style() { if (styled) return; styled = true; const s = document.createElement('style'); s.textContent = css; document.head.append(s); }
export const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]!));

/** the shell pauses the game loop while a card is up (ui.paused) */
export function overlay(cls = '') { style();
  if (!cls.includes('white')) document.querySelectorAll<HTMLElement>('.fl.white').forEach((w) => { w.style.transition = 'opacity .35s'; close(w); });   // the next card never lies over the white-out's words
  const o = document.createElement('div'); o.className = 'fl ' + cls; document.body.append(o); requestAnimationFrame(() => o.classList.add('on'));
  o.addEventListener('pointerdown', (e) => e.stopPropagation()); return o; }
export function close(o: HTMLElement) { o.classList.remove('on'); setTimeout(() => o.remove(), 650); }

/** opening story card: lines fade in one by one, tap to hurry or close. Shown every first play of a scene. */
export function intro(id: string, then: () => void) {
  const st = STORY[id]; if (!st || local.get('story_' + id) === '1') { then(); return; }
  const o = overlay(); const sc = SCENES[id];
  o.innerHTML = `<div class="k">${esc(sc.kicker)}</div>` + st.intro.map((l, i) => `<div class="l${i === 0 ? ' first' : ''}">${esc(l)}</div>`).join('') + '<div class="tap">Tap to begin</div>';
  const ls = [...Array.from(o.querySelectorAll<HTMLElement>('.l')), o.querySelector<HTMLElement>('.tap')!]; let i = 0, timer = 0;
  const step = () => { if (i < ls.length) { ls[i++].classList.add('on'); timer = window.setTimeout(step, i === 1 ? 900 : 1500); } };
  timer = window.setTimeout(step, 350);
  o.addEventListener('pointerup', () => { if (i < ls.length) { clearTimeout(timer); while (i < ls.length) ls[i++].classList.add('on'); return; }
    local.set('story_' + id, '1'); close(o); then(); });
}

/** white-out with lines (the fall from Highward); resolves when it has played */
export function fade(lines: string[], ms = 2600) {
  return new Promise<void>((res) => { const o = overlay('white'); o.innerHTML = lines.map((l, i) => `<div class="l${i === 0 ? ' first' : ''}">${esc(l)}</div>`).join('');
    const ls = o.querySelectorAll<HTMLElement>('.l'); ls.forEach((l, i) => setTimeout(() => l.classList.add('on'), 900 + i * 800));
    setTimeout(() => { res(); setTimeout(() => close(o), 400); }, 900 + lines.length * 800 + ms); });
}

/** completion card: what happened, then one tap into what comes next */
export function complete(id: string, outcome: string | undefined, onStay: () => void) {
  const st = STORY[id]; if (!st || document.getElementById('flEnd')) return;
  const d = done(); d.add(id); local.set('done', [...d].join(','));
  if (outcome) { const c = choices(); c[id] = outcome; local.set('choices', JSON.stringify(c)); }
  const nx = st.next && SCENES[st.next] ? st.next : null; if (nx) local.set('last', nx);
  const e = st.end(outcome); const o = overlay(); o.id = 'flEnd';
  const last = id === LAST, retry = /^lost/.test(outcome ?? ''), fight = /^[fb]\d|^daily/.test(id), parts = (outcome ?? '').split('-');   // a lost fight offers the fight again first
  const again = fight && !retry && Number(parts[3]) < 3;   // won without 3 stars: offer a run at them
  const chs = Object.keys(STORY).filter((k) => k !== 'highward'), nDone = chs.filter((k) => d.has(k)).length;
  o.innerHTML = `<div class="k">${esc(st.done)}${id === 'highward' || fight ? '' : ` \u00b7 ${nDone} of ${chs.length} chapters`}</div><h2>${esc(e.title)}</h2><p>${esc(e.body)}</p>${last ? `<div class="n">${esc(LAUNCH_END)}</div>` : ''}
    <div class="b">${retry ? `<a class="pri" href="?s=${id}&nostory${fight && parts[4] ? `&from=${esc(parts[4])}` : ''}"><b>Try again</b><span>${fight && parts[4] ? `From wave ${esc(parts[4])}` : esc(SCENES[id]?.name ?? '')}</span></a>` : ''}${again ? `<a class="${nx ? '' : 'pri'}" href="?s=${id}&nostory"><b>Go for 3 stars</b><span>${esc(SCENES[id]?.name ?? '')}</span></a>` : ''}${nx ? `<a class="${retry ? '' : 'pri'}" href="?s=${nx}"><b>${last ? 'Walk the valley' : 'Next'}</b><span>${esc(SCENES[nx].kicker)} \u00b7 ${esc(SCENES[nx].name)}</span></a>` : ''}
    ${id === 'highward' || id === 'f1' ? '' : '<button data-a="stay">Stay here</button>'}<a href="${location.pathname}">Title</a></div>`;
  o.querySelector('[data-a=stay]')?.addEventListener('click', () => { close(o); onStay(); });
}

/** a soft shade behind the top-left objective so it reads over a bright sky */
export function shadeTop() { style(); if (!document.getElementById('flShade')) { const s = document.createElement('div'); s.id = 'flShade'; document.body.append(s); } }

