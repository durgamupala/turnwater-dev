import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';

// Film look and the time powers on screen. Render (multisampled) -> ambient occlusion (strong devices) -> bloom ->
// tone map -> grade: contrast, warm highlights, cool shadows, vignette, grain; Freeze turns the world cold and still,
// Rewind tears colour channels and scans, Echo lifts amber.
const Grade = {
  uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uFreeze: { value: 0 }, uRewind: { value: 0 }, uEcho: { value: 0 }, uFade: { value: 0 }, uAspect: { value: 1 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: /* glsl */ `
uniform sampler2D tDiffuse; uniform float uTime, uFreeze, uRewind, uEcho, uFade, uAspect; varying vec2 vUv;
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main(){
  vec2 uv = vUv; vec2 c = uv - 0.5;
  // rewind: a sideways tear and channel split
  float tear = uRewind * (h(vec2(floor(uv.y * 90.0), floor(uTime * 24.0))) - 0.5) * 0.012;
  vec3 col;
  float ca = 0.0006 + uRewind * 0.008 + uFreeze * 0.002;
  col.r = texture2D(tDiffuse, uv + vec2(tear, 0.0) + c * ca).r;
  col.g = texture2D(tDiffuse, uv + vec2(tear, 0.0)).g;
  col.b = texture2D(tDiffuse, uv + vec2(tear, 0.0) - c * ca).b;
  // grade: gentle S-curve, warm highs, cool lows
  float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(col, col * col * (3.0 - 2.0 * col), 0.22);
  col *= mix(vec3(0.96, 0.99, 1.05), vec3(1.04, 1.0, 0.94), smoothstep(0.2, 0.8, l));
  col = mix(vec3(l), col, 1.08);
  // freeze: drained and cold, with a pale rim
  float lf = dot(col, vec3(0.3, 0.59, 0.11));
  float sat = max(col.r, max(col.g, col.b)) - min(col.r, min(col.g, col.b));
  float keep = smoothstep(0.25, 0.5, sat);           // the Walker's own marks (paths, arrows) keep their colour
  col = mix(col, (lf * lf * 0.9 + lf * 0.1) * vec3(0.8, 0.95, 1.15), uFreeze * 0.75 * (1.0 - keep));
  // rewind: sepia-teal and scanlines
  col = mix(col, vec3(lf) * vec3(0.7, 1.0, 0.98), uRewind * 0.7);
  col *= 1.0 - uRewind * 0.12 * step(0.5, fract(uv.y * 220.0 + uTime * 30.0));
  // echo: amber lift at the edges
  float r = length(c * vec2(uAspect, 1.0));
  col += vec3(0.9, 0.55, 0.15) * uEcho * smoothstep(0.35, 0.9, r) * 0.35;
  col += vec3(0.45, 0.7, 1.0) * uFreeze * smoothstep(0.45, 0.95, r) * 0.3;
  // vignette and film grain
  col *= 1.0 - smoothstep(0.45, 1.05, r) * 0.38;
  col += (h(uv * 731.0 + fract(uTime)) - 0.5) * 0.022;
  col = mix(col, vec3(0.027, 0.043, 0.078), uFade);
  gl_FragColor = vec4(col, 1.0);
}` };

export function makePost(renderer: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.PerspectiveCamera, high: boolean) {
  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  const rt = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType, samples: high ? 4 : 2 });
  const composer = new EffectComposer(renderer, rt);
  const rp = new RenderPass(scene, camera); composer.addPass(rp);
  let ao: GTAOPass | null = null;
  if (high) {
    ao = new GTAOPass(scene, camera, size.x, size.y); ao.output = GTAOPass.OUTPUT.Default;
    ao.updateGtaoMaterial({ radius: 0.6, distanceExponent: 1.4, thickness: 1.2, scale: 1.0, samples: 12 });
    ao.blendIntensity = 0.85; composer.addPass(ao);
  }
  const dbg = new URLSearchParams(location.search);
  const bloom = new UnrealBloomPass(new THREE.Vector2(size.x / 2, size.y / 2), 0.16, 0.18, 4.0); if (dbg.has('bloom')) composer.addPass(bloom); // off by default: the sky near the sun bloomed into a white haze over everything
  composer.addPass(new OutputPass());
  const grade = new ShaderPass(Grade); if (!dbg.has('nograde')) composer.addPass(grade);
  const u = grade.uniforms;
  function setSize(w: number, h: number) {
    composer.setSize(w, h); u.uAspect.value = w / h;
  }
  function setView(s: THREE.Scene, c: THREE.Camera) { rp.scene = s; rp.camera = c; if (ao) { ao.scene = s; ao.camera = c as THREE.PerspectiveCamera; } }
  return { composer, u, setSize, setView, render: (t: number) => { u.uTime.value = t; if (dbg.has('nopost')) renderer.render(rp.scene, rp.camera); else composer.render(); } };
}
export type Post = ReturnType<typeof makePost>;
