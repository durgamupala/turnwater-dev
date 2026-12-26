/* What the gate plays. Every scene runs in the page: G.step(dt, look every so many steps, when) moves the clock. */
module.exports = {
  /** a whole street fight by a bot; the number is the seed */ fight: { run: async (G, seed) => { const { F } = G; F.place(F.wx(16.4), F.wz(-4.6), Math.PI / 2); await F.shoot({ site: F.SIX, bot: 'new', seed, armed: seed % 2 === 1 }); for (let i = 0; i < 1500 && F.fight.on && !F.fight.S.over; i++) await G.step(1 / 30, 8, (i / 30).toFixed(1)); } },
};
