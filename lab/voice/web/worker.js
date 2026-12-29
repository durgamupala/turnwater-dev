/* The ear works beside the game, never inside its frames. */
import { makeEar, letters } from './ear.js'; let ear;
onmessage = async ({ data: d }) => { try { if (d.weights) { ear = await makeEar(d.wasm, d.weights, d.bank); postMessage({ ready: ear.bytes() }); } else { const r = ear.hear(d.x, d.lang); postMessage({ id: d.id, r, text: letters(r), bytes: ear.bytes() }); } } catch (e) { postMessage({ id: d.id, fail: String(e) }); } };
