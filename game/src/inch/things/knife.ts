import * as THREE from 'three';
/* The bread knife: 30 cm, a steel blade with fine teeth, a beech handle with two brass pins. Long side y from the end of the handle to the point, the edge at +x, as moves/things.ts cutting() wants it. */
export function knife(): THREE.Group {
  const root = new THREE.Group(), steel = new THREE.MeshStandardMaterial({ color: 0xaeb2b4, metalness: 0.95, roughness: 0.3 }), wood = new THREE.MeshStandardMaterial({ color: 0x7a5231, roughness: 0.62 }), brass = new THREE.MeshStandardMaterial({ color: 0xb08d4a, metalness: 0.9, roughness: 0.38 });
  const s = new THREE.Shape(); s.moveTo(-0.011, 0); s.lineTo(-0.011, 0.15); s.quadraticCurveTo(-0.009, 0.182, 0.008, 0.19); for (let i = 0; i < 34; i++) { const y = 0.186 - i * 0.005; s.quadraticCurveTo(0.0135, y - 0.0012, 0.0118, y - 0.005); } s.lineTo(0.0118, 0); s.closePath();
  const blade = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: 0.0012, bevelEnabled: true, bevelSize: 0.0004, bevelThickness: 0.0003, bevelSegments: 1, curveSegments: 3 }), steel); blade.position.z = -0.0006;
  const h = new THREE.Shape(); h.moveTo(-0.0115, 0.004); h.lineTo(0.0115, 0.004); h.quadraticCurveTo(0.0155, -0.03, 0.0125, -0.06); h.quadraticCurveTo(0.012, -0.09, 0.0165, -0.108); h.quadraticCurveTo(0, -0.121, -0.0135, -0.108); h.quadraticCurveTo(-0.0125, -0.06, -0.0115, 0.004);
  const grip = new THREE.Mesh(new THREE.ExtrudeGeometry(h, { depth: 0.009, bevelEnabled: true, bevelSize: 0.0035, bevelThickness: 0.004, bevelSegments: 4, curveSegments: 10 }), wood); grip.position.z = -0.0045; root.add(blade, grip);
  for (const y of [-0.028, -0.08]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.0032, 0.0032, 0.0176, 14), brass); p.rotation.x = Math.PI / 2; p.position.set(0, y, 0); root.add(p); }
  root.traverse((o) => { o.castShadow = o.receiveShadow = true; }); root.userData.grip = new THREE.Vector3(0, -0.055, 0);
  /* its hard edge: a blade 2 mm thick, a handle with round sides */ const part = (x: number, y: number, z: number, hx: number, hy: number, hz: number, r: number) => { const a = Math.abs(x) - hx + r, b = Math.abs(y) - hy + r, c = Math.abs(z) - hz + r; return Math.min(Math.max(a, b, c), 0) + Math.hypot(Math.max(a, 0), Math.max(b, 0), Math.max(c, 0)) - r; };
  root.userData.away = (q: THREE.Vector3) => Math.min(part(q.x, q.y - 0.095, q.z, 0.0125, 0.095, 0.001, 0.0005), part(q.x, q.y + 0.055, q.z, 0.0165, 0.0625, 0.0085, 0.007)); return root;
}
