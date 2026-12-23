// rough version of the train strike's third throw, built from the film's own frames. ?v=1 one target (today), ?v=3 three targets
const V3 = new URLSearchParams(location.search).get('v') === '3';
const W = 390, H = 844, cv = document.createElement('canvas'); cv.width = W; cv.height = H; document.body.style.margin = '0'; document.body.style.background = '#000'; document.body.append(cv); const c = cv.getContext('2d');
const IM = {}; for (const k of ['0.5', '2', '3.5', '5', '6.5', '7.4', '8', '9.5', '10.4']) { IM[k] = new Image(); IM[k].src = 'st/f' + k + '.jpg'; }
const S = { ph: 'aim', t: 0, pt: 0, pick: '', stars: 0, best: 0, over: false, res: '', tries: 0 };
const T = { gate: { x: 195, y: 470, r: 62, name: 'GATE', note: 'win now' }, ship: { x: 100, y: 62, r: 28, name: 'THEIR AIRSHIP', note: 'hard \u00b7 no shells tomorrow' }, line: { x: 290, y: 700, r: 52, name: 'THEIR LINE', note: 'prisoners build your town' } };
const go = (p) => { S.ph = p; S.pt = 0; };
const shipX = () => 100 + 6 * Math.sin(S.t * 2); // small ring on their other airship, which bobs
function tap(x, y) {
  if (S.ph === 'aim') { if (Math.hypot(x - 52, y - 305) < 80) go('hit'); return; }
  if (S.ph === 'fall') { if (S.pt > 0.35 && Math.hypot(x - 133, y - 275) < 90) go('caught'); return; }
  if (S.ph === 'choose') { const ts = V3 ? ['gate', 'ship', 'line'] : ['gate']; for (const k of ts) { const t = T[k], tx = k === 'ship' ? shipX() : t.x; if (Math.hypot(x - tx, y - t.y) < t.r + 8) { S.pick = k; go('result'); S.tries++; return; } } if (V3 && Math.hypot(x - shipX(), y - T.ship.y) < 110 && y < 220) { S.pick = 'miss'; go('result'); S.tries++; } return; }
  if (S.ph === 'end' || S.ph === 'late') { go('aim'); S.over = false; S.res = ''; }
}
cv.addEventListener('pointerdown', (e) => { const r = cv.getBoundingClientRect(); tap((e.clientX - r.left) * W / r.width, (e.clientY - r.top) * H / r.height); });
function ring(x, y, r, k) { c.lineWidth = 4; c.strokeStyle = '#fff'; c.beginPath(); c.arc(x, y, r, 0, 7); c.stroke(); c.strokeStyle = '#ff5a3c'; c.lineWidth = 5; c.beginPath(); c.arc(x, y, r * (1 + k), 0, 7); c.stroke(); }
function say(a, b = '', y = 70) { c.fillStyle = 'rgba(0,0,0,.45)'; c.fillRect(0, y - 52, W, b ? 92 : 70); c.textAlign = 'center'; c.fillStyle = '#fff'; c.font = (a.length > 14 ? '800 32px' : '800 40px') + ' Arial Narrow, Arial'; c.fillText(a, W / 2, y); if (b) { c.font = '600 18px Arial'; c.fillText(b, W / 2, y + 28); } }
function label(x, y, a, b) { c.textAlign = 'center'; c.font = '800 15px Arial'; c.lineWidth = 4; c.strokeStyle = '#000'; c.strokeText(a, x, y); c.fillStyle = '#fff'; c.fillText(a, x, y); c.font = '600 12px Arial'; c.strokeText(b, x, y + 15); c.fillStyle = '#ffe2a8'; c.fillText(b, x, y + 15); }
function boom(x, y, r) { const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, 'rgba(255,250,220,1)'); g.addColorStop(.4, 'rgba(255,170,60,.9)'); g.addColorStop(1, 'rgba(80,30,10,0)'); c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); }
function draw() {
  const bg = (k) => c.drawImage(IM[k], 0, 0, W, H);
  if (S.ph === 'aim') { bg('0.5'); say('TAP TO THROW IT', 'Put the train through their airship'); ring(52, 305, 44, .12 + .1 * Math.cos(S.t * 5)); }
  else if (S.ph === 'hit') { bg(S.pt < .8 ? '2' : '3.5'); say('DIRECT HIT'); }
  else if (S.ph === 'fall') { bg('5'); say('TAP TO STOP IT'); ring(133, 275, 56, Math.max(0, 1 - S.pt / 1.4)); }
  else if (S.ph === 'late') { bg('6.5'); c.fillStyle = 'rgba(0,0,0,' + Math.min(.8, S.pt) + ')'; c.fillRect(0, 0, W, H); say('TOO LATE', 'It came down on you \u00b7 tap to try again', 420); }
  else if (S.ph === 'caught') { bg('6.5'); say('STOPPED'); }
  else if (S.ph === 'choose') { bg('7.4'); if (V3) { say('THROW IT BACK', 'Pick what it hits', 185); for (const k of ['gate', 'ship', 'line']) { const t = T[k], x = k === 'ship' ? shipX() : t.x; ring(x, t.y, t.r, .1 + .1 * Math.cos(S.t * 6)); label(x, t.y + t.r + 20, t.name, t.note); } } else { say('THROW IT BACK'); ring(T.gate.x, T.gate.y, T.gate.r, .1 + .1 * Math.cos(S.t * 6)); } }
  else if (S.ph === 'result' || S.ph === 'end') { const p = S.pick;
    if (p === 'gate') { bg(S.ph === 'end' ? '10.4' : S.pt < 1 ? '8' : S.pt < 2 ? '9.5' : '10.4'); if (S.pt > .8) say('GATE DESTROYED', (V3 ? '\u2605 ' : '') + 'Your line charges in'); }
    else if (p === 'ship') { bg('7.4'); boom(shipX(), 70, 40 + 140 * Math.min(1, S.pt)); if (S.pt > .6) { boom(200, 330, 160 * Math.min(1, (S.pt - .6) * 1.5)); } if (S.pt > .8) say('BOTH AIRSHIPS DOWN', '\u2605\u2605\u2605 No shells from the sky tomorrow', 520); }
    else if (p === 'line') { bg('7.4'); boom(290, 700, 40 + 200 * Math.min(1, S.pt)); if (S.pt > .8) say('THEIR LINE CRUSHED', '\u2605\u2605 200 prisoners build in your town tonight', 420); }
    else { bg('7.4'); boom(150, 600, 60 + 60 * Math.min(1, S.pt)); if (S.pt > .8) say('MISSED', 'It fell in the field \u00b7 their gate holds', 420); }
    if (S.ph === 'end') { c.fillStyle = 'rgba(0,0,0,.5)'; c.fillRect(0, H - 150, W, 150); c.textAlign = 'center'; c.fillStyle = '#fff'; c.font = '800 26px Arial'; c.fillText('TAP TO PLAY AGAIN', W / 2, H - 90); if (V3) { c.font = '600 16px Arial'; c.fillText('Best: ' + ('\u2605'.repeat(S.best) || 'none yet'), W / 2, H - 60); } } }
}
function step(dt) { S.t += dt; S.pt += dt;
  if (S.ph === 'hit' && S.pt > 1.6) go('fall'); else if (S.ph === 'fall' && S.pt > 1.5) go('late'); else if (S.ph === 'caught' && S.pt > .7) go('choose');
  else if (S.ph === 'result' && S.pt > 3) { S.stars = { gate: V3 ? 1 : 0, ship: 3, line: 2, miss: 0 }[S.pick]; S.best = Math.max(S.best, S.stars); S.over = true; S.res = S.pick === 'miss' ? 'missed' : 'won:' + S.pick; go('end'); }
  draw(); }
window.__g = { step, state: () => ({ over: S.over, res: S.res }), S };
let last = 0; if (!location.search.includes('lab')) requestAnimationFrame(function f(n) { requestAnimationFrame(f); step(Math.min(.05, (n - last) / 1000 || 0)); last = n; });
addEventListener('load', () => step(0));
