import fs from 'fs'; import { makeEar, letters } from './ear.js';
const r = (f) => fs.readFileSync(new URL(f, import.meta.url)); const ear = await makeEar(r('./ear.wasm'), r(process.argv[2]), r('./bank.bin'));
const b = fs.readFileSync(process.argv[3]), x = new Float32Array(b.buffer, b.byteOffset, b.length / 4); const o = ear.hear(x, 9); console.log(JSON.stringify({ T: o.T, ms: Math.round(o.ms), mb: ear.bytes() / 1e6, text: letters(o), lp: [...o.lp.slice(0, 2800)], lang: o.lang }));
