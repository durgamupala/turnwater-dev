// Archive pictures (public/ui/relic_<id>.webp), drawn from the same frozen models the game loads. Not part of the
// build: tools/game/archive_thumbs.mjs imports it through the dev server.
import * as THREE from 'three';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import { loadModel, url } from '../assets';

let rig: { r: THREE.WebGLRenderer; env: THREE.Texture } | null = null;
export async function thumb(id: string, yaw = 35, elev = 14, size = 384): Promise<string> {
  if (!rig) {
    const r = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); r.setPixelRatio(1); r.toneMapping = THREE.AgXToneMapping; r.toneMappingExposure = 1.5;
    const pm = new THREE.PMREMGenerator(r); rig = { r, env: pm.fromEquirectangular(await new HDRLoader().loadAsync(url('sky/env_late_afternoon.hdr'))).texture };
  }
  const { r, env } = rig; r.setSize(size, size); r.setClearColor(0, 0);
  const m = await loadModel(id), s = new THREE.Scene(); s.environment = env; s.environmentIntensity = 0.5; s.add(m.root);
  const c = m.box.getCenter(new THREE.Vector3()), R = m.size.length() / 2, cam = new THREE.PerspectiveCamera(24, 1, R * 0.05, R * 40);
  const y = THREE.MathUtils.degToRad(yaw), e = THREE.MathUtils.degToRad(elev);
  const dir = new THREE.Vector3(Math.sin(y) * Math.cos(e), Math.sin(e), Math.cos(y) * Math.cos(e)), right = new THREE.Vector3(Math.cos(y), 0, -Math.sin(y));
  const key = new THREE.DirectionalLight(0xffd9a8, 5); key.position.copy(c).addScaledVector(dir, R * 2).addScaledVector(right, -R * 3).add(new THREE.Vector3(0, R * 3, 0)); key.target.position.copy(c);
  const rim = new THREE.DirectionalLight(0x9db8ff, 5); rim.position.copy(c).addScaledVector(dir, -R * 3).addScaledVector(right, R * 2).add(new THREE.Vector3(0, R * 2, 0)); rim.target.position.copy(c); s.add(key, key.target, rim, rim.target);
  // frame the model's own outline: fit the projected box corners to 84% of the picture
  let dist = R / Math.sin(THREE.MathUtils.degToRad(12)); const mid = c.clone();
  for (let k = 0; k < 4; k++) {
    cam.position.copy(mid).addScaledVector(dir, dist); cam.lookAt(mid); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
    const b = new THREE.Box2(), v = new THREE.Vector3(); m.root.traverse((o) => { const me = o as THREE.Mesh; if (!me.isMesh) return; const lod = o.parent as THREE.LOD; if (lod?.isLOD && lod.levels[0]?.object !== o) return;
      const p = me.geometry.attributes.position, st = Math.max(1, Math.floor(p.count / 4000)); for (let i = 0; i < p.count; i += st) { v.fromBufferAttribute(p, i).applyMatrix4(me.matrixWorld).project(cam); b.expandByPoint(new THREE.Vector2(v.x, v.y)); } });
    const w = b.getSize(new THREE.Vector2()), mc = b.getCenter(new THREE.Vector2()), half = Math.tan(THREE.MathUtils.degToRad(12)) * dist, up = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
    mid.addScaledVector(right, mc.x * half).addScaledVector(up, mc.y * half); dist *= Math.max(w.x, w.y) / 2 / 0.84;
  }
  cam.position.copy(mid).addScaledVector(dir, dist); cam.lookAt(mid); r.render(s, cam);
  return r.domElement.toDataURL('image/webp', 0.86);
}
