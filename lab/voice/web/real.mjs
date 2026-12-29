import fs from 'fs'; import { makeEar, LANGS } from './ear.js'; import { learn, sense } from './sense.js';
const ear = await makeEar(fs.readFileSync('./ear.wasm'), fs.readFileSync(process.argv[2]), fs.readFileSync('./bank.bin')), J = JSON.parse(fs.readFileSync('../test/real.json')); let A = 0, N = 0;
for (const l of LANGS) { const g = J.filter((x) => x[1] === l), book = [...learn(JSON.parse(fs.readFileSync(`./say_${l}.json`))), ...learn(Object.fromEntries(g.map((x) => [x[3], [[x[4], x[4]]]])))]; let n = 0, m = 0;
  for (const [f, , , act] of g) { const b = fs.readFileSync('../test/wav/' + f), t = sense(ear.hear(new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), LANGS.indexOf(l)), book); n += t[0]?.act === act; m += t.slice(0, 2).some((y) => y.act === act); } A += n; N += g.length; console.log(l, g.length, 'pieces, right first', Math.round(100 * n / g.length), 'in first two', Math.round(100 * m / g.length)); }
console.log('all', Math.round(100 * A / N));
