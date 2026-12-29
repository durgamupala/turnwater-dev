import * as THREE from 'three';
import { carve, type Block } from './knife';
import { Walls } from './walls';
/* The front of house s4, made from photographs of real old houses (CC0): its stone, its shutters and its plaster are what the camera saw, on a solid shape with real depth.
   It lies in the shade all morning, so its light is one picture of shade worked out beforehand (tools/game/inch_places/photofront). */
const X0 = 45.6, X1 = 53.2, FACE = -6.74, TOP = 9.6;
/** takes the old front out, before the piece is parted into houses. Its doorway, roof, cornice and pipes stay */
export function clearFront(m: THREE.Mesh) { const B = (x0: number, x1: number, y0: number, y1 = TOP, z1 = -6.2): Block => ({ lo: [x0, y0, -7.35], hi: [x1, y1, z1] }); carve(m, [B(X0 + 0.12, 48.665, 0.14, 3.2), B(50.135, X1 - 0.23, 0.14, 3.2), B(X0 + 0.12, 48.3, 3.2, 3.72), B(50.5, X1 - 0.23, 3.2, 3.72), B(X0 + 0.12, X1 - 0.23, 3.72), /* the old band beside the hood of the door */ B(48.3, 48.56, 3.2, 3.72), B(50.24, 50.5, 3.2, 3.72), B(48.56, 48.72, 0.14, 3.72, -6.7), B(50.08, 50.24, 0.14, 3.72, -6.7), /* beside the pipes only the wall goes */ B(X0 + 0.01, X0 + 0.12, 0.14, TOP, -6.65), B(X1 - 0.23, X1 - 0.01, 0.14, TOP, -6.65)]); 
  /* the band under the hood and the sides of the posts wore the old plaster: they are the same stone as the posts */ m.updateMatrixWorld(true); const P = m.geometry.getAttribute('position'), L = m.geometry.getAttribute('_layer'), v = new THREE.Vector3(); for (let i = 0; i < P.count; i++) { const l = L.getX(i); if (l !== 2 && l !== 3 && l !== 5) continue; v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); if (v.x > 48.5 && v.x < 50.3 && v.y > 0.1 && v.y < 3.75 && v.z > -6.76 && v.z < -6.4) L.setX(i, 17); } L.needsUpdate = true; }
export async function photoFront(W: Walls): Promise<THREE.Object3D> {
  const [g, map, shade, grain, pane] = await Promise.all([W.gltf.loadAsync('inch/photofront/front.glb'), W.ktx.loadAsync('inch/photofront/sheet.ktx2'), W.ktx.loadAsync('inch/photofront/shade.ktx2'), W.ktx.loadAsync('inch/photofront/grain.ktx2'), W.pane(0, 1, 0, 1, FACE, 1)]);
  map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8; shade.anisotropy = 2; grain.wrapS = grain.wrapT = THREE.RepeatWrapping; grain.anisotropy = 4; for (const t of [map, shade, grain]) W.keep(t);
  const o = g.scene, m = W.keep(new THREE.MeshBasicMaterial({ map })); o.position.set(X0, 0, FACE); o.name = 'photo_front_s4';
  m.onBeforeCompile = (s) => { s.uniforms.tShade = { value: shade }; s.uniforms.tGrain = { value: grain }; s.uniforms.uDay = { value: new THREE.Color(0.56, 0.555, 0.545) };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv1; varying vec2 vS; varying vec3 vAt, vN;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvS = uv1; vAt = position; vN = normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tShade, tGrain; uniform vec3 uDay; varying vec2 vS; varying vec3 vAt, vN;').replace('#include <map_fragment>', `#include <map_fragment>
{ float s = texture2D(tShade, vS).r; vec2 q = abs(vN.x) > 0.7 ? vAt.zy : abs(vN.y) > 0.7 ? vAt.xz : vAt.xy; float a = texture2D(tGrain, q * 2.0).r - 0.5, b = texture2D(tGrain, q * 0.61 + 0.3).r - 0.5; diffuseColor.rgb *= (1.0 + 0.34 * a + 0.22 * b) * s * s * uDay; }`); };
  o.traverse((q) => { const k = q as THREE.Mesh; if (!k.isMesh) return; W.keep(k.geometry); k.castShadow = k.receiveShadow = false; if (k.name.includes('glass')) k.material = pane.material; else k.material = m; }); return o;
}
