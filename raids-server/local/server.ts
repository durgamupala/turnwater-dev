// The raids service on this machine, for building and testing the game's side: npm run local   (127.0.0.1:8787, nothing is saved)
// The rules are the real ones: the same handler and schema as the live service, over an in-process Postgres.
//   POST /age {"secs":60}   makes every raid that much older: a test bot plays a two-minute raid in seconds
import { PGlite } from '@electric-sql/pglite';
import { readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { handle } from '../handler.ts';
import { caller } from './pg.ts';
const db = new PGlite(); await db.exec(readFileSync('schema.sql', 'utf8'));
const call = caller(db), port = Number(process.env.PORT ?? 8787);
createServer(async (req, res) => {
  let body = ''; for await (const c of req) body += c;
  if (req.url === '/age') { await db.query('update tw.raids set started = started - make_interval(secs => $1), ended = ended - make_interval(secs => $1)', [Number(JSON.parse(body).secs)]); res.end('{}'); return; }
  const r = await handle(new Request('http://local/', { method: req.method, body: req.method === 'POST' ? body : undefined }), call);
  res.writeHead(r.status, Object.fromEntries(r.headers)); res.end(await r.text());
}).listen(port, '127.0.0.1', () => console.log(`raids service on http://127.0.0.1:${port}`));
