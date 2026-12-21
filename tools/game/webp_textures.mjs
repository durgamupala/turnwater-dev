// Phone loads: re-encode big PNG textures inside built freeze glbs as WebP (quality 95). Run on dist after deploy_prep:
//   node tools/game/webp_textures.mjs game/dist/freeze/*.glb      (MIN_MB=4 default: only images over 4 MB)
// Only the image encoding changes (EXT_texture_webp, which the game's loader already uses); meshes, materials, UVs
// and every other byte stay. era2_plankboat's 4K weathered albedo: 13.3 MB PNG -> 1.7 MB.
import fs from 'fs'; import { execFileSync } from 'child_process';
const MIN = Number(process.env.MIN_MB ?? 4) * 1e6;
for (const f of process.argv.slice(2)) {
  const b = fs.readFileSync(f); if (b.readUInt32LE(0) !== 0x46546c67) continue;
  const jl = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + jl).toString()), binOff = 20 + jl + 8, binLen = b.readUInt32LE(20 + jl);
  const bin = b.subarray(binOff, binOff + binLen); const big = (j.images ?? []).map((im, i) => [im, i]).filter(([im]) => im.mimeType === 'image/png' && j.bufferViews[im.bufferView].byteLength > MIN);
  if (!big.length) continue;
  // rebuild the binary chunk: every buffer view copied in order, the big PNGs swapped for WebP
  const repl = new Map(); for (const [im] of big) { const v = j.bufferViews[im.bufferView], tmp = `/tmp/wt_${process.pid}`;
    fs.writeFileSync(tmp + '.png', bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength));
    execFileSync('python3', ['-I', '-c', `from PIL import Image; Image.open('${tmp}.png').save('${tmp}.webp', quality=95, method=4)`]);
    repl.set(im.bufferView, fs.readFileSync(tmp + '.webp')); im.mimeType = 'image/webp'; }
  // every block that lives in buffer 0: plain views, and meshopt views' compressed data (their extension points into buffer 0)
  const segs = []; j.bufferViews.forEach((v, k) => { if (v.buffer === 0) segs.push({ o: v, k }); const m = v.extensions?.EXT_meshopt_compression; if (m && m.buffer === 0) segs.push({ o: m, k: -1 }); });
  segs.sort((a, c) => (a.o.byteOffset ?? 0) - (c.o.byteOffset ?? 0));
  const parts = []; let off = 0;
  for (const { o, k } of segs) { const data = (k >= 0 && repl.get(k)) || bin.subarray(o.byteOffset ?? 0, (o.byteOffset ?? 0) + o.byteLength);
    const pad = (4 - (off % 4)) % 4; if (pad) { parts.push(Buffer.alloc(pad)); off += pad; } o.byteOffset = off; o.byteLength = data.length; parts.push(data); off += data.length; }
  const nb = Buffer.concat(parts); const pad = (4 - (nb.length % 4)) % 4; const nbin = Buffer.concat([nb, Buffer.alloc(pad)]); j.buffers[0].byteLength = nbin.length;
  j.extensionsUsed = [...new Set([...(j.extensionsUsed ?? []), 'EXT_texture_webp'])];
  for (const t of j.textures ?? []) { const im = j.images[t.source]; if (im?.mimeType === 'image/webp' && repl.has(im.bufferView)) { t.extensions = { ...(t.extensions ?? {}), EXT_texture_webp: { source: t.source } }; } }
  let js = Buffer.from(JSON.stringify(j)); const jp = (4 - (js.length % 4)) % 4; js = Buffer.concat([js, Buffer.alloc(jp, 0x20)]);
  const head = Buffer.alloc(12); head.writeUInt32LE(0x46546c67, 0); head.writeUInt32LE(2, 4); head.writeUInt32LE(12 + 8 + js.length + 8 + nbin.length, 8);
  const ch = (len, type) => { const h = Buffer.alloc(8); h.writeUInt32LE(len, 0); h.writeUInt32LE(type, 4); return h; };
  const out = Buffer.concat([head, ch(js.length, 0x4e4f534a), js, ch(nbin.length, 0x004e4942), nbin]); fs.writeFileSync(f, out);
  console.log(`webp ${f} ${(b.length / 1e6).toFixed(1)} -> ${(out.length / 1e6).toFixed(1)} MB`);
}
