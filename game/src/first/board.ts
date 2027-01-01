import * as THREE from 'three';
import { block, put, tone, type Made } from './things';
/* A painted board over whatever sells something, or over a place where something is wanted: dark wood, gilt letters, readable from both sides. Its frame goes into `m`; the letters come back as a mesh of their own. */
export function board(m: Made, text: string, at: THREE.Vector3, /** which way it looks */ yaw: number, w = 1.0, h = 0.27): THREE.Object3D {
  const c = document.createElement('canvas'), W = c.width = 512, H = c.height = Math.round(512 * h / w), p = c.getContext('2d')!; p.fillStyle = '#26302f'; p.fillRect(0, 0, W, H); p.strokeStyle = '#a98a4c'; p.lineWidth = 5; p.strokeRect(9, 9, W - 18, H - 18); p.fillStyle = '#e3d2a4'; p.textAlign = 'center'; p.textBaseline = 'middle'; let z = H * 0.66; do { p.font = `700 ${z}px Georgia, serif`; z -= 3; } while (p.measureText(text).width > W - 60); p.fillText(text, W / 2, H * 0.53);
  /* worn by weather */ let r = text.length * 7919 + 11; const R = () => ((r = (r * 48271) % 2147483647) / 2147483647); for (let i = 0; i < 170; i++) { p.fillStyle = `rgba(${i % 2 ? '20,26,26' : '90,84,66'},${0.08 + 0.12 * R()})`; p.fillRect(R() * W, R() * H, 2 + R() * 26, 1 + R() * 2); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; const mt = new THREE.MeshStandardMaterial({ map: t, roughness: 0.85 }), o = new THREE.Group(); o.position.copy(at); o.rotation.y = yaw;
  const on = (g: THREE.BufferGeometry) => g.rotateY(yaw).translate(at.x, at.y, at.z); m.wood.push(on(tone(block(w + 0.05, h + 0.05, 0.03, 1, text.length), 0x2c2a24))); for (const e of [-1, 1]) m.wood.push(on(tone(put(block(w + 0.1, 0.03, 0.045, 1, e + 3), 0, e * (h / 2 + 0.03), 0), 0x7a6238)));
  for (const e of [0, 1]) { const f = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mt); f.position.z = e ? -0.0168 : 0.0168; f.rotation.y = e * Math.PI; f.receiveShadow = true; o.add(f); } return o;
}
