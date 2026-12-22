import * as THREE from 'three';
// Dev only (never imported by the game): the last frame's scene-linear HDR and linear eye depth as base64, so a post
// or grade can be tried offline in seconds instead of a 60 s software render. tools/game/lab_frame.mjs --dump uses it.
export function dump(renderer: THREE.WebGLRenderer, look: any) {
  const rt = look.rt as THREE.WebGLRenderTarget, w = rt.width, h = rt.height;
  const b64 = (a: ArrayBufferView) => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); };
  const copy = (tex: THREE.Texture, expr: string) => {
    const t = new THREE.WebGLRenderTarget(w, h, { type: THREE.FloatType, depthBuffer: false }); const s = new THREE.Scene();
    s.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { t: { value: tex } }, depthTest: false, depthWrite: false, toneMapped: false,
      vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: `uniform sampler2D t; varying vec2 v; void main(){ gl_FragColor = ${expr}; }` })));
    const buf = new Float32Array(w * h * 4); renderer.setRenderTarget(t); renderer.render(s, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)); renderer.readRenderTargetPixels(t, 0, 0, w, h, buf); renderer.setRenderTarget(null); t.dispose(); return b64(buf); };
  return { w, h, ev: look.exposureEv, rgb: copy(rt.texture, 'texture2D(t, v)'), depth: copy(rt.depthTexture!, 'vec4(texture2D(t, v).x)') };
}
