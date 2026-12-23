import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import WebSocket from 'ws';
import { start } from './local.mjs';
import { AGAIN, BURST, FULL, MAX_PHONES, MAX_TEXT, NOISY, PATIENCE } from '../src/limits.js';
let S; before(async () => { S = await start(); }); after(() => S.stop());

const secret = (s) => (s + 'x'.repeat(16)).slice(0, 20), wait = (ms) => new Promise((r) => setTimeout(r, ms));
/** a phone: everything it hears, in order */
async function phone(street, who, { origin = 'http://game.test' } = {}) {
  const ws = new WebSocket(`ws://${S.url.host}/s/${street}?k=${secret(who)}`, { origin }), o = { ws, heard: [], came: 0, code: 0, /** the server's goodbye; the line itself may close some seconds later */ said: 0, status: 0, me: '', here: [] };
  ws.on('message', (d) => { const s = String(d); if (s[0] === '=') { const [me, ...here] = s.slice(1).split(' '); Object.assign(o, { me, here }); } else o.heard.push(s); if (s.includes('\n')) o.came += s.length - s.indexOf('\n') - 1; });
  ws.on('open', () => ws._receiver.on('conclude', (c) => { o.said = c; })); ws.on('close', (c) => { o.code = c; }); ws.on('error', () => {}); ws.on('unexpected-response', (_q, r) => { o.status = r.statusCode; ws.terminate(); });
  const t = Date.now(); while (!o.me && !o.code && !o.status && Date.now() - t < 4000) await wait(5);
  return o;
}
const until = async (f, ms = 3000) => { const t = Date.now(); while (!f()) { if (Date.now() - t > ms) assert.fail('waited too long for ' + f); await wait(5); } };

test('two phones in one street hear each other, and only each other', async () => {
  const a = await phone('f-one', 'a'), b = await phone('f-one', 'b'), c = await phone('f-two', 'c');
  assert.deepEqual(a.here, []); assert.deepEqual(b.here, [a.me]); await until(() => a.heard.includes('+' + b.me));
  a.ws.send('0{"hello":1}'); await until(() => b.heard.length); assert.deepEqual(b.heard, [a.me + ' 0\n{"hello":1}']);
  await wait(60); assert.deepEqual(c.heard, []); assert.ok(!a.heard.some((s) => s.includes('hello')), 'never your own words');
  b.ws.close(); await until(() => a.heard.includes('-' + b.me)); a.ws.close(); c.ws.close();
});
test('a line that breaks and comes back keeps its name; the others are not told that he left', async () => {
  const a = await phone('f-back', 'a'), b = await phone('f-back', 'b'), again = await phone('f-back', 'b');
  assert.equal(again.me, b.me); assert.deepEqual(again.here, [a.me]); await until(() => b.said); assert.equal(b.said, AGAIN);
  again.ws.send('0{"n":2}'); await until(() => a.heard.some((s) => s.endsWith('{"n":2}'))); assert.ok(!a.heard.includes('-' + b.me));
  assert.equal(a.heard.filter((s) => s === '+' + b.me).length, 1); a.ws.close(); again.ws.close();
});
test('a line cut without a word is noticed', async () => {
  const a = await phone('f-cut', 'a'), b = await phone('f-cut', 'b'); b.ws.terminate(); await until(() => a.heard.includes('-' + b.me)); a.ws.close();
});
test('rubbish and too long texts are not passed on; noise closes the line', async () => {
  const a = await phone('f-bad', 'a'), b = await phone('f-bad', 'b');
  for (const x of ['', 'hello', '=x y', '+' + b.me, '-' + b.me, Buffer.from('0{"bin":1}'), '{"no number":1}', '1'.repeat(20) + '{}', '0{' + 'x'.repeat(MAX_TEXT)]) a.ws.send(x);
  a.ws.send('0{"ok":1}'); await until(() => b.heard.length); assert.deepEqual(b.heard, [a.me + ' 0\n{"ok":1}']);
  for (let i = 0; i < PATIENCE + BURST + 200; i++) a.ws.send('0{"i":' + i + '}');
  await until(() => a.code || a.said); assert.equal(a.code || a.said, NOISY); await until(() => b.heard.includes('-' + a.me));
  assert.ok(b.heard.length < BURST + 60, 'passed on ' + b.heard.length); assert.equal(b.heard.filter((s) => s === '-' + a.me).length, 1); b.ws.close();
});
test('an ordinary fight is never held back: 30 a second for 6 seconds', async () => {
  const a = await phone('f-fair', 'a'), b = await phone('f-fair', 'b'); let n = 0; for (const t = Date.now(); Date.now() - t < 6000; n++) { a.ws.send('0{"i":' + n + '}'); if (n % 4 === 0) b.ws.send(b.came + '{}'); await wait(1000 / 30); }
  await until(() => b.heard.length === n); assert.equal(b.code, 0); a.ws.close(); b.ws.close();
});
test('a phone that is slow to take things in gets the newest, not a queue', async () => {
  const a = await phone('f-slow', 'a'), b = await phone('f-slow', 'b'), pad = 'x'.repeat(980); for (let i = 0; i < 40; i++) { a.ws.send(`0{"i":${i},"p":"${pad}"}`); await wait(25); }
  await wait(100); const n = b.heard.length; assert.ok(n >= 6 && n <= 8, 'without an answer only so much is sent: ' + n);
  b.ws.send(b.came + '{"b":1}'); await until(() => b.heard.length === n + 1); assert.match(b.heard.at(-1), /"i":39,/); await until(() => a.heard.some((s) => /^\S+ [0-9]{5}\n\{"b":1\}$/.test(s)));
  for (let i = 0; i < 9; i++) a.ws.send(`0{"j":${i},"p":"${pad}"}`); await wait(100); const h = b.heard.length; b.ws.send(String(b.came)); await until(() => b.heard.length === h + 1); assert.match(b.heard.at(-1), /"j":8,/, 'only a number is an answer too'); b.ws.send(String(b.came)); assert.ok(!a.heard.some((s) => s.endsWith('\n')), 'and is not passed on');
  a.ws.send('0{"i":40}'); await until(() => b.heard.at(-1).endsWith('{"i":40}')); a.ws.close(); b.ws.close();
});
test('whoever talks most does not wait longest', async () => {
  const a = await phone('f-turn', 'a'), c = await phone('f-turn', 'c'), b = await phone('f-turn', 'b'), pad = 'x'.repeat(3000); a.ws.send(`0{"a":0,"p":"${pad}"}`); a.ws.send(`0{"a":1,"p":"${pad}"}`); await wait(60); a.ws.send(`0{"a":2,"p":"${pad}"}`); await wait(60);
  const n = b.heard.length; assert.ok(n >= 2, 'his line is full now: ' + n); a.ws.send('0{"a":3}'); await wait(30); c.ws.send('0{"c":1}'); await wait(30); a.ws.send('0{"a":4}'); await wait(30); assert.equal(b.heard.length, n);
  b.ws.send(String(b.came)); await until(() => b.heard.length === n + 2); assert.match(b.heard[n], /"a":4}$/); assert.match(b.heard[n + 1], /"c":1}$/); for (const p of [a, b, c]) p.ws.close();
});
test('is the line alive', async () => { const a = await phone('f-ping', 'a'); a.ws.send('p'); await until(() => a.heard.includes('p')); a.ws.close(); });
test('a street holds so many and no more', async () => {
  const all = []; for (let i = 0; i < MAX_PHONES; i++) all.push(await phone('f-full', 'p' + i)); const more = await phone('f-full', 'late'); await until(() => more.code); assert.equal(more.code, FULL); assert.equal(more.me, '');
  const back = await phone('f-full', 'p3'); assert.equal(back.me, all[3].me, 'who was in may always come back'); for (const p of [...all, back]) p.ws.close();
});
test('only the game, only real streets', async () => {
  assert.equal((await phone('f-x', 'a', { origin: 'https://elsewhere.test' })).status, 403); assert.equal((await phone('F-X', 'a')).status, 404); assert.equal((await phone('f-' + 'a'.repeat(20), 'a')).status, 404);
  assert.equal((await fetch(new URL('/s/f-x', S.url))).status, 426); const r = await fetch(S.url); assert.equal(await r.text(), 'Turnwater live 1\n');
  const ws = new WebSocket(`ws://${S.url.host}/s/f-x?k=short`, { origin: 'http://game.test' }); const st = await new Promise((ok) => { ws.on('unexpected-response', (_q, x) => { ok(x.statusCode); ws.terminate(); }); ws.on('error', () => {}); }); assert.equal(st, 400);
});
test('one address may not open lines without end', async () => {
  const T = await start(0, { opens: 3 }), old = S; S = T; const st = []; for (let i = 0; i < 5; i++) { const p = await phone('f-many', 'q' + i); st.push(p.status || 101); p.ws.close(); } S = old; await T.stop(); assert.deepEqual(st, [101, 101, 101, 429, 429]);
});
