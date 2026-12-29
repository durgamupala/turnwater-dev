import fs from 'fs'; import { makeEar } from './ear.js'; const r = (f) => { const b = fs.readFileSync(f); console.log(f, b.length, b.byteOffset, b.buffer.byteLength); return b; };
const ear = await makeEar(r('./ear.wasm'), r('./t.bin'), r('./bank.bin')); console.log(ear.bytes()/1e6); for (const n of [16000,64000,64000]) { ear.hear(new Float32Array(n).fill(.01)); console.log(n, ear.bytes()/1e6); }
