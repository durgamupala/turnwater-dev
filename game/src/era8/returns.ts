import * as THREE from 'three';
import type { Look } from '../look';
// stub: replaced by the chapter build
export async function makeReturns(_renderer: THREE.WebGLRenderer, _look: Look) {
  const scene = new THREE.Scene(); const camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 1000);
  (window as any).__viewReady = 'returns';
  return { scene, camera, update: (_dt: number) => {} };
}
