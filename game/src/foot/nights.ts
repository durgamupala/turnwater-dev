/* What he holds while he sleeps is still his in the morning. Each night three small things lie there, picked by what the day was like, and he closes his hand on one.
   Five make him better at something, four belong to a gun. In here: which there are, what each does (rules.ts asks through the functions), which three the night offers,
   and the picture of the choice. Nothing is lost by choosing: what he leaves tonight comes back another night. */
export type Gift = 'watch' | 'clip' | 'button' | 'shoe' | 'lace' | 'bullet' | 'magazine' | 'shot' | 'lens' | 'rounds';
export type Gifts = Partial<Record<Gift, number>>;
interface Kind { /** he, or one of his guns */ of: 'he' | 'gun'; name: string; does: string; /** how often it can still help */ most: number }
export const GIFTS: Record<Gift, Kind> = {
  watch: { of: 'he', name: 'A stopped watch', does: 'You can hold the street still longer', most: 2 },
  clip: { of: 'he', name: 'A full clip', does: 'You load and fire faster', most: 2 },
  button: { of: 'he', name: 'A brass button', does: 'Bullets hurt you less', most: 2 },
  shoe: { of: 'he', name: 'A horseshoe', does: 'Your blows and kicks land harder', most: 2 },
  lace: { of: 'he', name: 'A shoelace', does: 'You can leap again sooner', most: 2 },
  bullet: { of: 'he', name: 'A bullet you stopped', does: 'Your palm reaches further, more often', most: 2 },
  magazine: { of: 'gun', name: 'A rifle magazine', does: 'Three more shots in your rifle', most: 2 },
  shot: { of: 'gun', name: 'A handful of shot', does: 'The scatter gun reaches further', most: 2 },
  lens: { of: 'gun', name: 'A glass lens', does: 'Time slows more when you aim with the glass', most: 2 },
  rounds: { of: 'gun', name: 'Pistol rounds', does: 'Your pistol shoots more and further', most: 2 },
};
const n = (g: Gifts, k: Gift) => g[k] ?? 0;
/** the numbers behind them */
export const GAIN = {
  /** s of stopped street more */ watch: (g: Gifts) => 1.2 * n(g, 'watch'), /** how much sooner he can do it again */ back: (g: Gifts) => 1 + 0.4 * n(g, 'watch'), /** as a part of the time to load */ load: (g: Gifts) => 0.76 ** n(g, 'clip'), /** as a part of the time between two shots */ gap: (g: Gifts) => 0.95 ** n(g, 'clip'), /** as a part of the hurt */ hurt: (g: Gifts) => 0.9 ** n(g, 'button'),
  blow: (g: Gifts) => 1 + 0.45 * n(g, 'shoe'), leap: (g: Gifts) => 0.55 ** n(g, 'lace'), /** metres */ palm: (g: Gifts) => 0.8 * n(g, 'bullet'), /** as a part of the wait until he can lift it again */ lift: (g: Gifts) => 0.6 ** n(g, 'bullet'), rifle: (g: Gifts) => 3 * n(g, 'magazine'), shot: (g: Gifts) => 3.5 * n(g, 'shot'), breath: (g: Gifts) => 0.9 * n(g, 'lens'), /** how slow the world goes at the glass, as a part */ slow: (g: Gifts) => 0.74 ** n(g, 'lens'), pistol: (g: Gifts) => 4 * n(g, 'rounds'), /** metres */ pistolFar: (g: Gifts) => 6 * n(g, 'rounds'),
};
/** what the day was like */ export interface Day { /** hurt by what, points */ by: Record<string, number>; loads: number; blows: number; leaps: number; caught: number; plans: number; /** shots with each gun */ shots: Record<string, number> }
export const DAY = (): Day => ({ by: {}, loads: 0, blows: 0, leaps: 0, caught: 0, plans: 0, shots: {} });
/** three for tonight: what the day asked for most, never three of one sort, and nothing he has had enough of. `R` 0..1 settles what is equal */
export function offer(g: Gifts, d: Day, R: () => number): Gift[] {
  const s = (k: string) => d.shots[k] ?? 0, by = (k: string) => d.by[k] ?? 0, want: Record<Gift, number> = { watch: 1 + d.plans * 1.2, clip: 0.6 + d.loads * 0.7, button: 0.5 + (by('shot') + by('iron')) / 30, shoe: d.blows * 0.6 + by('stab') / 40, lace: d.leaps * 0.5 + by('bomb') / 35, bullet: 0.4 + d.caught * 0.45, magazine: 0.3 + s('rifle') * 0.16, shot: s('scatter') * 0.6, lens: s('glass') * 0.5, rounds: 0.2 + s('pistol') * 0.12 };
  const all = (Object.keys(GIFTS) as Gift[]).filter((k) => n(g, k) < GIFTS[k].most).map((k) => ({ k, w: want[k] / (1 + 0.8 * n(g, k)) + R() * 0.5 })).sort((a, b) => b.w - a.w), he = all.filter((a) => GIFTS[a.k].of === 'he'), gun = all.filter((a) => GIFTS[a.k].of === 'gun'); const out = [...he.slice(0, 2), ...gun.slice(0, 1)]; for (const a of all) if (out.length < 3 && !out.includes(a)) out.push(a); return out.sort((a, b) => b.w - a.w).map((a) => a.k);
}
