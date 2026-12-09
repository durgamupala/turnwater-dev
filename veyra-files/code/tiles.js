import { BIOME_RGB, B, classify } from './land.js';
import { faceDir, dirFace } from './sphere.js';
export const floorAt = (L, d) => { const h = L.height(d); return h < 0 && L.iceAt(d) ? 0.25 : h; };
export const faceEdge = (L) => L.R * Math.PI / 2;
export const maxLevel = (L, seg, spacing) => Math.max(5, Math.round(Math.log2(faceEdge(L) / (seg * spacing))));
export function tileData(L, key, S) {
    const R = L.R, [f, l, i, j] = key.split(':').map(Number), n = 1 << l, size = 2 / n, u0 = -1 + i * size, v0 = -1 + j * size, E = S + 3;
    const c = faceDir(f, u0 + size / 2, v0 + size / 2), cr = R + Math.max(0, L.height(c)), C = [c[0] * cr, c[1] * cr, c[2] * cr];
    const P = new Float64Array(E * E * 3), H = new Float32Array(E * E), dirs = new Array(E * E);
    for (let b = 0; b < E; b++)
        for (let a = 0; a < E; a++) {
            const k = b * E + a, d = faceDir(f, u0 + size * (a - 1) / S, v0 + size * (b - 1) / S);
            dirs[k] = d;
            const h = floorAt(L, d);
            H[k] = h;
            const r = R + h;
            P[k * 3] = d[0] * r;
            P[k * 3 + 1] = d[1] * r;
            P[k * 3 + 2] = d[2] * r;
        }
    const V = (S + 1) * (S + 1), SK = 4 * S + 4, NV = V + SK;
    const pos = new Float32Array(NV * 3), nor = new Float32Array(NV * 3), col = new Float32Array(NV * 3), mw = new Float32Array(NV * 4), wet = new Float32Array(NV), tuv = new Float32Array(NV * 2);
    const tm = size * Math.PI / 4 * R;
    let minH = 1e9;
    const put = (o, k, drop) => {
        const a = k % E, b = (k - a) / E, d = dirs[k], h = H[k];
        minH = Math.min(minH, h);
        pos[o * 3] = P[k * 3] - C[0] - d[0] * drop;
        pos[o * 3 + 1] = P[k * 3 + 1] - C[1] - d[1] * drop;
        pos[o * 3 + 2] = P[k * 3 + 2] - C[2] - d[2] * drop;
        const ax = P[(k + 1) * 3] - P[(k - 1) * 3], ay = P[(k + 1) * 3 + 1] - P[(k - 1) * 3 + 1], az = P[(k + 1) * 3 + 2] - P[(k - 1) * 3 + 2];
        const bx = P[(k + E) * 3] - P[(k - E) * 3], by = P[(k + E) * 3 + 1] - P[(k - E) * 3 + 1], bz = P[(k + E) * 3 + 2] - P[(k - E) * 3 + 2];
        let nx = by * az - bz * ay, ny = bz * ax - bx * az, nz = bx * ay - by * ax;
        const nl = Math.hypot(nx, ny, nz) || 1;
        nx /= nl;
        ny /= nl;
        nz /= nl;
        if (nx * d[0] + ny * d[1] + nz * d[2] < 0) {
            nx = -nx;
            ny = -ny;
            nz = -nz;
        }
        nor[o * 3] = nx;
        nor[o * 3 + 1] = ny;
        nor[o * 3 + 2] = nz;
        const slope = 1 - (nx * d[0] + ny * d[1] + nz * d[2]), t = L.tempAt(d), m = L.moistAt(d), rv = L.water(d), road = L.roadAt(d);
        const bi = h < 0 && L.iceAt(d) ? B.packice : classify(h, t, m, rv, h < 2 ? 1 : 3, L.nationAt(d).id, 0);
        let rgb = BIOME_RGB[bi];
        const jit = 0.92 + ((Math.sin(d[0] * 9100 * L.K + d[2] * 7300 * L.K) * 43758.5) % 1 + 1) % 1 * 0.16;
        if (bi === B.grass || bi === B.forest || bi === B.savanna) {
            const dry = Math.max(0, Math.min(1, (0.55 - m) * 2.5)) * 0.75;
            rgb = [rgb[0] + (0.5 - rgb[0]) * dry, rgb[1] + (0.46 - rgb[1]) * dry, rgb[2] + (0.31 - rgb[2]) * dry];
        }
        if (bi === B.taiga) {
            const cold = Math.max(0, Math.min(1, (4 - t) / 6));
            rgb = [rgb[0] * (1 - cold * 0.3) + cold * 0.2, rgb[1] * (1 - cold * 0.3) + cold * 0.22, rgb[2] * (1 - cold * 0.3) + cold * 0.24];
        }
        let gr = 0, sa = 0, ro = 0, sn = 0;
        if (bi === B.snow || bi === B.ice || bi === B.packice)
            sn = 1;
        else if (bi === B.desert || bi === B.beach || bi === B.salt || bi === B.sea || bi === B.deep)
            sa = 1;
        else if (bi === B.rock)
            ro = 1;
        else if (bi === B.savanna) {
            gr = 0.5;
            sa = 0.5;
        }
        else
            gr = 1;
        const steep = Math.max(0, Math.min(1, (slope - 0.12) / 0.14));
        gr *= 1 - steep;
        sa *= 1 - steep;
        sn *= 1 - steep * 0.7;
        ro = Math.max(ro, steep);
        if (steep > 0)
            rgb = [rgb[0] * (1 - steep) + 0.4 * steep, rgb[1] * (1 - steep) + 0.37 * steep, rgb[2] * (1 - steep) + 0.34 * steep];
        if (road > 0) {
            const r2 = Math.min(1, road);
            rgb = [rgb[0] * (1 - r2) + 0.42 * r2, rgb[1] * (1 - r2) + 0.37 * r2, rgb[2] * (1 - r2) + 0.3 * r2];
            sa = Math.max(sa, r2);
            gr *= 1 - r2;
        }
        let paved = 0;
        for (const sp of L.near(d, -70))
            if (sp.kind === 'town' || sp.kind === 'ntown' || sp.kind === 'village') {
                const md = R * Math.acos(Math.min(1, d[0] * sp.c[0] + d[1] * sp.c[1] + d[2] * sp.c[2]));
                paved = Math.max(paved, Math.max(0, Math.min(1, (sp.r - md) / (sp.r * 0.12))) * (sp.kind === 'village' ? 0.6 : 0.85));
            }
        if (paved > 0 && h > 0) {
            rgb = [rgb[0] * (1 - paved) + 0.47 * paved, rgb[1] * (1 - paved) + 0.44 * paved, rgb[2] * (1 - paved) + 0.39 * paved];
            gr *= 1 - paved;
            ro = Math.max(ro, paved * 0.55);
            sa = Math.max(sa, paved * 0.45);
        }
        col[o * 3] = rgb[0] * jit;
        col[o * 3 + 1] = rgb[1] * jit;
        col[o * 3 + 2] = rgb[2] * jit;
        mw[o * 4] = gr;
        mw[o * 4 + 1] = sa;
        mw[o * 4 + 2] = ro;
        mw[o * 4 + 3] = sn;
        wet[o] = h > 0 ? Math.max(0, Math.min(1, (rv - 0.25) * 3)) : 0;
        tuv[o * 2] = (u0 + size * (a - 1) / S) * tm / size;
        tuv[o * 2 + 1] = (v0 + size * (b - 1) / S) * tm / size;
    };
    for (let b = 0; b <= S; b++)
        for (let a = 0; a <= S; a++)
            put(b * (S + 1) + a, (b + 1) * E + a + 1, 0);
    const drop = tm / S * 1.5 + 2, edge = [];
    for (let a = 0; a <= S; a++)
        edge.push(a);
    for (let b = 1; b <= S; b++)
        edge.push(b * (S + 1) + S);
    for (let a = S - 1; a >= 0; a--)
        edge.push(S * (S + 1) + a);
    for (let b = S - 1; b >= 1; b--)
        edge.push(b * (S + 1));
    edge.forEach((g, z) => { const a = g % (S + 1), b = (g - a) / (S + 1); put(V + z, (b + 1) * E + a + 1, drop); });
    const idx = new Uint16Array(S * S * 6 + edge.length * 6);
    let q = 0;
    for (let b = 0; b < S; b++)
        for (let a = 0; a < S; a++) {
            const p0 = b * (S + 1) + a, p1 = p0 + 1, p2 = p0 + S + 1, p3 = p2 + 1;
            idx[q++] = p0;
            idx[q++] = p1;
            idx[q++] = p2;
            idx[q++] = p1;
            idx[q++] = p3;
            idx[q++] = p2;
        }
    for (let z = 0; z < edge.length; z++) {
        const g0 = edge[z], g1 = edge[(z + 1) % edge.length], s0 = V + z, s1 = V + (z + 1) % edge.length;
        for (const v of [g0, s0, g1, g1, s0, s1])
            idx[q++] = v;
    }
    let wpos = null, wworld = null, wdepth = null;
    if (minH < 0.6) {
        wpos = new Float32Array(V * 3);
        wworld = new Float32Array(V * 3);
        wdepth = new Float32Array(V);
        for (let b = 0; b <= S; b++)
            for (let a = 0; a <= S; a++) {
                const o = b * (S + 1) + a, k = (b + 1) * E + a + 1, d = dirs[k];
                wworld[o * 3] = d[0] * R;
                wworld[o * 3 + 1] = d[1] * R;
                wworld[o * 3 + 2] = d[2] * R;
                wpos[o * 3] = d[0] * R - C[0];
                wpos[o * 3 + 1] = d[1] * R - C[1];
                wpos[o * 3 + 2] = d[2] * R - C[2];
                wdepth[o] = L.iceAt(d) ? -5 : -L.height(d);
            }
    }
    return { key, c: C, pos, nor, col, mw, wet, tuv, idx, minH, wpos, wworld, wdepth };
}
export const tileBuffers = (T) => [T.pos, T.nor, T.col, T.mw, T.wet, T.tuv, T.idx, T.wpos, T.wworld, T.wdepth].filter(Boolean).map((a) => a.buffer);
export const patchLevel = (L) => Math.max(4, Math.round(Math.log2(faceEdge(L) / 64)));
export function patchOf(L, d) { const [f, u, v] = dirFace(d), n = 1 << patchLevel(L); return f + ':' + Math.min(n - 1, Math.max(0, Math.floor((u + 1) / 2 * n))) + ':' + Math.min(n - 1, Math.max(0, Math.floor((v + 1) / 2 * n))); }
export const patchCentre = (L, key) => { const [f, i, j] = key.split(':').map(Number), n = 1 << patchLevel(L); return faceDir(f, -1 + (i + 0.5) * 2 / n, -1 + (j + 0.5) * 2 / n); };
export function patchPlants(L, key, NATURE) {
    const [f, i, j] = key.split(':').map(Number), n = 1 << patchLevel(L), size = 2 / n, G = Math.max(4, Math.round(size * Math.PI / 4 * L.R / 7));
    const names = [], kind = [], dir = [], turn = [], sz = [];
    for (let b = 0; b < G; b++)
        for (let a = 0; a < G; a++) {
            let hsh = Math.imul(f * 7919 + i * G + a, 73856093) ^ Math.imul(j * G + b, 19349663) ^ Math.imul(L.S.seed, 83492791);
            hsh = Math.imul(hsh ^ (hsh >>> 13), 0x5bd1e995);
            hsh ^= hsh >>> 15;
            const r1 = ((hsh >>> 0) % 1000) / 1000, r2 = ((hsh >>> 10) % 1000) / 1000, r3 = ((hsh >>> 20) % 1000) / 1000;
            const p = faceDir(f, -1 + i * size + (a + 0.15 + r2 * 0.7) / G * size, -1 + j * size + (b + 0.15 + r3 * 0.7) / G * size);
            const h = L.height(p);
            if (h < 0.4 || L.roadAt(p) > 0.2 || L.near(p, -60).length)
                continue;
            const list = NATURE[L.biomeAt(p)];
            if (!list)
                continue;
            let acc = 0, pick = '';
            for (const [nm, w] of list) {
                acc += w;
                if (r1 < acc) {
                    pick = nm;
                    break;
                }
            }
            if (!pick)
                continue;
            let ki = names.indexOf(pick);
            if (ki < 0) {
                ki = names.length;
                names.push(pick);
            }
            kind.push(ki);
            dir.push(p[0], p[1], p[2]);
            turn.push(r2 * 6.283);
            sz.push(0.8 + r3 * 0.5);
        }
    return { key, names, kind: Uint8Array.from(kind), dir: Float64Array.from(dir), turn: Float32Array.from(turn), size: Float32Array.from(sz) };
}
