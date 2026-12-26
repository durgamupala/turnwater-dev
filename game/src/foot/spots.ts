import * as THREE from 'three';
let map: THREE.CanvasTexture | null = null, geo: THREE.PlaneGeometry | null = null;
/** The soft dark place where a thing meets what it stands or lies on: `n` of them in a group, each one metre wide until it is scaled. They lie flat and never fight with the ground under them. */
export function darkSpots(n: number): THREE.Group {
  if (!map) { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, r = x.createRadialGradient(32, 32, 3, 32, 32, 31); r.addColorStop(0, 'rgba(10,8,8,.72)'); r.addColorStop(0.5, 'rgba(10,8,8,.4)'); r.addColorStop(1, 'rgba(10,8,8,0)'); x.fillStyle = r; x.fillRect(0, 0, 64, 64); map = new THREE.CanvasTexture(c); }
  geo ??= new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2); const g = new THREE.Group(); g.name = 'spots';
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0, map, transparent: true, depthWrite: false, fog: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -12 })); m.renderOrder = 1; g.add(m); } return g;
}
