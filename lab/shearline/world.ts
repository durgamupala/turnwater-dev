import * as THREE from 'three';
import { Sim, GW, GS, X0, S0, CELL, vnoise } from './sim.ts';

// ---- light: one low sun ahead and to the right, so everything is rimmed and throws a long shadow towards you
const AZ = 0.64, EL = 0.235;
export const SUN = new THREE.Vector3(Math.sin(AZ) * Math.cos(EL), Math.sin(EL), -Math.cos(AZ) * Math.cos(EL)).normalize();
const v3 = (v: THREE.Vector3) => `vec3(${v.x.toFixed(5)},${v.y.toFixed(5)},${v.z.toFixed(5)})`;
export const HAZE = /* glsl */`
const vec3 SUNDIR=${v3(SUN)};
vec3 hazeCol(vec3 d){ float s=max(dot(normalize(vec3(d.x,0.0,d.z)),normalize(vec3(SUNDIR.x,0.0,SUNDIR.z))),0.0); float c=max(dot(d,SUNDIR),0.0);
 vec3 cool=vec3(.20,.29,.50), warm=vec3(.95,.55,.31); vec3 h=mix(cool,warm,pow(s,3.0)*.72); return h+vec3(1.25,.70,.32)*(pow(c,10.0)*.45); }
vec4 hazeAt(vec3 cam,vec3 rel,float dens){ float d=length(rel); vec3 dir=rel/max(d,.001); d=d/(1.0+d/3600.0); float b=.0042; float k=dir.y*b*d; float f=abs(k)<.001?1.0:(1.0-exp(-k))/k;
 float a=dens*exp(clamp(-(cam.y+230.0)*b,-3.0,2.0))*f*max(0.0,d-22.0); return vec4(hazeCol(dir),1.0-exp(-a)); }
`;
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n varying vec3 vFogV;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n vFogV = mvPosition.xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG\n uniform vec3 fogColor; uniform float fogDensity; varying vec3 vFogV;\n${HAZE}\n#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG\n { vec3 fr=(vec4(vFogV,0.0)*viewMatrix).xyz; vec4 hz=hazeAt(cameraPosition,fr,fogDensity); gl_FragColor.rgb=mix(gl_FragColor.rgb,hz.rgb*fogColor,hz.a); }\n#endif`;

// tone mapping and output happen before the fog chunk in built-in materials, so do the fog in linear light first
for (const k of ['meshstandard', 'meshlambert', 'meshbasic'] as const) {
  const L = (THREE.ShaderLib as any)[k === 'meshstandard' ? 'standard' : k === 'meshlambert' ? 'lambert' : 'basic'];
  L.fragmentShader = L.fragmentShader.replace('#include <fog_fragment>', '').replace('#include <tonemapping_fragment>', '#include <fog_fragment>\n#include <tonemapping_fragment>');
}

function noiseTex(n: number) { // rgb = normal of a tiling fbm, a = height
  const h = new Float32Array(n * n), W = (x: number, m: number) => ((x % m) + m) % m;
  const lat = (ix: number, iy: number, m: number, k: number) => vnoise(W(ix, m) + 0.0001, W(iy, m) + 0.0001, k);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let v = 0, a = 0.5; for (let o = 0; o < 5; o++) { const m = 6 << o, u = x / n * m, w = y / n * m, i = Math.floor(u), j = Math.floor(w); let fx = u - i, fy = w - j; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
      v += a * ((lat(i, j, m, o) * (1 - fx) + lat(i + 1, j, m, o) * fx) * (1 - fy) + (lat(i, j + 1, m, o) * (1 - fx) + lat(i + 1, j + 1, m, o) * fx) * fy); a *= 0.55; }
    h[y * n + x] = v;
  }
  const d = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const g = (a: number, b: number) => h[W(b, n) * n + W(a, n)]; const dx = (g(x + 1, y) - g(x - 1, y)) * 11, dy = (g(x, y + 1) - g(x, y - 1)) * 11, i = (y * n + x) * 4; d[i] = 128 + dx * 127; d[i + 1] = 128 + dy * 127; d[i + 2] = h[y * n + x] * 255; d[i + 3] = 255; }
  const t = new THREE.DataTexture(d, n, n); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}

const CHUNK = 58; // rows
export class World {
  group = new THREE.Group(); sky: THREE.Mesh; far: THREE.Mesh; chunks: THREE.Mesh[] = [];
  data = new Uint8Array(GW * GS * 4); dat: THREE.DataTexture; nse = noiseTex(256); mat: THREE.MeshStandardMaterial; prevTouched: number[] = [];
  xs: number[] = [];
  constructor(loader: THREE.TextureLoader) {
    this.dat = new THREE.DataTexture(this.data, GW, GS); this.dat.magFilter = this.dat.minFilter = THREE.LinearFilter;
    for (const o of [330, 270, 220, 180, 152, 132, 119]) this.xs.push(-o); for (let i = 0; i < GW; i++) this.xs.push(X0 + i * CELL); for (const o of [119, 132, 152, 180, 220, 270, 330]) this.xs.push(o);
    const rock = loader.load('../shearline/rock_d.webp'); rock.wrapS = rock.wrapT = THREE.RepeatWrapping; rock.colorSpace = THREE.SRGBColorSpace; rock.anisotropy = 4;
    this.mat = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
    this.mat.onBeforeCompile = sh => {
      sh.uniforms.uDat = { value: this.dat }; sh.uniforms.uN = { value: this.nse }; sh.uniforms.uRock = { value: rock };
      const uv = `vec2((X.x-(${X0.toFixed(1)}))/${(CELL * GW).toFixed(1)}+${(0.5 / GW).toFixed(6)},(-X.z-(${S0.toFixed(1)}))/${(CELL * GS).toFixed(1)}+${(0.5 / GS).toFixed(6)})`;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\nuniform sampler2D uDat,uN; varying vec3 vWp; varying vec3 vBn; vec2 duv(vec3 X){return ${uv};}`)
        .replace('#include <begin_vertex>', `vec3 transformed=position; vec4 dd=texture2D(uDat,duv(position)); float inn=1.0-smoothstep(106.0,112.0,abs(position.x)); float ns=texture2D(uN,position.xz*.041).b-.5; transformed.y+=mix(.6,dd.r*4.0,inn)+(dd.g*2.6*(1.0+ns*2.4)+dd.b*ns*1.7)*inn; vWp=transformed; vBn=normal;`);
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nuniform sampler2D uDat,uN,uRock; varying vec3 vWp; varying vec3 vBn; vec2 duv(vec3 X){return ${uv};} vec3 gW; float gFlow; float gSnow; float gScar;`)
        .replace('#include <normal_fragment_maps>', `
 vec3 X=vWp; vec2 U=duv(X); vec4 d0=texture2D(uDat,U); vec2 e=vec2(1.4/${(CELL * GW).toFixed(1)},1.4/${(CELL * GS).toFixed(1)});
 float inn=1.0-smoothstep(104.0,110.0,abs(X.x));
 vec4 dl=texture2D(uDat,U-vec2(e.x,0.)),dr=texture2D(uDat,U+vec2(e.x,0.)),du=texture2D(uDat,U-vec2(0.,e.y)),dn=texture2D(uDat,U+vec2(0.,e.y));
 vec2 gd=vec2((dr.r-dl.r)*4.0+(dr.g-dl.g)*2.6,-((dn.r-du.r)*4.0+(dn.g-du.g)*2.6))/2.8*inn;
 float dist=length(X-cameraPosition); float churn=clamp(d0.g*2.2+d0.b,0.0,1.0)*inn; gFlow=clamp(d0.g*2.0,0.,1.)*inn;
 vec2 n1=texture2D(uN,X.xz*vec2(.021,.055)).rg*2.-1., n2=texture2D(uN,X.xz*vec2(.13,.21)+.3).rg*2.-1., n3=texture2D(uN,X.xz*.47).rg*2.-1.;
 float nearF=1.0/(1.0+dist*.012);
 vec2 g=n1*.20+n2*mix(.13,.85,churn)*(.35+.65*nearF)+n3*mix(.07,.9,churn)*nearF;
 vec3 bn=normalize(vBn); vec3 wn=normalize(vec3(bn.x/bn.y-gd.x-g.x,1.0,bn.z/bn.y-gd.y-g.y));
 float rk=texture2D(uN,X.xz*.017+X.y*.01).b; float thin=(1.0-smoothstep(.12,.55,d0.r*4.0))*inn;
 gScar=thin*(1.0-smoothstep(.45,.9,d0.b+gFlow)*.6);
 gSnow=smoothstep(.70,.80,bn.y+(rk-.5)*.42+(1.0-smoothstep(68.0,80.0,abs(X.x)))*.3); 
 gW=wn; normal=normalize((viewMatrix*vec4(wn,0.0)).xyz);`)
        .replace('#include <color_fragment>', `#include <color_fragment>`)
        .replace('#include <lights_physical_fragment>', `
 vec3 rc=(texture2D(uRock,X.xz*.07).rgb*.5+texture2D(uRock,vec2(X.x+X.z,X.y)*.045).rgb*.7)*vec3(1.0); rc=vec3(dot(rc,vec3(.33)))*vec3(.40,.43,.52)*1.05;
 float ao=.80+.36*texture2D(uN,X.xz*.09).b; vec3 snow=mix(vec3(.80,.86,.97),vec3(.90,.92,.97),churn)*mix(1.0,ao,.35+churn*.65);
 snow=mix(snow,mix(vec3(.20,.36,.62),vec3(.42,.58,.80),smoothstep(.3,.7,texture2D(uN,X.xz*vec2(.09,.016)).b)),gScar); diffuseColor.rgb=mix(rc,snow,gSnow);
#include <lights_physical_fragment>`)
        .replace('#include <emissivemap_fragment>', `
 { vec3 V=normalize(cameraPosition-X); vec3 H=normalize(V+SUNDIR); float cell=0.0; vec2 q=X.xz*11.0; vec2 id=floor(q); vec3 h3=fract(sin(vec3(dot(id,vec2(127.1,311.7)),dot(id,vec2(269.5,183.3)),dot(id,vec2(419.2,371.9))))*43758.5453);
   float tw=pow(max(dot(normalize(gW+(h3-.5)*1.5),H),0.0),420.0)*smoothstep(60.0,10.0,dist)*smoothstep(.38,.1,length(fract(q)-.5)); 
   float back=pow(max(dot(-V,SUNDIR),0.0),3.0); totalEmissiveRadiance+=gSnow*(vec3(2.6,2.0,1.4)*tw*1.5+vec3(.30,.16,.08)*back*.35); }`);
      // rough far-field shading would alias: specular off, it is snow
      sh.fragmentShader = sh.fragmentShader.replace('vec3 outgoingLight = totalDiffuse + totalSpecular + totalEmissiveRadiance;', 'vec3 outgoingLight = totalDiffuse + totalSpecular*.25 + totalEmissiveRadiance;');
    };
    const nx = this.xs.length;
    for (let c = 0; c * CHUNK < GS - 1; c++) {
      const rows = Math.min(CHUNK, GS - 1 - c * CHUNK) + 1, g = new THREE.BufferGeometry(), ix: number[] = [];
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(nx * rows * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(nx * rows * 3), 3));
      for (let j = 0; j < rows - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, d = a + nx, e = d + 1; if ((i + j) & 1) ix.push(a, b, d, b, e, d); else ix.push(a, b, e, a, e, d); }
      g.setIndex(ix); const m = new THREE.Mesh(g, this.mat); m.receiveShadow = true; this.chunks.push(m); this.group.add(m);
    }
    // sky
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(9000, 24, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { uN: { value: this.nse } },
      vertexShader: 'varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
      fragmentShader: `varying vec3 vD; uniform sampler2D uN; ${HAZE}
 void main(){ vec3 d=normalize(vD); float y=max(d.y,0.0); vec3 up=mix(vec3(.26,.38,.62),vec3(.07,.15,.36),smoothstep(0.0,.6,y)); vec3 h=hazeCol(d); vec3 c=mix(h,up,smoothstep(-.02,.30,d.y));
 vec2 p=d.xz/(y+.16); float n=texture2D(uN,p*.055+vec2(.1,.2)).b*.6+texture2D(uN,p*vec2(.21,.13)).b*.4; float cl=smoothstep(.40,.68,n)*smoothstep(.0,.10,y); float s=max(dot(d,SUNDIR),0.0);
 c=mix(c,vec3(.62,.50,.52)+vec3(1.5,.75,.30)*pow(s,5.0),cl*.62); c+=vec3(2.4,1.5,.75)*pow(s,60.0)*.8+vec3(14.,9.,5.)*smoothstep(.99955,.9998,s);
 gl_FragColor=vec4(c,1.0);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
 }` }));
    this.sky.frustumCulled = false; this.sky.renderOrder = -10; this.group.add(this.sky);
    this.far = this.buildFar(); this.group.add(this.far);
  }
  buildFar() {
    const nx = 140, nz = 110, P: number[] = [], C: number[] = [], ix: number[] = [];
    const ridge = (x: number, y: number) => { let v = 0, a = 1, f = 1, w = 1; for (let o = 0; o < 6; o++) { const n = 1 - Math.abs(vnoise(x * f + 31.7, y * f + 11.3, 60 + o) * 2 - 1); const q = n * n * w; v += q * a; w = Math.min(1, q * 1.6); a *= 0.5; f *= 2.05; } return v / 1.75; };
    const H = (x: number, z: number) => { const d = -z; const wind = 420 * Math.sin(d * 0.00075 + 0.6), val = Math.abs(x - wind * Math.min(1, d / 2500)); const fl = Math.min(1, Math.max(0, (val - 260) / 2300)); const k = fl * fl * (3 - 2 * fl) * (0.40 + 0.6 * Math.min(1, Math.max(0, (d - 1800) / 3800))); const farUp = Math.min(1, Math.max(0, (d - 5200) / 3000));
      return -520 + 40 * vnoise(x / 200, z / 200, 5) + ridge(x / 2100, z / 2100) * (1180 * Math.max(k, farUp * 0.92, 0.30 * Math.min(1, Math.max(0, (d - 1250) / 1200))) + 26); };
    for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const v = j / nz, d = 1060 + 9500 * Math.pow(v, 1.5), u = i / nx * 2 - 1, x = u * (700 + d * 0.72), z = -d; P.push(x, H(x, z), z); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i; ix.push(a, a + 1, a + nx + 1, a + 1, a + nx + 2, a + nx + 1); }
    g.setIndex(ix); g.computeVertexNormals(); void C;
    const m = new THREE.MeshLambertMaterial(); m.onBeforeCompile = sh => {
      sh.uniforms.uN = { value: this.nse };
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp; varying vec3 vBn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp=position; vBn=normal;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uN; varying vec3 vWp; varying vec3 vBn; float gMist;').replace('#include <emissivemap_fragment>','totalEmissiveRadiance+=vec3(.20,.16,.17)*gMist;')
        .replace('#include <normal_fragment_maps>', `vec2 g1=texture2D(uN,vWp.xz*.0016).rg*2.-1.; vec2 g2=texture2D(uN,vWp.xz*.0061).rg*2.-1.; vec3 bn=normalize(vBn); float alt=smoothstep(-470.0,-250.0,vWp.y); vec3 wn=normalize(bn+vec3(g1.x+g2.x*.8,0.0,g1.y+g2.y*.8)*(.12+.42*alt)); normal=normalize((viewMatrix*vec4(wn,0.)).xyz);
 float f1=texture2D(uN,vWp.xz*.0035).b,f2=texture2D(uN,vWp.xz*.03).b; float forest=(1.0-smoothstep(-330.0,-170.0,vWp.y+f1*160.0-60.0)); float rock=1.0-smoothstep(.62,.80,wn.y+(f2-.5)*.3);
 vec3 c=mix(vec3(.80,.85,.95),vec3(.075,.08,.115),rock*.9); diffuseColor.rgb=mix(c,vec3(.020,.036,.052)*(0.6+f2),forest);
 vec2 cw=vWp.xz*vec2(.00052,.00085); vec4 m1=texture2D(uN,cw),m2=texture2D(uN,cw*3.7+.2),m3=texture2D(uN,cw*11.0); float mh=m1.b*.6+m2.b*.28+m3.b*.12; float mist=1.0-smoothstep(-455.0,-385.0,vWp.y-(mh-.5)*190.0);
 vec3 mn=normalize(vec3((m1.rg*2.-1.)*.55+(m2.rg*2.-1.)*.45+(m3.rg*2.-1.)*.22,1.0).xzy); gMist=mist; normal=normalize(mix(normal,normalize((viewMatrix*vec4(mn,0.)).xyz),mist)); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.86,.86,.92),mist);`);
    };
    const me = new THREE.Mesh(g, m); me.frustumCulled = false; return me;
  }
  load(sim: Sim) {
    const nx = this.xs.length, all = new Float32Array(nx * GS);
    for (let j = 0; j < GS; j++) for (let i = 0; i < nx; i++) { const x = this.xs[i], s = S0 + j * CELL; const g = i - 7; all[j * nx + i] = g >= 0 && g < GW ? sim.H[j * GW + g] : sim.bed(x, s); }
    this.chunks.forEach((m, c) => {
      const p = m.geometry.attributes.position as THREE.BufferAttribute, n = m.geometry.attributes.normal as THREE.BufferAttribute, rows = p.count / nx;
      for (let r = 0; r < rows; r++) for (let i = 0; i < nx; i++) { const j = c * CHUNK + r, k = r * nx + i; p.setXYZ(k, this.xs[i], all[j * nx + i], -(S0 + j * CELL));
        const a = Math.max(0, i - 1), b = Math.min(nx - 1, i + 1), u = Math.max(0, j - 1), d = Math.min(GS - 1, j + 1);
        const gx = (all[j * nx + b] - all[j * nx + a]) / (this.xs[b] - this.xs[a]), gs = (all[d * nx + i] - all[u * nx + i]) / ((d - u) * CELL); const l = Math.hypot(gx, 1, gs); n.setXYZ(k, -gx / l, 1 / l, gs / l); }
      p.needsUpdate = n.needsUpdate = true; m.geometry.computeBoundingSphere(); m.geometry.boundingSphere!.radius += 6;
    });
    this.prevTouched.length = 0; sim.dirty = true; this.update(sim, true);
  }
  update(sim: Sim, full = false) {
    const D = this.data;
    if (sim.dirty || full) { for (let k = 0; k < GW * GS; k++) { D[k * 4] = sim.D[k] * 63.75; D[k * 4 + 2] = sim.rub[k] * 255; D[k * 4 + 3] = 255; if (full) D[k * 4 + 1] = 0; } sim.dirty = false; this.dat.needsUpdate = true; }
    if (this.prevTouched.length || sim.touched.length) { for (const k of this.prevTouched) if (!sim.flow[k]) { D[k * 4 + 1] *= 0.8; } for (const k of sim.touched) { const v = Math.min(255, sim.flow[k] * 80); D[k * 4 + 1] += (v - D[k * 4 + 1]) * 0.3; } const s = new Set(sim.touched); for (const k of this.prevTouched) if (D[k * 4 + 1] > 6) s.add(k); else D[k * 4 + 1] = 0; this.prevTouched = [...s]; this.dat.needsUpdate = true; }
  }
}
