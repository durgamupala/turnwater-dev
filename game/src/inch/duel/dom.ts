/* What the battles and the city need to live inside somebody else's page: their own box, their own style rules, and an end that leaves nothing behind. */
import type * as T from 'three';
/** every rule holds only inside `.name` */
export function scope(css: string, name: string): string {
  let out = '', i = 0; const pre = (s: string) => s.split(',').map((x) => (x.trim() === ':root' ? `.${name}` : `.${name} ${x.trim()}`)).join(',');
  while (i < css.length) { const a = css.indexOf('{', i); if (a < 0) break; const head = css.slice(i, a).trim(); let d = 1, b = a + 1; while (d && b < css.length) { if (css[b] === '{') d++; else if (css[b] === '}') d--; b++; } const body = css.slice(a + 1, b - 1); out += head.startsWith('@keyframes') ? `${head}{${body}}` : head.startsWith('@') ? `${head}{${scope(body, name)}}` : `${pre(head)}{${body}}`; i = b; }
  return out;
}
export interface Box { root: HTMLElement; w: () => number; h: () => number; /** place of a finger in the box */ x: (e: { clientX: number }) => number; y: (e: { clientY: number }) => number; on: (at: EventTarget, name: string, f: (e: any) => void, o?: AddEventListenerOptions) => void; html: (s: string) => HTMLElement; free: () => void }
export function box(host: HTMLElement, name: string, css: string): Box {
  const root = document.createElement('div'), st = document.createElement('style'), off: (() => void)[] = []; root.className = name; root.tabIndex = -1; st.textContent = scope(css, name); root.append(st); if (getComputedStyle(host).position === 'static' && host !== document.body) host.style.position = 'relative'; host.append(root); root.focus({ preventScroll: true });
  return { root, w: () => root.clientWidth || innerWidth, h: () => root.clientHeight || innerHeight, x: (e) => e.clientX - root.getBoundingClientRect().left, y: (e) => e.clientY - root.getBoundingClientRect().top,
    on(at, n, f, o) { at.addEventListener(n, f, o); off.push(() => at.removeEventListener(n, f, o)); }, html: (s) => { const d = document.createElement('div'); d.innerHTML = s; return d.firstElementChild as HTMLElement; },
    free() { off.forEach((f) => f()); off.length = 0; root.remove(); } };
}
/** shapes, stuffs and pictures go back to the phone */
export function empty(scene: T.Object3D, ren: T.WebGLRenderer) { scene.traverse((o: any) => { o.geometry?.dispose?.(); for (const m of [o.material].flat()) if (m) { for (const v of Object.values(m)) if ((v as any)?.isTexture) (v as any).dispose(); m.dispose?.(); } o.shadow?.map?.dispose?.(); if (o.isInstancedMesh || o.isSkinnedMesh) o.dispose?.(); o.skeleton?.dispose?.(); }); scene.clear(); ren.setAnimationLoop(null); ren.renderLists.dispose(); ren.dispose(); ren.forceContextLoss(); }
