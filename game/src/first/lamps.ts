import * as THREE from 'three';
/* LAMPS THAT GO ON AND OFF MUST NOT STOP THE PICTURE. Every change in how many lamps are lit makes the graphics chip build all surfaces anew: 10 to 20 seconds on the slow test machine, one or two on a phone. So the number stays the same while a mission lasts: for each lamp that's out a dark one stands in, far away. And a lamp that doesn't reach a spot costs that spot nothing. Check: lab/first/lamps.cjs */
{ const C = THREE.ShaderChunk as Record<string, string>, a = 'getPointLightInfo( pointLight, geometryPosition, directLight );', b = 'RE_Direct( directLight, geometryPosition', s = C.lights_fragment_begin, i = s.indexOf(a), j = s.indexOf(b, i); if (i > 0 && j > i && j < s.indexOf('unroll_loop_end', i)) C.lights_fragment_begin = s.slice(0, j) + 'if ( directLight.visible ) ' + s.slice(j); }
const MOST = 6;
export class Steady {
  private lamps: THREE.Light[] = []; private dark: THREE.PointLight[] = []; private want = 0; private t = 0;
  constructor(private scene: THREE.Scene) {}
  private find() { this.lamps = []; this.scene.traverse((o) => { if ((o as THREE.PointLight).isPointLight && !this.dark.includes(o as THREE.PointLight)) this.lamps.push(o as THREE.PointLight); }); }
  private lit() { let n = 0; for (const l of this.lamps) { let o: THREE.Object3D | null = l; while (o && o.visible) { if (o === this.scene) { n++; break; } o = o.parent; } } return n; }
  /** a mission begins */ fresh() { this.find(); this.want = Math.min(MOST, this.lamps.length); this.step(0); }
  /** while everything hidden is shown once to the chip: no more lamps than will really be lit together; the answer puts them back */ only() { this.find(); this.want = Math.min(MOST, this.lamps.length); const off: THREE.Light[] = []; for (let i = this.lamps.length - 1; i >= 0 && this.lit() > this.want; i--) { const l = this.lamps[i]; if (l.visible) { l.visible = false; off.push(l); } } this.step(0); return () => off.forEach((l) => (l.visible = true)); }
  /** before every picture */ step(dt: number) { if ((this.t += dt) > 1.5) { this.t = 0; this.find(); } const n = this.lit(); this.want = Math.max(this.want, n); while (this.dark.length < this.want - n) { const d = new THREE.PointLight(0, 0, 0.01); d.position.set(0, -900, 0); this.dark.push(d); this.scene.add(d); } this.dark.forEach((d, i) => (d.visible = i < this.want - n)); }
}
