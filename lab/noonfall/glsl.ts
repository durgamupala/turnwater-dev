import { X0, Y0, GW, GH } from './sim.ts';
/** Shared by every material: one sun, one shade map, one haze. */
export const COMMON = /* glsl */`
precision highp float;
uniform vec3 uSun; uniform vec3 uSunCol; uniform vec3 uSky; uniform vec3 uBounce; uniform float uTime; uniform sampler2D uMask; uniform vec3 uHazeC; uniform vec3 uHazeW; uniform float uHazeK;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ return vn(p)*.5+vn(p*2.03+7.1)*.27+vn(p*4.1+3.7)*.15+vn(p*8.3+1.3)*.08; }
// ground height, xz = three.js plane. Gentle inside the valley, real dunes outside it.
float tH(vec2 p){ float e=smoothstep(66.,150.,abs(p.x))+smoothstep(330.,430.,-p.y); float a=sin(p.x*.055+sin(p.y*.031)*1.6)*sin(p.y*.043+1.3)*.8; return a+e*(sin(p.x*.021+p.y*.013)*7.+sin(p.x*.047-p.y*.029+2.)*3.5+7.); }
vec2 muv(vec2 p){ return vec2((p.x-(${X0.toFixed(1)}))/${GW.toFixed(1)},(-p.y-(${Y0.toFixed(1)}))/${GH.toFixed(1)}); }
float inb(vec2 u){ return step(0.,u.x)*step(u.x,1.)*step(0.,u.y)*step(u.y,1.); }
float shadeRaw(vec2 p){ vec2 u=muv(p); return texture2D(uMask,u).r*inb(u); }
// B-spline read of the rule grid: the same 0.5 line the soldiers obey, without the squares
float shadeAt(vec2 p){ vec2 sz=vec2(${GW.toFixed(1)},${GH.toFixed(1)}); vec2 u=muv(p); if(inb(u)<.5) return 0.; vec2 st=u*sz-.5; vec2 i=floor(st),f=st-i; vec2 w0=(1.-f)*(1.-f)*(1.-f)/6.,w1=(4.-6.*f*f+3.*f*f*f)/6.,w3=f*f*f/6.,w2=1.-w0-w1-w3; vec2 g0=w0+w1,g1=w2+w3; vec2 a=(i-.5+w1/g0+0.)/sz,b=(i+1.5+w3/g1)/sz;
 return (texture2D(uMask,vec2(a.x,a.y)).r*g0.x+texture2D(uMask,vec2(b.x,a.y)).r*g1.x)*g0.y+(texture2D(uMask,vec2(a.x,b.y)).r*g0.x+texture2D(uMask,vec2(b.x,b.y)).r*g1.x)*g1.y; }
float ceilAt(vec2 p){ vec2 u=muv(p); return texture2D(uMask,u).g*64.*inb(u); }
vec3 hazeCol(vec3 v){ float c=max(dot(normalize(v.xz),normalize(uSun.xz)),0.); return mix(uHazeC,uHazeW,pow(c,5.)*.8+.2*c); }
vec3 haze(vec3 col,vec3 wp){ vec3 v=wp-cameraPosition; float d=length(v); float k=1.-exp(-pow(max(d-150.,0.)*uHazeK,1.25)*exp(-max(wp.y,0.)*.011)); return mix(col,hazeCol(v/d),clamp(k,0.,.93)); }
`;
export const TAIL = `\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n`;
