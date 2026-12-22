// node ktx2.mjs in.png out.ktx2 [srgb|linear] [uastc|etc1s] [q]   (npm i ktx2-encoder sharp; MIT / Apache-2.0)
import { encodeToKTX2 } from 'ktx2-encoder'; import sharp from 'sharp'; import fs from 'fs';
const [src, out, cs = 'linear', mode = 'uastc', q = '2'] = process.argv.slice(2);
const imageDecoder = async (b) => { const { data, info } = await sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
const u = mode === 'uastc'; const t = Date.now();
const r = await encodeToKTX2(new Uint8Array(fs.readFileSync(src)), { isUASTC: u, generateMipmap: true, isPerceptual: cs === 'srgb', isSetKTX2SRGBTransferFunc: cs === 'srgb', needSupercompression: u, enableRDO: u, rdoQualityLevel: Number(q), qualityLevel: u ? undefined : Number(q), compressionLevel: 2, isYFlip: false, imageDecoder });
fs.writeFileSync(out, r); console.log(out, mode, (r.length / 1e6).toFixed(2), 'MB', ((Date.now() - t) / 1000).toFixed(0) + 's');
