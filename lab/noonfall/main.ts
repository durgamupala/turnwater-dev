import * as THREE from 'three';
import { Sim, ARMY, NEED, DAY, GW, GH, X0, Y0, WALL_Y, DT, rng, elMaxAt, type Struct } from './sim.ts';
import { COMMON, TAIL } from './glsl.ts';
import * as M from './models.ts';
import { Snd } from './audio.ts';
import { BOTS, type Bot } from './bots.ts';

const Q = new URLSearchParams(location.search), HOLD = Q.has('hold'), $ = (id: string) => document.getElementById(id)!;
let seed = +(Q.get('seed') ?? 2), sim = new Sim(seed), bot: Bot | null = null; const snd = new Snd();
const canvas = $('c') as HTMLCanvasElement, R = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: HOLD });
R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = .82; let dpr = Math.min(2, devicePixelRatio || 1) * +(Q.get('q') ?? 1);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(56, 1, 4, 1600);
const maskBuf = new Uint8Array(GW * GH * 2), maskTex = new THREE.DataTexture(maskBuf, GW, GH, THREE.RGFormat, THREE.UnsignedByteType); maskTex.magFilter = maskTex.minFilter = THREE.LinearFilter; maskTex.needsUpdate = true;
const V3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const U = { uSun: { value: V3(0, 1, 0) }, uSunCol: { value: V3(1, 1, 1) }, uSky: { value: V3(1, 1, 1) }, uBounce: { value: V3(1, 1, 1) }, uTime: { value: 0 }, uMask: { value: maskTex }, uHazeC: { value: V3(.4, .4, .5) }, uHazeW: { value: V3(1, .7, .4) }, uHazeK: { value: .0027 }, uWin: { value: 0 }, uDisc: { value: new THREE.Vector2() } };
const TL = new THREE.TextureLoader(), tex = (n: string, srgb: boolean) => { const t = TL.load(`${import.meta.env.BASE_URL}../noonfall/${n}.webp`.replace('./../', '../')); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return { value: t }; };
const TX = { tS: tex('sand_d', true), tSN: tex('sand_n', false), tR: tex('rock_d', true), tRN: tex('rock_n', false) };
const mat = (vs: string, fs: string, o: THREE.ShaderMaterialParameters = {}, u: Record<string, THREE.IUniform> = {}) => new THREE.ShaderMaterial({ uniforms: { ...U, ...TX, ...u }, vertexShader: COMMON + vs, fragmentShader: COMMON + 'uniform sampler2D tS,tSN,tR,tRN; uniform float uWin;\n' + fs, ...o });

// --- sky
const sky = new THREE.Mesh(new THREE.SphereGeometry(1400, 24, 16), mat(`varying vec3 v; void main(){ v=position; gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.); gl_Position.z=gl_Position.w*.9999; }`, `varying vec3 v; uniform vec2 uDisc;
void main(){ vec3 d=normalize(v); float up=max(d.y,0.); vec3 c=mix(hazeCol(d)*.95,vec3(.09,.16,.36),smoothstep(.0,.2,up)); vec2 q=vec2(atan(d.x,-d.z)-uDisc.x,asin(d.y)-uDisc.y); float s=length(q); c+=uSunCol*(vec3(1.,.9,.62)*smoothstep(.029,.026,s)*1.5)+uSunCol*vec3(1.,.72,.42)*(exp(-s*20.)*.8+exp(-s*6.)*.2); c+=uSunCol*vec3(1.,.6,.3)*exp(-abs(q.y)*30.)*exp(-abs(q.x)*5.)*.16; float cl=fbm(vec2(d.x*6./(d.y+.14),d.y*24.)); c+=hazeCol(d)*.35*smoothstep(.5,.8,cl)*smoothstep(.0,.1,up); gl_FragColor=vec4(c,1.); ${TAIL} }`, { side: THREE.BackSide, depthWrite: false })); sky.frustumCulled = false; sky.renderOrder = -5; scene.add(sky);

// --- ground
{
  const nx = 110, nz = 160, P: number[] = [], I: number[] = []; for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const a = i / nx * 2 - 1, b = j / nz; P.push(Math.sign(a) * (Math.abs(a) * 110 + Math.pow(Math.abs(a), 5) * 420), 0, 130 - b * 470 - Math.pow(b, 7) * 640); }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i; I.push(a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I);
  const m = new THREE.Mesh(g, mat(`varying vec3 w; void main(){ w=position; w.y=tH(w.xz); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`, `varying vec3 w;
void main(){ vec2 p=w.xz; float dist=length(w-cameraPosition);
 float big=fbm(p*.018+3.), mid=fbm(p*.07); float stone=smoothstep(.56,.68,big*.75+mid*.3);
 vec3 a=texture2D(tS,p/19.).rgb, a2=texture2D(tS,p.yx/67.+.3).rgb; vec3 r=texture2D(tR,p/31.).rgb;
 vec3 sand=mix(a,a2,.4); float lum=dot(sand,vec3(.33)); sand=mix(vec3(lum),sand,.45)*vec3(2.35,1.55,.92)*mix(.75,1.15,mid)*mix(.82,1.1,big);
 vec3 alb=mix(sand,r*vec3(1.75,1.2,.85),stone*.8);
 vec3 n1=texture2D(tSN,p/19.).xyz*2.-1., n2=texture2D(tRN,p/31.).xyz*2.-1.; vec2 nn=mix(n1.xy*.8,n2.xy*1.3,stone);
 // wind ripples and long dune swells catch the raking light
 float q=p.y*1.15+p.x*.35+sin(p.x*.13+p.y*.05)*2.6+fbm(p*.12)*7.; float rf=(1.-smoothstep(120.,260.,dist))*(1.-stone)*smoothstep(.3,.6,fbm(p*.03+11.)); nn+=vec2(.3,.95)*cos(q)*.26*rf;
 vec2 e=vec2(1.2,0.); float h0=tH(p); vec2 gr=vec2(tH(p+e.xy)-h0,tH(p+e.yx)-h0)/1.2; float f0=fbm(p*.045); vec2 g2=vec2(fbm((p+e.xy*2.)*.045)-f0,fbm((p+e.yx*2.)*.045)-f0)*2.6;
 vec3 N=normalize(vec3(nn.x*.75-gr.x-g2.x,1.,nn.y*.75-gr.y-g2.y));
 float sh=smoothstep(.36,.62,shadeAt(p)+(mid-.5)*.05); float nl=max(dot(N,uSun),0.);
 vec3 V=normalize(cameraPosition-w); float gl=pow(max(dot(reflect(-uSun,N),V),0.),14.);
 vec3 lit=alb*uSunCol*nl*1.25+uSunCol*vec3(1.,.8,.55)*gl*.16*(1.-stone*.4);
 vec3 amb=mix(alb,vec3(dot(alb,vec3(.4,.4,.2))),.72*sh)*uSky*mix(.8,1.45,sh)*(.35+.65*N.y)*(.8+.5*n1.y);
 // a thin warm bleed at the edge of the dark so the line between life and death is unmistakable
 float raw=shadeAt(p); float ed=smoothstep(.12,.45,raw)*(1.-smoothstep(.45,.8,raw));
 vec3 c=amb+lit*(1.-sh)+uSunCol*vec3(1.,.42,.12)*ed*.16*alb;
 gl_FragColor=vec4(haze(c,w),1.); ${TAIL} }`)); m.frustumCulled = false; scene.add(m);
}

// --- rock, masonry
const stoneVS = `varying vec3 w,n; varying float vp; attribute float part; uniform mat4 uM; void main(){ vec4 q=modelMatrix*vec4(position,1.); w=q.xyz; n=normalize(mat3(modelMatrix)*normal); vp=part; gl_Position=projectionMatrix*viewMatrix*q; }`;
const stoneFS = (kind: 'rock' | 'brick') => `varying vec3 w,n; varying float vp; uniform float uFar;
vec3 tri(sampler2D t,vec3 p,vec3 b,float s){ return texture2D(t,p.zy/s).rgb*b.x+texture2D(t,p.xz/s).rgb*b.y+texture2D(t,p.xy/s).rgb*b.z; }
void main(){ vec3 N=normalize(n); if(!gl_FrontFacing) N=-N; vec3 b=pow(abs(N),vec3(4.)); b/=b.x+b.y+b.z; float ang=atan(N.x,N.z);
 vec3 a=tri(tR,w,b,23.),nt=tri(tRN,w,b,23.)*2.-1.; vec3 alb;
 ${kind === 'rock' ? `float st=w.y+fbm(w.xz*.06)*4.; float band=vn(vec2(st*.28,1.))*.65+vn(vec2(st*.9,5.))*.35; alb=a*mix(vec3(1.35,.72,.45),vec3(2.35,1.45,.95),smoothstep(.25,.75,band)); float crack=smoothstep(.42,.5,vn(vec2(ang*15.+w.x*.12,w.y*.05)))*.3+.7; alb*=mix(1.,crack,step(abs(N.y),.55)); N=normalize(N+nt.x*.55*vec3(N.z,0,-N.x)+vec3(0,nt.y*.45,0));
 alb*=1.-.35*smoothstep(.6,.9,N.y); alb=mix(alb,vec3(.5,.31,.17),smoothstep(5.,.0,w.y)*.6);`
  : `float u=abs(N.x)>.7071?w.z:w.x; ${''} float top=step(.7,abs(N.y)); u=mix(u,w.x,top); vec2 br=vec2(u/2.6,mix(w.y,w.z*.6,top)/1.35); br.x+=.5*step(1.,mod(br.y,2.)); vec2 f=fract(br); float mort=step(.05,f.x)*step(.09,f.y); alb=a*vec3(2.5,1.95,1.5)*(.78+.4*h21(floor(br)))*mix(.62,1.,mort*step(abs(N.y),.6)+step(.6,abs(N.y))); alb=mix(alb,alb*vec3(.6,.5,.45),smoothstep(.45,.8,fbm(vec2(u*.35,w.y*.08)))*.7); alb=mix(alb,vec3(.5,.31,.17),smoothstep(3.,.0,w.y)*.6); N=normalize(N+nt*.25);`}
 vec2 so=normalize(uSun.xz)*2.6; float sh=1.-smoothstep(-1.2,.8,w.y-ceilAt(w.xz+so)); sh*=1.-uFar;
 float nl=max(dot(N,uSun),0.); vec3 V=normalize(cameraPosition-w); float rim=pow(1.-max(dot(normalize(n)*(gl_FrontFacing?1.:-1.),V),0.),3.);
 vec3 amb=uSky*(.72+.5*N.y)+uBounce*(.5-.5*N.y)*exp(-w.y*.035)*(1.-.5*shadeAt(w.xz-so*2.)); 
 vec3 c=alb*(amb*.95+uSunCol*nl*(1.-sh)*1.15)+uSunCol*rim*(1.-sh)*.13*max(dot(-V,uSun)+.35,0.); c*=mix(.55,1.,smoothstep(-.5,5.,w.y));
 ${kind === 'brick' ? `if(vp>1.5){ vec3 fl=mix(vec3(.62,.035,.03),vec3(.95,.86,.68),uWin); float cr=smoothstep(.9,.6,abs(fract(w.y*.09)-.5)*2.); c=fl*(amb*1.6+uSunCol*.12)*(.8+.2*sin(w.x*2.+w.y*.5+uTime*2.))*mix(.75,1.,cr); } else if(vp>.5){ float g=smoothstep(12.,0.,w.y); c=mix(vec3(.02,.015,.03),mix(vec3(1.1,.36,.08),vec3(2.4,1.7,.8),uWin),g*g*(.65+.12*sin(uTime*9.+w.x))); }
 else { vec2 wn=vec2(fract(u/5.2)-.5,fract(w.y/7.)-.5); float win=step(abs(wn.x),.075)*step(abs(wn.y),.14)*step(5.,w.y)*step(abs(N.y),.4)*step(.45,h21(floor(vec2(u/5.2,w.y/7.)))); c=mix(c,vec3(2.2,1.,.32)*(.5+.5*h21(floor(vec2(u/5.2,w.y/7.))+3.)),win); }` : ''}
 gl_FragColor=vec4(haze(c,w),1.); ${TAIL} }`;
const rockM = mat(stoneVS, stoneFS('rock'), { side: THREE.DoubleSide }, { uFar: { value: 0 } }), farM = mat(stoneVS, stoneFS('rock'), { side: THREE.DoubleSide }, { uFar: { value: 1 } }), brickM = mat(stoneVS, stoneFS('brick').replace('float u=abs(N.x)>.7071?w.z:w.x;', 'float u=abs(N.x)>.7071?w.z:w.x;'), { side: THREE.DoubleSide }, { uFar: { value: 0 } });
const towM = mat(stoneVS.replace('n=normalize', 'uC; n=normalize').replace('uC; ', ''), stoneFS('brick').replace('float u=abs(N.x)>.7071?w.z:w.x;', 'float u=ang*17.;'), { side: THREE.DoubleSide }, { uFar: { value: 0 } });
const world = new THREE.Group(); scene.add(world); let towTop: THREE.Mesh | null = null, towLow: THREE.Mesh | null = null, towFull: THREE.Mesh | null = null;
const put = (g: THREE.BufferGeometry, m: THREE.Material, s: Struct) => { const o = new THREE.Mesh(g, m); o.position.set(s.x, 0, -s.y); world.add(o); return o; };
function buildWorld() {
  for (const c of [...world.children]) { world.remove(c); (c as THREE.Mesh).geometry.dispose(); }
  for (const s of sim.structs) { const o = put(M.structure({ ...s, h: s.full }, s.full), s.kind === 'tower' ? towM : s.kind === 'wall' ? brickM : rockM, s); if (s.kind === 'tower') { towFull = o; towLow = put(M.structure(s, 17), towM, s); towTop = put(M.structure({ ...s, h: s.full }, s.full, .46), towM, s); towLow.visible = towTop.visible = false; } }
}
buildWorld(); scene.add(new THREE.Mesh(M.citadel(), brickM));
{ const r = rng(5); for (let i = 0; i < 13; i++) { const side = i % 2 ? 1 : -1, near = i < 6, s: Struct = { kind: i % 4 === 3 ? 'spire' : 'butte', x: near ? side * (128 + r() * 40) : (i - 9) * 92 + r() * 50, y: near ? 20 + i * 62 : 470 + r() * 420, rx: 16 + r() * 30, ry: 16 + r() * 16, h: 26 + r() * r() * 70, full: 1, seed: r() * 6, hop: false }; s.full = s.h; const o = new THREE.Mesh(M.structure(s), farM); o.position.set(s.x, 0, -s.y); scene.add(o); } }

// --- loose rocks
const RN = 520, rocks = new THREE.InstancedMesh(M.rock(3), mat(`varying vec3 w,n; void main(){ vec4 q=instanceMatrix*vec4(position,1.); q.y+=tH(q.xz); w=q.xyz; n=normalize(mat3(instanceMatrix)*mix(normal,normalize(position),.45)); gl_Position=projectionMatrix*viewMatrix*q; }`, `varying vec3 w,n; void main(){ vec3 N=normalize(n); float sh=smoothstep(.36,.62,shadeAt(w.xz)); vec3 a=texture2D(tR,(w.xy+w.zz)/9.).rgb*vec3(2.1,1.45,1.); a=mix(a,vec3(dot(a,vec3(.42)))*vec3(.8,.9,1.2),.6*sh); vec3 c=a*(uSky*(.7+.4*N.y)+uBounce*.3*(1.-sh)+uSunCol*max(dot(N,uSun),0.)*(1.-sh)*1.1); gl_FragColor=vec4(haze(c,w),1.); ${TAIL} }`), RN + 60); rocks.frustumCulled = false; scene.add(rocks);
const D = new THREE.Object3D();
function scatter() { const r = rng(seed + 400); for (let i = 0; i < RN; i++) { let x = 0, y = 0; const far = i % 3 === 0; for (let k = 0; k < 9; k++) { x = (r() * 2 - 1) * (far ? 150 : 72); y = -60 + r() * 400; const cl = Math.sin(x * .09 + seed) + Math.sin(y * .07 + x * .02); if (sim.hAt(x, y) < .5 && (cl > .5 || far)) break; } const s = (far ? 1.1 : .35) + Math.pow(r(), 4) * (far ? 2.2 : 1.1); D.position.set(x, 0, -y); D.scale.set(s, s * (.6 + r() * .5), s); D.rotation.set(0, r() * 6.3, 0); D.updateMatrix(); rocks.setMatrixAt(i, D.matrix); }
  D.scale.setScalar(0); D.updateMatrix(); for (let i = RN; i < RN + 60; i++) rocks.setMatrixAt(i, D.matrix); rocks.instanceMatrix.needsUpdate = true; }
scatter();

// --- soldiers and their long shadows
const N = sim.n, sg = new THREE.InstancedBufferGeometry(), base = M.soldier(); sg.index = base.index; for (const k of ['position', 'normal', 'part']) sg.setAttribute(k, base.getAttribute(k));
const iA = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4), iB = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); iA.setUsage(THREE.DynamicDrawUsage); iB.setUsage(THREE.DynamicDrawUsage); sg.setAttribute('iA', iA); sg.setAttribute('iB', iB); sg.instanceCount = N;
const men = new THREE.Mesh(sg, mat(`attribute vec4 iA,iB; attribute float part; varying vec3 vN,w; varying vec2 vP; varying float vSh,vT,vDead,vFl,vH,vA;
void main(){ vH=position.y; vA=atan(position.x,position.z); vec3 p=position,n=normal; float age=iB.z,run=iB.x,ph=iA.w,team=floor(iB.w),vr=fract(iB.w);
 float s=sin(ph)*run,c=cos(ph)*run; float up=clamp((1.35-p.y)/1.35,0.,1.);
 if(part>.5&&part<2.5){ float k=part<1.5?s:-s; p.z+=k*up*.95; p.y+=max(0.,part<1.5?c:-c)*up*.5; }
 if(part<.5){ float low=clamp((2.5-p.y)/1.5,0.,1.); p.z-=low*run*(.55+.18*sin(ph*2.+p.x*3.)); p.x+=low*.14*sin(ph+p.z*2.)*(run+.25); }
 p.y+=abs(c)*.16; float lean=run*.2; if(part<.5||part>2.5){ p.z+=(p.y-1.2)*lean; }
 p*=.92+.16*vr;
 if(age>=0.){ float f=1.-pow(1.-clamp(age/.42,0.,1.),2.); float an=f*1.5*(vr>.35?-1.:1.); float cs=cos(an),sn=sin(an); p=vec3(p.x,p.y*cs-p.z*sn,p.y*sn+p.z*cs); n=vec3(n.x,n.y*cs-n.z*sn,n.y*sn+n.z*cs); p.y+=.22*f; }
 float hd=iA.z+(age>=0.?(fract(vr*37.7)-.5)*3.4*clamp(age*3.,0.,1.):0.); float cy=cos(hd),sy=sin(hd); p=vec3(p.x*cy+p.z*sy,p.y,-p.x*sy+p.z*cy); n=vec3(n.x*cy+n.z*sy,n.y,-n.x*sy+n.z*cy);
 if(iB.z<-1.5) p=vec3(0.); w=vec3(iA.x,0.,-iA.y); vSh=smoothstep(.36,.62,shadeRaw(w.xz)); w.y=tH(w.xz); w+=p; vN=n; vP=vec2(part,vr); vT=team; vDead=age>=0.?1.:0.; vFl=iB.y; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`,
`varying vec3 vN,w; varying vec2 vP; varying float vSh,vT,vDead,vFl,vH,vA;
void main(){ vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-w); float fold=vP.x<.5?.88+.13*sin(vA*5.+vP.y*9.)*(1.-smoothstep(1.6,2.6,vH)):1.; vec3 cape=mix(vec3(.88,.76,.57)*mix(.7,1.08,vP.y),vec3(.74,.045,.035)*mix(.7,1.25,vP.y),vT); vec3 a=cape*fold; float cloth=1.;
 if(vP.x>3.5){ a=vec3(.12,.09,.08); cloth=0.; } else if(vP.x>2.5){ a=mix(vec3(.72,.5,.26),vec3(.16,.1,.1),vT); cloth=.3; } else if(vP.x>.5){ a=mix(vec3(.36,.27,.2),vec3(.16,.07,.07),vT); cloth=0.; }
 a=mix(a,mix(vec3(dot(a,vec3(.3))),a,.6)*vec3(.42,.34,.33),vDead); float lit=1.-vSh, back=max(dot(-V,normalize(vec3(uSun.x,0.,uSun.z))),0.);
 float nl=max(dot(N,uSun),0.), tr=max(dot(-N,uSun),0.)*.34*cloth; float rim=pow(1.-abs(dot(N,V)),2.5);
 a*=mix(.38,1.,smoothstep(.2,2.7,vH)); vec3 c=a*(uSky*(1.5+.5*N.y)+uSunCol*(nl*1.05+tr)*lit+uBounce*.55*lit)+uSunCol*rim*(lit*(.12+.35*back)+.018)*mix(vec3(1.),a,.4);
 c+=vFl*lit*(1.-vDead)*mix(vec3(1.,.6,.25),vec3(1.,.2,.08),vT)*.34*(.4+rim);
 gl_FragColor=vec4(haze(c,w),1.); ${TAIL} }`, { side: THREE.DoubleSide })); men.frustumCulled = false; scene.add(men);
const shg = new THREE.InstancedBufferGeometry(); shg.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); shg.setIndex([0, 1, 2, 0, 2, 3]); shg.setAttribute('iA', iA); shg.setAttribute('iB', iB); shg.instanceCount = N;
const shm = new THREE.Mesh(shg, mat(`attribute vec4 iA,iB; varying vec2 q; varying float a; varying vec3 w; void main(){ vec2 g=vec2(iA.x,-iA.y); float sh=smoothstep(.36,.62,shadeRaw(g)); vec2 d=-normalize(uSun.xz); float L=min(3.1*length(uSun.xz)/uSun.y,13.); if(iB.z>=0.) L=mix(L,1.6,clamp(iB.z*2.5,0.,1.)); L=mix(L,.7,sh); vec2 r=vec2(-d.y,d.x); float W=mix(.62,.85,sh); vec2 p=g+r*position.x*W+d*(position.y*(L+.7)-.7); q=vec2(position.x,position.y); a=mix(.8,.42,sh); if(iB.z<-1.5) p=g; w=vec3(p.x,tH(p)+.09,p.y); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`,
`varying vec2 q; varying float a; varying vec3 w; void main(){ float e=(1.-smoothstep(.45,1.,abs(q.x)*mix(1.,1.5,smoothstep(.7,1.,q.y))))*(1.-smoothstep(.8,1.,q.y))*smoothstep(0.,.12,q.y); vec3 c=haze(vec3(.16,.12,.17)*uSky,w); gl_FragColor=vec4(c,a*e); ${TAIL} }`, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); shm.frustumCulled = false; shm.renderOrder = 1; scene.add(shm);

// --- standards carried in the ranks
const FN = 56, fg = new THREE.InstancedBufferGeometry(), fb = M.flag(); for (const k of ['position', 'normal', 'part']) fg.setAttribute(k, fb.getAttribute(k)); const fA = new THREE.InstancedBufferAttribute(new Float32Array(FN * 4), 4); fg.setAttribute('iA', fA); fg.instanceCount = FN; const flagOf = Array.from({ length: FN }, (_, i) => i < 38 ? i * 91 + 17 : ARMY + (i - 38) * 63 + 20);
const flags = new THREE.Mesh(fg, mat(`attribute vec4 iA; attribute float part; varying vec3 w; varying float p,t,s,k; void main(){ vec3 q=position; k=q.x/3.6; if(part<.5){ q.z+=sin(q.x*1.7-uTime*7.+iA.x)*.42*k; q.y+=sin(q.x*1.2-uTime*5.+iA.y)*.2*k; } vec2 g=vec2(iA.x,-iA.y); s=smoothstep(.36,.62,shadeRaw(g)); if(iA.w<.5) q=vec3(0.); w=vec3(g.x,tH(g),g.y)+q; p=part; t=iA.z; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }`,
`varying vec3 w; varying float p,t,s,k; void main(){ vec3 a=mix(vec3(.98,.9,.72),vec3(.85,.05,.035),t); a=mix(a,mix(vec3(.85,.52,.12),vec3(.12,.02,.03),t),step(.72,k)); if(p>3.) a=vec3(.2,.13,.09); float lit=1.-smoothstep(1.,7.,ceilAt(w.xz)-w.y+4.)*s; vec3 c=a*(uSky*1.05+uSunCol*.4*lit)*(.85+.25*sin(k*9.-uTime*7.)); gl_FragColor=vec4(haze(c,w),1.); ${TAIL} }`, { side: THREE.DoubleSide })); flags.frustumCulled = false; scene.add(flags);

// --- airship
const ship = new THREE.Mesh(M.airship(), mat(`varying vec3 w,n,o; void main(){ vec4 q=modelMatrix*vec4(position,1.); o=position; w=q.xyz; n=mat3(modelMatrix)*normal; gl_Position=projectionMatrix*viewMatrix*q; }`, `varying vec3 w,n,o; void main(){ vec3 N=normalize(n),V=normalize(cameraPosition-w); if(dot(N,V)<0.) N=-N; float rib=smoothstep(.0,.12,abs(fract(o.x/3.4)-.5))*.5+.5; vec3 a=mix(vec3(.62,.45,.27),vec3(.42,.06,.04),step(abs(o.x-9.),1.5))*mix(.8,1.,rib); if(o.y<-7.) a=vec3(.16,.1,.08); float rim=pow(1.-max(dot(N,V),0.),3.); vec3 c=a*(uSky*(1.+.3*N.y)+uBounce*(.6-.4*N.y)+uSunCol*max(dot(N,uSun),0.))+uSunCol*rim*.35; if(o.y<-7.6&&o.y>-8.7&&fract(o.x*.8)>.5) c=vec3(3.,1.7,.6); gl_FragColor=vec4(haze(c,w),1.); ${TAIL} }`, { side: THREE.DoubleSide })); ship.visible = false; ship.frustumCulled = false; scene.add(ship);

// --- dust, smoke, flashes: one pool each for solid and glowing puffs
class Puffs { n: number; i = 0; a: THREE.InstancedBufferAttribute; b: THREE.InstancedBufferAttribute; mesh: THREE.Mesh;
  constructor(n: number, glow: boolean) { this.n = n; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); this.a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4).fill(-99), 4); this.b = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4); g.setAttribute('a', this.a); g.setAttribute('b', this.b); g.instanceCount = n;
    this.mesh = new THREE.Mesh(g, mat(`attribute vec4 a,b; varying vec2 q; varying float k,sd; varying vec3 w; varying float kind; void main(){ float t=(uTime-a.w)/b.y; k=t; kind=b.z; sd=b.w; q=position.xy; float s=b.x*(${glow ? '1.-.5*t' : '.45+.9*sqrt(max(t,0.))'}); if(t<0.||t>1.) s=0.; vec3 c=a.xyz; c.y+=tH(c.xz)+${glow ? '0.' : 't*b.x*.55'}; c.x+=t*${glow ? '0.' : '2.2'}; vec4 m=viewMatrix*vec4(c,1.); w=c; float an=sd*6.; m.xy+=mat2(cos(an),-sin(an),sin(an),cos(an))*q*s; gl_Position=projectionMatrix*m; }`,
      glow ? `varying vec2 q; varying float k,sd,kind; varying vec3 w; void main(){ float r=length(q); float f=exp(-r*r*5.)*(1.-r); if(f<=0.) discard; vec3 c=mix(vec3(1.,.62,.22),vec3(1.,.25,.08),kind); float d=length(w-cameraPosition); gl_FragColor=vec4(c*(f*3.+exp(-r*r*40.)*5.)*(1.-k)*exp(-d*.0016),1.); ${TAIL} }`
        : `varying vec2 q; varying float k,sd,kind; varying vec3 w; void main(){ float r=length(q); float n=fbm(q*1.6+sd*31.+k*.6); float f=smoothstep(1.,.15,r+(n-.5)*.9); f*=smoothstep(1.,.6,r)*smoothstep(0.,.08,k)*pow(1.-k,1.4); if(f<.01) discard; float sh=smoothstep(.3,.7,shadeRaw(w.xz)); vec3 V=normalize(w-cameraPosition); float bs=pow(max(dot(V,uSun),0.),3.); vec3 a=mix(vec3(.85,.62,.4),vec3(.2,.16,.16),kind); vec3 c=a*(uSky*.85+uSunCol*(.3+.7*bs)*(1.-sh*.9)); gl_FragColor=vec4(haze(c,w),f*mix(.5,.8,clamp(kind+step(6.,sd),0.,1.))); ${TAIL} }`, glow ? { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending } : { transparent: true, depthWrite: false })); this.mesh.frustumCulled = false; this.mesh.renderOrder = glow ? 4 : 3; scene.add(this.mesh); }
  add(x: number, h: number, y: number, size: number, life: number, kind = 0, at = U.uTime.value, sd = Math.random()) { const i = this.i++ % this.n; this.a.setXYZW(i, x, h, -y, at); this.b.setXYZW(i, size, life, kind, sd); this.a.needsUpdate = this.b.needsUpdate = true; }
  clear() { (this.a.array as Float32Array).fill(-99); this.a.needsUpdate = true; } }
const dust = new Puffs(480, false), glow = new Puffs(150, true);

// --- tracers
const TN = 260, tg = new THREE.InstancedBufferGeometry(); tg.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3)); tg.setIndex([0, 1, 2, 0, 2, 3]); const tP = new THREE.InstancedBufferAttribute(new Float32Array(TN * 4).fill(-99), 4), tE = new THREE.InstancedBufferAttribute(new Float32Array(TN * 4), 4); tg.setAttribute('a', tP); tg.setAttribute('b', tE); tg.instanceCount = TN; let ti = 0;
const trace = new THREE.Mesh(tg, mat(`attribute vec4 a,b; varying float q,s,k; void main(){ vec3 p=a.xyz,e=b.xyz; float L=length(e-p); float v=230.; float t=(uTime-a.w)*v; vec3 d=(e-p)/L; float h=min(t,L),l=max(0.,min(t-20.,L)); k=b.w; q=position.x; s=position.y; if(t<0.||t>L+20.){ gl_Position=vec4(2.,2.,2.,1.); return; } vec3 c=p+d*mix(l,h,q); vec3 sd=normalize(cross(d,c-cameraPosition)); float w=max(.09,length(c-cameraPosition)*.00075); gl_Position=projectionMatrix*viewMatrix*vec4(c+sd*s*w,1.); }`, `varying float q,s,k; void main(){ float f=q*q*(1.-abs(s)*.7); vec3 c=mix(vec3(3.,1.9,.7),vec3(4.2,.75,.22),k); gl_FragColor=vec4(c*f,1.); ${TAIL} }`, { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); trace.frustumCulled = false; trace.renderOrder = 5; scene.add(trace);
const tracer = (x: number, h: number, y: number, X: number, H: number, Y: number, foe: number, at = U.uTime.value) => { const i = ti++ % TN; tP.setXYZW(i, x, h, -y, at); tE.setXYZW(i, X, H, -Y, foe); tP.needsUpdate = tE.needsUpdate = true; };

// --- the sight: a brass bracket on the leading shadow's tip, and chevrons that show the first pull
const sightU = { uTip: { value: V3(0, 0, 0) }, uBase: { value: V3(0, 0, 0) }, uTo: { value: V3(0, 0, 0) }, uOn: { value: V3(1, 1, 0) } };
const sight = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 2, 24), mat(`varying vec2 p; uniform vec3 uTip,uBase; void main(){ vec2 d=normalize(uTip.xz-uBase.xz),r=vec2(-d.y,d.x); vec2 l=vec2(position.x*56.,position.y*56.); p=l; vec2 g=uTip.xz+r*l.x+d*l.y; gl_Position=projectionMatrix*viewMatrix*vec4(g.x,tH(g)+.35,g.y,1.); }`, `varying vec2 p; uniform vec3 uOn; void main(){ float r=length(p-vec2(0.,-15.)); float an=atan(p.x,p.y+15.); float arc=(1.-smoothstep(.14,.42,abs(r-19.)))*(1.-smoothstep(.74,.78,abs(an))); float tick=(1.-smoothstep(.2,.5,abs(p.x)))*step(4.6,p.y)*step(p.y,8.4+uOn.x); float g=exp(-abs(r-19.)*.5)*(1.-smoothstep(.5,1.,abs(an)))*.12; float a=(arc+tick+g)*(.5+.6*uOn.x)*uOn.y; if(a<.01) discard; gl_FragColor=vec4(vec3(1.4,.85,.3)*a,1.); ${TAIL} }`, { transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending }, sightU)); sight.frustumCulled = false; sight.renderOrder = 2; scene.add(sight);
const chev = new THREE.Mesh(new THREE.PlaneGeometry(1, 1, 1, 24), mat(`varying vec2 p; uniform vec3 uTip,uTo; void main(){ vec2 a=uTip.xz,b=uTo.xz,d=b-a; float L=length(d); d/=L; vec2 r=vec2(-d.y,d.x); p=vec2(position.x*12.,(position.y+.5)*L); vec2 g=a+r*p.x+d*p.y; gl_Position=projectionMatrix*viewMatrix*vec4(g.x,tH(g)+.4,g.y,1.); }`, `varying vec2 p; uniform vec3 uOn,uTip,uTo; void main(){ float L=length(uTo.xz-uTip.xz); float y=p.y+abs(p.x)*.75; float f=fract(y/9.-uTime*.9); float w=(1.-smoothstep(.13,.2,abs(f-.5)))*(1.-smoothstep(4.2,4.7,abs(p.x))); float fl=exp(-pow((p.y/L-fract(uTime*.62)*1.3)*3.2,2.)); float a=w*(.16+.95*fl)*smoothstep(0.,6.,p.y)*uOn.z; if(a<.01) discard; gl_FragColor=vec4(vec3(1.3,.85,.32)*a,1.); ${TAIL} }`, { transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending }, sightU)); chev.frustumCulled = false; chev.renderOrder = 2; scene.add(chev);

// --- per-frame
const phase = new Float32Array(N), head = new Float32Array(N), shown = new Float32Array(N); let idle = 0, toX = 0, toY = 0, frontX = 0, camY = -78, camX = 9, shake = 0, acc = 0, moving = 0, alShown = ARMY, inShown = 0, hint = 1, held = 0, ended = false, buzz = 0;
for (let i = 0; i < N; i++) phase[i] = i * 2.399 % 6.283;
const mix = (a: number, b: number, t: number) => a + (b - a) * t, sm = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function events() {
  let k = 0, f = 0; const S = sim, T = U.uTime.value;
  for (const e of S.events) {
    if (e.type === 'kill' || e.type === 'clash') { k++; if (k % 2 === 1 || k < 20) { let sx, sh, sy; const b = S.batts[(Math.random() * S.batts.length) | 0]; if (Math.random() < .5 && b.alive > 20) { const i = b.first + ((Math.random() * b.n0) | 0); sx = S.px[i]; sy = S.py[i]; sh = 2.6; } else { sx = [-52, -17, 17, 52][(Math.random() * 4) | 0] + (Math.random() - .5) * 9; sy = WALL_Y - 3; sh = 21; } const at = T + Math.random() * .08; tracer(sx, sh, sy, e.x + (Math.random() - .5) * 2, .8, e.y + (Math.random() - .5) * 2, 1, at); if (Math.random() < .6) glow.add(sx, sh, sy, 1.5 + Math.random() * 1.5, .1, .4, at); } if (Math.random() < .5) dust.add(e.x, .5, e.y, 1.7 + Math.random() * 1.2, .8); }
    else if (e.type === 'foe') { f++; if (Math.random() < .8) { const i = (Math.random() * ARMY) | 0; if (!S.state[i]) { const at = T + Math.random() * .08; tracer(S.px[i], 2.6, S.py[i], e.x + (Math.random() - .5) * 2, 1, e.y + (Math.random() - .5) * 2, 0, at); glow.add(S.px[i], 2.7, S.py[i] + 1, 1.8, .09, 0, at); } } if (Math.random() < .5) dust.add(e.x, .5, e.y, 1.8 + Math.random() * 1.4, .9); }
    else if (e.type === 'shell') { const h = 12 + Math.random() * 20; glow.add(e.x, h, e.y - 15, 9, .28, .3); for (let i = 0; i < 7; i++) dust.add(e.x + (Math.random() - .5) * 7, h + (Math.random() - .5) * 6, e.y - 17, 3 + Math.random() * 4, 1.6, Math.random() * .5, T, 9); tracer(17, 30, WALL_Y + 18, e.x, h, e.y, 1); shake = Math.max(shake, .5); snd.boom(.5); navigator.vibrate?.(18); }
    else if (e.type === 'break') { const s = S.structs[2]; towFull!.visible = false; towLow!.visible = towTop!.visible = true; shake = 1.6; snd.boom(1); navigator.vibrate?.([60, 40, 120]); for (let i = 0; i < 46; i++) { const a = Math.random() * 6.3, r = 8 + Math.random() * 20; dust.add(s.x + Math.cos(a) * r, Math.random() * 14, s.y - 8 + Math.sin(a) * r, 7 + Math.random() * 11, 2.6 + Math.random() * 3.4, Math.random() * .25, T + Math.random() * 1.6, 9); } const r = rng(seed + 8); for (let i = 0; i < 60; i++) { const a = r() * 6.3, d = 17 + Math.pow(r(), 1.6) * 18, z = 1 + r() * r() * 3.4; D.position.set(s.x + Math.cos(a) * d, 0, -(s.y + Math.sin(a) * d)); D.scale.set(z, z * .8, z); D.rotation.set(r() * 3, r() * 6, r()); D.updateMatrix(); rocks.setMatrixAt(RN + i, D.matrix); } rocks.instanceMatrix.needsUpdate = true; }
    else if (e.type === 'airship') snd.horn([73, 110], .1, 3);
    else if (e.type === 'link') snd.horn([196, 294], .06, 1.1);
    else if (e.type === 'win') { snd.horn([147, 220, 294, 370], .11, 3.4); shake = 1; navigator.vibrate?.([40, 60, 40, 60, 160]); }
    else if (e.type === 'lose') { snd.horn([110, 104, 65], .1, 3.5); navigator.vibrate?.(200); }
  }
  S.events.length = 0; if (k) snd.shots(k, false); if (f) snd.shots(f, true); buzz += k; if (buzz > 60) { buzz = 0; navigator.vibrate?.(14); }
}
function advance(dt: number) { acc += Math.min(dt, .066); while (acc >= DT) { acc -= DT; if (bot) bot(sim); sim.step(); tick(DT); } }
function tick(dt: number) { // everything drawn that must keep step with the rules
  U.uTime.value += dt; events(); const S = sim; let mv = 0;
  for (let i = 0; i < N; i++) { if (S.state[i]) continue; const v = Math.hypot(S.vx[i], S.vy[i]); if (v > 1.2) { const h = Math.atan2(S.vx[i], -S.vy[i]); let d = h - head[i]; d = Math.atan2(Math.sin(d), Math.cos(d)); head[i] += d * .2; if (i < ARMY) mv++; } shown[i] += (Math.min(1, v / 11) - shown[i]) * .15; phase[i] += dt * (2 + v * .95); }
  moving = mix(moving, mv / ARMY, .05); let fx = 0, fk = 0; for (let i = 0; i < ARMY; i += 24) if (!S.state[i] && S.py[i] > S.front - 24) { fx += S.px[i]; fk++; } if (fk) frontX = fx / fk;
  for (let k = 0; k < 4; k++) { const i = (Math.random() * N) | 0; if (!S.state[i] && Math.hypot(S.vx[i], S.vy[i]) > 5) dust.add(S.px[i], .6, S.py[i], 2.4 + Math.random() * 3.4, 1.5 + Math.random() * 1.6); }
  if (towTop?.visible) { const q = S.t - S.brokeT, a = Math.min(1.75, .2 * q * q + .02 * q), s = S.structs[2]; towTop.rotation.set(0, 0, -a * S.flip * .9); towTop.rotation.x = a * .5; towTop.position.set(s.x + a * 7 * S.flip, -q * q * 3.1, -s.y); if (q > 3.2) towTop.visible = false; }
  const fy = Math.min(150, Math.max(-78, (S.t < 1 ? 0 : S.front * .45 + S.mid * .55) - 108)); camY += ((S.over === 'win' ? 132 : Math.max(fy, -78)) - camY) * dt * (S.over ? .8 : .55); const s = S.structs[S.ref]; camX += ((S.ref === 1 && S.t < 6 ? 9 * S.flip : Math.max(-20, Math.min(20, frontX * .5 + s.x * .12))) - camX) * dt * .5; shake *= Math.exp(-dt * 1.9);
  idle = S.held ? 0 : idle + dt; const tpx = S.tip(); hint += ((!S.over && ((S.t < 14 && S.ref === 1 && S.front < 55) || idle > 3.5) && Math.hypot(tpx[0] - toX, tpx[1] - toY) > 16 ? 1 : 0) - hint) * dt * 3; if (S.ref === 1 && S.front < 55) { toX = -13 * S.flip; toY = 16; } else { toX = frontX; toY = S.front - 4; } held += ((S.held ? 1 : 0) - held) * dt * 9;
}
const c1 = new THREE.Color(), lerp3 = (o: THREE.Vector3, a: number[], b: number[], t: number) => o.set(mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)); void c1;
function sync() {
  const S = sim, T = U.uTime.value, m = S.mask, c = S.ceil; for (let i = 0; i < GW * GH; i++) { maskBuf[i * 2] = m[i] * 255; const q = c[i] * 3.984; maskBuf[i * 2 + 1] = q > 255 ? 255 : q; } maskTex.needsUpdate = true;
  const A = iA.array as Float32Array, B = iB.array as Float32Array; for (let i = 0, k = 0; i < N; i++, k += 4) { A[k] = S.px[i]; A[k + 1] = S.py[i]; A[k + 2] = head[i]; A[k + 3] = phase[i]; B[k] = shown[i]; B[k + 1] = Math.min(1, S.lit[i] * 2.5); B[k + 2] = S.state[i] === 1 ? S.t - S.dead[i] : S.state[i] === 2 ? -2 : -1; B[k + 3] = (i < ARMY ? 0 : 1) + ((i * .61803) % 1) * .98; } 
  if (S.over === 'win') { // the ranks form up under the walls they took
    let k = 0; for (let i = 0; i < ARMY && k < 1980; i++) { if (S.state[i] !== 2) continue; const c = k % 90, r = (k / 90) | 0, g = c < 30 ? -34 : c < 60 ? 0 : 34, u = Math.min(1, Math.max(0, (S.overT - .2 - (21 - r) * .05 - (i % 17) * .03) / 2.6)), e = u * u * (3 - 2 * u), j = i * 4; k++; if (u <= 0) continue;
      A[j] = mix(g * S.flip + ((i % 13) - 6) * .7, (c - 44.5) * 1.18, e); A[j + 1] = mix(WALL_Y - 1, WALL_Y - 5 - (21 - r) * 1.42, e); A[j + 2] = 0; A[j + 3] = S.t * 12 + i; B[j] = u < 1 ? 1 - e * .6 : .12 * Math.abs(Math.sin(S.t * 5 + i * .01)); B[j + 1] = 0; B[j + 2] = -1; } }
  iA.needsUpdate = iB.needsUpdate = true;
  for (let k = 0; k < FN; k++) { const i = flagOf[k], v = S.over === 'win' && S.state[i] === 2 && B[i * 4 + 2] === -1; fA.setXYZW(k, v ? A[i * 4] : S.px[i], v ? A[i * 4 + 1] : S.py[i], i < ARMY ? 0 : 1, S.state[i] && !v ? 0 : 1); } fA.needsUpdate = true;
  // light: one low sun ahead of us, amber going to ember as the day falls; the dark stays blue
  const el = Math.atan(1 / S.cot), day = Math.min(1, S.t / DAY), warm = Math.max(1 - sm(14, 42, el * 57.3), day * .9); U.uSun.value.set(-Math.sin(S.a) * Math.cos(el), Math.sin(el), -Math.cos(S.a) * Math.cos(el));
  U.uDisc.value.set(Math.max(-.2, Math.min(.2, S.a * .36)) * -1, -.034 + (el - .22) * .10);
  const dusk = S.over === 'lose' && S.t >= DAY - .1 ? sm(0, 2.5, S.overT) : 0, br = mix(4.3, 5.6, sm(12, 26, 40 - el * 57.3)) * (1 - dusk * .93);
  lerp3(U.uSunCol.value, [1, .78, .52], [1, .5, .2], warm).multiplyScalar(br); lerp3(U.uSky.value, [.2, .32, .6], [.2, .235, .5], warm).multiplyScalar(1.12 - dusk * .5); lerp3(U.uBounce.value, [.62, .4, .24], [.62, .3, .14], warm).multiplyScalar(1 - dusk * .8);
  lerp3(U.uHazeC.value, [.24, .25, .42], [.27, .16, .28], warm).multiplyScalar(1 - dusk * .7); lerp3(U.uHazeW.value, [.92, .6, .37], [1.35, .52, .19], warm).multiplyScalar(1 - dusk * .75);
  U.uWin.value = S.over === 'win' ? sm(0, 1.2, S.overT) : 0;
  const sx = Math.sin(T * 41) * shake * .5, sy = Math.sin(T * 53) * shake * .5; cam.position.set(camX + sx, 95 + sy, -camY); cam.rotation.set(-22.8 * Math.PI / 180, 0, 0); cam.updateMatrixWorld();
  const s = S.structs[S.ref], tp = S.tip(s); sightU.uTip.value.set(tp[0], 0, -tp[1]); sightU.uBase.value.set(s.x, 0, -s.y); sightU.uTo.value.set(toX, 0, -toY); sightU.uOn.value.set(held, S.over ? 0 : 1, hint); chev.visible = hint > .02;
  const Z = S.airship; ship.visible = Z.on; if (Z.on) { ship.position.set(Z.x, Z.alt + Math.sin(T * .7) * .6, -Z.y); ship.rotation.y = Z.v > 0 ? Math.PI : 0; }
  hud();
}
let hudT = -1, lastAl = '', lastIn = '';
function hud() {
  const S = sim, g = HOLD ? 1 : .2; alShown += (S.alive - alShown) * g; inShown += (S.inside - inShown) * g; if (Math.abs(alShown - S.alive) < 1) alShown = S.alive; if (Math.abs(inShown - S.inside) < 1) inShown = S.inside;
  const a = Math.round(alShown).toLocaleString('en-GB'), b = Math.round(inShown).toLocaleString('en-GB'); if (a !== lastAl) $('al').textContent = lastAl = a; if (b !== lastIn) $('in').textContent = lastIn = b;
  const q = Math.max(0, Math.ceil(DAY - S.t + S.overT)); if (q !== hudT) { hudT = q; $('d').textContent = String(q); $('d').style.color = q <= 15 ? '#ff9a5c' : ''; }
  $('t').style.opacity = S.touched || S.t > 3.5 ? '0' : '1';
  $('g').textContent = !S.touched ? 'Drag to move the sun' : 'Sunlight kills. Stay in the shade';   // two lines, gone once the crossing is under way
  $('g').style.opacity = S.over || (S.touched && S.t > 14) ? '0' : '1';
  if (S.over && !ended && S.overT > .5) { ended = true; $('eb').textContent = S.alive.toLocaleString('en-GB'); $('ei').textContent = S.over === 'win' ? 'came through the light' : S.t >= DAY ? `left, and the sun went down with ${S.inside.toLocaleString('en-GB')} inside` : 'left. You needed 2,000 to take the fortress'; $('e').style.opacity = '1'; }
}
function restart(next: boolean) { if (next) seed++; sim = new Sim(seed); bot = null; ended = false; $('e').style.opacity = '0'; camY = -78; camX = 9 * sim.flip; shake = 0; hint = 1; alShown = ARMY; inShown = 0; moving = 0; acc = 0; dust.clear(); glow.clear(); (tP.array as Float32Array).fill(-99); tP.needsUpdate = true; buildWorld(); scatter(); shown.fill(0); }
function size() { const w = innerWidth, h = innerHeight; R.setPixelRatio(dpr); R.setSize(w, h, false); cam.aspect = w / h; const fit = Math.max(1, .462 / cam.aspect); cam.fov = 2 * Math.atan(Math.tan(28 * Math.PI / 180) * Math.min(1.25, fit)) * 180 / Math.PI; cam.updateProjectionMatrix(); }
addEventListener('resize', size); size();

// --- touch: a relative drag anywhere. The thumb never has to be where the men are.
let pid = -1, lx = 0, ly = 0; const ray = new THREE.Raycaster(), nd = new THREE.Vector2();
const ground = (x: number, y: number): [number, number] => { nd.set(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2); ray.setFromCamera(nd, cam); const d = ray.ray.direction, o = ray.ray.origin, k = -o.y / Math.min(-.12, d.y); return [o.x + d.x * k, -(o.z + d.z * k)]; };
canvas.addEventListener('pointerdown', e => { snd.start(); if (sim.over) { if (sim.overT > .9) restart(sim.over === 'win'); return; } if (pid >= 0) return; pid = e.pointerId; try { canvas.setPointerCapture(pid); } catch { /* synthetic */ } lx = e.clientX; ly = e.clientY; bot = null; sim.grab(); });
canvas.addEventListener('pointermove', e => { if (e.pointerId !== pid || sim.over) return; const dx = e.clientX - lx, dy = e.clientY - ly; lx = e.clientX; ly = e.clientY;
  const tp = sim.tip(), v = V3(tp[0], 0, -tp[1]).project(cam), px = Math.min(innerWidth, Math.max(0, (v.x + 1) / 2 * innerWidth)), py = Math.min(innerHeight * .9, Math.max(innerHeight * .22, (1 - v.y) / 2 * innerHeight)), a = ground(px, py), b = ground(px + dx, py + dy); sim.drag((b[0] - a[0]) * 1.2, (b[1] - a[1]) * 1.2); });
const up = (e: PointerEvent) => { if (e.pointerId === pid) { pid = -1; sim.release(); } }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); addEventListener('contextmenu', e => e.preventDefault());

const render = () => { sync(); R.render(scene, cam); };
(window as unknown as { __lab: unknown }).__lab = { get sim() { return sim; }, step(dt: number, n: number) { for (let i = 0; i < n; i++) advance(dt); }, render, bot(n: string) { bot = BOTS[n]?.(seed) ?? null; }, restart, info: () => ({ calls: R.info.render.calls, tris: R.info.render.triangles }), elMaxAt };
if (!HOLD) { let last = performance.now(), slow = 0, fr = 0; R.setAnimationLoop(t => { const dt = Math.min(.1, (t - last) / 1000); last = t; advance(dt * (sim.over && sim.overT < 1.6 ? .45 : 1)); render(); snd.frame(moving, Math.abs(sim.aVel) + Math.abs(sim.cVel) * .5, sim.el); fr++; if (fr > 60) { slow = slow * .95 + (dt > .024 ? .05 : 0); if (slow > .6 && dpr > 1.1) { dpr = Math.max(1, dpr - .35); slow = 0; size(); } } }); }
