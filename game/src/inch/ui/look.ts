import { settings } from '../../ui/settings';
/* One look for everything that lies over the picture: cool white, thin, no boxes, nothing that jumps. The same letters as before (BC); other scripts use the phone's own. */
export const INK = '#f2f6f8', FONT = 'BC,"Arial Narrow",system-ui,sans-serif';
const CSS = `@font-face{font-family:BC;font-weight:800;src:url(next/font/bc800.woff2) format("woff2");font-display:swap}@font-face{font-family:BC;font-weight:600;src:url(next/font/bc600.woff2) format("woff2");font-display:swap}
.in-ui,.in-ui *{box-sizing:border-box;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}.in-ui{font:600 calc(18px*var(--s,1))/1.28 ${FONT};color:${INK}}.in-ui button{font:inherit;color:inherit;background:none;border:0;padding:0;margin:0;touch-action:manipulation;cursor:pointer}.in-ui button:focus-visible,.in-ui select:focus-visible{outline:2px solid #9fd4ff;outline-offset:3px}
@media(prefers-reduced-motion:reduce){.in-ui *{animation:none!important}}`;
let there = false;
/** a layer of its own over the picture; `cls` names it */
export function layer(cls: string, css = ''): HTMLDivElement { const st = document.createElement('style'); st.textContent = (there ? '' : CSS) + css; there = true; document.head.append(st); const d = document.createElement('div'); d.className = `in-ui ${cls}`; document.body.append(d); const size = () => d.style.setProperty('--s', String(settings().textSize)); size(); addEventListener('tw:settings', size); return d; }
