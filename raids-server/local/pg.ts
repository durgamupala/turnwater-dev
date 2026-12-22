// Runs a database function by name on an in-process Postgres, the way Supabase's web API does: one value for a function that
// returns one, rows for a function that returns a table.
import type { PGlite } from '@electric-sql/pglite';
import type { Call } from '../handler.ts';
export const caller = (db: PGlite): Call => async (fn, args) => {
  const k = Object.keys(args), r = await db.query<Record<string, unknown>>(`select * from public.${fn}(${k.map((x, i) => `${x} => $${i + 1}`).join(', ')})`, Object.values(args));
  return r.fields.length === 1 && r.fields[0].name === fn ? r.rows[0]?.[fn] : r.rows;
};
