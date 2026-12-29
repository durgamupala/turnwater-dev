/* Where every button stands, on any glass. The only place that says so: rings, SEND, the deed, the whistle, pause. Middle and radius in page pixels.
   Thumbs rest low at both sides, so the rings are there; SEND straight above its ring; the one deed button in the place of the right ring (a ring comes first). */
export interface Spot { x: number; y: number; r: number }
export interface Edge { t: number; r: number; b: number; l: number }
export interface Spots { left: Spot; right: Spot; sendLeft: Spot; sendRight: Spot; deed: Spot; deed2: Spot; whistle: Spot; pause: Spot; /** as much bigger or smaller than on an ordinary iPhone */ k: number }
/** size = the player's own "Text and buttons", 1 to 1.24 */
export function spots(w: number, h: number, e: Edge, size = 1): Spots {
  const low = Math.min(w, h), k = Math.max(0.82, Math.min(1.12, low / 402)) * (low < 350 ? Math.min(size, 1.08) : size), wide = w > h, r = 50 * k, word = 24 * k, side = Math.max(wide ? 34 : 26, 12) * k, x = side + r, y = h - Math.max(e.b, 12) - (wide ? 20 : 52) * k - word - r, up = r + 10 * k + word + 33 * k;
  const left = { x: e.l + x, y, r }, right = { x: w - e.r - x, y, r }, above = (s: Spot): Spot => ({ x: s.x, y: s.y - up, r: 33 * k });
  return { left, right, sendLeft: above(left), sendRight: above(right), deed: { x: right.x, y, r: 43 * k }, deed2: { x: right.x, y: y - up - 2 * k, r: 32 * k }, whistle: { x: right.x - 116 * k, y: y + 12 * k, r: 28 * k }, pause: { x: w - Math.max(e.r, 12) - 26, y: Math.max(e.t, 12) + 26, r: 22 }, k };
}
let edge: Edge | null = null; if (typeof addEventListener === 'function') addEventListener('resize', () => { edge = null; });
/** what the phone keeps for itself at each side */
export function inset(): Edge { if (!edge) { const d = document.createElement('div'); d.style.cssText = 'position:fixed;visibility:hidden;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)'; document.body.append(d); const s = getComputedStyle(d), n = (v: string) => parseFloat(v) || 0; edge = { t: n(s.paddingTop), r: n(s.paddingRight), b: n(s.paddingBottom), l: n(s.paddingLeft) }; d.remove(); } return edge; }
