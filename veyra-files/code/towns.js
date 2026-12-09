import { kit } from './kits.js';
import { FINDS } from './land.js';
import { norm, add, mul, rng, angle } from './sphere.js';
export const frontOf = (yaw) => [Math.sin(yaw), Math.cos(yaw)];
export const yawFacing = (fx, fz) => Math.atan2(fx, fz);
const CELL = 12;
const ckey = (i, j) => (i + 4096) * 8192 + j + 4096;
export function solidsNear(Lo, x, z) { return Lo.cells.get(ckey(Math.floor(x / CELL), Math.floor(z / CELL))) || NONE; }
const NONE = [];
const NATURE = /palm|tamarisk|oak|bushes|cypress|street_tree|scrub|dune_grass|rocks|tree_pot|ossa_rocks/;
const ROOM_FOR = [[/cafe/, 'room_cafe'], [/clinic/, 'room_clinic'], [/school/, 'room_school'], [/workshop|smithy|foundry|mill|kiln|shed/, 'room_workshop'], [/hall|market|godown|loft|arcade/, 'room_hall'], [/./, 'room_home']];
const cache = new Map();
export const USABLE = /stall|kiosk|bench|cafe|water_seller|notice|fountain|cart|crate|barrel|well|trough|produce|sign|bin|shelter|planter|tank|drum|wagon|sacks|basket|jar|workbench|anvil|forge|pump|info_screen|charge|recycle|console|locker|rover|module|grinder|fish_rack|tripod|water_skins|firewood|pot_stones|mat_roll|hide_frame|rope/;
export const keepLayout = (id, Lo) => { if (!cache.has(id))
    cache.set(id, Lo); };
export const hasLayout = (id) => cache.has(id);
export function layout(sp) {
    const hit = cache.get(sp.id);
    if (hit)
        return hit;
    const r = rng(sp.seed), K = kit(sp.kit), items = [], solids = [], houses = [], lights = [], streets = [];
    const pick = (a) => a[Math.floor(r() * a.length)];
    const bigs = K.filter((p) => p.kind === 'b' && Math.max(p.w, p.d) <= 24 && !/landing_pad|monorail|track|tower_crane|transit_stop|fuel_line/.test(p.name));
    const props = K.filter((p) => p.kind === 'p' && !NATURE.test(p.name) && Math.max(p.w, p.d) < 6);
    const lamps = props.filter((p) => p.lamp), nature = K.filter((p) => NATURE.test(p.name) && !/tree_pot/.test(p.name));
    const rooms = K.filter((p) => p.kind === 'r');
    const place = (p, x, z, yaw, o = {}) => {
        const it = { piece: p.name, kit: sp.kit, x, z, yaw, s: 1, sink: 0, tilt: 0, kind: p.kind, ...o };
        items.push(it);
        if (p.lamp && !it.ruin)
            lights.push({ x, y: Math.max(0.6, p.h * 0.9), z });
        if (p.kind === 'b' && it.enter === undefined)
            solids.push({ x, z, hw: p.w / 2 * it.s, hd: p.d / 2 * it.s, yaw, h: Math.max(0.6, p.h * it.s - it.sink) });
        else if (p.kind === 'p' && (p.cover || /crate|barrel|cart|stall|kiosk|boat|tank|generator|container|rover/.test(p.name)))
            solids.push({ x, z, hw: Math.max(0.25, p.w / 2), hd: Math.max(0.25, p.d / 2), yaw, h: p.h });
        else if (p.kind === 'p' && NATURE.test(p.name) && p.h > 2.5)
            solids.push({ x, z, hw: 0.3, hd: 0.3, yaw: 0, h: p.h });
        return it;
    };
    const enterable = (p, x, z, yaw) => {
        const name = (ROOM_FOR.find(([re]) => re.test(p.name)) || ROOM_FOR[5])[1];
        const rm = rooms.find((q) => q.name === name) || rooms[0];
        if (!rm || rm.w > p.w - 0.6 || rm.d > p.d - 0.6 || p.h < 2.9)
            return false;
        const it = place(p, x, z, yaw, { enter: houses.length });
        place(rm, x, z, yaw, { enter: houses.length });
        const [fx, fz] = frontOf(yaw);
        houses.push({ x, z, w: rm.w, d: rm.d, yaw, room: rm.name, item: items.indexOf(it), door: { x: x + fx * p.d / 2, z: z + fz * p.d / 2, out: [fx, fz] } });
        walls(solids, x, z, p.w, p.d, yaw, p.h, houses.length - 1);
        walls(solids, x, z, rm.w, rm.d, yaw, 3, houses.length - 1);
        return true;
    };
    const street = (x0, z0, x1, z1, hw, every) => {
        const L = Math.hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / L, uz = (z1 - z0) / L;
        for (let t = 6; t < L - 4; t += every) {
            const n = Math.floor(t / every), side = n % 2 ? 1 : -1, px = x0 + ux * t - uz * (hw - 1.6) * side, pz = z0 + uz * t + ux * (hw - 1.6) * side;
            if (Math.hypot(px, pz) > sp.r - 6 || (Math.abs(px) < 16 && Math.abs(pz) < 16))
                continue;
            const use = props.filter((q) => USABLE.test(q.name)), p = lamps.length && n % 2 ? pick(lamps) : r() < 0.75 && use.length ? pick(use) : r() < 0.5 && props.length ? pick(props) : nature.length ? pick(nature) : null;
            if (p)
                place(p, px, pz, Math.atan2(ux, uz) + (side > 0 ? Math.PI / 2 : -Math.PI / 2));
        }
    };
    if (sp.kind === 'town' || sp.kind === 'ntown') {
        const LOT = 26, PITCH = 62, R = sp.r - 8, nL = Math.floor(R / PITCH), hwOf = (k) => (k === 0 ? 7 : 5);
        const at = [];
        for (let k = -nL - 1; k <= nL; k++) {
            const a0 = k * PITCH + hwOf(k) + LOT / 2, a1 = (k + 1) * PITCH - hwOf(k + 1) - LOT / 2;
            for (const v of [a0, a1])
                if (Math.abs(v) < R)
                    at.push(v);
        }
        for (let k = -nL; k <= nL; k++) {
            const c = k * PITCH, half = Math.sqrt(Math.max(0, R * R - c * c));
            if (half < 20)
                continue;
            streets.push({ along: 'z', at: c, hw: hwOf(k), from: -half, to: half }, { along: 'x', at: c, hw: hwOf(k), from: -half, to: half });
        }
        const near = (v) => { const k = Math.round(v / PITCH); return [k * PITCH, Math.abs(v - k * PITCH)]; };
        for (const x of at)
            for (const z of at) {
                if (Math.hypot(x, z) > R - 10)
                    continue;
                if (Math.abs(x) < 16 && Math.abs(z) < 16)
                    continue;
                const p = pick(bigs);
                if (!p)
                    break;
                const [lx, dx] = near(x), [lz, dz] = near(z);
                const yaw = dx <= dz ? yawFacing(Math.sign(lx - x), 0) : yawFacing(0, Math.sign(lz - z));
                if (r() < 0.3 && enterable(p, x, z, yaw))
                    continue;
                place(p, x, z, yaw + (r() - 0.5) * 0.06);
            }
        for (const st of streets) {
            const every = st.hw > 6 ? 11 : 15;
            if (st.along === 'z')
                street(st.at, st.from, st.at, st.to, st.hw, every);
            else
                street(st.from, st.at, st.to, st.at, st.hw, every);
        }
        const mid = K.find((p) => /fountain|fire_pit|beacon|great_dish|crystal_spire/.test(p.name));
        if (mid)
            place(mid, 0, 0, 0);
        for (let k = 0; k < 6 && nature.length; k++) {
            const a = k / 6 * Math.PI * 2;
            place(pick(nature), Math.cos(a) * 8.5, Math.sin(a) * 8.5, r() * 6.28);
        }
    }
    else if (sp.kind === 'village' || sp.kind === 'camp') {
        const n = sp.kind === 'camp' ? 3 + Math.floor(r() * 3) : 4 + Math.floor(r() * 4);
        const pool = sp.kind === 'camp' ? kit(1).filter((p) => /tent|windbreak|shade/.test(p.name)) : bigs.filter((p) => Math.max(p.w, p.d) < 16);
        let entered = 0;
        for (let k = 0; k < n && pool.length; k++) {
            const a = k / n * Math.PI * 2 + r() * 0.4, d = 14 + r() * (sp.r - 26), x = Math.cos(a) * d, z = Math.sin(a) * d, yaw = Math.atan2(-x, -z);
            const p = pick(pool);
            const kk = sp.kind === 'camp' ? 1 : sp.kit;
            if (sp.kind === 'village' && !entered && enterable(p, x, z, yaw)) {
                entered++;
                continue;
            }
            const it = place(p, x, z, yaw);
            it.kit = kk;
        }
        if (sp.kind === 'camp')
            lights.push({ x: 0, y: 0.8, z: 0 });
        const K1 = sp.kind === 'camp' ? kit(1) : K;
        const fire = K1.find((p) => /fire_pit|fountain|well/.test(p.name));
        if (fire) {
            const it = place(fire, 0, 0, 0);
            it.kit = sp.kind === 'camp' ? 1 : sp.kit;
        }
        for (let k = 0; k < 7 && props.length; k++) {
            const a = r() * 6.28, d = 4 + r() * 10;
            place(pick(props), Math.cos(a) * d, Math.sin(a) * d, r() * 6.28);
        }
        for (let k = 0; k < 5 && nature.length; k++) {
            const a = r() * 6.28, d = sp.r * (0.5 + r() * 0.5);
            place(pick(nature), Math.cos(a) * d, Math.sin(a) * d, r() * 6.28);
        }
    }
    else if (sp.kind === 'ruin') {
        const pool = kit(sp.kit <= 3 ? sp.kit : 3).filter((p) => p.kind === 'b' && /stone|hill_house|kiln|smithy|mill|house|granary|store|gate|beacon/.test(p.name));
        for (let k = 0; k < 3 + Math.floor(r() * 3) && pool.length; k++) {
            const a = r() * 6.28, d = r() * (sp.r - 8), p = pick(pool);
            const it = place(p, Math.cos(a) * d, Math.sin(a) * d, r() * 6.28, { sink: 0.5 + r() * 1.2, tilt: (r() - 0.5) * 0.12, ruin: true, s: 0.9 + r() * 0.2 });
            it.kit = sp.kit <= 3 ? sp.kit : 3;
        }
    }
    else if (sp.kind === 'find' && sp.tpl !== undefined) {
        const T = FINDS[sp.tpl], a = r() * 6.28, c = Math.cos(a), sn = Math.sin(a);
        for (const [kk, name, x, z, yaw, ruin] of T.items) {
            const p = kit(kk).find((q) => q.name === name);
            if (!p)
                continue;
            const it = place(p, x * c - z * sn, x * sn + z * c, yaw - a, ruin ? { sink: 0.4 + r() * 0.8, tilt: (r() - 0.5) * 0.1, ruin: true } : {});
            it.kit = kk;
        }
    }
    const cells = new Map();
    solids.forEach((q, i) => { const br = Math.hypot(q.hw, q.hd) + 4; for (let a = Math.floor((q.x - br) / CELL); a <= Math.floor((q.x + br) / CELL); a++)
        for (let b = Math.floor((q.z - br) / CELL); b <= Math.floor((q.z + br) / CELL); b++) {
            const k = ckey(a, b);
            const l = cells.get(k);
            if (l)
                l.push(i);
            else
                cells.set(k, [i]);
        } });
    const L = { items, solids, houses, lights, streets, cells };
    cache.set(sp.id, L);
    return L;
}
function walls(out, x, z, w, d, yaw, h, enter) {
    const c = Math.cos(yaw), s = Math.sin(yaw), T = 0.15, DOOR = 1.7;
    const at = (lx, lz, hw, hd) => out.push({ x: x + lx * c + lz * s, z: z - lx * s + lz * c, hw, hd, yaw, h, enter });
    at(0, -d / 2, w / 2, T);
    at(-w / 2, 0, T, d / 2);
    at(w / 2, 0, T, d / 2);
    const side = (w - DOOR) / 4;
    at(-(DOOR / 2 + side), d / 2, side, T);
    at(DOOR / 2 + side, d / 2, side, T);
}
export function spotDir(L, sp, x, z) { return norm(add(sp.c, add(mul(sp.east, x / L.R), mul(sp.north, z / L.R)))); }
const parkedCache = new WeakMap();
export function parkedAt(L) {
    const hit = parkedCache.get(L);
    if (hit)
        return hit;
    const out = [];
    parkedCache.set(L, out);
    for (const sp of L.spots) {
        const town = sp.kind === 'town' || sp.kind === 'ntown';
        if (!town && sp.kind !== 'village')
            continue;
        const r = rng(sp.seed + 9), age = sp.era || sp.kit;
        const road = age >= 5 ? 'motorcar' : age >= 4 ? 'car' : sp.kit === 3 ? 'lorry' : r() < 0.5 ? 'camel' : 'cart';
        const n = sp.kind === 'town' ? 3 : sp.kind === 'ntown' ? 2 : 1;
        for (let k = 0; k < n; k++) {
            const x = (k - 1) * 7 + 3, z = town ? -3.5 : sp.r - 6;
            out.push({ kind: road, at: spotDir(L, sp, x, z), head: sp.east, spot: sp.id });
        }
        if (sp.kind === 'town' && sp.era >= 4)
            out.push({ kind: 'plane', at: spotDir(L, sp, 0, sp.r + 50), head: sp.east, spot: sp.id });
        if (sp.kind === 'town' && sp.era >= 7)
            out.push({ kind: 'jet', at: spotDir(L, sp, 40, sp.r + 55), head: sp.east, spot: sp.id });
        for (let a = 0; a < 24; a++) {
            let put = false;
            for (let d = sp.r; d < sp.r + 600; d += 15) {
                const x = Math.cos(a / 24 * 6.283) * d, z = Math.sin(a / 24 * 6.283) * d, p = spotDir(L, sp, x, z);
                if (L.height(p) < -1.6) {
                    out.push({ kind: 'boat', at: p, head: norm(add(mul(sp.east, -Math.sin(a / 24 * 6.283)), mul(sp.north, Math.cos(a / 24 * 6.283)))), spot: sp.id });
                    put = true;
                    break;
                }
            }
            if (put)
                break;
        }
    }
    return out;
}
export const nearSpots = (L, d, m) => L.spots.filter((s) => angle(d, s.c) * L.R < s.r + m);
