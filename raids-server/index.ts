// Supabase Edge Function entry. The two variables are set by Supabase itself; the secret key never leaves the server
// (sent as apikey only: it is not a JWT, and the old service_role key stops working at the end of 2026).
import { handle } from './handler.ts';
declare const Deno: { env: { get(k: string): string | undefined }; serve(f: (r: Request) => Promise<Response>): void };
const URL_ = Deno.env.get('SUPABASE_URL')!, KEY: string = JSON.parse(Deno.env.get('SUPABASE_SECRET_KEYS')!).default;
Deno.serve((req) => handle(req, async (fn, args) => {
  const r = await fetch(`${URL_}/rest/v1/rpc/${fn}`, { method: 'POST', headers: { apikey: KEY, 'content-type': 'application/json' }, body: JSON.stringify(args) });
  const t = await r.text(), v = t ? JSON.parse(t) : null; if (!r.ok) throw new Error(v?.message ?? 'server'); return v;
}));
