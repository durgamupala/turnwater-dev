import * as THREE from 'three';
import { makeOrbit } from '../planet/orbit';

// FLY ON's ending: first orbit. Veyra (the owner-approved planet render, src/planet/orbit.ts) seen from ~220 km over
// the night side, the lights of a wired planet below and the dawn terminator ahead; the sun breaks over the limb while
// the capsule drifts in the foreground. Planet units: radius 1. The capsule is drawn at 1e-5 units per metre
// (same on screen as a real capsule a few metres away; keeps depth precision for the planet).
export function makeOrbitEnd(capsule: THREE.Object3D | null) {
  const o = makeOrbit(); const group = new THREE.Group();
  for (const c of [...o.scene.children]) group.add(c);
  let U: Record<string, THREE.IUniform> | null = null;
  group.traverse((m) => { const sm = (m as THREE.Mesh).material as THREE.ShaderMaterial; if (!U && sm?.uniforms?.uCiv) U = sm.uniforms; });
  const R = Number(new URLSearchParams(location.search).get('oR') ?? 1.6);   // high first orbit: the planet's maps hold up from here (from 220 km the cloud map's texels showed)
  // over a lit-up coast at night (the brightest stretch of the lights map: u 0.156, v 0.57), heading east toward dawn
  const d0 = new THREE.Vector3(0.81, 0.218, 0.543).normalize(); const cam = d0.clone().multiplyScalar(R);
  const east = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), d0).normalize(), north = new THREE.Vector3().crossVectors(d0, east);
  const dip = Math.acos(1 / R);
  const sunGlow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({ uniforms: { uK: { value: 0 } }, transparent: true, depthWrite: false, depthTest: true, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv * 2.0 - 1.0; vec4 mv = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); mv.xy += position.xy * length(modelMatrix[0].xyz); gl_Position = projectionMatrix * mv; }',
    fragmentShader: `uniform float uK; varying vec2 vUv; void main(){ float r2 = dot(vUv, vUv); if (r2 > 1.0) discard; float a = atan(vUv.y, vUv.x);
      float rays = 0.5 + 0.5 * pow(abs(cos(a * 3.0)), 24.0) + 0.3 * pow(abs(cos(a * 7.0 + 0.4)), 40.0);
      vec3 c = vec3(1.0, 0.96, 0.9) * (exp(-r2 * 900.0) * 30.0 + exp(-r2 * 60.0) * 1.2 + exp(-r2 * 8.0) * 0.25 * rays) + vec3(1.0, 0.55, 0.25) * exp(-r2 * 3.0) * 0.08;
      gl_FragColor = vec4(c * uK, 1.0); }` }));
  sunGlow.frustumCulled = false; sunGlow.renderOrder = 6; group.add(sunGlow);
  const sunL = new THREE.DirectionalLight(0xfff4e6, 0); group.add(sunL, sunL.target);
  const earthshine = new THREE.HemisphereLight(0x0a0f1c, 0x1a1408, 0.4); group.add(earthshine);
  const cap = new THREE.Group(); group.add(cap);
  const K = 1e-5;   // planet units per capsule metre (drawn small and near: same picture, depth precision kept)
  if (capsule && new URLSearchParams(location.search).has('ocap')) { cap.scale.setScalar(K); cap.add(capsule); }   // off: up close the unpassed model reads plain (?ocap to see it)
  let t = 0;
  for (const m of group.children) { const g = (m as THREE.Mesh).geometry as THREE.SphereGeometry; if (g?.type === 'SphereGeometry') m.rotation.y = 0; }
  function update(dt: number, camera: THREE.PerspectiveCamera, look: { exposureEv: number }) {
    t += dt;
    const fwd0 = east.clone().multiplyScalar(Math.cos(0.5)).addScaledVector(north, Math.sin(0.5)).normalize();
    // the sun climbs over the limb ahead and the dawn line sweeps across the ground toward the capsule
    const e = THREE.MathUtils.lerp(-dip - 0.03, -dip + 0.06, THREE.MathUtils.smoothstep(t, 0.5, 12));
    const L = fwd0.clone().multiplyScalar(Math.cos(e)).addScaledVector(d0, Math.sin(e)).addScaledVector(new THREE.Vector3().crossVectors(fwd0, d0), innerWidth >= innerHeight ? 0.25 : 0.1).normalize();
    if (U) { U.uSun.value.copy(L); U.uCiv.value = 1; U.uOut.value = 0; U.uTime.value += dt; U.uRotP.value = 0; U.uRotC.value = 0; }
    camera.near = 2e-5; camera.far = 300; const a = innerWidth / innerHeight; camera.aspect = a; camera.fov = a >= 1 ? 44 : 68; camera.updateProjectionMatrix();
    const yaw = -0.16 + t * 0.004, pitch = -dip * (a >= 1 ? 0.8 : 0.57);   // portrait: less of the near night side, whose lights map texels would show as soft blocks
    const right0 = new THREE.Vector3().crossVectors(fwd0, d0).normalize();
    const fh = fwd0.clone().multiplyScalar(Math.cos(yaw)).addScaledVector(right0, Math.sin(yaw));
    const fwd = fh.multiplyScalar(Math.cos(pitch)).addScaledVector(d0, Math.sin(pitch)).normalize();
    camera.position.copy(cam); camera.up.copy(d0); camera.lookAt(cam.clone().add(fwd));
    const sunVis = THREE.MathUtils.smoothstep(e, -dip - 0.012, -dip + 0.02);
    sunGlow.position.copy(cam).addScaledVector(L, 60); sunGlow.scale.setScalar(60 * (a >= 1 ? 0.9 : 1.3));
    (sunGlow.material as THREE.ShaderMaterial).uniforms.uK.value = sunVis;
    sunL.position.copy(cam).addScaledVector(L, 1); sunL.target.position.copy(cam); sunL.intensity = 5 * sunVis;
    // the capsule: side-on, lower left, ~14 m off, slowly rolling; the sunrise rims it
    const right = new THREE.Vector3().crossVectors(fwd, d0).normalize(), up = new THREE.Vector3().crossVectors(right, fwd);
    cap.position.copy(cam).addScaledVector(fwd, 14 * K).addScaledVector(right, (a >= 1 ? -4.5 : -1.7) * K).addScaledVector(up, (a >= 1 ? -2.2 : -4.2) * K);
    cap.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), right.clone().multiplyScalar(-0.85).addScaledVector(up, 0.35).addScaledVector(fwd, 0.4).normalize()); cap.rotateY(t * 0.05);
    look.exposureEv = 0;
  }
  return { group, update };
}
