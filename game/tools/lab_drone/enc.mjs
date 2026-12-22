import { readFileSync, writeFileSync } from 'fs'; import { execFileSync } from 'child_process';
import { encodeToKTX2 } from '/tmp/lab/out/f_drone/tmp/node/node_modules/ktx2-encoder/dist/node/index.js';
const [src, out, n, q = 200] = process.argv.slice(2);
const dec = async () => ({ width: +n, height: +n, data: new Uint8Array(execFileSync('python3', ['-c', `import cv2,sys;a=cv2.cvtColor(cv2.imread(sys.argv[1]),cv2.COLOR_BGR2RGBA);sys.stdout.buffer.write(a.tobytes())`, src], { maxBuffer: 2 ** 30 })) });
const r = await encodeToKTX2(new Uint8Array(readFileSync(src)), { isUASTC: false, qualityLevel: +q, compressionLevel: 2, generateMipmap: true, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, imageDecoder: dec });
writeFileSync(out, r); console.log(out, (r.length / 1e6).toFixed(2), 'MB');
