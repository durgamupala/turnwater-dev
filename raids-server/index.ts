// Supabase Edge Function entry. The two variables are set by Supabase itself; the service key never leaves the server.
import { handle } from './handler.ts';
declare const Deno: { env: { get(k: string): string | undefined }; serve(f: (r: Request) => Promise<Response>): void };
const URL_ = Deno.env.get('SUPABASE_URL')!, KEY = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
Deno.serve((req) => handle(req, async (fn, args) => {
  const r = await fetch(`${URL_}/rest/v1/rpc/${fn}`, { method: 'POST', headers: { apikey: KEY, authorization: `Bearer ${KEY}`, 'content-type': 'application/json' }, body: JSON.stringify(args) });
  const t = await r.text(), v = t ? JSON.parse(t) : null; if (!r.ok) throw new Error(v?.message ?? 'server'); return v;
}));
