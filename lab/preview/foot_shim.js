/* The page host refuses .glb and .bin, so files travel as text in packs. The text is turned back into files while it comes in and nothing of it is kept:
   a phone has about a gigabyte for one page. Each file is let go as soon as the game has taken it. */
window.createImageBitmap = undefined;
(() => {
  const real = window.fetch.bind(window), /* one version of the page holds 256 MB: packs that did not change stay in the folder of the version before */ IN = (k) => (/^(full[125678]|music1|props|stones|town|men)(\.json)?$/.test(k) ? 'k2/' : k === 'home' || k === 'home.json' ? 'k4/' : /^soon(\.json)?$/.test(k) ? 'k8/' : /^people(\.json)?$/.test(k) ? 'k10/' : /^sounds(\.json)?$/.test(k) ? 'k11/' : /^(voice|houses)(\.json)?$/.test(k) ? 'k12/' : k === 'rooms' || k === 'rooms.json' ? 'k7/' : k === 'folk' || k === 'folk.json' ? 'k5/' : 'k3/'), PACKS = @@, SONGS = &&, FIRST = (k) => !/^(soon|fight|folk|full\d+)$/.test(k), T = new Uint8Array(256).fill(255), where = new Map(), N = window.__bytes = { got: 0, all: ##, /** still on their way */ open: new Set() };
  window.__late = %%; window.__small = $$; [...'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'].forEach((c, i) => { T[c.charCodeAt(0)] = i; });
  for (const k in PACKS) for (const f of PACKS[k]) where.set(f[0], k);
  const wait = (ms) => new Promise((y) => setTimeout(y, ms));
  /** reads one pack; `give(name, bytes)` as soon as a file is whole. A line that breaks off is picked up again from the start; files already given are passed over */
  const read = async (k, give, want) => {
    const given = new Set(), first = FIRST(k); N.open.add(k);
    for (let round = 0; ; round++) {
      let n = 0;
      try {
        const r = await real(IN(k) + k + '.json'); if (!r.ok) throw Error(k + ' ' + r.status); const d = r.body.getReader(); let i = -1, left = 0, out = null, o = 0, acc = 0, have = 0;
        const next = () => { for (;;) { i++; const f = PACKS[k][i]; if (!f) return false; left = f[1]; o = acc = have = 0; out = given.has(f[0]) || want && want !== f[0] ? null : new Uint8Array(f[2]); if (left) return true; } }, whole = () => { if (out) { const f = PACKS[k][i]; given.add(f[0]); give(f[0], out); out = null; } };
        next();
        for (;;) {
          let timer; const q = await Promise.race([d.read(), new Promise((_, no) => { timer = setTimeout(() => no(Error('silent')), 25000); })]); clearTimeout(timer); if (q.done) break; const v = q.value; n += v.length; if (first && !want) N.got += v.length;
          for (let p = v[0] === 34 && n === v.length ? 1 : 0; p < v.length && i < PACKS[k].length;) {
            const end = Math.min(v.length, p + left); left -= end - p;
            if (!out) { p = end; } else {
              while (p < end && have) { const c = T[v[p++]]; if (c === 255) continue; acc = acc << 6 | c; if (++have === 4) { out[o++] = acc >> 16; out[o++] = acc >> 8; out[o++] = acc; acc = have = 0; } }
              for (const stop = end - 4; p <= stop; p += 4) { const a = T[v[p]], b = T[v[p + 1]], c = T[v[p + 2]], e = T[v[p + 3]]; if ((a | b | c | e) > 63) break; const w = a << 18 | b << 12 | c << 6 | e; out[o++] = w >> 16; out[o++] = w >> 8; out[o++] = w; }
              while (p < end) { const c = T[v[p++]]; if (c === 255) continue; acc = acc << 6 | c; if (++have === 4) { out[o++] = acc >> 16; out[o++] = acc >> 8; out[o++] = acc; acc = have = 0; } }
            }
            if (!left) { if (out && have > 1) { out[o++] = have === 3 ? acc >> 10 : acc >> 4; if (have === 3) out[o++] = acc >> 2; } whole(); if (!next()) break; }
          }
        }
        if (i < PACKS[k].length) throw Error(k + ' broke off'); N.open.delete(k); return;
      } catch (e) { if (first && !want) N.got -= n; if (round > 5) { N.failed = k; throw e; } await wait(800 * (round + 1)); }
    }
  };
  /** what the first minute needs, but not the first picture (the blasts, the sacks in the street, the light in the bakery), leaves the line to what he waits for */ const firstIn = async () => { for (let i = 0; i < 1200; i++) { if (window.__ok || N.got > 0.97 * N.all && ![...N.open].some(FIRST)) return; await wait(100); } };
  const packs = {}, files = new Map(), /** short lists several places ask for */ lists = new Map();
  const take = async (name) => {
    if (lists.has(name)) return lists.get(name).slice(); const k = where.get(name); let f = files.get(name);
    if (!f && packs[k]) { /* asked for a second time: read again, only this one */ let b; (window.__again ??= []).push(name); await read(k, (_, x) => { b = x; }, name); return b; }
    if (!f) { for (const [n] of PACKS[k]) { const q = {}; q.p = new Promise((ok, no) => { q.ok = ok; q.no = no; }); q.p.catch(() => {}); files.set(n, q); }
      packs[k] = (k === 'soon' ? firstIn() : Promise.resolve()).then(() => read(k, (n, b) => files.get(n)?.ok(b))).catch((e) => { for (const [n] of PACKS[k]) files.get(n)?.no(e); for (const [n] of PACKS[k]) files.delete(n); delete packs[k]; }); f = files.get(name); }
    f.asked = (f.asked ?? 0) + 1; const b = await f.p; files.delete(name); if (/\.json$|army\.bin$/.test(name) && b.length < 4e5) lists.set(name, b.slice()); return b;
  };
  const snd = {}, words = (f) => snd[f] ??= (async () => { for (let i = 0; ; i++) try { const r = await real(IN(f) + f); if (!r.ok) throw Error(f); return (await r.json())[0]; } catch (e) { if (i > 5) { delete snd[f]; throw e; } await wait(800 * (i + 1)); } })();
  const un = (s) => { if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s); const x = atob(s), a = new Uint8Array(x.length); for (let i = 0; i < a.length; i++) a[i] = x.charCodeAt(i); return a; };
  const names = [...where.keys()].sort((a, b) => b.length - a.length);
  window.fetch = async (u, opt) => {
    const at = String(u?.url ?? u), m = /((?:audio|next\/arms_sfx)\/[^?]*\.mp3)$/.exec(at);
    if (m) { const f = SONGS[m[1]] ?? 'sounds.json', all = await words(f), b = all[m[1]]; if (!b) return new Response('', { status: 404 }); if (f === 'voice.json') /* everybody takes his lines at about the same time; in other languages nobody asks for them (lang/voice_<code>.json) */ setTimeout(() => delete snd[f], 45e3); else if (f !== 'sounds.json') delete snd[f]; return new Response(un(b)); }
    const k = names.find((r) => at === r || at.endsWith('/' + r)); if (!k) return real(u, opt); return new Response(await take(k));
  };
})();
