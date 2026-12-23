import * as THREE from 'three';
import { playFight } from './fight';
import type { Kind } from './rules';
const Q = new URLSearchParams(location.search), root = document.getElementById('game')!, FILM = Q.has('film');
const r = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: FILM }); r.toneMapping = THREE.NoToneMapping; r.outputColorSpace = THREE.LinearSRGBColorSpace; root.prepend(r.domElement);
const fit = () => { r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.setSize(root.clientWidth, root.clientHeight, false); }; fit(); addEventListener('resize', fit);
const no = { rifles: false, siege: false, light: false, bread: false };
const g = await playFight(r, root, (Q.get('fight') ?? 'bridge') as Kind, Number(Q.get('level') ?? 1), { ...no, siege: Q.has('siege') }, { first: true, bot: Q.has('bot') ? Number(Q.get('bot')) : undefined });
(window as unknown as { __w: unknown }).__w = g;
if (!FILM) { let last = performance.now(); r.setAnimationLoop((n) => { g.step((n - last) / 1000); last = n; g.draw(); }); }
