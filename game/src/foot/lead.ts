import * as THREE from 'three';
/* The way as one line of cool light along the ground, from his feet to the place. The arrows lay flat among pale stones and behind the
   sandbags, and a child did not see them. The line keeps its width on the screen, has a dark edge so that it stands off any floor, light
   runs along it towards the place, and where something stands before it a faint trace of it still shows. */
const N = 72, LONG = 26, FROM = 0.75;
const VERT = `attribute float s,e;uniform float reach;varying float vS,vE;varying vec3 vP;void main(){vS=s;vE=e;vec4 w=modelMatrix*vec4(position,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
const FRAG = `precision highp float;uniform float t,k,all,seen,bright,call;uniform vec3 you,eye;varying float vS,vE;varying vec3 vP;void main(){
  float a=abs(vE),core=1.-smoothstep(.34,.46,a),edge=1.-smoothstep(.55,1.,a);
  float f=fract((vS+abs(vE)*.8)/1.5-t*.7),run=smoothstep(.36,.44,f)*(1.-smoothstep(.9,.98,f));
  float ends=smoothstep(${FROM.toFixed(2)},${(FROM + 0.7).toFixed(2)},vS)*(1.-smoothstep(all-1.,all-.3,vS))*(1.-smoothstep(${(LONG - 9).toFixed(1)},${LONG.toFixed(1)},vS));
  /* never over the man himself */ vec2 d=vP.xz-eye.xz,u=you.xz-eye.xz;float q=clamp(dot(u,d)/max(dot(d,d),1e-4),0.,1.),man=q<.999?smoothstep(.34,.5,length(u-d*q)):1.;
  float o=ends*k*mix(edge*.42,.34+.62*run,core);/* he whistled: a wave of light runs ahead of him to the place */ float wave=call<0.?0.:exp(-pow((vS-call*16.)/1.6,2.));if(seen<.5)o*=(.42+.4*wave)*core*man;o=min(1.,o+wave*.5*core*ends*k);
  gl_FragColor=vec4(mix(vec3(.02,.03,.045),mix(vec3(.42,.52,.6),vec3(.95,.99,1.),max(run,wave)),core)*bright,o);}`;
export class Lead {
  root = new THREE.Group(); private g = new THREE.BufferGeometry(); private p = new Float32Array((N + 1) * 6); private s = new Float32Array((N + 1) * 2);
  private u = { t: { value: 0 }, k: { value: 0 }, all: { value: 0 }, bright: { value: 1 }, call: { value: -1 }, you: { value: new THREE.Vector3() }, eye: { value: new THREE.Vector3() } };
  constructor() {
    const e = new Float32Array((N + 1) * 2), ix: number[] = []; for (let i = 0; i <= N; i++) { e[i * 2] = -1; e[i * 2 + 1] = 1; if (i < N) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
    this.g.setAttribute('position', new THREE.BufferAttribute(this.p, 3)); this.g.setAttribute('s', new THREE.BufferAttribute(this.s, 1)); this.g.setAttribute('e', new THREE.BufferAttribute(e, 1)); this.g.setIndex(ix);
    for (const seen of [1, 0]) { const m = new THREE.Mesh(this.g, new THREE.ShaderMaterial({ uniforms: { ...this.u, seen: { value: seen } }, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, depthFunc: seen ? THREE.LessEqualDepth : THREE.GreaterDepth, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 })); m.frustumCulled = false; m.renderOrder = 3; this.root.add(m); }
  }
  update(t: number, k: number, way: { x: number; z: number }[], all: number, you: { x: number; y: number; z: number }, eye: { x: number; y: number; z: number }, floor: (x: number, z: number) => number, bright = 1, call = -1) {
    this.u.bright.value = bright; this.u.call.value = call;
    this.root.visible = k > 0.02; this.u.t.value = t; this.u.k.value = k; this.u.all.value = all; this.u.you.value.set(you.x, you.y, you.z); this.u.eye.value.set(eye.x, eye.y, eye.z);
    /* corners cut round */ let w = way; for (let n = 0; n < 3; n++) { const o = [w[0]]; for (let i = 1; i < w.length; i++) { const a = w[i - 1], b = w[i], L = Math.hypot(b.x - a.x, b.z - a.z), q = Math.min(0.25, 0.8 / Math.max(L, 0.01)); if (i > 1) o.push({ x: a.x + (b.x - a.x) * q, z: a.z + (b.z - a.z) * q }); if (i < w.length - 1) o.push({ x: b.x + (a.x - b.x) * q, z: b.z + (a.z - b.z) * q }); } o.push(w[w.length - 1]); w = o; }
    const len = [0]; for (let i = 1; i < w.length; i++) len.push(len[i - 1] + Math.hypot(w[i].x - w[i - 1].x, w[i].z - w[i - 1].z));
    const end = Math.min(LONG, len[len.length - 1]), at = (s: number) => { let j = 1; while (j < w.length - 1 && len[j] < s) j++; const q = Math.min(1, Math.max(0, (s - len[j - 1]) / Math.max(len[j] - len[j - 1], 1e-3))); return { x: w[j - 1].x + (w[j].x - w[j - 1].x) * q, z: w[j - 1].z + (w[j].z - w[j - 1].z) * q }; };
    for (let i = 0; i <= N; i++) { const s = FROM + (end - FROM) * i / N, c = at(s), a = at(Math.max(0, s - 0.2)), b = at(Math.min(end, s + 0.2)), L = Math.hypot(b.x - a.x, b.z - a.z) || 1, r = Math.min(0.62, 0.05 * Math.hypot(c.x - eye.x, c.z - eye.z) + 0.02), nx = (b.z - a.z) / L * r, nz = -(b.x - a.x) / L * r; for (const [o, e] of [[0, -1], [1, 1]]) { const j = (i * 2 + o) * 3, x = c.x + nx * e, z = c.z + nz * e; this.p[j] = x; this.p[j + 1] = floor(x, z) + 0.045; this.p[j + 2] = z; this.s[i * 2 + o] = s; } }
    this.g.getAttribute('position').needsUpdate = true; this.g.getAttribute('s').needsUpdate = true;
  }
}
