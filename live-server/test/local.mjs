// The real server with its real settings (wrangler.toml), on this machine: node test/local.mjs [port]. Tests import start().
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
const root = fileURLToPath(new URL('..', import.meta.url));
const free = () => new Promise((ok) => { const s = createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)); }); });
export async function start(port = 0, { origins = 'http://game.test', opens = 1000 } = {}) {
  port ||= await free();
  /* the same settings, but no address of our own here, and another limit where a test asks for it */
  const dir = mkdtempSync(tmpdir() + '/live-'), conf = readFileSync(root + 'wrangler.toml', 'utf8').replace(/^routes = .*$/m, '').replace('main = "src/index.js"', `main = ${JSON.stringify(root + 'src/index.js')}`).replace(/limit = \d+/, `limit = ${opens}`);
  writeFileSync(dir + '/wrangler.toml', conf);
  const p = spawn(process.execPath, [root + 'node_modules/wrangler/bin/wrangler.js', 'dev', '--config', dir + '/wrangler.toml', '--ip', '127.0.0.1', '--port', String(port), '--inspector-port', String(await free()), '--var', 'ALLOWED_ORIGINS:' + origins, '--show-interactive-dev-session=false'], { stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, WRANGLER_SEND_METRICS: 'false', CI: '1' } });
  process.on('exit', () => p.kill('SIGTERM')); let said = ''; p.stdout.on('data', (d) => { said += d; }); p.stderr.on('data', (d) => { said += d; });
  const url = new URL(`http://127.0.0.1:${port}`);
  for (let i = 0; ; i++) { if (await fetch(url).then((r) => r.ok, () => false)) break; if (i > 200 || p.exitCode !== null) throw new Error('the server did not start\n' + said); await new Promise((r) => setTimeout(r, 100)); }
  return { url, said: () => said, stop: () => new Promise((ok) => { p.once('exit', () => { rmSync(dir, { recursive: true, force: true }); ok(); }); p.kill('SIGINT'); setTimeout(() => p.kill('SIGKILL'), 3000).unref(); }) };
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const s = await start(Number(process.argv[2] ?? 8790), { origins: process.env.ORIGINS ?? 'http://localhost:5173,http://localhost:8123' });
  console.log('live server on ' + s.url); for (const k of ['SIGINT', 'SIGTERM']) process.on(k, () => void s.stop().then(() => process.exit(0)));
}
