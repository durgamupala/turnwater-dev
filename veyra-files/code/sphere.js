export const v3 = (x = 0, y = 0, z = 0) => [x, y, z];
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
export const madd = (a, b, k) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a) => Math.hypot(a[0], a[1], a[2]);
export const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (e0, e1, x) => { const t = clamp((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t); };
export const flat = (v, up) => madd(v, up, -dot(v, up));
export const angle = (a, b) => Math.atan2(len(cross(a, b)), dot(a, b));
export function rotate(v, k, a) {
    const c = Math.cos(a), s = Math.sin(a), d = dot(k, v) * (1 - c), x = cross(k, v);
    return [v[0] * c + x[0] * s + k[0] * d, v[1] * c + x[1] * s + k[1] * d, v[2] * c + x[2] * s + k[2] * d];
}
export const SIZES = {
    r40: { seed: 1209, circ: 40000, grid: 128, relief: 1 },
    r120: { seed: 1209, circ: 120000, grid: 192, relief: 1 },
    r240: { seed: 1209, circ: 240000, grid: 256, relief: 1 },
};
export const PLANET = SIZES.r240;
export const scaleOf = (S) => S.circ / 40000;
export const radiusOf = (S) => S.circ / (2 * Math.PI);
export const latOf = (d) => Math.asin(clamp(d[1], -1, 1));
export const lonOf = (d) => Math.atan2(d[0], d[2]);
export const fromLatLon = (lat, lon) => [Math.cos(lat) * Math.sin(lon), Math.sin(lat), Math.cos(lat) * Math.cos(lon)];
export const DEG = Math.PI / 180;
export const FACES = [
    [[1, 0, 0], [0, 0, -1], [0, 1, 0]], [[-1, 0, 0], [0, 0, 1], [0, 1, 0]],
    [[0, 1, 0], [1, 0, 0], [0, 0, -1]], [[0, -1, 0], [1, 0, 0], [0, 0, 1]],
    [[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [-1, 0, 0], [0, 1, 0]],
];
const Q = Math.PI / 4;
export function faceDir(f, u, v) {
    const [n, U, V] = FACES[f];
    const a = Math.tan(u * Q), b = Math.tan(v * Q);
    return norm([n[0] + U[0] * a + V[0] * b, n[1] + U[1] * a + V[1] * b, n[2] + U[2] * a + V[2] * b]);
}
export function faceOf(d) {
    const ax = Math.abs(d[0]), ay = Math.abs(d[1]), az = Math.abs(d[2]);
    if (ax >= ay && ax >= az)
        return d[0] >= 0 ? 0 : 1;
    if (ay >= az)
        return d[1] >= 0 ? 2 : 3;
    return d[2] >= 0 ? 4 : 5;
}
export function dirFace(d) {
    const f = faceOf(d), [n, U, V] = FACES[f], k = dot(d, n);
    return [f, Math.atan(dot(d, U) / k) / Q, Math.atan(dot(d, V) / k) / Q];
}
export function hash(i, j, k, s) {
    let h = Math.imul(i, 0x27d4eb2d) ^ Math.imul(j, 0x165667b1) ^ Math.imul(k, 0x9e3779b1) ^ Math.imul(s, 0x85ebca6b);
    h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
    h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
    return (h ^ (h >>> 15)) >>> 0;
}
export const rand01 = (i, j, k, s) => hash(i, j, k, s) / 4294967296;
export function rng(seed) { let s = seed >>> 0 || 1; return () => { s = Math.imul(s ^ (s >>> 15), 0x2c1b3c6d) + 0x6d2b79f5 >>> 0; s ^= s >>> 13; return (s >>> 0) / 4294967296; }; }
const G = [[1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0], [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1], [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1]];
const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);
export function noise(x, y, z, s) {
    const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), fx = x - X, fy = y - Y, fz = z - Z;
    const u = fade(fx), v = fade(fy), w = fade(fz);
    const g = (i, j, k, dx, dy, dz) => { const q = G[hash(X + i, Y + j, Z + k, s) % 12]; return q[0] * dx + q[1] * dy + q[2] * dz; };
    const a = lerp(g(0, 0, 0, fx, fy, fz), g(1, 0, 0, fx - 1, fy, fz), u), b = lerp(g(0, 1, 0, fx, fy - 1, fz), g(1, 1, 0, fx - 1, fy - 1, fz), u);
    const c = lerp(g(0, 0, 1, fx, fy, fz - 1), g(1, 0, 1, fx - 1, fy, fz - 1), u), d = lerp(g(0, 1, 1, fx, fy - 1, fz - 1), g(1, 1, 1, fx - 1, fy - 1, fz - 1), u);
    return lerp(lerp(a, b, v), lerp(c, d, v), w) * 1.1;
}
export function fbm(p, f, oct, s, gain = 0.5) {
    let a = 1, t = 0, n = 0;
    for (let o = 0; o < oct; o++) {
        t += a * noise(p[0] * f, p[1] * f, p[2] * f, s + o * 31);
        n += a;
        a *= gain;
        f *= 2.03;
    }
    return t / n;
}
export function ridged(p, f, oct, s) {
    let a = 1, t = 0, n = 0, w = 1;
    for (let o = 0; o < oct; o++) {
        const r = 1 - Math.abs(noise(p[0] * f, p[1] * f, p[2] * f, s + o * 57));
        const q = r * r * w;
        t += a * q;
        n += a;
        w = clamp(q * 1.6, 0, 1);
        a *= 0.5;
        f *= 2.1;
    }
    return t / n;
}
