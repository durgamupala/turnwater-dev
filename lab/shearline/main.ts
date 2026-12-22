import * as THREE from 'three';
import { Sim, DT, LIMIT, LATCH, MAXP, type Slide } from './sim.ts';
import { World, HAZE, SUN } from './world.ts';
import * as M from './models.ts';
import { Sound } from './sound.ts';
import { makeBot, type Bot } from './bot.ts';

const Q = new URLSearchParams(location.search), hold = Q.has('hold'), $ = (s: string) => document.querySelector(s) as HTMLElement;
const cv = $('#c') as HTMLCanvasElement;
const R = new THREE.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: hold, powerPreference: 'high-performance' });
let dpr = Math.min(2, devicePixelRatio || 1) * +(Q.get('q') ?? 1); R.setPixelRatio(dpr);
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 0.86; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.info.autoReset = false;
const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0xffffff, 0.00105); const fog = scene.fog as THREE.FogExp2;
const cam = new THREE.PerspectiveCamera(66, 1, 1, 20000);
const sun = new THREE.DirectionalLight(0xffb673, 7.0), hemi = new THREE.HemisphereLight(0x86abec, 0x6a80b6, 1.55); scene.add(sun, sun.target, hemi);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); { const c = sun.shadow.camera; c.left = -78; c.right = 78; c.top = 92; c.bottom = -62; c.near = 10; c.far = 520; } sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.25; sun.shadow.radius = 2;
const loader = new THREE.TextureLoader(), world = new World(loader); scene.add(world.group);
const snd = new Sound(); let sim = new Sim(+(Q.get('seed') ?? 1) || 1), seed = sim.seed;

const dummy = new THREE.Object3D(), tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3(), cA = new THREE.Color();
const clamp = (v: number, a: number, b: number) => v < a ? a : v > b ? b : v, lerp = (a: number, b: number, t: number) => a + (b - a) * t;

// ---------- rocks
const rockTex = loader.load('../shearline/rock_d.webp'), rockN = loader.load('../shearline/rock_n.webp'); for (const t of [rockTex, rockN]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; } rockTex.colorSpace = THREE.SRGBColorSpace;
const rockMat = new THREE.MeshStandardMaterial({ roughness: 0.92 });
rockMat.onBeforeCompile = sh => {
  sh.uniforms.uT = { value: rockTex }; sh.uniforms.uN = { value: rockN }; sh.uniforms.uNz = { value: world.nse };
  sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp; varying vec3 vBn; varying float vLow; attribute float aGlow; varying float vGlow;').replace('#include <project_vertex>', '#include <project_vertex>\nvWp=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz; vBn=normalize(mat3(modelMatrix*instanceMatrix)*objectNormal); vLow=position.y; vGlow=aGlow;');
  sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uT,uN,uNz; varying vec3 vWp; varying vec3 vBn; varying float vLow; varying float vGlow; float gSn;')
    .replace('#include <normal_fragment_maps>', `vec3 bn=normalize(vBn); vec2 ua=vec2(vWp.x*.8+vWp.z*.8,vWp.y)*.13; vec2 ub=vWp.xz*.13; float w=smoothstep(.5,.8,abs(bn.y)); vec2 nn=mix(texture2D(uN,ua).rg,texture2D(uN,ub).rg,w)*2.-1.; vec3 T=normalize(cross(vec3(0.,1.,0.),bn)+vec3(1e-4,0.,0.)); vec3 wn=normalize(bn+(T*nn.x+cross(bn,T)*nn.y)*1.1);
 float nz=texture2D(uNz,vWp.xz*.11+vWp.y*.07).b; gSn=smoothstep(.50,.66,wn.y*.55+bn.y*.45+(nz-.5)*.5); gSn=max(gSn,smoothstep(-.02,-.35,vLow+(nz-.5)*.5)); wn=normalize(mix(wn,bn+vec3(0.,.35,0.),gSn*.8)); normal=normalize((viewMatrix*vec4(wn,0.)).xyz);
 vec3 tx=mix(texture2D(uT,ua).rgb,texture2D(uT,ub).rgb,w); tx=vec3(dot(tx,vec3(.33)))*mix(vec3(1.),tx*2.,.25); diffuseColor.rgb=mix(tx*vec3(.56,.60,.72)*1.15,vec3(.84,.89,.97),gSn);`)
    .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=vec3(1.7,.62,.14)*vGlow*(.015+.9*pow(1.-max(dot(normalize(vBn),normalize(cameraPosition-vWp)),0.),3.));');
};
const rockMs = [0, 1, 2, 3].map(k => { const g = M.rockGeo(k + 1); const m = new THREE.InstancedMesh(g, rockMat, 24); g.setAttribute('aGlow', new THREE.InstancedBufferAttribute(new Float32Array(24), 1)); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m; });

// ---------- trees: baked sprites that turn to the camera and fall when hit
const TREES = 420, treeG = new THREE.InstancedBufferGeometry(); { const p = new THREE.PlaneGeometry(1, 1); treeG.index = p.index; treeG.setAttribute('position', p.attributes.position); treeG.setAttribute('uv', p.attributes.uv); }
const tP = new THREE.InstancedBufferAttribute(new Float32Array(TREES * 4), 4), tQ = new THREE.InstancedBufferAttribute(new Float32Array(TREES * 3), 3); treeG.setAttribute('aP', tP); treeG.setAttribute('aQ', tQ);
const spr = loader.load('../shearline/spruce.webp'); spr.colorSpace = THREE.SRGBColorSpace; spr.anisotropy = 4;
const treeV = (sh: boolean) => `attribute vec4 aP; attribute vec3 aQ; varying vec2 vU; varying vec3 vR; uniform vec3 uRight; void main(){ float h=aP.w, w=h*.3252; float lx=position.x*w, ly=(position.y+.5)*h; float a=aQ.y; vec3 right=${sh ? `vec3(${Math.cos(0.64).toFixed(4)},0.,${Math.sin(0.64).toFixed(4)})` : 'uRight'}; vec3 up=normalize(vec3(sin(a)*aQ.z,cos(a),-sin(a))); vec3 r2=normalize(right-up*dot(right,up)); vec3 P=aP.xyz+r2*lx+up*(ly-h*.045);
 vU=vec2((uv.x+floor(aQ.x+.5))/3.0,uv.y); vR=P-cameraPosition; gl_Position=projectionMatrix*viewMatrix*vec4(P,1.0); }`;
const treeM = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uT: { value: spr }, uRight: { value: new THREE.Vector3(1, 0, 0) }, uD: { value: 0.001 }, uTint: { value: new THREE.Color(1, 1, 1) } }, vertexShader: treeV(false),
  fragmentShader: `uniform sampler2D uT; uniform float uD; uniform vec3 uTint; varying vec2 vU; varying vec3 vR; ${HAZE}
 void main(){ vec4 t=texture2D(uT,vU); if(t.a<.45) discard; vec3 c=t.rgb/max(t.a,.6)*uTint*vec3(.62,.70,.74); vec4 h=hazeAt(cameraPosition,vR,uD); c=mix(c,h.rgb,h.a); gl_FragColor=vec4(c,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }` });
const treeMesh = new THREE.Mesh(treeG, treeM); treeMesh.frustumCulled = false; treeMesh.castShadow = true;
treeMesh.customDepthMaterial = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uT: { value: spr }, uRight: { value: new THREE.Vector3(1, 0, 0) } }, vertexShader: treeV(true), fragmentShader: `uniform sampler2D uT; varying vec2 vU; varying vec3 vR;
 #include <packing>
 void main(){ if(texture2D(uT,vU).a<.4) discard; gl_FragColor=packDepthToRGBA(gl_FragCoord.z+vR.x*0.0); }` }); scene.add(treeMesh);

// ---------- army
const vcol = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, flatShading: true });
const manMat = new THREE.MeshLambertMaterial({ vertexColors: true });
const legs = (sh: any) => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float part; attribute float aPh;').replace('#include <begin_vertex>', `vec3 transformed=position; { float sw=(part>.5&&part<2.5)?(part<1.5?1.:-1.)*sin(aPh)*.62*step(-.5,aPh):0.; float yy=transformed.y-.86; if(part>.5&&part<2.5){ transformed.z+=-yy*sw*.9; transformed.y+=abs(sw)*.12*(-yy);} else transformed.y+=abs(sin(aPh))*.05*step(-.5,aPh); }`); };
manMat.onBeforeCompile = legs; const MEN = 520, manG = M.soldier(), manPh = new THREE.InstancedBufferAttribute(new Float32Array(MEN), 1); manG.setAttribute('aPh', manPh);
const men = new THREE.InstancedMesh(manG, manMat, MEN); men.castShadow = true; men.frustumCulled = false; scene.add(men);
{ const d = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }); d.onBeforeCompile = legs; men.customDepthMaterial = d; }
const crawl = new THREE.InstancedMesh(M.crawler(), vcol, 16); crawl.castShadow = crawl.receiveShadow = true; crawl.frustumCulled = false; scene.add(crawl);
const fort = new THREE.Group(), fMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, flatShading: true });
fMat.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float part; varying float vPt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvPt=part;'); sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vPt;').replace('#include <emissivemap_fragment>', 'if(vPt>2.5) totalEmissiveRadiance+=vec3(5.,1.9,.4);'); };
const hull = new THREE.Mesh(M.fortHull(), fMat), upG = M.fortLeg(true), loG = M.fortLeg(false), ups: THREE.Mesh[] = [], los: THREE.Mesh[] = []; fort.add(hull); for (let i = 0; i < 4; i++) { ups.push(new THREE.Mesh(upG, vcol)); los.push(new THREE.Mesh(loG, vcol)); fort.add(ups[i], los[i]); } fort.traverse(o => { o.castShadow = true; o.receiveShadow = true; }); scene.add(fort);

// ---------- slab plates
const plMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, flatShading: true });
plMat.onBeforeCompile = sh => { sh.uniforms.uNz = { value: world.nse }; sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;').replace('#include <project_vertex>', '#include <project_vertex>\nvWp=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz;');
  sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp; uniform sampler2D uNz;').replace('#include <normal_fragment_maps>', `vec3 a1=texture2D(uNz,vWp.xz*.17).rgb,a2=texture2D(uNz,vWp.xz*.33+vWp.y*.21+.4).rgb,a3=texture2D(uNz,vWp.xz*.7).rgb; normal=normalize(normal+vec3(a1.rg*2.-1.,0.)*.55+vec3(a2.rg*2.-1.,0.)*.5+vec3(a3.rg*2.-1.,0.)*.3); diffuseColor.rgb*=.72+a1.b*.32+a2.b*.24;`); };
const CH = 1500, chunks = new THREE.InstancedMesh(M.chunkGeo(3), plMat, CH); chunks.castShadow = true; chunks.receiveShadow = true; chunks.frustumCulled = false; scene.add(chunks);
const PV = 6, plates = Array.from({ length: PV }, (_, k) => { const m = new THREE.InstancedMesh(M.plateGeo(k + 1), plMat, MAXP / PV); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m; });

// ---------- rider and scarf
const riderG = new THREE.Group(), riderM = new THREE.Mesh(M.rider(), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.7, flatShading: true })); riderM.castShadow = true; riderM.scale.setScalar(1.22); riderG.add(riderM); scene.add(riderG);
const SC = 12, scarfP = Array.from({ length: SC }, () => new THREE.Vector3()), scarfG = new THREE.BufferGeometry(); scarfG.setAttribute('position', new THREE.BufferAttribute(new Float32Array(SC * 6), 3)); { const ix: number[] = []; for (let i = 0; i < SC - 1; i++) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); scarfG.setIndex(ix); scarfG.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(SC * 6).map((_, i) => i % 3 === 1 ? 1 : 0), 3)); }
const scarf = new THREE.Mesh(scarfG, new THREE.MeshStandardMaterial({ color: 0xd3121a, emissive: 0x5a0306, side: THREE.DoubleSide, roughness: 0.8 })); scarf.frustumCulled = false; scarf.castShadow = true; scene.add(scarf);

// ---------- ribbons (cracks, tracks, tracers) and glow points
class Ribbon {
  n = 0; pos: Float32Array; colr: Float32Array; g = new THREE.BufferGeometry(); m: THREE.Mesh;
  max: number; constructor(max: number, add: boolean) { this.max = max;
    this.pos = new Float32Array(max * 12); this.colr = new Float32Array(max * 16); const ix = new Uint16Array(max * 6); for (let i = 0; i < max; i++) ix.set([i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 1, i * 4 + 3, i * 4 + 2], i * 6);
    this.g.setIndex(new THREE.BufferAttribute(ix, 1)); this.g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); this.g.setAttribute('aC', new THREE.BufferAttribute(this.colr, 4));
    this.m = new THREE.Mesh(this.g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending, polygonOffset: !add, polygonOffsetFactor: -4, polygonOffsetUnits: -8,
      vertexShader: 'attribute vec4 aC; varying vec4 vC; void main(){ vC=aC; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec4 vC; void main(){ gl_FragColor=vC;\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); this.m.frustumCulled = false; this.m.renderOrder = add ? 6 : 2; scene.add(this.m);
  }
  quad(ax: number, ay: number, az: number, bx: number, by: number, bz: number, ux: number, uy: number, uz: number, wa: number, wb: number, r: number, g: number, b: number, a: number, a2 = a) { if (this.n >= this.max) return; const o = this.n * 12, c = this.n * 16; this.pos.set([ax - ux * wa, ay - uy * wa, az - uz * wa, ax + ux * wa, ay + uy * wa, az + uz * wa, bx - ux * wb, by - uy * wb, bz - uz * wb, bx + ux * wb, by + uy * wb, bz + uz * wb], o); this.colr.set([r, g, b, a, r, g, b, a, r, g, b, a2, r, g, b, a2], c); this.n++; }
  joint(ax: number, ay: number, az: number, ux: number, uz: number, wa: number, bx: number, by: number, bz: number, vx: number, vz: number, wb: number, r: number, g: number, b: number, a: number) { if (this.n >= this.max) return; const o = this.n * 12, c = this.n * 16; this.pos.set([ax - ux * wa, ay, az - uz * wa, ax + ux * wa, ay, az + uz * wa, bx - vx * wb, by, bz - vz * wb, bx + vx * wb, by, bz + vz * wb], o); for (let k = 0; k < 4; k++) this.colr.set([r, g, b, a], c + k * 4); this.n++; }
  ground(ax: number, as: number, bx: number, bs: number, wa: number, wb: number, r: number, g: number, b: number, a: number, a2 = a, up = 0.14) { const dx = bx - ax, dz = -(bs - as), l = Math.hypot(dx, dz) || 1; this.quad(ax, sim.top(ax, as) + up, -as, bx, sim.top(bx, bs) + up, -bs, -dz / l, 0, dx / l, wa, wb, r, g, b, a, a2); }
  end() { this.g.setDrawRange(0, this.n * 6); const p = this.g.attributes.position as THREE.BufferAttribute, c = this.g.attributes.aC as THREE.BufferAttribute; p.clearUpdateRanges(); p.addUpdateRange(0, this.n * 12); c.clearUpdateRanges(); c.addUpdateRange(0, this.n * 16); p.needsUpdate = c.needsUpdate = true; this.n = 0; }
}
const marks = new Ribbon(3000, false), fire = new Ribbon(300, false); fire.m.renderOrder = 6;
const GL = 900, glowG = new THREE.BufferGeometry(), gP = new Float32Array(GL * 3), gC = new Float32Array(GL * 4); glowG.setAttribute('position', new THREE.BufferAttribute(gP, 3)); glowG.setAttribute('aC', new THREE.BufferAttribute(gC, 4)); let gn = 0;
const glowM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uH: { value: 800 } }, vertexShader: 'attribute vec4 aC; varying vec3 vC; uniform float uH; void main(){ vec4 m=viewMatrix*vec4(position,1.); gl_Position=projectionMatrix*m; float s=aC.w*uH/-m.z; gl_PointSize=clamp(s,2.,uH*.4); vC=aC.rgb*min(1.,s*.5)*exp(m.z*.0018); }', fragmentShader: 'varying vec3 vC; void main(){ float d=length(gl_PointCoord-.5)*2.; float g=max(0.,1.-d); gl_FragColor=vec4(vC*(g*g*.55+smoothstep(.32,.0,d)*1.2),1.); }' });
const glows = new THREE.Points(glowG, glowM); glows.frustumCulled = false; glows.renderOrder = 7; scene.add(glows);
const glow = (x: number, y: number, z: number, r: number, g: number, b: number, s: number) => { if (gn >= GL) return; gP[gn * 3] = x; gP[gn * 3 + 1] = y; gP[gn * 3 + 2] = z; gC[gn * 4] = r; gC[gn * 4 + 1] = g; gC[gn * 4 + 2] = b; gC[gn * 4 + 3] = s; gn++; };

// ---------- powder: few, small, low and lit
const PN = 340; type Pt = { x: number; y: number; z: number; vx: number; vy: number; vz: number; t: number; T: number; s0: number; s1: number; a: number; k: number; r: number; g: number };
const pts: Pt[] = []; let pw = 0; const pG = new THREE.InstancedBufferGeometry(); { const p = new THREE.PlaneGeometry(2, 2); pG.index = p.index; pG.setAttribute('position', p.attributes.position); }
const pA = new THREE.InstancedBufferAttribute(new Float32Array(PN * 4), 4), pB = new THREE.InstancedBufferAttribute(new Float32Array(PN * 4), 4); pG.setAttribute('aA', pA); pG.setAttribute('aB', pB);
const pM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uN: { value: world.nse }, uD: { value: 0.001 }, uS: { value: new THREE.Vector3() } },
  vertexShader: 'attribute vec4 aA,aB; varying vec2 vU; varying vec4 vB; varying vec3 vR; void main(){ vec4 m=viewMatrix*vec4(aA.xyz,1.); float c=cos(aB.y),s=sin(aB.y); vU=position.xy; vec2 q=position.xy; m.xy+=q*aA.w*vec2(1.18,.86); vR=aA.xyz-cameraPosition; vB=aB; gl_Position=projectionMatrix*m; }',
  fragmentShader: `varying vec2 vU; varying vec4 vB; varying vec3 vR; uniform sampler2D uN; uniform float uD; uniform vec3 uS; ${HAZE}
 void main(){ float r=length(vU); if(r>1.) discard; float c=cos(vB.y),s=sin(vB.y); vec2 q=mat2(c,-s,s,c)*vU; vec4 n=texture2D(uN,q*.16+vB.y*.37); vec4 n2=texture2D(uN,q*.42+vB.y*.11); float d=n.b*.62+n2.b*.38; float body=1.-r*r; float a=smoothstep(.30,.72,d*.75+body*.52-.16)*smoothstep(1.,.72,r); a*=vB.x; if(a<.012) discard;
 vec2 ng=(mat2(c,s,-s,c)*((n.rg*2.-1.)*.8+(n2.rg*2.-1.)*.7)); vec3 N=normalize(vec3(vU*.95-ng*.9,.75)); float l=clamp(dot(N,uS)*.62+.50,0.,1.); float rim=pow(r,2.)*max(0.,dot(normalize(vU+1e-4),normalize(uS.xy)));
 vec3 lo=mix(vec3(.50,.58,.80),vec3(.05,.045,.05),vB.z), hi=mix(vec3(1.75,1.30,.88),vec3(.42,.24,.15),vB.z); vec3 col=mix(lo,hi,smoothstep(.12,.95,l))+vec3(.5,.28,.12)*rim*(1.-vB.z*.6); col+=vec3(4.,1.3,.25)*vB.w*body*body*d;
 vec4 h=hazeAt(cameraPosition,vR,uD); col=mix(col,h.rgb,h.a); gl_FragColor=vec4(col,a);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }` });
const pMesh = new THREE.Mesh(pG, pM); pMesh.frustumCulled = false; pMesh.renderOrder = 5; scene.add(pMesh);
const puff = (x: number, y: number, z: number, vx: number, vy: number, vz: number, T: number, s0: number, s1: number, a: number, k = 0, g = 0) => { const p: Pt = { x, y, z, vx, vy, vz, t: 0, T, s0, s1, a, k, r: Math.random() * 6.28, g }; if (pts.length < PN) pts.push(p); else { pts[pw = (pw + 1) % PN] = p; } };

// ---------- shell warnings on the snow
const ringG = new THREE.PlaneGeometry(2, 2); ringG.rotateX(-Math.PI / 2); const ringM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: true, polygonOffset: true, polygonOffsetFactor: -8, polygonOffsetUnits: -30, vertexShader: 'varying vec2 vU; varying float vT; void main(){ vU=position.xz; vT=instanceColor.x; gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 vU; varying float vT; void main(){ float r=length(vU); if(r>1.) discard; float e=smoothstep(.90,.95,r)*smoothstep(1.,.97,r); float q=1.-vT; float c=smoothstep(q+.02,q-.10,r)*0.+smoothstep(.035,.0,abs(r-q))*.8; gl_FragColor=vec4(mix(vec3(.05,.07,.16),vec3(1.,.20,.05),clamp(e+c,0.,1.)),clamp((1.-r*.6)*.38*vT+e*.85+c,0.,.95)); }' });
const rings = new THREE.InstancedMesh(ringG, ringM, 10); rings.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(30), 3); rings.frustumCulled = false; rings.renderOrder = 3; scene.add(rings);

// ---------- state that only the picture needs
let cy = 0, lift = 0, shake = 0, slow = 1, slowT = 0, ry = 0, lean = 0, pose = 0, started = false, focus: Slide | null = null, wasCut = false, msgT = 0, hurtV = 0, shownK = 0, dieT = 0, fortFall = 0;
const cp = new THREE.Vector3(), look = new THREE.Vector3(), trail: number[] = [], tracers: { a: THREE.Vector3; b: THREE.Vector3; t: number; T: number }[] = []; let aimX = 0, fov = 66, snapCam = true, wall = 0, manStart = new Float32Array(0);
const crackSeed = (i: number) => { const v = Math.sin(i * 127.1 + 3.3) * 43758.5; return v - Math.floor(v); };
const gy = (x: number, s: number) => sim.top(x, s);

function loadLevel(sd: number) {
  sim = new Sim(sd); seed = sd; (window as any).__lab && ((window as any).__lab.sim = sim); world.load(sim);
  const cnt = [0, 0, 0, 0]; sim.rocks.forEach(q => { const m = rockMs[q.kind], i = cnt[q.kind]++; if (i >= 24) return; dummy.position.set(q.x, sim.ground(q.x, q.s) + 0.6, -q.s); dummy.rotation.set(0, q.rot, 0); dummy.scale.set(q.r * 1.25, q.r * 1.12, q.r * 1.25); dummy.updateMatrix(); m.setMatrixAt(i, dummy.matrix); (q as any).m = m; (q as any).i = i; }); rockMs.forEach((m, k) => { m.count = Math.min(24, cnt[k]); m.instanceMatrix.needsUpdate = true; });
  // scenery forest on the shoulders plus the trees that can fall
  let n = 0; const put = (x: number, s: number, h: number) => { if (n >= TREES) return; tP.setXYZW(n, x, sim.top(x, s) - 0.1, -s, h * 1.25); tQ.setXYZ(n, Math.floor(crackSeed(n + sd) * 3), 0, 0); n++; };
  sim.trees.forEach(q => put(q.x, q.s, q.h)); let j = 0; while (n < TREES && j++ < 3000) { const a = crackSeed(j * 3 + sd), b = crackSeed(j * 3 + 1 + sd), s = -10 + a * 1090, sd2 = b < 0.5 ? -1 : 1, x = sd2 * (82 + Math.abs(b - 0.5) * 62); if (crackSeed(Math.floor(s / 38) + sd2 * 7 + sd) < 0.36) continue; put(x, s, 6 + crackSeed(j) * 9); }
  treeG.instanceCount = n; tP.needsUpdate = tQ.needsUpdate = true;
  cy = 0; lift = 0; shake = 0; slowT = 0; focus = null; trail.length = 0; tracers.length = 0; pts.length = 0; snapCam = true; dieT = 0; shownK = 0; fortFall = 0; hurtV = 0; ry = gy(sim.px, sim.ps); scarfP.forEach((p, i) => p.set(sim.px, ry + 2, -sim.ps + i * 0.3)); manStart = new Float32Array(sim.men.length);
  $('#e').style.opacity = '0'; $('#f').style.opacity = '0'; $('#k').style.opacity = $('#p').style.opacity = '1';
}

function say(big: string, small: string, T = 1.4) { $('#m').innerHTML = `${big}<small>${small}</small>`; msgT = T; }
const vib = (p: number | number[]) => { try { navigator.vibrate?.(p); } catch { /* not supported */ } };

function events() {
  for (const e of sim.ev) {
    const y = gy(e.x, e.s), z = -e.s, near = Math.max(0, 1 - Math.hypot(e.x - sim.px, e.s - sim.ps) / 180);
    switch (e.k) {
      case 'bite': snd.bite(); vib(12); shake = Math.max(shake, 0.25); for (let i = 0; i < 7; i++) puff(sim.px, ry + 0.3, -sim.ps, (Math.random() - .5) * 7, 2 + Math.random() * 3, (Math.random() - .5) * 6, 0.7, 0.3, 1.5, 0.55); break;
      case 'release': { const sl = sim.slides[sim.slides.length - 1]; focus = sl; { let n = 0, q = 0; for (const m of sim.men) if (m.st < 2 && m.s > sl.s && m.s < sl.s + sl.reach * 1.1 && Math.abs(m.x - sl.x) < sl.span * 0.5 + 18) { n++; q += m.x; } aimX = n > 5 ? q / n : sl.x; } snd.crack(Math.min(1, e.a! / 90)); vib([18, 60, 90]); shake = Math.max(shake, 0.5 + e.a! / 120); slowT = 0; slow = e.a! > 30 ? 0.3 : 0.8; say(`${Math.round(e.a!)} m`, sl.mult > 1 ? `Slides joined, ${sl.mult.toFixed(1)}x weight` : ''); break; }
      case 'shot': { snd.shot(); const a = new THREE.Vector3(e.x, y + 1.7, z), hit = e.a!; const b = new THREE.Vector3(sim.px + (hit ? 0 : e.b! * 9), ry + (hit ? 1.4 : 1 + (e.c! + .4) * 6), -sim.ps + (hit ? 0 : 3)); tracers.push({ a, b, t: 0, T: Math.max(0.12, a.distanceTo(b) / 190) }); break; }
      case 'ouch': hurtV = Math.min(1, hurtV + (e.a ? 0.7 : 0.35)); vib(e.a ? 70 : 25); shake = Math.max(shake, e.a ? 1.2 : 0.25); break;
      case 'cannon': { const m = e.a ? 17.5 : 4.2; snd.cannon(!!e.a); for (let i = 0; i < 3; i++) puff(e.x, y + m, z + (e.a ? 17 : 5), (Math.random() - .5) * 3, 1.4, 4 + i * 2, 0.9, 0.6, e.a ? 4.5 : 2.2, 0.6, 0.35, i ? 0 : 1); break; }
      case 'boom': snd.boom(0.3 + near); shake = Math.max(shake, near * 1.1); for (let i = 0; i < 6; i++) puff(e.x + (Math.random() - .5) * 3, y + 0.6, z + (Math.random() - .5) * 3, (Math.random() - .5) * 8, 4 + Math.random() * 7, (Math.random() - .5) * 8, 1.1 + Math.random() * .5, 0.8, 3.6, 0.75, i < 3 ? 0.75 : 0.1, i < 2 ? 1 : 0); break;
      case 'crawldead': snd.boom(0.8); shake = Math.max(shake, 0.7); for (let i = 0; i < 5; i++) puff(e.x + (Math.random() - .5) * 4, y + 2, z, (Math.random() - .5) * 4, 4 + Math.random() * 4, -2, 1.6, 1, 4.2, 0.75, 0.9, i < 3 ? 1 : 0); break;
      case 'forthit': snd.boom(1.2); vib([60, 40, 120]); shake = 1.6; for (let i = 0; i < 12; i++) puff(e.x + (Math.random() - .5) * 24, y + 2 + Math.random() * 6, z + 6, (Math.random() - .5) * 10, 5 + Math.random() * 6, 4, 1.8, 2, 6, 0.6, 0.1); break;
      case 'win': snd.boom(1.6); snd.crack(1); vib([120, 60, 260]); finish(true); break;
      case 'lose': snd.boom(0.7); vib([200]); finish(false); break;
    }
  }
}
function finish(w: boolean) {
  msgT = 0; sim.shells.length = 0; $('#h').style.opacity = '0';
  $('#e').querySelector('h1')!.textContent = w ? 'The pass holds' : sim.why === 'shot' ? 'You were hit' : sim.why === 'past' ? 'They got past you' : 'The fortress got past';
  $('#e').querySelector('p')!.textContent = `${sim.kills} of ${sim.total + 5 * (sim.machines.length - 1)} buried. Widest cut ${Math.round(sim.best)} m.`; $('#e').style.opacity = '1'; $('#k').style.opacity = $('#p').style.opacity = '0'; $('#f').style.opacity = '0';
}

// ---------- picture-side per-step work: spray, powder, trail. Runs with sim steps so hand-stepped tests match.
let acc2 = 0;
function visualStep(dt: number) {
  if (sim.kills > 0 || sim.t > 16) $('#h').style.opacity = '0';
  const sp = sim.v, c = Math.cos(sim.dir), s = Math.sin(sim.dir), down = sim.touch && sim.press === 1 && !sim.over; acc2 += dt; hurtV *= Math.exp(-dt * 2.6);
  const n = trail.length; if (!n || Math.hypot(trail[n - 2] - sim.px, trail[n - 1] - sim.ps) > 1.1) { trail.push(sim.px, sim.ps); if (trail.length > 180) trail.splice(0, 2); }
  if (sim.hp > 0) for (const sd of [-1, 1]) { if (Math.random() > (down ? 0.5 : 0.12)) continue; const bx = sim.px + c * sd * (down ? 1.6 : 0.4) - s * 1.0, bz = -sim.ps + s * sd * (down ? 1.6 : 0.4) + c * 1.0; const side = -lean * 3; puff(bx, ry + 0.15, bz, s * sp * 0.45 + c * (sd * 2.2 + side) + (Math.random() - .5), 1.6 + Math.random() * (down ? 3.4 : 1.4), -c * sp * 0.45 + s * (sd * 2.2 + side), 0.55 + Math.random() * .3, 0.22, down ? 1.2 : 0.8, down ? 0.45 : 0.3); }
  // powder rides low on the shoulders and tail of the slide; the leading plates stay clear
  let budget = 4; for (let t = 0; t < 34 && budget > 0; t++) { const p = sim.plates[Math.random() * MAXP | 0]; if (p.on !== 1 || p.vs < 9) continue; const sl = sim.slides.find(q => q.id === p.slide); if (!sl) continue; const lead = sl.front - p.s; const front = lead < 7; if (Math.hypot(p.x - sim.px, p.s - sim.ps) < 9) continue;
    puff(p.x + (Math.random() - .5) * 3, gy(p.x, p.s) + 0.8, -p.s + 1, p.vx * 0.45 + (Math.random() - .5) * 5, front ? 1.6 : 2.4 + Math.random() * 2, -p.vs * (front ? 0.80 : 0.45), front ? 1.0 : 1.5, 1.2, front ? 3.2 : 4.6 + Math.random() * 1.8, front ? 0.50 : 0.46); budget--; }
  for (const m of sim.machines) if (m.st === 2 && m.kind === 1 && m.t < 14 && Math.random() < 0.035) puff(m.x, gy(m.x, m.s) + 2, -m.s, 1.5, 3.2, 0.5, 2.4, 0.7, 3.2, 0.5, 1, 0.12);
  for (const m of sim.machines) if (m.kind === 2 && m.st < 2 && m.s - sim.ps < 330 && Math.random() < 0.28) puff(m.x + (Math.random() < .5 ? -4 : 4), gy(m.x, m.s) + 28 - fortFall * 14, -m.s - 3, 2, 3.4, 1, 2.6, 0.9, 4.6, 0.4, 1);
  for (let i = pts.length - 1; i >= 0; i--) { const p = pts[i]; p.t += dt; if (p.t > p.T) { pts[i] = pts[pts.length - 1]; pts.pop(); continue; } const dr = Math.exp(-dt * 1.9); p.vx *= dr; p.vz *= dr; p.vy = p.vy * dr - (p.k > 0.5 ? -0.4 : 1.7) * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.r += dt * 0.25; }
  for (let i = tracers.length - 1; i >= 0; i--) if ((tracers[i].t += dt) > tracers[i].T + 0.05) tracers.splice(i, 1);
  // scarf: a chain dragged by the neck
  tmp.set(sim.px - s * 0.0, ry + 1.52, -sim.ps + c * 0.0); scarfP[0].copy(tmp); for (let i = 1; i < SC; i++) { const p = scarfP[i], a = scarfP[i - 1]; p.y += (Math.sin(acc2 * 17 - i * 0.9) * 1.1 + 0.35) * dt * (i / 5); p.x += Math.sin(acc2 * 13 - i * 0.8) * dt * 1.2; tmp2.copy(p).sub(a); const L = tmp2.length() || 1; p.copy(a).addScaledVector(tmp2, 0.25 / L); if (p.y < gy(p.x, -p.z) + 0.5) p.y = gy(p.x, -p.z) + 0.5; }
}

function step(dt = DT, n = 1, bot?: Bot) {
  for (let i = 0; i < n; i++) { bot?.(sim); sim.step(); events(); lean = lerp(lean, clamp((((sim.touch ? sim.steer * 1.08 : 0) - sim.dir) * 0.9), -0.6, 0.6), 0.12); pose = lerp(pose, sim.touch && sim.press ? 1 : 0, 0.18); const g = gy(sim.px, sim.ps) + Math.min(2.2, sim.bil(sim.flow, sim.px, sim.ps) * 1.1); ry = lerp(ry, g, g > ry ? 0.3 : 0.14); visualStep(dt); world.update(sim); camera(dt); }
}

function camera(dt: number) {
  const k = (r: number) => 1 - Math.exp(-dt * r); let want = 0;
  if (focus && sim.t - focus.t < 3.0 && focus.live > 5 && focus.span > 28 && focus.cs > sim.ps - 10) want = clamp(0.45 + focus.span / 110, 0.6, 1); if (sim.over > 0) want = 1;
  lift += (want - lift) * k(want > lift ? 3.4 : 1.9); const m = lift * lift * (3 - 2 * lift);
  cy += (clamp(sim.dir * 0.52, -0.62, 0.62) - cy) * k(2.6);
  let fx = sim.px + Math.sin(cy) * 36, fs = sim.ps + Math.cos(cy) * 36, fh = sim.ground(fx, fs) + 2, yaw = cy;
  let tx = fx, ts = fs; if (focus) { tx = focus.cx * 0.35 + aimX * 0.6 + sim.px * 0.05; ts = Math.min(sim.ps + 84, lerp(focus.cs, focus.front, 0.75) + 8); } const fz = sim.machines[sim.machines.length - 1]; if (sim.over > 0) { tx = fz.x; ts = fz.s - 4; }
  const a2 = Math.atan2(tx - sim.px, Math.max(24, ts - sim.ps)); yaw = lerp(cy, clamp(a2 * 0.92 + cy * 0.08, -0.85, 0.85), m);
  const back = lerp(18.5, 33, m), up = lerp(17.5, 35, m); const px = sim.px - Math.sin(yaw) * back + Math.cos(yaw) * 0, ps = sim.ps - Math.cos(yaw) * back;
  tmp.set(px, Math.max(ry + up, sim.ground(px, ps) + 9), -ps); fx = lerp(fx, tx, m); fs = lerp(fs, ts, m); fh = lerp(fh, sim.ground(tx, ts) + (sim.over > 0 ? 10 : 2), m); tmp2.set(fx, fh, -fs);
  if (sim.over > 0) { const side = sim.px > fz.x ? 1 : -1, a = 0.55 * side + sim.overT * 0.05 * side, ex = fz.x + Math.sin(a) * 62, es = fz.s - Math.cos(a) * 62; tmp.set(ex, sim.ground(ex, es) + 15, -es); tmp2.set(fz.x, sim.ground(fz.x, fz.s) + 9 - fortFall * 3, -fz.s); }
  if (snapCam) { cp.copy(tmp); look.copy(tmp2); snapCam = false; } else { const w = sim.over > 0 ? 2.2 : 7; cp.lerp(tmp, k(w)); look.lerp(tmp2, k(Math.min(5.5, w + 1))); cp.x += (tmp.x - cp.x) * 0.02; }
  fov = lerp(64, 73, m) + clamp(sim.v - 18, 0, 6) * 0.6; shake *= Math.exp(-dt * 3.2);
}

function render(_dt = 0) {
  R.info.reset(); wall = performance.now() / 1000; const T = sim.t;
  // ----- camera
  const sh = shake * shake * 0.5; cam.position.copy(cp); cam.position.x += Math.sin(T * 61) * sh; cam.position.y += Math.sin(T * 73 + 1) * sh; cam.fov = fov; cam.lookAt(look.x + Math.sin(T * 47) * sh * 1.5, look.y + Math.sin(T * 59) * sh * 1.5, look.z); cam.rotateZ(-lean * 0.05); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); world.sky.position.copy(cam.position);
  // the sun sinks as you go down
  const pr = clamp(sim.ps / 900, 0, 1); sun.color.setRGB(1, lerp(0.50, 0.33, pr), lerp(0.20, 0.10, pr)); sun.intensity = lerp(6.6, 5.6, pr); hemi.intensity = lerp(1.6, 1.25, pr); fog.density = lerp(0.0011, 0.00125, pr); (fog.color as THREE.Color).setRGB(1, lerp(1, 0.86, pr), lerp(1, 0.92, pr)); treeM.uniforms.uD.value = pM.uniforms.uD.value = fog.density; treeM.uniforms.uTint.value.setRGB(1, lerp(1, 0.86, pr), lerp(1, 0.86, pr)).multiplyScalar(lerp(1, 0.82, pr));
  // shadow box follows, snapped to texels
  const cx = lerp(sim.px, look.x, 0.55), cz = lerp(-sim.ps, look.z, 0.75); tmp.set(cx, sim.ground(cx, -cz), cz); sun.target.position.copy(tmp); sun.position.copy(tmp).addScaledVector(SUN, 230);
  // ----- rider
  const slopeF = (gy(sim.px + Math.sin(sim.dir) * 1.5, sim.ps + Math.cos(sim.dir) * 1.5) - gy(sim.px - Math.sin(sim.dir) * 1.5, sim.ps - Math.cos(sim.dir) * 1.5)) / 3, dead = sim.hp <= 0;
  if (dead) dieT = sim.overT; riderG.position.set(sim.px, ry + 0.02, -sim.ps); riderG.rotation.set(0, 0, 0); riderG.rotateY(-sim.dir - lean * 0.35); riderG.rotateX(clamp(Math.atan(slopeF), -0.7, 0.4)); riderG.rotateZ(-lean * 1.0 + (dead ? Math.min(1.4, dieT * 4) : 0)); riderM.morphTargetInfluences![0] = pose;
  { const a = scarfG.attributes.position as THREE.BufferAttribute; for (let i = 0; i < SC; i++) { const p = scarfP[i], w = 0.17 - i * 0.004, tw = Math.sin(acc2 * 9 - i * 0.7) * 0.5; a.setXYZ(i * 2, p.x - w * Math.cos(tw), p.y + w * Math.sin(tw), p.z); a.setXYZ(i * 2 + 1, p.x + w * Math.cos(tw), p.y - w * Math.sin(tw), p.z); } a.needsUpdate = true; }
  // ----- army
  gn = 0; let c = 0; for (let i = 0; i < sim.men.length; i++) { const m = sim.men[i]; if (m.st >= 3) continue; const rel = m.s - sim.ps; if (rel > 290 || rel < -25 || c >= MEN) continue; const y = gy(m.x, m.s), k = 1.42;
    if (m.st === 2) { dummy.position.set(m.x, y + m.h + 0.6, -m.s); dummy.rotation.set(m.t * 9 + m.ph, m.ph * 3, m.t * 7); dummy.scale.setScalar(k * (m.t > 1.1 ? Math.max(0.01, (1.5 - m.t) * 2.5) : 1)); manPh.array[c] = 1.2; if (m.t < 0.25) glow(m.x, y + m.h + 2, -m.s, 1.6, 1.0, 0.45, 0.8); }
    else { const run = m.st === 1; dummy.position.set(m.x, y - 0.06, -m.s); dummy.rotation.set(run ? 0.25 : 0.12, run ? Math.atan2(m.vx, -1.8) : 0.1 * Math.sin(m.ph * 9), 0); dummy.scale.setScalar(k); manPh.array[c] = (m.ph + T * (run ? 13 : 6.5)) % 6.283; if (i % 2 === 0) { const f = 0.75 + 0.25 * Math.sin(m.ph * 7 + T * 3); glow(m.x, y + 2.75, -m.s + 0.4, 2.1 * f, 1.35 * f, 0.62 * f, 0.62); } }
    dummy.updateMatrix(); men.setMatrixAt(c++, dummy.matrix); }
  men.count = c; men.instanceMatrix.needsUpdate = true; manPh.needsUpdate = true;
  let cc = 0; fort.visible = false; for (const m of sim.machines) { if (m.s - sim.ps > 340 || (m.s - sim.ps < -40 && m.kind === 1)) continue; const y = sim.ground(m.x, m.s) + (m.st === 2 ? 0.4 : sim.bil(sim.D, m.x, m.s) * 0.7);
    if (m.kind === 1) { const gx = (gy(m.x, m.s + 2.5) - gy(m.x, m.s - 2.5)) / 5; dummy.position.set(m.x, y, -m.s); dummy.rotation.set(-Math.atan(gx) + (m.st === 2 ? 0.35 : 0), 0.05 * Math.sin(m.ph), m.st === 2 ? Math.min(1.9, m.t * 3) : 0.02 * Math.sin(m.ph * 3)); dummy.scale.setScalar(1.25); dummy.updateMatrix(); if (cc < 16) crawl.setMatrixAt(cc++, dummy.matrix); if (m.st === 0) for (const s of [-1, 1]) glow(m.x + s * 1.3, y + 3.2, -m.s + 3.8, 3.2, 2.2, 1.1, 1.9); else if (m.st === 2 && m.t < 9) glow(m.x, y + 2, -m.s, 2.5, 0.8, 0.15, 3.5 + Math.sin(T * 20)); }
    else { fort.visible = true; if (m.st === 2) fortFall = Math.min(1, m.t / 2.6); const f = fortFall * fortFall; fort.position.set(m.x, y - 0.5 - f * 7, -m.s); fort.rotation.set(-f * 0.55, 0, f * 0.42); const w = m.ph * 0.55; hull.position.y = Math.sin(w * 2) * 0.35; hull.rotation.z = Math.sin(w) * 0.025;
      for (let i = 0; i < 4; i++) { const sx = i & 1 ? 1 : -1, sz = i & 2 ? 1 : -1, ph = w + (i === 0 || i === 3 ? 0 : Math.PI), up = Math.max(0, Math.sin(ph)) * 1.8, fz = sz * 5.4 + Math.cos(ph) * 2.2, fx = sx * 10.6; const gyy = sim.ground(m.x + fx, m.s - fz) - y + 0.8; const hip = tmp.set(sx * 7.6, 11.6, sz * 3.8), foot = tmp2.set(fx, Math.max(-3, gyy) + up, fz); const kx = (hip.x + foot.x) / 2 + sx * 3.6, ky = (hip.y + foot.y) / 2 + 2.2, kz = (hip.z + foot.z) / 2; const seg = (o: THREE.Mesh, ax: number, ay: number, az: number, bx: number, by: number, bz: number, L: number) => { o.position.set(ax, ay, az); const d = new THREE.Vector3(bx - ax, by - ay, bz - az), l = d.length(); o.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); o.scale.set(1, l / L, 1); }; seg(ups[i], kx, ky, kz, hip.x, hip.y, hip.z, 7.2); seg(los[i], foot.x, foot.y, foot.z, kx, ky, kz, 8.2); }
      if (m.st === 0) { for (const s of [-1, 1]) glow(m.x + s * 4.9, y + 18, -m.s + 6, 4.5, 2.6, 1.0, 5.5); glow(m.x, y + 21.6, -m.s + 3.4, 5, 0.6, 0.2, 3.2); } } }
  crawl.count = cc; crawl.instanceMatrix.needsUpdate = true;
  // ----- plates
  let cn = 0; const pc = new Array(PV).fill(0); for (let i = 0; i < MAXP; i++) { const p = sim.plates[i]; if (!p.on || p.s < sim.ps - 45 || p.s > sim.ps + 300) continue; const k = i % PV, g = sim.ground(p.x, p.s), D = sim.bil(sim.D, p.x, p.s), run = p.run, sl = p.t - p.delay; const e = 1.2, sx = (sim.ground(p.x + e, p.s) - sim.ground(p.x - e, p.s)) / 2.4, ss = (sim.ground(p.x, p.s + e) - sim.ground(p.x, p.s - e)) / 2.4;
    const br = clamp((run - 3 - p.seed * 9) / 16, 0, 1), sd = p.seed * 6.28, sz = p.size * (run < 1 ? 0.56 : lerp(0.56, 0.36, br)); const flow = sim.flow[sim.idx(p.x, p.s)]; const tumble = p.on === 1 ? run * (0.10 + 0.13 * p.seed) : run * (0.10 + 0.13 * p.seed); const hop = p.on === 1 ? Math.abs(Math.sin(run * 0.16 + sd)) * br * (0.5 + 2.6 * p.seed) : 0;
    const th = lerp(1.5, sz * 0.8, br); const dd = Math.hypot(p.x - sim.px, p.s - sim.ps), clr = sz + 3.4, pu = run > 0.5 && dd < clr ? (clr - dd) / (dd || 1) : 0, ox = (p.x - sim.px) * pu, os = (p.s - sim.ps) * pu; dummy.position.set(p.x + ox, g + (run < 0.05 && sl < 0 ? Math.max(0.2, 1.7 - Math.min(0.55, p.t * 2.4)) : lerp(1.0, sz * 0.45 + Math.min(1.8, flow * 1.4) + D * 0.6, br)) + hop - (p.on === 2 ? sz * 0.3 : 0), -p.s - os);
    dummy.rotation.set(-Math.atan(-ss) * 1 + br * Math.sin(tumble * 2 + sd) * 1.1 - tumble * br, sd + br * tumble * 0.6, Math.atan(sx) + br * Math.cos(tumble * 1.7 + sd) * 0.9); dummy.scale.set(sz * (0.86 + 0.36 * ((p.seed * 7.3) % 1)), th, sz * (0.80 + 0.42 * p.seed)); dummy.updateMatrix(); if (pc[k] < MAXP / PV) plates[k].setMatrixAt(pc[k]++, dummy.matrix);
    if (br > 0.08) { const nn = p.on === 1 ? 4 : 2, vx = p.vx * 0.05, vs = p.vs * 0.05; for (let q = 0; q < nn && cn < CH; q++) { const a = crackSeed(i * 5 + q), b = crackSeed(i * 5 + q + 700), rr = (1.2 + a * 3.2) * br, an = b * 6.28 + run * 0.04, x = p.x + Math.cos(an) * rr - vx * q, s = p.s + Math.sin(an) * rr - vs * q * 2 + (p.on === 1 && q === 0 ? 2.5 : 0), h = p.on === 1 ? Math.abs(Math.sin(run * (0.17 + a * 0.12) + b * 6)) * (0.8 + a * 3.2) : -0.1, z = (0.28 + b * b * 0.85) * (0.4 + br * 0.6); if (Math.hypot(x - sim.px, s - sim.ps) < 3.2) continue; dummy.position.set(x, sim.ground(x, s) + D * 0.9 + Math.min(1.6, flow * 1.2) + h, -s); dummy.rotation.set(run * (0.3 + a) + a * 6, b * 6, run * 0.4 * b); dummy.scale.set(z * (0.8 + a * 0.6), z, z); dummy.updateMatrix(); chunks.setMatrixAt(cn++, dummy.matrix); } } }
  chunks.count = cn; chunks.instanceMatrix.needsUpdate = true; plates.forEach((m, k) => { m.count = pc[k]; m.instanceMatrix.needsUpdate = true; });
  // ----- trees hit by a slide
  let td = false; for (let i = 0; i < sim.trees.length; i++) { const q = sim.trees[i]; if (!q.down) continue; const t = (T - q.down) * 1.9; if (t > 4) { if (tP.getW(i)) { tP.setW(i, 0); tP.needsUpdate = true; } continue; } td = true; tQ.setY(i, Math.min(1.5, t * t * 1.3)); tQ.setZ(i, clamp(q.dir * 0.08, -1, 1)); if (t > 1.2) { tP.setZ(i, tP.getZ(i) - 0.12); tP.setY(i, tP.getY(i) - 0.06); tP.needsUpdate = true; } } if (td) tQ.needsUpdate = true;
  treeM.uniforms.uRight.value.set(1, 0, 0).applyQuaternion(cam.quaternion).setY(0).normalize();
  // ----- marks on the snow
  for (let i = 2; i + 1 < trail.length; i += 2) { const a = trail[i - 2], b = trail[i - 1], x = trail[i], s = trail[i + 1], d = Math.hypot(x - a, s - b) || 1, nx = (s - b) / d, ns = -(x - a) / d, f = i / trail.length; for (const w of [-0.3, 0.3]) marks.ground(a + nx * w, b + ns * w, x + nx * w, s + ns * w, 0.10, 0.10, 0.16, 0.24, 0.45, 0.6 * f, 0.6 * f, 0.07); }
  const crack = (p: number[], w: number, live: boolean) => {
    const n = p.length / 2; if (n < 2) return; const X: number[] = [], Y: number[] = [], W: number[] = []; // subdivide and jag the ridden line
    for (let i = 0; i < n; i++) { const e = i === 0 || i === n - 1 ? 0 : 1; const i0 = Math.max(0, i - 1), i1 = Math.min(n - 1, i + 1), dx = p[i1 * 2] - p[i0 * 2], ds = p[i1 * 2 + 1] - p[i0 * 2 + 1], l = Math.hypot(dx, ds) || 1; const put = (x: number, y: number, k: number) => { const j = (crackSeed(k) - .5) * 1.0 * e; X.push(x - ds / l * j); Y.push(y + dx / l * j); W.push(w * (0.45 + crackSeed(k + 40) * 1.0)); }; put(p[i * 2], p[i * 2 + 1], i * 2); if (i < n - 1) put((p[i * 2] + p[i * 2 + 2]) / 2, (p[i * 2 + 1] + p[i * 2 + 3]) / 2, i * 2 + 1); }
    const m = X.length; let pnx = 0, pnz = 0; for (let i = 0; i < m; i++) { const a = Math.max(0, i - 1), b = Math.min(m - 1, i + 1), dx = X[b] - X[a], dz = -(Y[b] - Y[a]), l = Math.hypot(dx, dz) || 1, nx = -dz / l, nz = dx / l;
      if (i) { const x0 = X[i - 1], s0 = Y[i - 1], x1 = X[i], s1 = Y[i], y0 = sim.top(x0, s0), y1 = sim.top(x1, s1); for (const [k, r, g, bl, al, u] of live ? [[2.6, 0.22, 0.33, 0.62, 0.34, 0.11], [1, 0.010, 0.022, 0.070, 0.97, 0.15]] : [[1, 0.010, 0.022, 0.070, 0.97, 0.15]]) marks.joint(x0, y0 + u, -s0, pnx, pnz, W[i - 1] * k, x1, y1 + u, -s1, nx, nz, W[i] * k, r, g, bl, al); }
      pnx = nx; pnz = nz; const br = crackSeed(i + 9); if (live && i > 1 && br > 0.62) { const sd = br > 0.78 ? 1 : -0.6, L = (1.5 + crackSeed(i + 5) * 6) * (live ? Math.min(1, (m - i) / 14) : 1); let u = X[i], v = Y[i]; for (let k = 1; k <= 4; k++) { const u2 = u + (crackSeed(i * 3 + k) - .5) * 2.2, v2 = v + sd * L / 4; marks.ground(u, v, u2, v2, w * 0.42 * (1.2 - k * 0.24), w * 0.42 * (0.96 - k * 0.24), 0.02, 0.04, 0.11, 0.9, 0.9, 0.13); u = u2; v = v2; } } } };
  for (const sl of sim.slides) if (sl.s > sim.ps - 90) crack(sl.pts, 0.24 + Math.min(0.3, (T - sl.t) * 0.7), false);
  if (sim.cutting) { crack(sim.cut, 0.17, true); const n = sim.cut.length; marks.ground(sim.cut[n - 2], sim.cut[n - 1], sim.px, sim.ps, 0.17, 0.1, 0.012, 0.03, 0.085, 0.95); }
  const aim = !sim.over ? sim.aim() : -1; for (const q of sim.rocks) { const m = (q as any).m as THREE.InstancedMesh, a = m.geometry.attributes.aGlow as THREE.InstancedBufferAttribute, i = (q as any).i, on = sim.rocks[aim] === q ? 1 : 0, v = a.getX(i); a.setX(i, v + (on - v) * 0.2); a.needsUpdate = true; }
  if (aim >= 0) { const q = sim.rocks[aim], d = Math.hypot(q.x - sim.px, q.s - sim.ps), n = Math.floor(d / 3.2), pul = 0.75 + 0.25 * Math.sin(wall * 9); if (sim.cutting || !started) for (let i = 1; i < n; i++) { const a = (i + 0.12) / n, b = (i + 0.62) / n; marks.ground(lerp(sim.px, q.x, a), lerp(sim.ps, q.s, a), lerp(sim.px, q.x, b), lerp(sim.ps, q.s, b), 0.2, 0.2, 1.5, 0.42, 0.05, 0.9, 0.9, 0.2); } void d; void pul; }
  marks.end();
  for (const t of tracers) { const f1 = clamp(t.t / t.T, 0, 1), f0 = clamp(f1 - 0.16, 0, 1); tmp.lerpVectors(t.a, t.b, f0); tmp2.lerpVectors(t.a, t.b, f1); const d = tmp2.clone().sub(tmp).normalize(), u = d.clone().cross(tmp2.clone().sub(cam.position)).normalize(); fire.quad(tmp.x, tmp.y, tmp.z, tmp2.x, tmp2.y, tmp2.z, u.x, u.y, u.z, 0.03, 0.09, 3.4, 0.62, 0.05, 0.0, 1); if (t.t < 0.06) glow(t.a.x, t.a.y, t.a.z, 4, 2.4, 1, 1.6); }
  let rc = 0; for (const q of sim.shells) { const f = q.t / q.T, sx = lerp(q.fx, q.x, f), ss = lerp(q.fs, q.s, f), y0 = gy(q.fx, q.fs) + q.fh, y1 = gy(q.x, q.s), yy = lerp(y0, y1, f) + Math.sin(f * Math.PI) * 22; glow(sx, yy, -ss, 5, 2, 0.6, 2.2); if (rc < 10) { const gx = (gy(q.x + 3, q.s) - gy(q.x - 3, q.s)) / 6, gs = (gy(q.x, q.s + 3) - gy(q.x, q.s - 3)) / 6; dummy.position.set(q.x, y1 + 0.35, -q.s); dummy.rotation.set(Math.atan(-gs) * -1 * -1, 0, Math.atan(gx)); dummy.scale.setScalar(4.6); dummy.updateMatrix(); rings.setMatrixAt(rc, dummy.matrix); rings.instanceColor!.setX(rc, f); rc++; } } rings.count = rc; rings.instanceMatrix.needsUpdate = true; rings.instanceColor!.needsUpdate = true;
  if (pose > 0.5 && sim.hp > 0) for (const s of [-1, 1]) glow(sim.px + Math.cos(sim.dir) * s * 1.7 - Math.sin(sim.dir) * 1.3, ry + 0.2, -sim.ps + Math.sin(sim.dir) * s * 1.7 + Math.cos(sim.dir) * 1.3, sim.cutting ? 1.6 : 0.5, sim.cutting ? 0.9 : 0.6, sim.cutting ? 0.4 : 0.8, 0.9);
  fire.end(); glowG.setDrawRange(0, gn); glowG.attributes.position.needsUpdate = glowG.attributes.aC.needsUpdate = true;
  pts.sort((a, b) => a.z - b.z); for (let i = 0; i < pts.length; i++) { const p = pts[i], f = p.t / p.T; pA.setXYZW(i, p.x, p.y, p.z, lerp(p.s0, p.s1, Math.sqrt(f))); pB.setXYZW(i, p.a * Math.min(1, f * 9) * (1 - f) * (1.25 - f * 0.25), p.r, p.k, p.g * Math.max(0, 1 - f * 2.2)); } pG.instanceCount = pts.length; pA.needsUpdate = pB.needsUpdate = true; pM.uniforms.uS.value.copy(SUN).transformDirection(cam.matrixWorldInverse);
  R.render(scene, cam); void cA; void LATCH; void wasCut;
  // ----- hud
  shownK += (sim.kills - shownK) * 0.25; if (Math.abs(sim.kills - shownK) < 0.6) shownK = sim.kills; $('#k span').textContent = String(Math.round(shownK)); const pb = $('#p b'); pb.style.width = `${Math.min(100, sim.past / LIMIT * 100)}%`; pb.style.background = sim.past > LIMIT * 0.66 ? '#ff5a36' : '#fff';
  $('#hurt').style.opacity = String(clamp(Math.max(hurtV * 0.65, (45 - sim.hp) / 60), 0, 1)); const fm = sim.machines[sim.machines.length - 1]; if (!sim.over && fm.s - sim.ps < 215) { $('#f').style.opacity = '1'; $('#f b').style.width = `${Math.max(0, fm.hp / fm.max * 100)}%`; }
  $('#m').style.opacity = String(clamp(msgT * 2.2, 0, 1)); let act = 0; for (const s of sim.slides) act += s.live * s.speed; snd.frame(sim.v, sim.cutting, Math.min(1, act / 5200));
}

// ---------- touch: thumb position steers all the time; blades are down while you hold,
// push the thumb up the screen to lift them (faster, still steering), pull back to dig in again
let id = -1, ax = 0, ay = 0, blades = true; const SPAN = 82;
const move = (x: number, y: number) => { if (x - ax > SPAN) ax = x - SPAN; if (x - ax < -SPAN) ax = x + SPAN; if (y - ay > 14) ay = y - 14; if (ay - y > 74) ay = y + 74; const up = ay - y; if (blades && up > 48) { blades = false; vib(6); } else if (!blades && up < 26) { blades = true; vib(6); } const v = (x - ax) / SPAN; sim.input(Math.sign(v) * Math.pow(Math.abs(v), 1.15), blades); };
addEventListener('pointerdown', e => { e.preventDefault(); snd.start(); if (sim.over) { if (sim.overT > 1.0) { const lost = $('#e').querySelector('h1')!.textContent !== 'The pass holds'; loadLevel(seed + 1); started = true; if (lost) { $('#h').lastChild!.textContent = 'Hold and slide to the next rock to cut the snow above the soldiers'; $('#h').style.opacity = '1'; } } return; } if (id >= 0) return; id = e.pointerId; ax = e.clientX; ay = e.clientY; blades = true; if (!started) { $('#h s').style.display = 'none'; $('#h').lastChild!.textContent = 'Slide to the next rock to cut the snow above the soldiers'; } started = true; sim.input(0, true); }, { passive: false });
addEventListener('pointermove', e => { if (e.pointerId === id) move(e.clientX, e.clientY); }, { passive: false }); const upF = (e: PointerEvent) => { snd.start(); /* phones only allow sound after a finger lifts */ if (e.pointerId === id) { id = -1; sim.input(0, false, false); } }; addEventListener('pointerup', upF); addEventListener('pointercancel', upF); addEventListener('contextmenu', e => e.preventDefault()); addEventListener('touchmove', e => e.preventDefault(), { passive: false });
const keys = new Set<string>(); const kb = () => sim.input((keys.has('ArrowRight') || keys.has('d') ? 1 : 0) - (keys.has('ArrowLeft') || keys.has('a') ? 1 : 0), !keys.has('Shift') && !keys.has('ArrowUp'), keys.size > 0); addEventListener('keydown', e => { keys.add(e.key); started = true; $('#h').style.opacity = '0'; if (sim.over && sim.overT > 1) loadLevel(seed + 1); kb(); }); addEventListener('keyup', e => { keys.delete(e.key); kb(); });

function resize() { const w = innerWidth, h = innerHeight; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); glowM.uniforms.uH.value = h * dpr * 0.75; } addEventListener('resize', resize);
loadLevel(seed); resize(); { const q = sim.rocks[1]; $('#h s').style.setProperty('--d', `${q.x > 0 ? 78 : -78}px`); }
(window as any).__lab = { get sim() { return sim; }, set sim(_v) { /* kept in step by loadLevel */ }, R, load: loadLevel, step: (dt = DT, n = 1) => step(dt, n, cur), render, bot: (n: string | null) => { cur = n ? makeBot(n, seed) : undefined; started = true; $('#h').style.opacity = '0'; }, info: () => ({ calls: R.info.render.calls, tris: R.info.render.triangles, parts: pts.length, prog: R.info.programs?.length }) };
let cur: Bot | undefined; if (Q.get('bot')) (window as any).__lab.bot(Q.get('bot'));
camera(DT);
let last = 0, acc = 0, slowFrames = 0, idleT = 0;
function loop(now: number) {
  requestAnimationFrame(loop); const raw = Math.min(0.1, (now - last) / 1000 || 0.016); last = now; idleT += raw;
  if (raw > 0.024) slowFrames++; else slowFrames = Math.max(0, slowFrames - 0.5); if (slowFrames > 70 && dpr > 1) { dpr = Math.max(1, dpr * 0.8); R.setPixelRatio(dpr); resize(); slowFrames = 0; }   // phones that struggle get fewer pixels, not fewer frames
  slowT += raw; if (slowT > 0.28) slow += ((slowT < 1.3 ? 0.72 : 1) - slow) * 0.12; const ts = !started && idleT < 7 ? 0.16 : slow; msgT -= raw;
  acc += Math.min(0.05, raw) * ts; while (acc >= DT) { acc -= DT; step(DT, 1, cur); } render(raw);
}
if (!hold) requestAnimationFrame(loop); else render();
