const location={search:'?deep&deepfar'};const HALF=6.7,LANES={cut:[[27,31.2],[60.4,64.4]],back:[18.4,22.4]};
const [A, B] = LANES.cut, [b0, b1] = LANES.back, near = -HALF + 0.35, far = HALF - 0.35, D = Math.PI / 180;
/** crates stand along x: 0.82 m long, 0.4 deep, 0.35 high */
const stack = (s,w,t,k) => [[s, w, t, k], [s + 0.05, w + 0.02, t + 7, k, 0.35 * k], [s - 0.03, w, t - 5, k * 0.8, 0.7 * k]];
const KINDS = [
  { file: 'barrel', box: [0.36, 0.36, 0.87], shade: true, at: [[-6.3, 5.9, 30], [-7.1, 6.0, 0], [-0.4, 5.9, 0], [4.2, near, 10], [5.0, near + 0.05, 70], [26.2, far, 0], [31.9, far + 0.1, 40, 1.05], [31.7, far - 0.75, 200], [52.2, near, 0], [53.0, near, 90], [66, far, 0], [24.2, b0 + 0.55, 0], [25.1, b0 + 0.5, 80], [44, b0 + 0.5, 20], [44.85, b0 + 0.55, 120], [59.4, b1 - 0.5, 0], [6.4, b1 - 0.55, 0], [A[1] - 0.6, 11.6, 0], [B[0] + 0.55, 13.4, 0], [B[0] + 0.6, 14.2, 50], [4.0, -24.5, 0]].map((a) => [a[0], a[1], (a[2] ?? 0) * D, a[3] ?? 1]) },
  { file: 'crate', box: [0.41, 0.2, 0.34], shade: true, at: [...stack(-7.6, -5.7, 8, 1.3), [-6.5, -5.85, -6, 1.3], ...stack(8.1, far + 0.05, 0, 1.25), ...stack(17.2, far, 90, 1.2), ...stack(39.6, near + 0.1, 0, 1.3), [40.9, near, 12, 1.3], ...stack(27.6, 15.2, 90, 1.3), ...stack(51.5, b0 + 0.4, 0, 1.3), [52.8, b0 + 0.4, -8, 1.3], ...stack(35.8, b1 - 0.5, 4, 1.3), [2.6, b0 + 0.4, 0, 1.3], [70.5, near, 5, 1.3], ...stack(64, 9.6, 90, 1.25), [50.6, -1.28, 0, 1.0], [50.6, -1.7, 0, 1.0], [50.6, -1.28, 0, 1.0, 0.34], [50.6, -1.7, 0, 1.0, 0.34]].map((a) => [a[0], a[1], (a[2] ?? 0) * D, a[3] ?? 1, a[4] ?? 0]) },
  { file: 'bench', box: [0.58, 0.25, 0.45], shade: true, at: [[36.5, near + 0.05, 0, 1.15], [58, near + 0.05, 0, 1.15], [20.6, far + 0.05, 180 * D, 1.15], [48.5, far + 0.05, 180 * D, 1.15], [12.5, -25.8, 0, 1.15]] },
  { file: 'planter', box: [0.46, 0.21, 0.42], at: [[33.6, near + 0.05, 0], [34.7, near + 0.05, Math.PI], [46.2, near, 0], [35.2, far + 0.1, 0], [36.2, far + 0.1, Math.PI], [56.5, far + 0.1, 0], [69, far + 0.1, 0], [23.6, near, 0], [16.4, -28.7, 0], [15.3, -28.7, Math.PI], [14.2, -28.7, 0]] },
  { file: 'lamp', box: [0.13, 0.13, 3.8], shade: true, at: [[-3, -5.35], [24.6, -5.35], [42, -5.35], [60, -5.35], [7, 5.35, Math.PI], [25.2, 5.35, Math.PI], [51, 5.35, Math.PI], [68, 5.35, Math.PI], [17.2, b1 - 0.35, Math.PI], [57.5, b0 + 0.35]] },
  { file: 'ladder', box: [0.4, 0.22, 1.3], at: [[43.4, near + 0.2, 0.2, 1.3], [38.2, b0 + 0.5, 0, 1.3]] },
  { file: 'bucket', at: [[-1.1, 4.5], [-3.0, 4.2], [6.0, near], [32.6, far], [45.7, b0 + 0.5], [5.2, b1 - 0.5], [3.4, -23.9], [44.6, near + 0.1]] },
  { file: 'basket', at: [[9.0, far + 0.05, 0.3, 1.4], [52.4, near + 0.02, 0.2, 1.2, 0.87], [13.4, -20.4, 0.5, 1.7], [21.6, b1 - 0.6, 1, 1.5]] },
  { file: 'board', box: [0.45, 0.3, 1.4], shade: true, at: [[17.9, 5.2, -1.9, 0.86], [54.5, -5.3, 1.9, 0.86]] },
  { file: 'car', box: [1.95, 0.78, 1.5], shade: true, at: [[47.5, 3.9, 0, 1]] },
  { file: 'cart', box: [1.4, 0.85, 1.1], shade: true, at: [[56, -3.7, 0.06, 1], [-4.3, -3.5, 0.35, 1], [12, b1 - 1.1, Math.PI, 0.95]] },
];
/* The houses in real depth (?deep = your row, ?deepfar = the far one) have their doors and shop windows elsewhere, and a foot of stones that stands out a hand: what stood before a door or a shop window moves along the same wall.
   A shop's window starts 0.72 m up, a home's 1.2 m: what is lower may stay. [kind, s it had, s, w, turn in degrees] */
const Q = new URLSearchParams(location.search), DEEP = { near: Q.has('deep'), far: Q.has('deepfar') };
const MOVED = [
  ['near', 'barrel', 4.2, -3.8, near + 0.12], ['near', 'barrel', 5.0, -3.05, near + 0.17], /* between the first house's window and its door */
  ['near', 'barrel', 52.2, 52.2, near + 0.12], ['near', 'barrel', 53.0, 53.0, near + 0.12], ['near', 'basket', 52.4, 52.4, near + 0.14],
  ['near', 'crate', 39.6, 39.0, near + 0.34, 90], ['near', 'crate', 40.9, 40.9, near + 0.16], ['near', 'crate', 70.5, 70.5, near + 0.14], ['near', 'bench', 58, 58, near + 0.13], ['near', 'bench', 36.5, 35.85, near + 0.07], ['near', 'planter', 46.2, 47.0, near + 0.05], ['near', 'ladder', 43.4, 60.95, 8.4, -90] /* against the side wall in the upper passage */, ['near', 'bucket', 44.6, 43.9, near + 0.1],
  ['far', 'crate', 8.1, -4.45, far - 0.05], ['far', 'crate', 17.2, 16.57, far - 0.27, 90], ['far', 'barrel', 26.2, 27.5, 8.2], ['far', 'barrel', 31.9, 31.95, far - 0.12], ['far', 'barrel', 31.7, 31.7, far - 0.92],
  ['far', 'bench', 20.6, 20.6, far - 0.09], ['far', 'planter', 69, 69, far + 0.02], ['far', 'basket', 9.0, 8.6, far - 0.12], ['far', 'bench', 48.5, 47.0, far - 0.02], ['far', 'planter', 35.2, 34.8, far], ['far', 'planter', 36.2, 35.75, far], ['far', 'planter', 56.5, 54.8, far], ['far', 'barrel', 66, 65.6, far - 0.12], ['far', 'bucket', -1.1, -1.4, 4.5],
];
for (const [row, file, from, s, w, turn] of MOVED) if (DEEP[row]) for (const a of KINDS.find((k) => k.file === file).at) if (Math.abs(a[0] - from) < 0.07 && (a[1] > 0) === (row === 'far') && Math.abs(a[1]) < 7) { const ds = a[0] - from; a[0] = s + ds; a[1] = w; if (turn !== undefined) a[2] = turn * D + (file === 'crate' ? ds * 1.5 : 0); }

const Z=JSON.parse(require('fs').readFileSync('/tmp/w5/hs/zones.json')); const off={};
for(const k of KINDS){const b=k.box??[.15,.15,.3];for(const [s,w,t=0,q=1,up=0] of k.at){const a=Math.abs(w);if(a<4.4||a>7||w<-7)continue;const c=Math.abs(Math.cos(t)),n=Math.abs(Math.sin(t)),hs=(k.file==='barrel'?b[0]:b[0]*c+b[1]*n)*q,hw=(k.file==='barrel'?b[0]:b[0]*n+b[1]*c)*q,h=up+b[2]*q*1,row=w>0?'far':'near',bad=[];
 for(const [r,kind,z0,z1,h0] of Z){if(r!==row||s+hs<z0||s-hs>z1)continue;const lim={door:0,shopwin:.72,win:1.22,pipe:0}[kind];if(kind==='pipe'?a+hw>6.35:h>lim)bad.push(kind+'@'+z0.toFixed(1)+'-'+z1.toFixed(1));}
 if(a+hw>6.62)bad.push('into the wall '+(a+hw).toFixed(2)); if(a<5.6&&bad.length)bad.push('(at the kerb)');
 if(bad.length)console.log(k.file,s.toFixed(2),w.toFixed(2),'h',h.toFixed(2),bad.join(' '));}}