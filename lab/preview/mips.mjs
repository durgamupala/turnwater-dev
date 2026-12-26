// The same KTX2 picture without its largest sizes: node mips.mjs IN.ktx2 OUT.ktx2 [how many to leave out = 2]
// By hand and not with ktx-parse: that one loses the image descriptions of pictures with layers.
import fs from 'node:fs';
const [src, out, n = '2'] = process.argv.slice(2), k = +n, b = fs.readFileSync(src), u = (o) => b.readUInt32LE(o), q = (o) => Number(b.readBigUInt64LE(o)), L = u(40), layers = Math.max(1, u(32)) * u(36), etc1s = u(44) === 1;
if (k >= L) throw Error('fewer sizes than that');
const index = Array.from({ length: L }, (_, i) => [0, 8, 16].map((o) => q(80 + i * 24 + o))).slice(k), part = (o, l) => b.subarray(o, o + l), dfd = part(u(48), u(52)), kvd = part(u(56), u(60)); let sgd = part(q(64), q(72));
if (etc1s) sgd = Buffer.concat([sgd.subarray(0, 20), sgd.subarray(20 + 20 * layers * k)]); // one description for each layer of each size, the largest first
const head = Buffer.from(b.subarray(0, 80)), chunks = [], put = (d, by) => { const at = Math.ceil(end / by) * by; if (at > end) chunks.push(Buffer.alloc(at - end)); chunks.push(d); end = at + d.length; return at; }; let end = 80 + 24 * (L - k);
head.writeUInt32LE(Math.max(1, u(20) >> k), 20); head.writeUInt32LE(Math.max(1, u(24) >> k), 24); head.writeUInt32LE(L - k, 40);
head.writeUInt32LE(put(dfd, 4), 48); head.writeUInt32LE(kvd.length ? put(kvd, 4) : 0, 56); head.writeBigUInt64LE(BigInt(sgd.length ? put(sgd, 8) : 0), 64); head.writeBigUInt64LE(BigInt(sgd.length), 72);
const list = Buffer.alloc(24 * (L - k)); for (let i = index.length - 1; i >= 0; i--) { const [o, l, whole] = index[i]; [put(part(o, l), 1), l, whole].forEach((v, j) => list.writeBigUInt64LE(BigInt(v), i * 24 + j * 8)); }
fs.writeFileSync(out, Buffer.concat([head, list, ...chunks]));
