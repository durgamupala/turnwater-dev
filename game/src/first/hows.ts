import type { P3, Sim } from './sim';
/* EVERY STEP SAYS WHAT TO DO AND HOW (Raju, 2 Jan: "I don't know what to do from here"). The first line is an order, the second says how his hands do it: how(S, 'p_3_', TABLE) once per mission, AFTER signs(), lines() and plain().
   A row: which line of the part, what it reads instead (t), how it's done (h: a text, or one that changes with what happens), what stands at the mark (n), and where the mark is when the part has none (at). */
export interface How { t?: string; h?: string | ((S: Sim) => string); n?: string; at?: (S: Sim) => P3 | null } export type Row = [RegExp, How] | [RegExp, How, string];
export function how(S: Sim, prefix: string, rows: Row[]) { const were = new WeakMap<object, string>(); S.hooks.push(() => { const g = S.goal as Sim['goal'] & { how?: string }; if (!String(S.phase).startsWith(prefix) || !g.s) return; const was = were.get(g) ?? g.s, r = rows.find(([q, , p]) => (!p || S.phase === prefix + p) && q.test(was))?.[1]; if (!r) return; were.set(g, was);
  if (r.t) g.s = r.t; if (r.h && !g.how) g.how = typeof r.h === 'string' ? r.h : r.h(S); if (!g.at && r.at) g.at = r.at(S); if (r.n && g.at && !g.name) g.name = r.n; }); }
