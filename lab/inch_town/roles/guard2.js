// The guard before the church: his rifle slanting before his chest, he shifts his weight and looks along the street
const g = await person('guard2', 'young', { x: 71.5, z: -1.2, yaw: -Math.PI / 2 }), o = thing('rifle_2', things.makeRifle()); gun(g, o, { ahead: 0.31, l: 0.036, r: 0.04, thumb: -0.75 }); run(1.6); home(g);
await act('base', { loop: true }, async () => { see(g, V(45, 1.6, 3)); run(1.5); mv(g, 'look', 0.9, { speed: 0.85 }); run(9); see(g, V(45, 1.5, -12)); run(4); see(g, null); run(2); });
await act('no', {}, async () => { mv(g, 'talk'); run(4); });
