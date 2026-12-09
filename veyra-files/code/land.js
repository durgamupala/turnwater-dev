import { PLANET, radiusOf, scaleOf, norm, dot, cross, madd, add, mul, angle, faceDir, dirFace, fromLatLon, latOf, clamp, lerp, smooth, fbm, ridged, noise, rng, DEG } from './sphere.js';
export const BIOMES = ['deep', 'sea', 'packice', 'beach', 'desert', 'salt', 'savanna', 'grass', 'forest', 'rainforest', 'marsh', 'taiga', 'tundra', 'ice', 'rock', 'snow'];
export const B = Object.fromEntries(BIOMES.map((b, i) => [b, i]));
export const BIOME_RGB = [
    [0.02, 0.07, 0.12], [0.05, 0.16, 0.2], [0.78, 0.82, 0.86], [0.76, 0.69, 0.52], [0.78, 0.6, 0.4], [0.86, 0.84, 0.8], [0.6, 0.53, 0.31], [0.33, 0.4, 0.18],
    [0.16, 0.25, 0.1], [0.1, 0.2, 0.07], [0.27, 0.3, 0.17], [0.2, 0.25, 0.16], [0.45, 0.43, 0.33], [0.86, 0.9, 0.94], [0.42, 0.39, 0.36], [0.92, 0.94, 0.97],
];
export const ANCHORS = [
    { id: 'saahil', lat: 14, lon: 0, r: 0.36, lift: 2, rough: 30, wet: -0.4, era: 1, coast: true, kit: 1 },
    { id: 'velamar', lat: -22, lon: 50, r: 0.26, lift: -80, rough: 90, wet: 0.3, era: 2, coast: true, kit: 2 },
    { id: 'ashtar', lat: -36, lon: -26, r: 0.3, lift: 6, rough: 14, wet: 0.45, kit: 4 },
    { id: 'korra', lat: 50, lon: -62, r: 0.32, lift: 110, rough: 150, wet: 0.05, era: 3, kit: 3 },
    { id: 'qeyra', lat: 8, lon: 98, r: 0.34, lift: 14, rough: 18, wet: -0.55, era: 4, kit: 4 },
    { id: 'zeyth', lat: -48, lon: 124, r: 0.28, lift: 240, rough: 55, wet: -0.15, era: 5, kit: 5 },
    { id: 'ilva', lat: 36, lon: 152, r: 0.3, lift: 70, rough: 140, wet: 0.2, era: 6, kit: 6 },
    { id: 'brask', lat: 60, lon: 44, r: 0.26, lift: 110, rough: 220, wet: 0.2, kit: 3 },
    { id: 'tamsura', lat: -10, lon: -98, r: 0.34, lift: 70, rough: 160, wet: 0.5, kit: 5 },
    { id: 'oruma', lat: 22, lon: -142, r: 0.26, lift: 50, rough: 250, wet: 0.1, kit: 6 },
    { id: 'nhal', lat: -74, lon: 60, r: 0.46, lift: 50, rough: 60, wet: -0.1, era: 7, coast: true, kit: 7 },
    { id: 'lumora', lat: 78, lon: 168, r: 0.32, lift: 190, rough: 320, wet: -0.1, kit: 7 },
];
export const BENDS = [
    [14, 15, 11, 200, 70, 8, 140],
    [50, -62, 10, 0, 359, 4, 110],
];
export const NECKLACE = [14, 15, 22, 3];
export const FINDS = [
    { name: "Herders' camp", where: /desert|savanna|grass|tundra|salt/, r: 14, items: [[1, 'round_tent', 0, 0, 0, 0], [1, 'fire_pit', 5, 3, 0, 0], [1, 'water_skins', 3.5, -2, 1, 0], [1, 'firewood', 6.5, 0.5, 2, 0], [1, 'pen', -7, 4, 0.4, 0]] },
    { name: 'Old lookout', where: /grass|savanna|desert|rock|tundra|forest|taiga/, r: 10, items: [[1, 'lookout', 0, 0, 0.3, 0], [1, 'rope', 2.2, 1.5, 0, 0], [1, 'bench', -2, 2, 1.2, 0]] },
    { name: "Fishers' landing", where: /beach|grass|marsh|savanna|desert|tundra/, coast: true, r: 14, items: [[1, 'fish_rack', 0, 0, 0, 0], [2, 'boat_beached', 6, -3, 0.8, 0], [2, 'nets', -3, 3, 0.2, 0], [2, 'fish_baskets', 2.5, 3, 0, 0]] },
    { name: 'The deep well', where: /desert|savanna|salt|grass/, r: 10, items: [[1, 'trough', 0, 0, 0, 0], [1, 'jar', 1.4, 0.8, 0, 0], [1, 'jar_small', 1.8, -0.5, 0, 0], [1, 'shade', -4, 1, 0.5, 0]] },
    { name: 'A broken cart', where: /./, road: true, r: 9, items: [[3, 'handcart', 0, 0, 0.6, 0], [3, 'cart_wheels', 2.2, 1, 1.4, 0], [3, 'crates', -2, 1.5, 0.2, 0], [3, 'barrels', -1, -2, 0, 0]] },
    { name: "Charcoal burners' clearing", where: /forest|taiga|rainforest/, r: 12, items: [[3, 'coal', 0, 0, 0, 0], [3, 'timber', 4, 2, 0.5, 0], [1, 'firewood', -3, 2.5, 0, 0], [1, 'hide_tent', -5, -4, 0.8, 0]] },
    { name: 'Fallen stone house', where: /grass|savanna|desert|forest|tundra|rock|taiga/, r: 12, items: [[1, 'stone_hut', 0, 0, 0.4, 1], [1, 'pot_stones', 4, 3, 0, 0], [1, 'rocks', -4, 2, 1, 0]] },
    { name: 'Cape beacon', where: /beach|grass|rock|tundra|desert|savanna/, coast: true, r: 10, items: [[2, 'beacon', 0, 0, 0, 0], [2, 'anchor_stones', 3, 2, 0, 0], [2, 'tar_pot', -2.5, 1.5, 0, 0]] },
    { name: 'Granary on the plain', where: /grass|savanna/, r: 14, items: [[1, 'granary', 0, 0, 0.2, 0], [1, 'drying_racks', 7, 2, 0.4, 0], [1, 'sacks', -4, 3, 0, 0], [1, 'basket', -3, 4.5, 0, 0]] },
    { name: 'Cold kiln', where: /grass|savanna|desert|forest/, r: 10, items: [[1, 'kiln_hut', 0, 0, 0.7, 1], [1, 'firewood', 3.5, 2, 0, 0], [1, 'jar', -3, 2, 0, 0]] },
    { name: 'Mill on the stream', where: /grass|forest|taiga|marsh/, r: 12, items: [[3, 'mill', 0, 0, 0.3, 0], [3, 'timber', 6, 2, 0.2, 0], [3, 'sacks', -5, 3, 0, 0]] },
    { name: 'Signal house', where: /grass|savanna|desert|salt|tundra|forest/, road: true, r: 10, items: [[4, 'signal_box', 0, 0, 0.1, 1], [4, 'tele_pole', 5, 0, 0, 0], [4, 'tele_pole', -5, 0, 0, 0]] },
    { name: 'Dry derrick', where: /desert|salt|savanna/, r: 12, items: [[4, 'derrick', 0, 0, 0.5, 1], [4, 'drums', 4, 3, 0.2, 0], [4, 'pipes', -4, 2, 1.1, 0]] },
    { name: 'Cairn and stones', where: /rock|snow|tundra|taiga|ice|grass/, r: 8, items: [[1, 'rocks', 0, 0, 0, 0], [1, 'pot_stones', 2, 1, 0.5, 0], [1, 'rocks', -2.4, -1, 2, 0]] },
    { name: 'Fallen cargo drone', where: /./, r: 12, items: [[7, 'cargo_drone', 0, 0, 0.9, 1], [7, 'shards', 3.5, 2, 0, 0], [7, 'module_crate', -3, -2, 0.6, 0]] },
    { name: 'Wayside shelter', where: /./, road: true, r: 9, items: [[5, 'shelter', 0, 0, 0, 0], [5, 'bench', 2.6, 0.5, 0, 0], [5, 'sign_post', -2.5, 1.2, 0, 0], [5, 'bin', 3.6, -0.6, 0, 0]] },
    { name: 'Water tower on the line', where: /desert|salt|savanna|grass|tundra/, road: true, r: 10, items: [[4, 'water_tower', 0, 0, 0.3, 1], [4, 'track', 5, 0, 0, 0], [4, 'buffer_stop', 5, 4.5, 0, 0]] },
    { name: 'Reed huts by the water', where: /marsh|beach|rainforest|savanna/, r: 12, items: [[1, 'reed_hut', 0, 0, 0.2, 0], [1, 'reed_hut', 7, 2, 1.4, 1], [1, 'fish_rack', -4, 3, 0, 0], [1, 'mat_roll', 2, -3, 0, 0]] },
];
const N_OCEAN = 11;
const SEA_EPS = 0.02;
const Q = 400;
export class Land {
    constructor(S = PLANET, data, later = false) {
        this.plates = [];
        this.spots = [];
        this.roads = [];
        this.roadCells = new Map();
        this.index = new Map();
        this.S = S;
        this.R = radiusOf(S);
        this.N = S.grid;
        this.K = scaleOf(S);
        this.anchorDirs = ANCHORS.map((a) => fromLatLon(a.lat * DEG, a.lon * DEG));
        const r = rng(S.seed * 7 + 3);
        const tangent = (c) => { const t = norm(cross(c, [r() - 0.5, r() - 0.5, r() - 0.5])); return mul(t, 0.4 + r() * 0.6); };
        ANCHORS.forEach((a, i) => this.plates.push({ c: this.anchorDirs[i], drift: tangent(this.anchorDirs[i]), cont: true, a: i }));
        for (let k = 0, tries = 0; k < N_OCEAN && tries < 999; tries++) {
            const c = norm([r() * 2 - 1, r() * 2 - 1, r() * 2 - 1]);
            if (this.plates.some((p) => dot(p.c, c) > Math.cos(0.42)))
                continue;
            this.plates.push({ c, drift: tangent(c), cont: false, a: -1 });
            k++;
        }
        if (data)
            this.load(data);
        else if (!later)
            for (const _ of this.steps()) { }
    }
    static async make(S = PLANET, progress) {
        const L = new Land(S, undefined, true);
        let t0 = Date.now();
        for (const f of L.steps()) {
            if (Date.now() - t0 > 12) {
                progress === null || progress === void 0 ? void 0 : progress(f);
                await new Promise((ok) => setTimeout(ok, 0));
                t0 = Date.now();
            }
        }
        progress === null || progress === void 0 ? void 0 : progress(1);
        return L;
    }
    toData() { const { h, riv, temp, moist, nat, biome, flow, down, spots, roads } = this; return { h, riv, temp, moist, nat, biome, flow, down, spots, roads }; }
    load(D) { Object.assign(this, { h: D.h, riv: D.riv, temp: D.temp, moist: D.moist, nat: D.nat, biome: D.biome, flow: D.flow, down: D.down }); this.spots = []; this.index = new Map(); for (const s of D.spots)
        this.addSpot(s); this.roads = D.roads; this.indexRoads(); }
    idx(f, i, j) { return (f * this.N + j) * this.N + i; }
    cellOf(d) { const [f, u, v] = dirFace(d); const N = this.N; return this.idx(f, clamp(Math.floor((u + 1) / 2 * N), 0, N - 1), clamp(Math.floor((v + 1) / 2 * N), 0, N - 1)); }
    cellDir(c) { const N = this.N, f = Math.floor(c / (N * N)), r = c - f * N * N, j = Math.floor(r / N), i = r - j * N; return faceDir(f, (i + 0.5) / N * 2 - 1, (j + 0.5) / N * 2 - 1); }
    get cellKm2() { return 4 * Math.PI * this.R * this.R / (6 * this.N * this.N) / 1e6; }
    base(d) {
        const s = this.S.seed;
        const w = norm(madd(d, [fbm(d, 1.9, 4, s + 1), fbm(d, 1.9, 4, s + 2), fbm(d, 1.9, 4, s + 3)], 0.24));
        let c1 = -2, c2 = -2, i1 = 0, i2 = 0;
        for (let i = 0; i < this.plates.length; i++) {
            const c = dot(w, this.plates[i].c);
            if (c > c1) {
                c2 = c1;
                i2 = i1;
                c1 = c;
                i1 = i;
            }
            else if (c > c2) {
                c2 = c;
                i2 = i;
            }
        }
        let cont = 0, na = 0, best = 0;
        for (let i = 0; i < ANCHORS.length; i++) {
            const a = ANCHORS[i];
            const m = smooth(a.r * 1.62, a.r * 0.42, angle(w, this.anchorDirs[i]));
            if (m > best) {
                best = m;
                na = i;
            }
            cont = Math.max(cont, m);
        }
        const A = ANCHORS[na];
        let h = lerp(-140, 56, cont) + fbm(d, 3.1, 6, s + 9) * 175;
        h += best * (A.lift + A.rough * (ridged(d, 15, 5, s + 20 + na) - 0.42) * 2.1);
        h += Math.pow(smooth(0.74, 0.98, ridged(d, 5.5, 3, s + 60)), 2) * 250 * (1 - cont);
        {
            const [la, lo, rr, ww] = NECKLACE, a0 = Math.abs(angle(d, fromLatLon(la * DEG, lo * DEG)) - rr * DEG), k = smooth(ww * DEG, ww * DEG * 0.4, a0);
            if (k > 0)
                h = Math.max(h, lerp(h, 40 + 60 * fbm(d, 30, 3, s + 66), k * smooth(0.1, 0.35, noise(d[0] * 34, d[1] * 34, d[2] * 34, s + 67))));
        }
        if (A.id === 'velamar')
            h += best * (ridged(d, 26, 4, s + 61) - 0.55) * 160;
        const P = this.plates[i1], Qp = this.plates[i2];
        const conv = dot(madd(P.drift, Qp.drift, -1), norm(madd(Qp.c, P.c, -1)));
        const bw = Math.exp(-Math.pow((c1 - c2) / 0.035, 2));
        const land = smooth(-140, 30, h);
        if (conv > 0)
            h += bw * conv * (90 + 330 * ridged(d, 8, 5, s + 40)) * (0.25 + 0.75 * land);
        else
            h += bw * conv * 60;
        for (const [lat, lon, rho, from, to, wid, deep] of BENDS) {
            const cb = fromLatLon(lat * DEG, lon * DEG), a0 = angle(d, cb), rel = Math.abs(a0 - rho * DEG);
            if (rel > wid * DEG * 1.6)
                continue;
            const e = norm(cross([0, 1, 0], cb)), n = cross(cb, e), t = madd(d, cb, -dot(d, cb));
            let br = Math.atan2(dot(t, e), dot(t, n)) / DEG;
            if (br < 0)
                br += 360;
            const inArc = from <= to ? br >= from && br <= to : br >= from || br <= to;
            if (!inArc)
                continue;
            const edge = Math.min(Math.abs(((br - from + 540) % 360) - 180), Math.abs(((br - to + 540) % 360) - 180)), taper = smooth(0, 14, Math.min(edge, 14));
            const w = wid * (0.55 + 0.9 * fbm(d, 9, 4, s + 90)) * taper;
            h = Math.min(h, lerp(h, -deep, smooth(w * DEG, w * DEG * 0.35, rel)));
        }
        return [clamp(h, -320, 640), na];
    }
    *steps() {
        const N = this.N, C = 6 * N * N;
        const h0 = new Float32Array(C), nat = new Uint8Array(C), dirs = new Array(C);
        for (let c = 0; c < C; c++) {
            const d = this.cellDir(c);
            dirs[c] = d;
            const [h, na] = this.base(d);
            h0[c] = h;
            nat[c] = na;
            if ((c & 4095) === 4095)
                yield 0.65 * c / C;
        }
        const nb = new Int32Array(C * 8), du = 2 / N;
        for (let f = 0; f < 6; f++) {
            for (let j = 0; j < N; j++)
                for (let i = 0; i < N; i++) {
                    const c = this.idx(f, i, j);
                    let k = 0;
                    const u = (i + 0.5) / N * 2 - 1, v = (j + 0.5) / N * 2 - 1;
                    for (let dj = -1; dj <= 1; dj++)
                        for (let di = -1; di <= 1; di++) {
                            if (!di && !dj)
                                continue;
                            const ii = i + di, jj = j + dj;
                            nb[c * 8 + k++] = ii >= 0 && ii < N && jj >= 0 && jj < N ? this.idx(f, ii, jj) : this.cellOf(faceDir(f, u + di * du, v + dj * du));
                        }
                }
            yield 0.65 + 0.03 * f / 6;
        }
        const hf = Float32Array.from(h0), down = new Int32Array(C).fill(-1), seen = new Uint8Array(C), order = new Int32Array(C);
        let on = 0;
        const heap = new Int32Array(C), hk = new Float32Array(C);
        let hn = 0;
        const push = (c, k) => { let i = hn++; while (i > 0) {
            const p = (i - 1) >> 1;
            if (hk[p] <= k)
                break;
            heap[i] = heap[p];
            hk[i] = hk[p];
            i = p;
        } heap[i] = c; hk[i] = k; };
        const pop = () => { const top = heap[0]; const lc = heap[--hn], lk = hk[hn]; let i = 0; for (;;) {
            let m = 2 * i + 1;
            if (m >= hn)
                break;
            if (m + 1 < hn && hk[m + 1] < hk[m])
                m++;
            if (hk[m] >= lk)
                break;
            heap[i] = heap[m];
            hk[i] = hk[m];
            i = m;
        } heap[i] = lc; hk[i] = lk; return top; };
        for (let c = 0; c < C; c++)
            if (h0[c] < 0) {
                seen[c] = 1;
                push(c, h0[c]);
            }
        while (hn) {
            const c = pop();
            order[on++] = c;
            for (let k = 0; k < 8; k++) {
                const n = nb[c * 8 + k];
                if (seen[n])
                    continue;
                seen[n] = 1;
                hf[n] = Math.max(h0[n], hf[c] + SEA_EPS);
                down[n] = c;
                push(n, hf[n]);
            }
            if ((on & 32767) === 0)
                yield 0.68 + 0.08 * on / C;
        }
        const cellA = (128 / N) * (128 / N), A = new Float32Array(C).fill(cellA);
        for (let k = on - 1; k >= 0; k--) {
            const c = order[k];
            if (down[c] >= 0)
                A[down[c]] += A[c];
        }
        let cut = new Float32Array(C);
        for (let c = 0; c < C; c++)
            if (h0[c] >= 0 && A[c] > 6)
                cut[c] = Math.min(48, 7.5 * Math.log(A[c] / 6));
        for (let pass = 0; pass < 3; pass++) {
            const nx = Float32Array.from(cut);
            for (let c = 0; c < C; c++)
                for (let k = 0; k < 8; k++) {
                    const n = nb[c * 8 + k];
                    nx[c] = Math.max(nx[c], cut[n] * 0.55);
                }
            cut = nx;
        }
        yield 0.8;
        const h = new Float32Array(C);
        for (let c = 0; c < C; c++)
            h[c] = h0[c] < 0 ? h0[c] : Math.max(0.4, hf[c] - cut[c] * clamp(hf[c] / 25, 0.15, 1));
        for (let k = 0; k < on; k++) {
            const c = order[k], d = down[c];
            if (d >= 0 && h0[c] >= 0)
                h[c] = Math.max(h[c], Math.max(h[d], 0) + SEA_EPS);
        }
        const riv = new Float32Array(C), L0 = Math.log(28), L1 = Math.log(5000);
        for (let c = 0; c < C; c++)
            if (h0[c] >= 0 && A[c] >= 28)
                riv[c] = clamp((Math.log(A[c]) - L0) / (L1 - L0), 0, 1) * 0.8 + 0.2;
        const sd = new Float32Array(C).fill(1e9);
        const q = new Int32Array(C);
        let qh = 0, qt = 0;
        for (let c = 0; c < C; c++)
            if (h[c] < 0) {
                sd[c] = 0;
                q[qt++] = c;
            }
        while (qh < qt) {
            const c = q[qh++];
            for (let k = 0; k < 8; k++) {
                const n = nb[c * 8 + k];
                if (sd[n] > sd[c] + 1) {
                    sd[n] = sd[c] + 1;
                    q[qt++] = n;
                }
            }
        }
        yield 0.84;
        const temp = new Float32Array(C), moist = new Float32Array(C), bio = new Uint8Array(C), s = this.S.seed, sdk = 128 / N;
        for (let c = 0; c < C; c++) {
            const d = dirs[c], lat = Math.abs(latOf(d)), l01 = lat / (Math.PI / 2), hh = Math.max(0, h[c]);
            temp[c] = 30 - 52 * Math.pow(l01, 1.35) - 0.021 * hh + fbm(d, 4, 3, s + 70) * 3;
            const belt = 0.5 + 0.34 * Math.cos(6 * lat);
            moist[c] = clamp(belt * 0.62 + 0.42 * Math.exp(-sd[c] * sdk / 9) + ANCHORS[nat[c]].wet * smooth(0, 0.5, 1 - angle(d, this.anchorDirs[nat[c]]) / 0.6) * 0.5 + riv[c] * 0.25 + fbm(d, 5, 3, s + 80) * 0.12 - 0.1, 0, 1);
            bio[c] = classify(h[c], temp[c], moist[c], riv[c], sd[c], ANCHORS[nat[c]].id, hf[c] - h0[c]);
            if ((c & 32767) === 32767)
                yield 0.84 + 0.08 * c / C;
        }
        Object.assign(this, { h, riv, temp, moist, nat, biome: bio, flow: A, down });
        yield* this.places(sd);
    }
    field(F, d) {
        const N = this.N, [f, u, v] = dirFace(d), x = (u + 1) / 2 * N - 0.5, y = (v + 1) / 2 * N - 0.5;
        const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j;
        const at = (ii, jj) => ii >= 0 && ii < N && jj >= 0 && jj < N ? F[this.idx(f, ii, jj)] : F[this.cellOf(faceDir(f, (ii + 0.5) / N * 2 - 1, (jj + 0.5) / N * 2 - 1))];
        return lerp(lerp(at(i, j), at(i + 1, j), fx), lerp(at(i, j + 1), at(i + 1, j + 1), fx), fy);
    }
    height(d) {
        let h = this.field(this.h, d);
        const h0 = h, rv = this.field(this.riv, d), s = this.S.seed, k = this.K;
        const dry = (1 - smooth(0.05, 0.3, rv)) * smooth(-6, 3, h);
        const rough = clamp(0.25 + Math.max(0, h) / 260, 0.25, 1.3) * dry;
        h += (fbm(d, 190 * k, 4, s + 100) * 7 + noise(d[0] * 1500 * k, d[1] * 1500 * k, d[2] * 1500 * k, s + 101) * 0.45) * rough;
        if (k > 1.5)
            h += fbm(d, 30 * k, 3, s + 103) * 16 * clamp(0.2 + Math.max(0, h) / 220, 0.2, 1.2) * dry * smooth(1.5, 4.5, k);
        if (h0 > 0)
            h = Math.max(h, Math.min(h0, 0.6));
        if (rv > 0.12 && h > 0)
            h -= smooth(0.12, 0.45, rv) * 2.6;
        const road = this.roadAt(d);
        if (road > 0)
            h = lerp(h, Math.max(h, 0.6), road * 0.6);
        const b = this.index.get(this.qkey(d));
        if (b)
            for (const sp of b) {
                const m = this.R * angle(d, sp.c);
                if (m < sp.r + sp.sk)
                    h = lerp(h, sp.h, smooth(sp.r + sp.sk, sp.r, m));
            }
        return h;
    }
    qkey(d) { const R = this.R; return ((Math.floor(d[0] * R / Q) + 2048) * 4096 + Math.floor(d[1] * R / Q) + 2048) * 4096 + Math.floor(d[2] * R / Q) + 2048; }
    addSpot(sp) {
        this.spots.push(sp);
        const R = this.R, reach = sp.r + sp.sk + 90, n = Math.ceil(reach / Q), cx = Math.floor(sp.c[0] * R / Q), cy = Math.floor(sp.c[1] * R / Q), cz = Math.floor(sp.c[2] * R / Q);
        for (let i = -n; i <= n; i++)
            for (let j = -n; j <= n; j++)
                for (let k = -n; k <= n; k++) {
                    const x = (cx + i + 0.5) * Q, y = (cy + j + 0.5) * Q, z = (cz + k + 0.5) * Q;
                    const dx = Math.abs(x - sp.c[0] * R), dy = Math.abs(y - sp.c[1] * R), dz = Math.abs(z - sp.c[2] * R);
                    if (Math.max(dx, dy, dz) > reach + Q * 0.5 + 1)
                        continue;
                    if (Math.abs(Math.hypot(x, y, z) - R) > reach + Q)
                        continue;
                    const key = ((cx + i + 2048) * 4096 + cy + j + 2048) * 4096 + cz + k + 2048;
                    const l = this.index.get(key);
                    if (l)
                        l.push(sp);
                    else
                        this.index.set(key, [sp]);
                }
        return sp;
    }
    near(d, extra) { const out = [], b = this.index.get(this.qkey(d)); if (b)
        for (const s of b)
            if (dot(d, s.c) > Math.cos((s.r + 70 + extra) / this.R))
                out.push(s); return out; }
    around(d, m) {
        const R = this.R, n = Math.ceil(m / Q), cx = Math.floor(d[0] * R / Q), cy = Math.floor(d[1] * R / Q), cz = Math.floor(d[2] * R / Q), seen = new Set(), out = [];
        for (let i = -n; i <= n; i++)
            for (let j = -n; j <= n; j++)
                for (let k = -n; k <= n; k++) {
                    const b = this.index.get(((cx + i + 2048) * 4096 + cy + j + 2048) * 4096 + cz + k + 2048);
                    if (!b)
                        continue;
                    for (const s of b)
                        if (!seen.has(s)) {
                            seen.add(s);
                            if (R * angle(d, s.c) < m + s.r)
                                out.push(s);
                        }
                }
        return out;
    }
    water(d) { return this.field(this.riv, d); }
    tempAt(d) { return this.field(this.temp, d); }
    moistAt(d) { return this.field(this.moist, d); }
    biomeAt(d) { const c = this.cellOf(d); return BIOMES[classify(this.height(d), this.tempAt(d), this.moistAt(d), this.field(this.riv, d), this.h[c] < 0 ? 0 : 3, ANCHORS[this.nat[c]].id, 0)]; }
    nationAt(d) { return ANCHORS[this.nat[this.cellOf(d)]]; }
    iceAt(d) { return this.tempAt(d) < -7; }
    roadAt(d) {
        const ids = this.roadCells.get(this.cellOf(d));
        if (!ids)
            return 0;
        let best = 0;
        for (const k of ids) {
            const r = this.roads[k];
            const dist = this.R * segDist(d, r.a, r.b);
            best = Math.max(best, smooth(r.w * 0.5 + 1.2, r.w * 0.5, dist));
        }
        return best;
    }
    frameAt(c) { const ref = Math.abs(c[1]) > 0.95 ? [0, 0, 1] : [0, 1, 0]; const east = norm(cross(ref, c)); return [east, cross(c, east)]; }
    *places(sd) {
        const R = this.R, s = this.S.seed, r = rng(s * 13 + 5), C = this.h.length, t = clamp((this.K - 1) / 5, 0, 1), grow = 1 + 5 * t;
        const ok = (c, lo, hi) => this.h[c] >= lo && this.h[c] <= hi && this.riv[c] < 0.15;
        const flatness = (c) => { const d = this.cellDir(c); let m = 0; for (const k of [[0.004, 0], [-0.004, 0], [0, 0.004], [0, -0.004]]) {
            const [e, n] = this.frameAt(d);
            m += Math.abs(this.field(this.h, norm(add(d, add(mul(e, k[0] / this.K), mul(n, k[1] / this.K))))) - this.h[c]);
        } return m; };
        const put = (kind, d, na, rr, name, era = 0, h, tpl) => {
            const [east, north] = this.frameAt(d), A = ANCHORS[na], c = this.cellOf(d);
            const sp = { id: kind + this.spots.length, kind, nation: A.id, era, kit: era || A.kit, c: d, east, north, r: rr, h: h !== null && h !== void 0 ? h : Math.max(this.h[c], 2.5), seed: Math.floor(r() * 1e9), name, sk: kind === 'find' ? 10 + rr * 0.8 : 70 };
            if (tpl !== undefined)
                sp.tpl = tpl;
            return this.addSpot(sp);
        };
        const clear = (d, m) => this.around(d, m).length === 0;
        const seaDist = (c) => { let k = 0, x = c; while (x >= 0 && this.h[x] >= 0 && k < 60) {
            x = this.down[x];
            k++;
        } return k; };
        const heroR = lerp(165, 690, t), sea3 = Math.max(3, Math.round((heroR + 250) / (Math.sqrt(this.cellKm2) * 1000)));
        ANCHORS.forEach((A, na) => {
            if (!A.era)
                return;
            let best = -1, bs = -1e9;
            for (let c = 0; c < C; c++) {
                if (this.nat[c] !== na || !ok(c, 3, 220))
                    continue;
                const d = this.cellDir(c), a = angle(d, this.anchorDirs[na]);
                if (a > A.r * 0.9)
                    continue;
                const sdc = seaDist(c);
                let sc = -a * 30 - flatness(c) * 0.4 - Math.abs(this.temp[c] - 22) * 0.05;
                if (A.coast)
                    sc -= Math.abs(sdc - sea3) * 3;
                else
                    sc -= sdc < sea3 ? 6 : 0;
                if (sc > bs) {
                    bs = sc;
                    best = c;
                }
            }
            if (best >= 0)
                put('town', this.cellDir(best), na, heroR, TOWN_NAMES[A.id] || A.id, A.era);
        });
        yield 0.93;
        const nT = Math.round(17 * t), ntR = lerp(165, 400, t), per = new Array(ANCHORS.length).fill(0);
        for (let k = 0, tries = 0; k < nT && tries < 40000; tries++) {
            const na = (k + Math.floor(tries / 2000)) % ANCHORS.length, A = ANCHORS[na];
            if (per[na] >= 2)
                continue;
            const c = Math.floor(r() * C);
            if (this.nat[c] !== na || !ok(c, 3, 260))
                continue;
            const d = this.cellDir(c);
            if (angle(d, this.anchorDirs[na]) > A.r || flatness(c) > 14 || this.temp[c] < -6 || !clear(d, 2500 * t + 420))
                continue;
            put('ntown', d, na, ntR, (VILLAGE_PREFIX[A.id] || 'Ve') + TOWN_SUFFIX[Math.floor(r() * TOWN_SUFFIX.length)]);
            per[na]++;
            k++;
        }
        const want = [['village', 70, lerp(55, 180, t)], ['ruin', Math.round(45 * grow), 22], ['camp', Math.round(50 * grow), 16], ['wild', Math.round(60 * grow), 40]];
        for (const [kind, n, rr] of want) {
            for (let k = 0, tries = 0; k < n && tries < n * 80; tries++) {
                const c = Math.floor(r() * C);
                if (!ok(c, kind === 'wild' ? 1 : 2, kind === 'ruin' ? 520 : 300))
                    continue;
                const d = this.cellDir(c);
                if (kind !== 'wild' && this.temp[c] < -8 && ANCHORS[this.nat[c]].id !== 'nhal')
                    continue;
                if (!clear(d, (kind === 'village' ? 420 * (1 + t) : 300) + rr))
                    continue;
                k++;
                const A = ANCHORS[this.nat[c]];
                put(kind, d, this.nat[c], rr, (VILLAGE_PREFIX[A.id] || 'Ve') + SUFFIX[Math.floor(r() * SUFFIX.length)]);
            }
            yield 0.95;
        }
        const sett = this.spots.filter((p) => p.kind === 'town' || p.kind === 'ntown' || p.kind === 'village' || p.kind === 'camp');
        const joined = new Set(), reachM = 2600 * grow, cellM = Math.sqrt(this.cellKm2) * 1000;
        for (const a of sett) {
            const big = a.kind === 'town' || a.kind === 'ntown';
            const near = sett.filter((b) => b !== a).map((b) => [b, angle(a.c, b.c) * R]).filter(([, m]) => m < reachM * (big ? 1.6 : 1)).sort((x, y) => x[1] - y[1]).slice(0, big ? 4 : 2);
            for (const [b, m] of near) {
                const key = a.id < b.id ? a.id + b.id : b.id + a.id;
                if (joined.has(key))
                    continue;
                let dry = true;
                const n = Math.max(20, Math.ceil(m / (cellM * 0.5)));
                for (let i = 1; i < n; i++) {
                    const p = norm(add(mul(a.c, 1 - i / n), mul(b.c, i / n)));
                    if (this.field(this.h, p) < 0.8 || this.field(this.riv, p) > 0.6) {
                        dry = false;
                        break;
                    }
                }
                if (!dry)
                    continue;
                joined.add(key);
                this.roads.push({ a: a.c, b: b.c, w: big || b.kind === 'town' || b.kind === 'ntown' ? 6 : 4 });
            }
        }
        this.indexRoads();
        yield 0.96;
        const roadT = FINDS.map((f, i) => [f, i]).filter(([f]) => f.road);
        for (const rd of this.roads) {
            const m = angle(rd.a, rd.b) * R, side = norm(cross(rd.a, rd.b));
            let last = 0;
            for (let x = 200; x < m - 200; x += 250) {
                const p = norm(add(mul(rd.a, 1 - x / m), mul(rd.b, x / m)));
                if (this.around(p, 450).some((q) => q.kind !== 'wild')) {
                    last = x;
                    continue;
                }
                if (x - last < BEAT)
                    continue;
                for (const off of [30, -30, 45, -45, 60, -60]) {
                    const q = norm(madd(p, side, off / R)), c = this.cellOf(q);
                    if (this.h[c] < 1 || this.riv[c] > 0.3)
                        continue;
                    const bi = BIOMES[this.biome[c]], fit = roadT.filter(([f]) => f.where.test(bi));
                    if (!fit.length)
                        continue;
                    const [f, i] = fit[Math.floor(r() * fit.length)];
                    put('find', q, this.nat[c], f.r, f.name, 0, Math.max(this.height(q), 0.8), i);
                    last = x;
                    break;
                }
            }
        }
        yield 0.97;
        const landKm2 = this.landKm2(), want2 = Math.round(landKm2) - this.spots.filter((p) => p.kind === 'find').length;
        for (let k = 0, tries = 0; k < want2 && tries < want2 * 40; tries++) {
            const c = Math.floor(r() * C);
            if (!ok(c, 1, 560))
                continue;
            const d = norm(add(this.cellDir(c), mul(this.frameAt(this.cellDir(c))[0], (r() - 0.5) * cellM / R)));
            const bi = BIOMES[this.biome[c]], coast = sd[c] <= 2;
            const fit = FINDS.map((f, i) => [f, i]).filter(([f]) => f.where.test(bi) && (!f.coast || coast));
            if (!fit.length || !clear(d, 260))
                continue;
            const [f, i] = fit[Math.floor(r() * fit.length)];
            put('find', d, this.nat[c], f.r, f.name, 0, Math.max(this.height(d), 0.8), i);
            k++;
            if ((k & 511) === 511)
                yield 0.97 + 0.03 * k / Math.max(1, want2);
        }
    }
    landKm2() { let n = 0; for (let c = 0; c < this.h.length; c++)
        if (this.h[c] >= 0)
            n++; return n * this.cellKm2; }
    indexRoads() {
        this.roadCells = new Map();
        const R = this.R, cellM = Math.sqrt(this.cellKm2) * 1000;
        this.roads.forEach((rd, k) => {
            const m = angle(rd.a, rd.b) * R, steps = Math.ceil(m / (cellM / 3)) + 1, side = norm(cross(rd.a, rd.b));
            for (let t = 0; t <= steps; t++) {
                const p = norm(add(mul(rd.a, 1 - t / steps), mul(rd.b, t / steps)));
                for (const o of [0, 8, -8]) {
                    const c = this.cellOf(o ? norm(madd(p, side, o / R)) : p);
                    const l = this.roadCells.get(c);
                    if (!l)
                        this.roadCells.set(c, [k]);
                    else if (l[l.length - 1] !== k && !l.includes(k))
                        l.push(k);
                }
            }
        });
    }
    landing(d) {
        if (this.height(d) > 0.8)
            return d;
        const [e, n] = this.frameAt(d);
        for (let ring = 1; ring < 300; ring++)
            for (let k = 0; k < 24; k++) {
                const a = k / 24 * Math.PI * 2, rr = ring * 25 / this.R;
                const p = norm(add(d, add(mul(e, Math.cos(a) * rr), mul(n, Math.sin(a) * rr))));
                if (this.height(p) > 0.8)
                    return p;
            }
        return d;
    }
}
export const BEAT = 1500;
export function classify(h, t, m, rv, sd, nation, lake) {
    if (h < 0)
        return t < -7 ? B.packice : h < -40 ? B.deep : B.sea;
    if (nation === 'saahil')
        m = Math.min(m, 0.07 + m * 0.3);
    if (t < -9)
        return B.ice;
    if (h > 330 && t < 1)
        return B.snow;
    if (h > 300)
        return t < 3 ? B.snow : B.rock;
    if (lake > 3 && m > 0.45)
        return B.marsh;
    if (h < 3.5 && sd < 2 && rv < 0.3 && t > -2)
        return B.beach;
    if (t < 0)
        return B.tundra;
    if (t < 7)
        return m > 0.38 ? B.taiga : B.tundra;
    if (t < 19)
        return m < 0.24 ? (nation === 'qeyra' && h < 40 ? B.salt : B.desert) : m < 0.45 ? B.grass : B.forest;
    if (m < 0.26)
        return nation === 'qeyra' && h < 40 ? B.salt : B.desert;
    if (m < 0.42)
        return B.savanna;
    if (m < 0.62)
        return B.forest;
    return B.rainforest;
}
export function segDist(d, a, b) {
    const n = norm(cross(a, b));
    const off = dot(d, n);
    const p = norm(madd(d, n, -off));
    const ab = angle(a, b);
    if (angle(a, p) <= ab && angle(b, p) <= ab)
        return Math.abs(Math.asin(clamp(off, -1, 1)));
    return Math.min(angle(d, a), angle(d, b));
}
export const TOWN_NAMES = { saahil: 'The Meeting Sand', velamar: 'Lelamoor', korra: 'Brakrik', qeyra: 'Salt Pass', zeyth: 'Ithaze', ilva: 'Corvelle', nhal: 'Nhal launch site' };
const VILLAGE_PREFIX = { saahil: 'Aa', velamar: 'Lel', ashtar: 'Shath', korra: 'Kor', qeyra: 'Qir', zeyth: 'Zeth', ilva: 'Elv', brask: 'Skav', tamsura: 'Tamur', oruma: 'Orum', nhal: 'Nhe', lumora: 'Lum' };
const TOWN_SUFFIX = [' Vael', 'andir', 'ostra', 'imeth', 'aruun', 'ekkar', 'oland'];
const SUFFIX = ['een', 'ara', 'oth', 'ani', 'ul', 'esh', 'imar', 'uun', 'ella', 'ok'];
