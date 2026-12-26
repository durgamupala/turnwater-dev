// Every picture the sample shows, packed the way a phone's graphics chip keeps it (KTX2): held about 6 times smaller than an unpacked webp.
// node small_pictures.mjs PUBLIC OUT [part of a name]   reads game/tests/foot_files.txt; writes OUT/<same path>, a.webp becoming a.ktx2
// needs: @gltf-transform/core extensions, meshoptimizer, ktx2-encoder, sharp (npm i in a folder above)
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, KHRTextureBasisu, EXTTextureWebP } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'; import { encodeToKTX2 } from 'ktx2-encoder'; import sharp from 'sharp'; import fs from 'node:fs'; import path from 'node:path'; import crypto from 'node:crypto';
const [pub, out, only = ''] = process.argv.slice(2); await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), log = console.log; console.log = () => {}; // the packer talks a lot
/** light and data need the finer packing (8 bits a point), everything else 4 */ const FINE = /light_|blast_|dust|fire\.webp/, /** read without turning it over */ ASIS = /foot\/bakery\/|foot\/wash\/|film_[abc]/;
const done = new Map();
async function pack(img, { fine = false, data = false, flip = false, mips = true, name = '' }) {
  const id = crypto.createHash('md5').update(img).update([fine, data, flip, mips].join()).digest('hex'); if (done.has(id)) return done.get(id);
  const imageDecoder = async (b) => { let s = sharp(b); const m = await s.metadata(), w = Math.ceil(m.width / 4) * 4, h = Math.ceil(m.height / 4) * 4; if (w !== m.width || h !== m.height) s = s.resize(w, h, { fit: 'fill' }); if (flip) s = s.flip(); const { data: d, info } = await s.ensureAlpha().raw().toBuffer({ resolveWithObject: true }); if (/rough_wood/.test(name)) for (let k = 0; k < d.length; k += 4) { /* as quiet() in fight.ts does it to the ordinary picture */ const l = d[k] * 0.3 + d[k + 1] * 0.6 + d[k + 2] * 0.1; for (let j = 0; j < 3; j++) d[k + j] = l + (d[k + j] - l) * 0.34; } return { data: new Uint8Array(d), width: info.width, height: info.height }; };
  const o = await encodeToKTX2(img, { isUASTC: fine, generateMipmap: mips, isPerceptual: !data, isSetKTX2SRGBTransferFunc: !data, isYFlip: false, imageDecoder, compressionLevel: 2, ...(fine ? { needSupercompression: true, enableRDO: true, rdoQualityLevel: 1 } : { qualityLevel: data ? 235 : 210 }) });
  done.set(id, o); return o;
}
const list = fs.readFileSync(new URL('../../game/tests/foot_files.txt', import.meta.url), 'utf8').split('\n').filter((f) => f && f.includes(only) && !/^foot\/(train|bridge|film|cover|bags\/more)|locomotive|m_heavy|_young|sol05/.test(f));
for (const f of list) {
  if (/\.webp$/.test(f)) { const o = path.join(out, f.replace(/webp$/, 'ktx2')); fs.mkdirSync(path.dirname(o), { recursive: true }); if (fs.existsSync(o)) continue; const b = await pack(fs.readFileSync(path.join(pub, f)), { fine: FINE.test(f), data: /_n\.webp|light_|blast_|folds|dust/.test(f), flip: !ASIS.test(f), mips: !/fire\.webp|light_|blast_/.test(f), name: f }); fs.writeFileSync(o, b); log(f, fs.statSync(path.join(pub, f)).size, '>', b.length); }
  if (/\.glb$/.test(f)) { const d = await io.read(path.join(pub, f)), T = d.getRoot().listTextures().filter((t) => !/ktx2/.test(t.getMimeType())); if (!T.length) continue; const o = path.join(out, f); fs.mkdirSync(path.dirname(o), { recursive: true }); if (fs.existsSync(o)) continue;
    const colour = new Set(); for (const m of d.getRoot().listMaterials()) for (const t of [m.getBaseColorTexture(), m.getEmissiveTexture()]) if (t) colour.add(t);
    for (const t of T) t.setImage(await pack(t.getImage(), { data: !colour.has(t), name: f })).setMimeType('image/ktx2').setURI('');
    d.createExtension(KHRTextureBasisu).setRequired(true); for (const e of d.getRoot().listExtensionsUsed()) if (e.extensionName === 'EXT_texture_webp') e.dispose(); await io.write(o, d); log(f, fs.statSync(path.join(pub, f)).size, '>', fs.statSync(o).size); }
}
