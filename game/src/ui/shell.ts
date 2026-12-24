// The game's front end: title screen, chapter select, loading screen (byte-counted % + time left), settings, pause menu,
// first-play hints, error/offline screens, credits, add-to-home-screen. Loads before main.ts and never touches three.js,
// so the title is interactive while the game code is still arriving. main.ts talks to it through `ui`.
import { SCENES, ORDER } from './scenes';
import { settings, saveSettings, graphicsParams, local, Settings } from './settings';
import { ultra } from '../tier';
import { t, LANGS, Key } from './strings';
import { audio } from '../audio/audio';
import * as flow from './flow';
import * as rift from './rift';
import * as daily from '../fight/daily';
import * as raids from './raids';
import { learn, raids as myRaids, target as raidTarget } from '../fight/raids';
import { current as recording } from '../fight/learn';
import { FILM_CREDITS_HTML } from './credits_films';
import { AUDIO_CREDITS_HTML } from './credits_audio';   // generated from public/audio/CREDITS.json (tools/audio/gen_credits.py)

const svg = (d: string, s = 24) => `<svg viewBox="0 0 24 24" width="${s}" height="${s}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const ICON = {
  pause: svg('<path d="M9 6v12M15 6v12"/>', 22),
  close: svg('<path d="M6 6l12 12M18 6L6 18"/>', 20),
  warn: svg('<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.5"/>', 40),
  offline: svg('<path d="M2 8.5a15 15 0 0 1 20 0M5 12a10 10 0 0 1 14 0M8.5 15.5a5 5 0 0 1 7 0M12 19v.5"/><path d="M3 3l18 18"/>', 40),
  share: svg('<path d="M12 3v12M8 7l4-4 4 4"/><path d="M6 11v9h12v-9"/>', 20),
  plus: svg('<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M12 8v8M8 12h8"/>', 20),
};
const q0 = new URLSearchParams(location.search);
const shot = q0.has('shot');
const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const h = (tag: string, cls = '', html = '') => { const e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; return e; };
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]!));

// ---------- errors the launch gate reads: window.__twErrors (plus console.error) ----------
const errs: string[] = ((window as any).__twErrors ??= []);
function record(m: string) { errs.push(m); console.error('[turnwater]', m); }

// ---------- ?s=<scene> expands to the view's parameters (and the graphics setting's scatter density) ----------
export const sceneId = (() => { const s = q0.get('s'); return s && SCENES[s] ? s : null; })();
if (sceneId === 'raid' && !raidTarget()) location.replace('?s=raids&bad=1');   // a link cut short on its way
if (sceneId) {
  const m = new URLSearchParams(location.search); new URLSearchParams(SCENES[sceneId].q).forEach((v, k) => { if (!m.has(k)) m.set(k, v); });
  const g = graphicsParams(); if (g.q !== null && !m.has('q')) m.set('q', String(g.q));
  history.replaceState(null, '', '?' + m.toString());
}
const playing = !!new URLSearchParams(location.search).get('view');
document.documentElement.classList.toggle('calm', settings().reduceMotion || matchMedia('(prefers-reduced-motion: reduce)').matches);

// ---------- byte counter: every fetch's body is counted as it streams in ----------
let loaded = 0, expect = 0, t0 = performance.now(), lastByte = performance.now(), isReady = false, failed = false;
const nativeFetch = window.fetch.bind(window);
window.fetch = async (...a: Parameters<typeof fetch>) => {
  let r: Response;
  try { r = await nativeFetch(...a); }
  catch (e) { if (!isReady) { record(`fetch failed ${String(a[0])}`); if (!navigator.onLine) fail('offline', e); } throw e; }
  const src = String(a[0] instanceof Request ? a[0].url : a[0]);   // blob:/data: = textures unpacked from a glb already counted
  if (!/^(blob|data):/.test(src)) try { const rd = r.clone().body?.getReader(); if (rd) (async () => { for (;;) { const { done, value } = await rd.read(); if (done) break; loaded += value.length; lastByte = performance.now(); } })().catch(() => {}); } catch { /* counted as zero */ }
  if (!r.ok) record(`${r.status} ${String(a[0])}`);
  return r;
};
(window as any).__loaded = () => loaded;

// ---------- loading screen ----------
let tipI = 0, tipTimer = 0, paintTimer = 0;
function startLoading() {
  const sc = sceneId ? SCENES[sceneId] : null; const ld = $('ld'); ld.classList.add('on');
  if (sc) { $('ldKick').textContent = sc.kicker; $('ldName').textContent = sc.name; $('ldTip').textContent = sc.tips[0]; if (!['timeline', 'daily', 'raid', 'raids'].includes(sceneId!)) local.set('last', sceneId!); }
  $('ldCancel').textContent = t('cancel'); $('ldCancel').onclick = () => { location.href = location.pathname; };
  if (sc && sc.tips.length > 1) tipTimer = window.setInterval(() => { const e = $('ldTip'); e.style.opacity = '0'; setTimeout(() => { e.textContent = sc.tips[++tipI % sc.tips.length]; e.style.opacity = '1'; }, 350); }, 6500);
  fetch('ui/loadsize.json', { cache: 'no-cache' }).then((r) => r.json()).then((m) => { expect = m[sceneId ?? ''] ?? 0; }).catch(() => {});
  paintTimer = window.setInterval(paint, 200); paint();
}
function paint() {
  if (isReady || failed) return;
  const el = (performance.now() - t0) / 1000;
  // bytes against this scene's measured total, held at 99 until the view has actually drawn
  const p = expect ? Math.min(99, Math.floor(loaded / expect * 100)) : Math.min(90, Math.floor(90 * (1 - Math.exp(-loaded / 1.2e8))));
  $('ldFill').style.width = p + '%'; $('ldPct').textContent = p + '%';
  let sub = `${(loaded / 1e6).toFixed(0)}${expect ? ' / ' + (expect / 1e6).toFixed(0) : ''} MB`;
  if (expect && loaded >= expect * 0.985) sub = t('building') + '\u2026';
  else if (expect && el > 3 && loaded > 2e6) { const left = (expect - loaded) / (loaded / el); sub += ` \u00b7 ${left < 60 ? `about ${Math.max(5, Math.round(left / 5) * 5)} s` : `about ${Math.round(left / 60)} min`} ${t('left')}`; }
  $('ldSub').textContent = sub;
  // a stall with nothing arriving: say so instead of sitting on a frozen bar
  // (desktop 4K tier: once every byte is in, a long first build is the GPU compiling/drawing the bigger frame, not a stall)
  if (performance.now() - lastByte > 60000 && el > 60 && !(expect && loaded >= expect * 0.985 && ultra())) fail(navigator.onLine ? 'load' : 'offline', 'no data for 60 s');
}
addEventListener('offline', () => { if (playing && !isReady) fail('offline', 'went offline while loading'); });
addEventListener('error', (e) => { record(String(e.message)); });
addEventListener('unhandledrejection', (e) => { const r = (e as PromiseRejectionEvent).reason; record(String(r?.message ?? r)); });

// ---------- error / offline screen ----------
export function fail(kind: 'load' | 'gpu' | 'webgl' | 'boot' | 'offline', e?: unknown) {
  const detail = e === undefined ? '' : String((e as any)?.stack ?? (e as any)?.message ?? e);
  record(`${kind}: ${detail.split('\n')[0]}`);
  if (shot) { const hud = document.getElementById('hud'); if (hud) hud.textContent = `${kind}: ${detail}`; return; }
  if (failed) return; failed = true; ui.paused = true; clearInterval(paintTimer); clearInterval(tipTimer);
  if (playing) $('ld').classList.add('on', 'failed'); document.getElementById('pauseBtn')?.classList.remove('on'); closeSheets();
  const off = kind === 'offline';
  const s = sheet('err', `<div class="ico">${off ? ICON.offline : ICON.warn}</div><h2>${off ? t('off_title') : t('err_title')}</h2>
    <p>${off ? t('off_body') : t(('err_' + kind) as Key)}</p>
    <div class="btns">${kind === 'webgl' ? '' : `<button class="pri" data-a="retry">${t('err_retry')}</button>`}<button data-a="title">${t('err_title_btn')}</button></div>
    ${detail && !off ? `<details><summary>${t('err_details')}</summary><pre>${esc(detail.slice(0, 1200))}</pre></details>` : ''}`, false);
  s.querySelector('[data-a=retry]')?.addEventListener('click', () => location.reload());
  s.querySelector('[data-a=title]')!.addEventListener('click', () => { location.href = location.pathname; });
}

// ---------- modal sheets (settings, credits, pause, chapters, errors) ----------
function closeSheets() { document.querySelectorAll('.sheet').forEach((e) => e.remove()); }
function sheet(id: string, html: string, closable = true, onClose?: () => void) {
  document.getElementById('sh_' + id)?.remove();
  const wrap = h('div', 'sheet'); wrap.id = 'sh_' + id;
  const card = h('div', 'card ' + id, html); wrap.append(card);
  if (closable) {
    const x = h('button', 'x', ICON.close); x.setAttribute('aria-label', t('close')); card.prepend(x);
    const done = () => { wrap.classList.remove('on'); setTimeout(() => wrap.remove(), 220); onClose?.(); };
    x.onclick = done; wrap.addEventListener('pointerdown', (e) => { if (e.target === wrap) done(); });
    (wrap as any).close = done;
  }
  document.body.append(wrap); requestAnimationFrame(() => wrap.classList.add('on'));
  wrap.addEventListener('pointerdown', (e) => e.stopPropagation()); wrap.addEventListener('keydown', (e) => e.stopPropagation());
  return card;
}

function openChapters() {
  const c = sheet('chapters', `<h2>${t('chapters')}</h2><div class="chs"></div>`);
  fetch('ui/loadsize.json').then((r) => r.json()).then((m) => c.querySelectorAll<HTMLElement>('[data-mb]').forEach((e) => { const v = m[e.dataset.mb!]; if (v) e.textContent = v > 1e6 ? `${Math.round(v / 1e6)} MB` : '< 1 MB'; })).catch(() => {});
  const list = c.querySelector('.chs')!;
  for (const id of ORDER) {
    const s = SCENES[id]; const a = h('a', 'ch') as HTMLAnchorElement; a.href = `?s=${id}`;
    a.innerHTML = `<img src="ui/th_${id}.webp" alt="" loading="lazy"><div><small>${esc(s.kicker)}${flow.isDone(id) ? ' \u00b7 \u2713 played' : ''}</small><b>${esc(s.name)}</b><span>${esc(s.line)}</span></div><i data-mb="${id}"></i>`;
    list.append(a);
  }
}

function openSettings(onClose?: () => void) {
  const s = settings();
  const seg = (k: keyof Settings, opts: [string, string][]) => `<div class="seg" data-k="${k}">${opts.map(([v, l]) => `<button data-v="${v}"${String(s[k]) === v ? ' class="sel"' : ''}>${l}</button>`).join('')}</div>`;
  const rng = (k: keyof Settings, min: number, max: number, step: number) => `<input type="range" data-k="${k}" min="${min}" max="${max}" step="${step}" value="${s[k]}">`;
  const tog = (k: keyof Settings) => `<label class="tog"><input type="checkbox" data-k="${k}"${s[k] ? ' checked' : ''}><i></i></label>`;
  const c = sheet('settings', `<h2>${t('settings')}</h2>
    <section><h3>${t('graphics')}</h3>${seg('graphics', [['auto', t('g_auto')], ['low', t('g_low')], ['medium', t('g_medium')], ['high', t('g_high')], ...(matchMedia('(pointer: coarse)').matches ? [] : [['ultra', t('g_ultra')] as [string, string]])])}<p class="note">${t('g_note')}</p></section>
    <section><h3>${t('audio')}</h3>
      <div class="row"><span>${t('master')}</span>${rng('master', 0, 1, 0.05)}</div>
      <div class="row"><span>${t('music')}</span>${rng('music', 0, 1, 0.05)}</div>
      <div class="row"><span>${t('effects')}</span>${rng('effects', 0, 1, 0.05)}</div></section>
    <section><h3>${t('controls')}</h3>
      <div class="row"><span>${t('lookSpeed')}</span>${rng('lookSpeed', 0.4, 2, 0.1)}</div>
      <div class="row"><span>${t('invertY')}</span>${tog('invertY')}</div>
      <div class="row"><span>${t('hints')}</span>${tog('hints')}</div>
      <div class="row"><span></span><button class="link" data-a="reset">${t('resetHints')}</button></div></section>
    <section><h3>${t('access')}</h3>
      <div class="row"><span>${t('reduceMotion')}</span>${tog('reduceMotion')}</div>
      <div class="row"><span>${t('language')}</span><select data-k="lang">${LANGS.map(([v, l]) => `<option value="${v}"${s.lang === v ? ' selected' : ''}>${l}</option>`).join('')}</select></div></section>`, true, onClose);
  c.querySelectorAll<HTMLElement>('.seg').forEach((g) => g.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest('button'); if (!b) return;
    g.querySelectorAll('button').forEach((x) => x.classList.toggle('sel', x === b)); saveSettings({ [g.dataset.k!]: b.dataset.v } as Partial<Settings>);
  }));
  c.querySelectorAll<HTMLInputElement>('input[type=range]').forEach((r) => r.addEventListener('input', () => saveSettings({ [r.dataset.k!]: Number(r.value) } as Partial<Settings>)));
  c.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach((r) => r.addEventListener('change', () => {
    saveSettings({ [r.dataset.k!]: r.checked } as Partial<Settings>);
    if (r.dataset.k === 'reduceMotion') document.documentElement.classList.toggle('calm', r.checked);
  }));
  c.querySelector<HTMLSelectElement>('select')!.addEventListener('change', (e) => saveSettings({ lang: (e.target as HTMLSelectElement).value }));
  c.querySelector('[data-a=reset]')!.addEventListener('click', (e) => { ORDER.forEach((id) => local.set('hint_' + id, '')); ['move', 'look', 'hold', 'echo'].forEach((k) => local.set('hint_k_' + k, '')); saveSettings({ hints: true }); (c.querySelector('[data-k=hints]') as HTMLInputElement).checked = true; (e.target as HTMLElement).textContent = '\u2713'; });
}

function openCredits() {
  sheet('credits', `<h2>${t('credits')}</h2>
    <div class="cred">
      <p class="big">TURNWATER</p><p>A game by <b>Wavecairn Games</b></p>
      <p>Built on the Tidewright engine. Every object, vehicle, building and creature in Veyra comes out of our own asset pipelines, checked against real photographs.</p>
      <h3>${t('licences')}</h3>
      <ul>
        <li><b>Terrain</b>: produced using Copernicus WorldDEM-30 \u00a9 DLR e.V. 2010\u20132014 and \u00a9 Airbus Defence and Space GmbH 2014\u20132018, provided under COPERNICUS by the European Union and ESA.</li>
        <li><b>Skies, ground textures, plants and rocks</b>: Poly Haven (polyhaven.com), CC0.</li>
        <li><b>three.js</b> \u00a9 three.js authors, MIT licence.</li>
        <li><b>three-mesh-bvh</b> \u00a9 Garrett Johnson, MIT licence.</li>
        ${AUDIO_CREDITS_HTML}
        ${FILM_CREDITS_HTML}
      </ul>
      <p class="small">All names, places and designs in Turnwater are original. Any resemblance to real products is unintended.</p>
      <p class="small"><a href="https://turnwater.app/privacy" target="_blank" rel="noopener">${t('privacy')}</a> \u00b7 v${__TW_VERSION__}</p>
    </div>`);
}

// ---------- add to home screen ----------
let deferred: any = null;
const standalone = matchMedia('(display-mode: standalone), (display-mode: fullscreen)').matches || (navigator as any).standalone === true;
const ios = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); deferred = e; $('tInstall')?.classList.add('on'); });
function openInstall() {
  if (deferred) { deferred.prompt(); deferred.userChoice.finally(() => { deferred = null; $('tInstall').classList.remove('on'); }); return; }
  sheet('install', `<h2>${t('ios_title')}</h2><ol class="steps">
    <li><span class="n">1</span>${t('ios_1')} <span class="glyph">${ICON.share}</span></li>
    <li><span class="n">2</span>${t('ios_2')} <span class="glyph">${ICON.plus}</span></li>
    <li><span class="n">3</span>${t('ios_3')}</li></ol>`);
}

// ---------- title ----------
function startTitle() {
  $('title').classList.add('on');
  void audio.music('theme', 0.9);   // starts on the first tap (iPhone rule); prefetched meanwhile
  const nx = flow.nextScene(); const cont = flow.isDone('highward') ? nx : null;
  const go = cont ?? 'highward'; const s = SCENES[go];
  $('tPlayL').textContent = cont ? t('continue') : t('play'); $('tPlayS').textContent = `${s.kicker} \u00b7 ${s.name}`;
  ($('tPlay') as HTMLAnchorElement).href = `?s=${go}`;
  if (daily.isOpen()) { const a = $('tRaid') as HTMLAnchorElement, paint = () => { const r = daily.rift(), held = daily.isHeld(r), left = daily.until(daily.raidEnds(daily.raidDay()));
    a.className = held ? 'on' : 'on here'; $('tRaidL').textContent = held ? 'Next raid in' : 'The Unturner is raiding'; $('tRaidT').textContent = left; $('tRaidS').textContent = r.streak ? rift.streakText(r.streak) : 'Defend your fire'; }; paint(); setInterval(paint, 1000); }
  // last night's attacks on your fire (fight/raids.ts), until the raids screen has told you about them
  const nw = myRaids().news; if (nw) { $('tNight').textContent = `Last night: ${nw.held} of ${nw.came} held${nw.embers ? `, +${nw.embers} embers` : ''}`; $('tNight').classList.add('on'); }
  $('tCh').onclick = openChapters; $('tSet').onclick = () => openSettings(); $('tCred').onclick = openCredits;
  if (!standalone && ios) $('tInstall').classList.add('on');
  $('tInstall').onclick = openInstall;
}

// menu buttons click softly (sound effects level)
document.addEventListener('click', (e) => { const b = (e.target as HTMLElement)?.closest?.('button, a'); if (b && !(b.id === 'holdBtn')) audio.ui(b.classList.contains('pri') ? 'confirm' : 'click'); }, true);

// ---------- pause ----------
const pauseBtn = h('button', '', ICON.pause); pauseBtn.id = 'pauseBtn'; pauseBtn.setAttribute('aria-label', t('paused'));
pauseBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); e.preventDefault(); pause(); });
function pause() {
  if (ui.paused || !isReady || failed || (sceneId === 'timeline' || sceneId === 'raids')) return; ui.paused = true; pauseBtn.classList.remove('on'); dispatchEvent(new Event('tw:pause'));
  const s = sceneId ? SCENES[sceneId] : null;
  const c = sheet('pause', `<small>${s ? esc(s.kicker) : ''}</small><h2>${s ? esc(s.name) : t('paused')}</h2><div class="btns col">
    <button class="pri" data-a="resume">${t('resume')}</button><button data-a="settings">${t('settings')}</button>
    <button data-a="restart">${t('restart')}</button><button data-a="quit">${t('quit')}</button></div>`, true, resume);
  const close = () => (c.parentElement as any).close();
  c.querySelector('[data-a=resume]')!.addEventListener('click', close);
  c.querySelector('[data-a=settings]')!.addEventListener('click', () => openSettings());
  c.querySelector('[data-a=restart]')!.addEventListener('click', () => location.reload());
  c.querySelector('[data-a=quit]')!.addEventListener('click', () => { location.href = location.pathname; });
}
function resume() { if (failed) return; ui.paused = false; pauseBtn.classList.add('on'); dispatchEvent(new Event('tw:resume')); }
addEventListener('keydown', (e) => { if ((e.code === 'Escape' || e.code === 'KeyP') && playing && isReady) { const p = document.getElementById('sh_pause'); if (p) (p as any).close(); else pause(); } });
document.addEventListener('visibilitychange', () => { if (document.hidden && playing && isReady && !ui.paused) pause(); });

// ---------- story flow: the game fires tw:complete / tw:fade (src/ui/flow.ts) ----------
let riftScore: rift.RiftScore | null = null;
addEventListener('tw:complete', (e) => { if (shot || failed) return; const d = (e as CustomEvent).detail ?? {};
  ui.paused = true; pauseBtn.classList.remove('on'); closeSheets(); document.getElementById('hints')?.remove();
  void audio.sfx('boom', { bus: 'power', gain: 0.5 }); try { navigator.vibrate?.([30, 60, 90]); } catch { /* not on iPhone */ }   // the chapter's payoff
  if (d.id === 'raid') { raids.finish(String(d.outcome ?? '')); return; }
  // a won fight leaves an Echo behind (fight/raids.ts); its end card says so
  const echo = /^kept/.test(d.outcome ?? '') ? learn(recording.rec?.life()) : null; recording.rec = null;
  if (d.id === 'daily') { rift.finish(riftScore ?? new rift.RiftScore(), String(d.outcome ?? '')); raids.learned(echo); return; }
  if (d.id === 'f1' && /^kept/.test(d.outcome ?? '')) daily.openArchive();   // the first fire held: raids begin
  flow.complete(String(d.id ?? ''), d.outcome, () => { ui.paused = false; pauseBtn.classList.add('on'); dispatchEvent(new Event('tw:stay')); }); raids.learned(echo); });   // tw:stay: the scene hands control back (Ripple)
addEventListener('tw:fade', (e) => { if (shot) return; const d = (e as CustomEvent).detail ?? {}; void flow.fade(d.lines ?? [], d.ms).then(() => dispatchEvent(new Event('tw:faded'))); });

// ---------- first-play hints (once per scene, Settings can bring them back) ----------
function showHints() {
  if (!sceneId || !settings().hints || local.get('hint_' + sceneId) === '1') return;
  // move/look/hold/echo are taught once in the whole game (first scene that uses them); tap/drag differ per scene
  const seen = (k: string) => k !== 'tap' && k !== 'drag' && local.get('hint_k_' + k) === '1';
  const kinds = SCENES[sceneId].hints.filter((k) => !seen(k)); if (!kinds.length || !matchMedia('(pointer: coarse)').matches && !kinds.some((k) => k === 'drag' || k === 'tap')) return;
  const o = h('div', 'hints'); o.id = 'hints';
  const touch = matchMedia('(pointer: coarse)').matches;
  const tip = (cls: string, key: Key, extra = '') => `<div class="hint ${cls}">${extra}<span>${t(key)}</span></div>`;
  let html = '';
  if (kinds.includes('move')) html += tip('move', touch ? 'hint_move' : 'hint_move', '<i class="ring"></i>');
  if (kinds.includes('look')) html += tip('look', 'hint_look', '<i class="swipe"></i>');
  if (kinds.includes('hold')) html += tip('hold', 'hint_hold', '<i class="arrow"></i>');
  if (kinds.includes('echo')) html += tip('echo', 'hint_echo', '<i class="arrow"></i>');
  if (kinds.includes('drag')) html += `<div class="hint mid"><span>${SCENES[sceneId].drag ?? t('hint_drag')}</span></div>`;
  if (kinds.includes('tap')) html += `<div class="hint mid tap${sceneId === 'ch3' ? ' low' : ''}"><span>${SCENES[sceneId].tap ?? t('hint_tap')}</span></div>`;
  if (!touch) html = html.replace(t('hint_move'), 'W A S D to walk').replace(t('hint_look'), 'Drag to look around').replace(t('hint_hold'), 'Hold Space to stop time').replace(t('hint_echo'), 'E for Echo');
  o.innerHTML = html + `<button class="ok">${t('hint_ok')}</button>`;
  document.body.append(o); requestAnimationFrame(() => o.classList.add('on'));
  const done = () => { if (!o.isConnected) return; local.set('hint_' + sceneId, '1'); kinds.forEach((k) => local.set('hint_k_' + k, '1')); o.classList.remove('on'); setTimeout(() => o.remove(), 400); };
  o.addEventListener('pointerdown', (e) => { e.stopPropagation(); done(); }); setTimeout(done, 12000);
}

// ---------- the game tells the shell when it can be seen ----------
export const ui = {
  paused: false,
  sceneId,
  /** call once the view has drawn its first real frames (main.ts, at __ready) */
  ready() {
    if (isReady || failed) return; isReady = true; clearInterval(paintTimer); clearInterval(tipTimer);
    $('ldFill').style.width = '100%'; $('ldPct').textContent = '100%';
    setTimeout(() => { $('ld').classList.add('out'); setTimeout(() => { $('ld').classList.remove('on', 'out'); }, 600); if (!shot && sceneId !== 'timeline' && sceneId !== 'raids') { document.body.append(pauseBtn); pauseBtn.classList.add('on'); flow.shadeTop();
      if (sceneId === 'raid' && !q0.has('nostory')) { ui.paused = true; raids.rules(() => { ui.paused = false; showHints(); }); }
      else if (sceneId === 'daily' && !q0.has('nostory')) { ui.paused = true; rift.rules(() => { ui.paused = false; riftScore = new rift.RiftScore(); }); }
      else if (sceneId === 'daily') riftScore = new rift.RiftScore();
      else if (sceneId && flow.STORY[sceneId] && !q0.has('nostory')) { ui.paused = true; flow.intro(sceneId, () => { ui.paused = false; showHints(); }); } else showHints(); } }, 250);
  },
  fail,
  /** the Graphics setting's pixel-ratio cap (call right after the renderer exists, before views size targets) */
  applyGraphics(r: { setPixelRatio(n: number): void }) { const g = graphicsParams(); if (g.dpr !== null) r.setPixelRatio(Math.min(devicePixelRatio, g.dpr)); },
  /** true when the browser can't make a WebGL 2 context at all */
  noWebGL() { try { return !document.createElement('canvas').getContext('webgl2'); } catch { return true; } },
};
(window as any).__ui = ui;

if (!shot) { if (playing) startLoading(); else startTitle(); }
// the game code (three.js + views, ~250 KB gzipped) only loads once a scene is chosen; the title never waits for it
if (playing) import('../main').catch((e) => fail(navigator.onLine ? 'load' : 'offline', e));
else (window as any).__ready = 'title';
if (import.meta.env.PROD && 'serviceWorker' in navigator && !shot) addEventListener('load', () => navigator.serviceWorker.register('sw.js?v=' + __TW_VERSION__).catch((e) => record('sw: ' + e)));

declare const __TW_VERSION__: string;
