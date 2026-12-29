/* The microphone: listens from a tap until he has said it, gives back sound at 16,000 numbers a second. Nothing is kept or sent. */
export async function listen({ loud = () => {}, most = 6, quiet = .65, signal } = {}) {
  const st = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
  const C = new (window.AudioContext || window.webkitAudioContext)(); await C.resume(); const R = C.sampleRate, src = C.createMediaStreamSource(st), bits = []; let n = 0, floor = 1, said = 0, still = 0, first = -1;
  const code = 'registerProcessor("tap",class extends AudioWorkletProcessor{process(i){const c=i[0][0];if(c)this.port.postMessage(c.slice());return true}})', url = URL.createObjectURL(new Blob([code], { type: 'text/javascript' }));
  let node, stop; const done = new Promise((r) => { stop = r; });
  const take = (b) => { bits.push(b); n += b.length; let e = 0; for (const v of b) e += v * v; e = Math.sqrt(e / b.length); const s = b.length / R, t = n / R; if (t > .08) floor = Math.min(floor * (1 + .25 * s), Math.max(e, 2e-4)); loud(Math.min(1, e * 9));
    if (e > Math.max(.006, floor * 3.2)) { said += s; still = 0; if (first < 0) first = t; } else still += s;
    if ((said > .1 && still > quiet) || t > most || (said <= .1 && t > 4.5)) stop(); };
  signal?.addEventListener('abort', () => stop());
  try { await C.audioWorklet.addModule(url); node = new AudioWorkletNode(C, 'tap'); let hold = []; node.port.onmessage = (m) => { hold.push(m.data); if (hold.length === 8) { const a = new Float32Array(hold.length * 128); hold.forEach((h, i) => a.set(h, i * 128)); hold = []; take(a); } }; }
  catch { node = C.createScriptProcessor(1024, 1, 1); node.onaudioprocess = (e) => take(e.inputBuffer.getChannelData(0).slice()); }
  const mute = C.createGain(); mute.gain.value = 0; src.connect(node).connect(mute).connect(C.destination); await done; node.disconnect(); src.disconnect(); st.getTracks().forEach((t) => t.stop()); C.close(); URL.revokeObjectURL(url);
  const x = new Float32Array(n); let p = 0; for (const b of bits) { x.set(b, p); p += b.length; } if (said <= .1) return null;
  const from = Math.max(0, Math.floor((first - .3) * R)); return slow(x.subarray(from), R);
}
/** any rate -> 16,000, with what lies above 7,500 taken out first */
export function slow(x, R) { if (R === 16000) return x.slice(); const k = R / 16000, W = 24, h = [], cut = Math.min(1, 7500 / (R / 2)), o = new Float32Array(Math.floor(x.length / k)); for (let j = -W; j <= W; j++) { const a = Math.PI * j * cut; h.push((j ? Math.sin(a) / (Math.PI * j) : cut) * (.5 + .5 * Math.cos(Math.PI * j / (W + 1)))); }
  for (let i = 0; i < o.length; i++) { const c = i * k, b = Math.floor(c), f = c - b; let u = 0, v = 0; for (let j = -W; j <= W; j++) { u += (x[b + j] ?? 0) * h[j + W]; v += (x[b + 1 + j] ?? 0) * h[j + W]; } o[i] = u * (1 - f) + v * f; } return o; }
