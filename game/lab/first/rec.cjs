/* Pictures out of any test player's run, whatever it plays: REC=/tmp/x.png [EVERY=10 seconds of play] [MOST=40] [SIZE=600x600] [WIDE=240] [COLS=8] node -r ./lab/first/rec.cjs lab/first/m12/run.cjs all 0.8 81
   Without the buttons and words: only what is seen. Each picture carries its second and the name of the part. */
const pw = require('playwright'), fs = require('fs'), { execSync } = require('child_process'), T = pw.chromium, launch = T.launch.bind(T), EVERY = +(process.env.EVERY || 10), MOST = +(process.env.MOST || 40); let pages = [];
const hook = async (p) => { try { await p.evaluate(([every, most]) => { if (!window.ready || !window.first || window.REC_) return; const F = first, R = window.REC_ = [], d = Object.getPrototypeOf(F.film).draw, v = Object.getPrototypeOf(F.view).draw, run = F.run; let t = 0, next = every, busy = false; F.run = function (dt, ...a) { t += dt; if (t >= next && R.length < most && !busy && dt > 0.005) { next = t + every; busy = true; const fd = F.film.draw, vd = F.view.draw; try { delete F.film.draw; delete F.view.draw; if (!F.film.draw) F.film.draw = d; if (!F.view.draw) F.view.draw = v; const r = run.call(F, dt, ...a); R.push([t, F.sim.phase + ` ${F.sim.you.x.toFixed(1)},${F.sim.you.y.toFixed(1)},${F.sim.you.z.toFixed(1)} ${F.sim.you.yaw.toFixed(1)}`, F.film.gl.domElement.toDataURL('image/jpeg', 0.85)]); return r; } finally { F.film.draw = fd; F.view.draw = vd; busy = false; } } return run.call(F, dt, ...a); }; }, [EVERY, MOST]); } catch { /* not there yet */ } };
const dress = (p) => { if (pages.includes(p)) return p; pages.push(p); for (const k of ['waitForFunction', 'addScriptTag']) { const f = p[k].bind(p); p[k] = async (...a) => { const r = await f(...a); await hook(p); return r; }; } return p; };
T.launch = async (...a) => { const b = await launch(...a), np = b.newPage.bind(b), nc = b.newContext.bind(b), cl = b.close.bind(b); const big = (q) => (process.env.SIZE ? [{ ...(q[0] || {}), viewport: { width: +process.env.SIZE.split('x')[0], height: +process.env.SIZE.split('x')[1] } }] : q); b.newPage = async (...q) => dress(await np(...big(q))); b.newContext = async (...q) => { const c = await nc(...big(q)), n = c.newPage.bind(c); c.newPage = async (...z) => dress(await n(...z)); return c; };
  const save = async () => { let n = 0; const names = []; for (const p of pages) { let l = []; try { l = await p.evaluate(() => window.REC_ || []); } catch { /* gone */ } for (const [t, ph, u] of l) { fs.writeFileSync(`/tmp/rec${process.pid}_${n++}.jpg`, Buffer.from(u.split(',')[1], 'base64')); names.push(t.toFixed(0) + ' ' + ph); } } pages = []; if (!n) return; fs.writeFileSync(`/tmp/rec${process.pid}.json`, JSON.stringify(names));
    execSync(`python3 - <<'P'
import json,glob,os
from PIL import Image,ImageDraw
n=json.load(open('/tmp/rec${process.pid}.json')); im=[]
for i,t in enumerate(n):
    f='/tmp/rec${process.pid}_%d.jpg'%i; a=Image.open(f).convert('RGB'); w0=${+(process.env.WIDE || 240)}; a=a.resize((w0,round(a.height*w0/a.width))); ImageDraw.Draw(a).text((5,5),t,fill=(255,255,0)); im.append(a); os.remove(f)
c=${+(process.env.COLS || 8)}; w,h=im[0].size; s=Image.new('RGB',(w*c,h*((len(im)+c-1)//c)))
for i,a in enumerate(im): s.paste(a,(i%c*w,i//c*h))
s.save('${process.env.REC}')
P`); }; b.close = async () => { await save(); return cl(); }; return b; };
