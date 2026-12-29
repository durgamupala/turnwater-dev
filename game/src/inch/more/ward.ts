import { bed, high, inBed, TOP, WARD } from './hill';
import { Stage, TONE as C, V } from './stage';
/* The room at the top where four hands hold: who stands where, so that from your eyes you see her, the doctor's hands, and between them, through the window, the roof across the street */
export const F = high(TOP) + WARD.floor, YOU = { x: 0.9, z: 105.05, yaw: Math.PI + 0.5, pitch: -0.3 } as const, HEART = V(0.5, F + 0.92, 104.15), PERCH = V(-5.0, 0, 94.6);
export function ward(st: Stage, o: { sheet?: boolean; empty?: boolean } = {}) {
  const b = bed(st, 'nora_bed', 0.75, 104.15, { y: F, long: 1.45, wide: 0.75, turn: -Math.PI / 2, blanket: o.sheet ? 0xe6e3da : C.blue }); const nora = o.empty ? null : inBed(st, 'x_nora', b.o); if (o.sheet && nora) { nora.traverse((q) => { const m = q as { material?: unknown }; if (m.material) (m as { material: unknown }).material = st.mat(0xe6e3da); }); nora.scale.set(1.04, 1.02, 1); }
  st.who('x_doctor', 0.62, 103.15, 0); st.who('x_general', -0.72, 103.1, 0.35); st.who('x_nurse', 2.25, 104.75, -Math.PI / 2 - 0.4); st.box('tray_table', -0.55, 105.1, 0.5, 0.8, 0.4, C.white, { y: F }); st.box('dish', -0.55, 105.05, 0.2, 0.03, 0.2, C.iron, { y: F + 0.8, soft: true, round: true, kind: 'loose' }); for (let i = 0; i < 3; i++) st.box('towel' + i, -0.7, 105.2, 0.12, 0.025, 0.1, 0xdedbd1, { y: F + 0.8 + i * 0.025, soft: true }); for (const [i, x] of [-3.6, 3.4].entries()) bed(st, 'ward_bed' + i, x, 108.6, { y: F }); st.lamp(V(0.6, F + 2.6, 105.2), 6, 7, 0xfff0d8); return { b, nora };
}
