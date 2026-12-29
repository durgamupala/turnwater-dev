// The guard at the town wall: his rifle slanting before his chest, he shifts his weight and looks along the street
const g = await person('guard1', 'young', { x: -7.6, z: 0.8, yaw: Math.PI / 2 }), o = thing('rifle_1', things.makeRifle()); gun(g, o, { ahead: 0.31, l: 0.036, r: 0.04, thumb: -0.75 }); run(1.6); home(g);
await act('base', { loop: true }, async () => { see(g, V(20, 1.6, 3)); run(3); mv(g, 'look', 0.9, { speed: 0.85 }); run(6); see(g, V(20, 1.5, -12)); run(4); see(g, null); run(2); });
await act('no', {}, async () => { mv(g, 'talk'); run(4); });
