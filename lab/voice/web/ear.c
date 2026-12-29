/* The ear, small enough to live beside the game: sound in, letters out. Weights stay one byte each in memory.
   clang --target=wasm32 -O3 -msimd128 -nostdlib -Wl,--no-entry -Wl,--export-dynamic -o ear.wasm ear.c */
#include <wasm_simd128.h>
#define API __attribute__((visibility("default")))
#define D 384
#define H 6
#define NB 80
extern unsigned char __heap_base; static unsigned long top_ = 0;
API void *room(unsigned long n) { if (!top_) top_ = (unsigned long)&__heap_base; top_ = (top_ + 15) & ~15ul; void *p = (void *)top_; top_ += n; long need = (long)(top_ >> 16) + 1 - (long)__builtin_wasm_memory_size(0); if (need > 0) __builtin_wasm_memory_grow(0, need); return p; }
API unsigned long mark(void) { room(0); return top_; } API void back(unsigned long t) { top_ = t; }
void *memset(void *d, int c, unsigned long n) { unsigned char *p = d; while (n--) *p++ = c; return d; }
void *memcpy(void *d, const void *s, unsigned long n) { unsigned char *p = d; const unsigned char *q = s; while (n--) *p++ = *q++; return d; }
static float ex(float x) { if (x < -87) return 0; if (x > 88) x = 88; float k = __builtin_floorf(x * 1.44269504f + .5f), r = x - k * .693359375f + k * 2.12194440e-4f; float y = 1 + r * (1 + r * (.5f + r * (.1666666f + r * (.0416666f + r * (.0083333f + r * .0013888f))))); union { int i; float f; } u; u.i = ((int)k + 127) << 23; return y * u.f; }
static float lg10(float x) { union { float f; int i; } u; u.f = x; int e = ((u.i >> 23) & 255) - 127; u.i = (u.i & 0x7fffff) | 0x3f800000; float m = u.f; if (m > 1.41421356f) { m *= .5f; e++; } float t = (m - 1) / (m + 1), t2 = t * t; return (e * .69314718f + 2 * t * (1 + t2 * (1.f/3 + t2 * (.2f + t2 * (1.f/7 + t2 / 9))))) * .4342944819f; }
static float gelu(float x) { float a = __builtin_fabsf(x) * .70710678f, t = 1 / (1 + .3275911f * a), e = 1 - (((((1.061405429f * t - 1.453152027f) * t) + 1.421413741f) * t - .284496736f) * t + .254829592f) * t * ex(-a * a); return .5f * x * (1 + (x < 0 ? -e : e)); }
/* one byte a weight, its rows' sizes, then what is added */
typedef struct { const signed char *w; const float *s, *b; int in, out; } Mat;
static const unsigned char *at; static Mat mat(int out, int in, int bias) { Mat m; m.in = in; m.out = out; m.s = (const float *)at; at += 4 * out; m.b = bias ? (const float *)at : 0; if (bias) at += 4 * out; m.w = (const signed char *)at; at += ((in + 15) & ~15) * out; return m; }
static const float *vec(int n) { const float *p = (const float *)at; at += 4 * n; return p; }
static void mul(const Mat *m, const float *x, float *y) {      /* the thing heard in 12 bits, the weight in 8, summed in 32 */
  short q[1552]; int n = m->in, N = (n + 15) & ~15; v128_t mx = wasm_f32x4_splat(1e-9f); int i;
  for (i = 0; i + 4 <= n; i += 4) mx = wasm_f32x4_pmax(mx, wasm_f32x4_abs(wasm_v128_load(x + i))); float a = 1e-9f; float t[4]; wasm_v128_store(t, mx); for (i = 0; i < 4; i++) if (t[i] > a) a = t[i]; for (i = n & ~3; i < n; i++) if (__builtin_fabsf(x[i]) > a) a = __builtin_fabsf(x[i]);
  float k = 4000.f / a; if (n > 384) k = 2000.f / a; v128_t K = wasm_f32x4_splat(k); for (i = 0; i + 8 <= n; i += 8) wasm_v128_store(q + i, wasm_i16x8_narrow_i32x4(wasm_i32x4_trunc_sat_f32x4(wasm_f32x4_nearest(wasm_f32x4_mul(wasm_v128_load(x + i), K))), wasm_i32x4_trunc_sat_f32x4(wasm_f32x4_nearest(wasm_f32x4_mul(wasm_v128_load(x + i + 4), K))))); for (; i < N; i++) q[i] = i < n ? (short)__builtin_nearbyintf(x[i] * k) : 0;
  const signed char *w = m->w; for (int o = 0; o < m->out; o++, w += N) { v128_t s = wasm_i32x4_splat(0), s2 = s; for (i = 0; i < N; i += 16) { v128_t b = wasm_v128_load(w + i); s = wasm_i32x4_add(s, wasm_i32x4_dot_i16x8(wasm_i16x8_extend_low_i8x16(b), wasm_v128_load(q + i))); s2 = wasm_i32x4_add(s2, wasm_i32x4_dot_i16x8(wasm_i16x8_extend_high_i8x16(b), wasm_v128_load(q + i + 8))); } s = wasm_i32x4_add(s, s2); int r = wasm_i32x4_extract_lane(s, 0) + wasm_i32x4_extract_lane(s, 1) + wasm_i32x4_extract_lane(s, 2) + wasm_i32x4_extract_lane(s, 3); y[o] = (float)r * m->s[o] / k + (m->b ? m->b[o] : 0); }
}
typedef struct { const float *w, *b; } Norm; static Norm nrm(void) { Norm n; n.w = vec(D); n.b = vec(D); return n; }
static void norm(const Norm *n, const float *x, float *y) { float m = 0, v = 0; for (int i = 0; i < D; i++) m += x[i]; m /= D; for (int i = 0; i < D; i++) v += (x[i] - m) * (x[i] - m); v = 1 / __builtin_sqrtf(v / D + 1e-5f); for (int i = 0; i < D; i++) y[i] = (x[i] - m) * v * n->w[i] + n->b[i]; }
static struct { Mat c1, c2; const float *lang; struct { Norm n1, n2; Mat q, k, v, o, a, b; } l[8]; Norm ln; Mat out, lid; int L, A, G; } M; static const float *FB, *CS, *HN;
API void begin(const unsigned char *w, int layers, int letters, int langs, const float *bank, const float *cosines, const float *hann) {
  at = w; M.L = layers; M.A = letters; M.G = langs; FB = bank; CS = cosines; HN = hann; M.c1 = mat(D, NB * 3, 1); M.c2 = mat(D, D * 3, 1); M.lang = vec((langs + 1) * D);
  for (int i = 0; i < layers; i++) { M.l[i].n1 = nrm(); M.l[i].q = mat(D, D, 1); M.l[i].k = mat(D, D, 0); M.l[i].v = mat(D, D, 1); M.l[i].o = mat(D, D, 1); M.l[i].n2 = nrm(); M.l[i].a = mat(D * 4, D, 1); M.l[i].b = mat(D, D * 4, 1); }
  M.ln = nrm(); M.out = mat(letters, D, 1); M.lid = mat(langs, D, 1);
}
/** 16,000 numbers a second in; `pos` = where each moment stands; returns moments written (50 a second), out = letters x moments (logs), lid = languages */
API int hear(const float *x, int n, int lang, const float *pos, float *out, float *lid) {
  int F = n / 160, T = (F + 1) / 2; float *mel = room(4 * NB * (F + 2)), pw[208], mx = -99; for (int i = 0; i < NB; i++) mel[i] = mel[(F + 1) * NB + i] = 0; float *mm = mel + NB;
  for (int f = 0; f < F; f++) { float s[400]; for (int i = 0; i < 400; i++) { int j = f * 160 + i - 200; if (j < 0) j = -j; if (j >= n) j = 2 * n - 2 - j; s[i] = x[j] * HN[i]; }
    /* real sound: fold the window in two, then 201 pitches */ float ev[201], od[201]; ev[0] = s[0]; od[0] = 0; ev[200] = s[200]; od[200] = 0; for (int i = 1; i < 200; i++) { ev[i] = s[i] + s[400 - i]; od[i] = s[i] - s[400 - i]; }
    for (int k = 0; k <= 200; k++) { float a = 0, b = 0; int p = 0; for (int i = 0; i <= 200; i++) { a += ev[i] * CS[p]; b += od[i] * CS[p + 300 >= 400 ? p - 100 : p + 300]; p += k; if (p >= 400) p -= 400; } pw[k] = a * a + b * b; }
    for (int m = 0; m < NB; m++) { const float *b = FB + m * 201; float e = 0; for (int k = 0; k <= 200; k++) e += b[k] * pw[k]; e = lg10(e < 1e-10f ? 1e-10f : e); mm[f * NB + m] = e; if (e > mx) mx = e; } }
  for (int i = 0; i < F * NB; i++) { float v = mm[i] < mx - 8 ? mx - 8 : mm[i]; mm[i] = (v + 4) / 4; }
  float *a = room(4 * D * (F + 2)), in[D * 3], *X = room(4 * D * T); for (int i = 0; i < D; i++) a[i] = a[(F + 1) * D + i] = 0;
  for (int f = 0; f < F; f++) { for (int c = 0; c < NB; c++) for (int j = 0; j < 3; j++) in[c * 3 + j] = mel[(f + j) * NB + c]; float *y = a + (f + 1) * D; mul(&M.c1, in, y); for (int i = 0; i < D; i++) y[i] = gelu(y[i]); }
  for (int t = 0; t < T; t++) { for (int j = 0; j < 3; j++) for (int c = 0; c < D; c++) in[c * 3 + j] = a[(2 * t + j) * D + c]; float *y = X + t * D; mul(&M.c2, in, y); for (int i = 0; i < D; i++) y[i] = gelu(y[i]) + pos[t * D + i] + M.lang[lang * D + i]; }
  float *Q = room(4 * D * T), *K = room(4 * D * T), *V = room(4 * D * T), *w = room(4 * T), y[D * 4], z[D], u[D]; const int d = D / H; const float sc = 1 / __builtin_sqrtf(d);
  for (int l = 0; l < M.L; l++) { for (int t = 0; t < T; t++) { norm(&M.l[l].n1, X + t * D, z); mul(&M.l[l].q, z, Q + t * D); mul(&M.l[l].k, z, K + t * D); mul(&M.l[l].v, z, V + t * D); }
    for (int t = 0; t < T; t++) { for (int h = 0; h < H; h++) { const float *q = Q + t * D + h * d; float m = -1e9f, s = 0; for (int j = 0; j < T; j++) { const float *k = K + j * D + h * d; v128_t r = wasm_f32x4_splat(0); for (int i = 0; i < d; i += 4) r = wasm_f32x4_add(r, wasm_f32x4_mul(wasm_v128_load(q + i), wasm_v128_load(k + i))); w[j] = (wasm_f32x4_extract_lane(r, 0) + wasm_f32x4_extract_lane(r, 1) + wasm_f32x4_extract_lane(r, 2) + wasm_f32x4_extract_lane(r, 3)) * sc; if (w[j] > m) m = w[j]; }
        for (int j = 0; j < T; j++) { w[j] = ex(w[j] - m); s += w[j]; } v128_t r[16]; for (int i = 0; i < d / 4; i++) r[i] = wasm_f32x4_splat(0); for (int j = 0; j < T; j++) { float g = w[j] / s; if (g < 1e-7f) continue; v128_t G = wasm_f32x4_splat(g); const float *v = V + j * D + h * d; for (int i = 0; i < d / 4; i++) r[i] = wasm_f32x4_add(r[i], wasm_f32x4_mul(G, wasm_v128_load(v + i * 4))); } for (int i = 0; i < d / 4; i++) wasm_v128_store(u + h * d + i * 4, r[i]); }
      mul(&M.l[l].o, u, z); float *p = X + t * D; for (int i = 0; i < D; i++) p[i] += z[i]; norm(&M.l[l].n2, p, z); mul(&M.l[l].a, z, y); for (int i = 0; i < D * 4; i++) y[i] = gelu(y[i]); mul(&M.l[l].b, y, z); for (int i = 0; i < D; i++) p[i] += z[i]; } }
  for (int i = 0; i < D; i++) u[i] = 0; for (int t = 0; t < T; t++) { norm(&M.ln, X + t * D, z); for (int i = 0; i < D; i++) u[i] += z[i] / T; float *o = out + t * M.A, m = -1e9f, s = 0; mul(&M.out, z, o); for (int i = 0; i < M.A; i++) if (o[i] > m) m = o[i]; for (int i = 0; i < M.A; i++) s += ex(o[i] - m); s = lg10(s) * 2.302585f + m; for (int i = 0; i < M.A; i++) o[i] -= s; }
  mul(&M.lid, u, lid); return T;
}
