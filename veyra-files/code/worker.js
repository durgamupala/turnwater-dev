import { Land } from './land.js';
import { tileData, tileBuffers, patchPlants } from './tiles.js';
import { layout } from './towns.js';
let L = null, NATURE = {};
const ctx = self;
ctx.onmessage = (e) => {
    const m = e.data;
    if (m.type === 'land' && m.data) {
        L = new Land(m.S, m.data);
        NATURE = m.NATURE || {};
    }
    else if (m.type === 'land') {
        const S = m.S;
        const l = new Land(S, undefined, true);
        let t = 0;
        for (const f of l.steps()) {
            const now = Date.now();
            if (now - t > 80) {
                ctx.postMessage({ type: 'progress', f });
                t = now;
            }
        }
        L = l;
        NATURE = m.NATURE || {};
        const D = l.toData();
        const copy = { ...D, h: D.h.slice(), riv: D.riv.slice(), temp: D.temp.slice(), moist: D.moist.slice(), nat: D.nat.slice(), biome: D.biome.slice(), flow: D.flow.slice(), down: D.down.slice() };
        ctx.postMessage({ type: 'land', data: copy }, [copy.h, copy.riv, copy.temp, copy.moist, copy.nat, copy.biome, copy.flow, copy.down].map((a) => a.buffer));
    }
    else if (m.type === 'tile' && L) {
        const T = tileData(L, m.key, m.seg);
        ctx.postMessage({ type: 'tile', T, gen: m.gen }, tileBuffers(T));
    }
    else if (m.type === 'layout' && L) {
        const sp = L.spots.find((s) => s.id === m.id);
        ctx.postMessage({ type: 'layout', id: m.id, Lo: sp ? layout(sp) : null });
    }
    else if (m.type === 'patch' && L) {
        const P = patchPlants(L, m.key, NATURE);
        ctx.postMessage({ type: 'patch', P }, [P.kind.buffer, P.dir.buffer, P.turn.buffer, P.size.buffer]);
    }
};
