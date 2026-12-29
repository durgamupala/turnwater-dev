import { layer } from './look';
import { save } from './save';
import { lang, say, tr, w } from './words';
/* "Tell us what you think": one box, one button. Goes to INCH_FEEDBACK (set by lab/launch/build.py); without an address there is no button at all. Nothing that says who he is goes along: his words, his language, the part he is in, the version, what kind of phone. */
const G = globalThis as { INCH_FEEDBACK?: string; INCH_NET?: { version: string } };
export const canTell = () => !!G.INCH_FEEDBACK;
const CSS = `.ifb{position:fixed;inset:0;z-index:60;display:none;overflow:auto;background:#070a0e;touch-action:pan-y}.ifb.on{display:block}.ifb .in{max-width:440px;margin:0 auto;padding:calc(24px + env(safe-area-inset-top)) 24px calc(24px + env(safe-area-inset-bottom))}.ifb h2{margin:0 0 10px;font-weight:600;font-size:calc(25px*var(--s));line-height:1.2}.ifb p{margin:0 0 14px;color:#c6cfd6}.ifb small{display:block;margin:8px 0 18px;font-size:calc(15px*var(--s));color:#a9b4bc}
.ifb textarea{display:block;width:100%;height:150px;padding:12px;font:inherit;font-size:max(16px,calc(18px*var(--s)));color:#f2f6f8;background:rgba(242,246,248,.07);border:1px solid rgba(242,246,248,.4);border-radius:0;resize:none;-webkit-user-select:text!important;user-select:text!important;-webkit-appearance:none}.ifb .t{display:block;width:100%;min-height:54px;padding:8px 0;text-align:start;font-size:calc(23px*var(--s));border-top:1px solid rgba(242,246,248,.14)}.ifb .t:disabled{opacity:.35}[lang=ar] .ifb .in{direction:rtl}`;
let el: HTMLElement | null = null, kept = '';
export function tell() {
  el ??= layer('ifb', CSS); el.innerHTML = `<div class="in">${w('Tell us what you think', 'h2')}${w('What was good? What got in your way?', 'p')}<textarea maxlength="2000" dir="auto" aria-label="${tr('Tell us what you think')}"></textarea>${w("Please don't write your name or number.", 'small')}<p id="how" role="status" hidden></p><button class="t" id="go">${w('Send it')}</button><button class="t" id="no">${w('Back')}</button></div>`; el.classList.add('on');
  const q = <T extends HTMLElement>(s: string) => el!.querySelector<T>(s)!, box = q<HTMLTextAreaElement>('textarea'), go = q<HTMLButtonElement>('#go'), how = q('#how'), can = () => { go.disabled = box.value.trim().length < 2; kept = box.value; }; box.value = kept; can(); box.oninput = can;
  /* the game's own keys and fingers must not hear what happens here */ for (const k of ['keydown', 'keyup', 'pointerdown', 'touchstart']) q('.in').addEventListener(k, (e) => e.stopPropagation());
  q('#no').onclick = () => { box.blur(); el!.classList.remove('on'); el!.innerHTML = ''; };
  go.onclick = async () => { go.disabled = true; how.hidden = true; const stop = new AbortController(), t = setTimeout(() => stop.abort(), 15000);
    try { const r = await fetch(G.INCH_FEEDBACK!, { method: 'POST', signal: stop.signal, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: box.value.trim(), lang: lang(), part: save().at, done: save().done.length, version: G.INCH_NET?.version ?? '', phone: /iPhone|iPad|Android|Mac|Windows/.exec(navigator.userAgent)?.[0] ?? 'other', size: `${innerWidth}x${innerHeight}` }) }); if (!r.ok) throw Error(String(r.status)); kept = box.value = ''; say(how, 'Thank you. It has arrived.'); }
    catch { go.disabled = false; say(how, 'It was not sent. Check your connection and try again.'); } finally { clearTimeout(t); how.hidden = false; } };
}
