import * as THREE from 'three';
import type { Game } from '../game';
import { FAR } from '../map';
/* What the kitchen window shows, in grey: roofs, the gorge, Halden, the bald hill with its gun, and a red dot high beside it that nobody mentions */
export function vista(g: Game) {
  const o = new THREE.Group(), m = (c: number) => new THREE.MeshStandardMaterial({ color: c, roughness: 1 }), add = (x: THREE.BufferGeometry, c: number, at: [number, number, number]) => { const q = new THREE.Mesh(x, m(c)); q.position.set(...at); o.add(q); return q; }; add(new THREE.BoxGeometry(400, 1, 85), 0x8d927c, [0, -0.6, 64]); add(new THREE.BoxGeometry(700, 1, 520), 0x7f8a6a, [0, -0.6, 408]); add(new THREE.BoxGeometry(800, 2, 40), 0x515a55, [0, -50, 130]);
  for (let i = 0; i < 26; i++) { const n = Math.sin(i * 12.9898) * 43758.5453, r = n - Math.floor(n), far = i > 11; add(new THREE.BoxGeometry(8, far ? 7 : 5, 8), far ? 0x9b8f86 : 0xa09488, [-60 + (i % 13) * 13 + r * 5, far ? 3 : 1.5, far ? 175 + r * 60 : 45 + r * 40]); }
  const [hx, hy, hz] = FAR.hill, hill = add(new THREE.SphereGeometry(150, 40, 20), 0x9a9b7c, [hx, hy - 150 * 0.62, hz + 30]); hill.scale.y = 0.62; const gun = add(new THREE.CylinderGeometry(0.9, 1.4, 11, 10), 0x34383b, [FAR.gun[0], FAR.gun[1] + 3, FAR.gun[2]]); gun.rotation.x = -1.0; add(new THREE.BoxGeometry(7, 4, 6), 0x34383b, [FAR.gun[0], FAR.gun[1], FAR.gun[2] + 3]);
  const kite = new THREE.Mesh(new THREE.OctahedronGeometry(2.2), new THREE.MeshBasicMaterial({ color: 0xc41414 })); kite.scale.set(1, 1.3, 0.1); kite.position.set(...FAR.kite); kite.name = 'red_dot'; o.add(kite); const flash = new THREE.Mesh(new THREE.SphereGeometry(16, 16, 12), new THREE.MeshBasicMaterial({ color: 0xfff3d0, transparent: true, opacity: 0 })); flash.position.set(...FAR.gun); o.add(flash); hill.rotation.y = hx * 0; g.world.add(o); return { o, kite, flash, hy };
}
