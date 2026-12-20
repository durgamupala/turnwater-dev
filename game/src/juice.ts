// Impact feedback for the big moments (engagement review, 20 Dec): a camera shake that decays, an optional screen
// flash (DOM, display colour, so exposure can't blow it out) and a short vibration where the phone allows it.
// Chapters call kick(); views call shake(camera, dtReal) right after they place the camera each frame.
import type * as THREE from 'three';
let amp = 0, rot = 0;
const flashEl = document.createElement('div');
Object.assign(flashEl.style, { position: 'fixed', inset: '0', pointerEvents: 'none', zIndex: '6', opacity: '0', transition: 'opacity .45s ease-out' });
const off = new URLSearchParams(location.search).has('shot');
/** strength 0..1; flash = CSS colour of a full-screen flash (omit for none) */
export function kick(strength: number, flash?: string) {
  if (off) return; const calm = document.documentElement.classList.contains('calm');   // Reduce motion (settings / OS): no shake, soft flash
  if (!calm) { amp = Math.max(amp, strength); rot = Math.max(rot, strength); }
  if (flash) { if (!flashEl.isConnected) document.body.append(flashEl); flashEl.style.transition = 'none'; flashEl.style.background = flash; flashEl.style.opacity = String(calm ? 0.2 : Math.min(0.85, 0.35 + strength * 0.5));
    requestAnimationFrame(() => requestAnimationFrame(() => { flashEl.style.transition = 'opacity .6s ease-out'; flashEl.style.opacity = '0'; })); }
  try { if (strength > 0.3) navigator.vibrate?.(Math.round(30 + strength * 90)); } catch { /* no haptics */ }
}
export function shake(camera: THREE.Camera, dt: number) {
  if (amp < 0.002) return; const r = () => Math.random() - 0.5;
  camera.position.x += r() * 0.16 * amp; camera.position.y += r() * 0.16 * amp; camera.position.z += r() * 0.16 * amp;
  camera.rotation.x += r() * 0.03 * rot; camera.rotation.z += r() * 0.02 * rot;
  amp *= Math.exp(-dt * 5); rot *= Math.exp(-dt * 6);
}
