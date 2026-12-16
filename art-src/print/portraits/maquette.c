// Ebbfall lighting maquette: a tiny CSG ray-marcher.
//
// The portraits are cut from planes of light and shadow. Drawing those planes convincingly needs a head that
// actually turns in space, so each character is first modelled as a clay maquette (sculpt.py emits the shapes)
// and this program measures it: surface, normal, key-light shadow, occlusion. The measurements are then cut into
// flat ink shapes by printkit.py; nothing from here is shown as a render.
//
// usage: maquette scene.bin out.bin          (see sculpt.py: Scene.render)
#include <math.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 norm(v3 a) { float l = len(a); return l > 0 ? mul(a, 1 / l) : a; }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }

enum { ADD, SUB, INT, PAINT, PUSH, POP_ADD, POP_SUB, POP_INT, DISP, SHELL };
enum { ELL, POLY, BOX, TORUS, CONE, PLANE };
enum { N_FBM, N_STRAND, N_POLAR, N_WEAVE };

typedef struct {
    float op, type, k, mat;
    float bx, by, bz, br;      // bounding sphere
    float m[12];               // world -> local
    float p[12];
    float ps, pc, skip, pad;   // polyline start/count, matching pop for a skipped group
} Rec;

static int W, H, NR, NP;
static float ppu, camy, camd, camx;
static v3 Ldir;
static float shk;
static Rec *R0; static int N0;
static float *PT;
static float *out;

static float hash3(int x, int y, int z) {
    unsigned h = (unsigned)x * 374761393u + (unsigned)y * 668265263u + (unsigned)z * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
    return (h & 0xffffff) / 16777215.0f;
}
static float vnoise(v3 p) {
    float fx = floorf(p.x), fy = floorf(p.y), fz = floorf(p.z);
    int X = (int)fx, Y = (int)fy, Z = (int)fz;
    float x = p.x - fx, y = p.y - fy, z = p.z - fz;
    x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z);
    float r = 0;
    for (int i = 0; i < 8; i++) {
        int dx = i & 1, dy = (i >> 1) & 1, dz = i >> 2;
        r += hash3(X + dx, Y + dy, Z + dz) * (dx ? x : 1 - x) * (dy ? y : 1 - y) * (dz ? z : 1 - z);
    }
    return r * 2 - 1;
}
static float fbm(v3 p) { return 0.6f * vnoise(p) + 0.28f * vnoise(add(mul(p, 2.03f), V(11, 3, 7))) + 0.12f * vnoise(add(mul(p, 4.1f), V(5, 17, 2))); }

static inline v3 xf(const float *m, v3 p) {
    return V(m[0] * p.x + m[1] * p.y + m[2] * p.z + m[3], m[4] * p.x + m[5] * p.y + m[6] * p.z + m[7], m[8] * p.x + m[9] * p.y + m[10] * p.z + m[11]);
}

static float prim(const Rec *r, v3 wp) {
    v3 p = xf(r->m, wp);
    const float *a = r->p;
    switch ((int)r->type) {
        case ELL: {
            v3 q = V(p.x / a[0], p.y / a[1], p.z / a[2]);
            v3 g = V(q.x / a[0], q.y / a[1], q.z / a[2]);
            float k0 = len(q), k1 = len(g);
            float m = fminf(a[0], fminf(a[1], a[2]));
            if (k1 < 1e-6f) return -m;
            return k0 * (k0 - 1) / k1;
        }
        case POLY: {
            const float *q = PT + 4 * (int)r->ps; int n = (int)r->pc; float best = 1e9f;
            float sq = a[0] > 0 ? a[0] : 1;  // flatten in local z
            for (int i = 0; i < n - 1; i++, q += 4) {
                v3 A = V(q[0], q[1], q[2]), B = V(q[4], q[5], q[6]);
                v3 pa = sub(p, A), ba = sub(B, A);
                float t = clampf(dot(pa, ba) / (dot(ba, ba) + 1e-9f), 0, 1);
                v3 e = sub(pa, mul(ba, t)); e.z *= sq;
                float d = len(e) - (q[3] + (q[7] - q[3]) * t);
                if (d < best) best = d;
            }
            return best;
        }
        case BOX: {
            v3 q = V(fabsf(p.x) - a[0] + a[3], fabsf(p.y) - a[1] + a[3], fabsf(p.z) - a[2] + a[3]);
            v3 o = V(fmaxf(q.x, 0), fmaxf(q.y, 0), fmaxf(q.z, 0));
            return len(o) + fminf(fmaxf(q.x, fmaxf(q.y, q.z)), 0) - a[3];
        }
        case TORUS: {  // axis y, squashable section
            float l = sqrtf(p.x * p.x + p.z * p.z) - a[0];
            return sqrtf(l * l + p.y * p.y * a[2] * a[2]) - a[1];
        }
        case CONE: {  // capped cone along y: half height a0, r bottom a1, r top a2, wall thickness a3 (0 = solid), round a4, squash z a5
            float z = p.z * (a[5] > 0 ? a[5] : 1);
            float rr = sqrtf(p.x * p.x + z * z);
            float t = clampf((p.y + a[0]) / (2 * a[0]), 0, 1);
            float rad = a[1] + (a[2] - a[1]) * t;
            float sl = (a[2] - a[1]) / (2 * a[0]); float c = 1 / sqrtf(1 + sl * sl);
            float dr = (rr - rad) * c;
            if (a[3] > 0) dr = fabsf(dr) - a[3];
            float dy = fabsf(p.y) - a[0];
            dr += a[4]; dy += a[4];
            float ox = fmaxf(dr, 0), oy = fmaxf(dy, 0);
            return sqrtf(ox * ox + oy * oy) + fminf(fmaxf(dr, dy), 0) - a[4];
        }
        case PLANE: return p.y;
    }
    return 1e9f;
}

static float disp(const Rec *r, v3 wp) {
    v3 p = xf(r->m, wp);
    const float *a = r->p;  // amp, fx, fy, fz, seed, sharp
    v3 s = V(a[4] * 13.1f, a[4] * 7.7f, a[4] * 3.3f);
    switch ((int)r->type) {
        case N_FBM: return a[0] * fbm(add(V(p.x * a[1], p.y * a[2], p.z * a[3]), s));
        case N_STRAND: {  // ridged, stretched along the direction with the lowest frequency
            float n = fbm(add(V(p.x * a[1], p.y * a[2], p.z * a[3]), s));
            float w = vnoise(add(V(p.x * a[1] * 2.7f, p.y * a[2] * 1.6f, p.z * a[3] * 2.7f), s));
            return a[0] * (1 - 2.2f * fabsf(n) + 0.35f * w);
        }
        case N_POLAR: {  // strands falling away from the local y axis (a crown or a parting)
            float ang = atan2f(p.x, p.z), rad = sqrtf(p.x * p.x + p.z * p.z);
            v3 q = V(cosf(ang) * a[1], rad * a[2] + p.y * a[3], sinf(ang) * a[1]);
            float n = fbm(add(q, s));
            float w = vnoise(add(mul(q, 2.3f), s));
            return a[0] * (1 - 2.2f * fabsf(n) + 0.35f * w);
        }
        case N_WEAVE: {  // knitted ribs around y
            float ang = atan2f(p.x, p.z);
            return a[0] * (fabsf(sinf(ang * a[1])) * 0.8f + 0.35f * sinf(p.y * a[2] + sinf(ang * a[1] * 2) * 1.2f));
        }
    }
    return 0;
}

static inline void sminm(float *d, float *m, float b, float bm, float k) {
    if (b < *d) *m = bm;
    if (k <= 0) { if (b < *d) *d = b; return; }
    float h = fmaxf(k - fabsf(*d - b), 0) / k;
    *d = fminf(*d, b) - h * h * k * 0.25f;
}
static inline void smaxm(float *d, float *m, float b, float bm, float k) {
    if (b > *d && bm > 0) *m = bm;
    if (k <= 0) { if (b > *d) *d = b; return; }
    float h = fmaxf(k - fabsf(*d - b), 0) / k;
    *d = fmaxf(*d, b) + h * h * k * 0.25f;
}

static Rec *RG; static int NG;  // geometry only: drawn strokes do not slow the march
static float map(v3 p, float *mat) {
    const Rec *R = mat ? R0 : RG; const int NR = mat ? N0 : NG;
    float sd[8], sm[8]; int sp = 0;
    float d = 1e9f, m = 0;
    for (int i = 0; i < NR; i++) {
        const Rec *r = R + i; int op = (int)r->op;
        if (op == PUSH) {
            float b = len(sub(p, V(r->bx, r->by, r->bz))) - r->br;
            if (b > 0.5f && (int)r[(int)r->skip].op == POP_ADD && b > d + r[(int)r->skip].k) { i += (int)r->skip; continue; }
            if (b > 8.0f && (int)r[(int)r->skip].op == POP_ADD) { if (b - 2 < d) { d = b - 2; } i += (int)r->skip; continue; }
            sd[sp] = d; sm[sp++] = m; d = 1e9f; m = 0; continue;
        }
        if (op == POP_ADD) { float b = d, bm = m; d = sd[--sp]; m = sm[sp]; sminm(&d, &m, b, bm, r->k); continue; }
        if (op == POP_SUB) { float b = d; d = sd[--sp]; m = sm[sp]; smaxm(&d, &m, -b, r->mat, r->k); continue; }
        if (op == POP_INT) { float b = d; d = sd[--sp]; m = sm[sp]; smaxm(&d, &m, b, 0, r->k); continue; }
        if (op == DISP) {
            if (d < r->br) {
                float w = 1;
                if (r->p[6] > 0) { float l = len(sub(p, V(r->p[7], r->p[8], r->p[9]))); w = clampf((r->p[6] - l) / (r->p[6] * 0.35f), 0, 1); }
                if (r->mat <= 0 || (int)r->mat == (int)m) d -= w * disp(r, p);
            }
            continue;
        }
        float b = len(sub(p, V(r->bx, r->by, r->bz))) - r->br;
        if (op == ADD && b > d + r->k) continue;
        if (op == SUB && b > r->k - d) continue;
        if (op == PAINT) { if (mat && b < 0.2f && prim(r, p) < 0 && (r->p[11] <= 0 || (int)r->p[11] == (int)m)) m = r->mat; continue; }
        float q = prim(r, p);
        if (op == ADD) sminm(&d, &m, q, r->mat, r->k);
        else if (op == SUB) smaxm(&d, &m, -q, r->mat, r->k);
        else if (op == INT) smaxm(&d, &m, q, 0, r->k);
    }
    if (mat) *mat = m;
    return d;
}

static v3 normal(v3 p, float e) {
    v3 n = V(0, 0, 0);
    const float s[4][3] = {{1, -1, -1}, {-1, -1, 1}, {-1, 1, -1}, {1, 1, 1}};
    for (int i = 0; i < 4; i++) { v3 k = V(s[i][0], s[i][1], s[i][2]); n = add(n, mul(k, map(add(p, mul(k, e)), NULL))); }
    return norm(n);
}

static int nextrow; static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static void *work(void *arg) {
    (void)arg;
    for (;;) {
        pthread_mutex_lock(&mu); int y = nextrow++; pthread_mutex_unlock(&mu);
        if (y >= H) return NULL;
        for (int x = 0; x < W; x++) {
            float *o = out + 9 * ((size_t)y * W + x);
            v3 ro = V(camx, camy, camd);
            v3 tgt = V(camx + (x + 0.5f - W * 0.5f) / ppu, camy - (y + 0.5f - H * 0.5f) / ppu, 0);
            v3 rd = norm(sub(tgt, ro));
            float t = camd - 46, d = 0; int hit = 0;
            for (int i = 0; i < 260; i++) {
                d = map(add(ro, mul(rd, t)), NULL);
                if (d < 0.004f) { hit = 1; break; }
                t += d * 0.72f;
                if (t > camd + 48) break;
            }
            if (!hit && d < 0.05f) hit = 1;
            if (!hit) { memset(o, 0, 36); continue; }
            v3 p = add(ro, mul(rd, t)); float m; map(p, &m);
            v3 n = normal(p, 0.02f);
            float sh = 1, tt = 0.12f;
            v3 q = add(p, mul(n, 0.05f));
            for (int i = 0; i < 90 && tt < 46; i++) {
                float h = map(add(q, mul(Ldir, tt)), NULL);
                if (h < 0.002f) { sh = 0; break; }
                sh = fminf(sh, shk * h / tt);
                tt += clampf(h * 0.75f, 0.04f, 2.5f);
            }
            float ao = 0, sc = 1;
            for (int i = 1; i <= 5; i++) { float h = 0.28f * i * i * 0.45f + 0.08f; ao += (h - map(add(p, mul(n, h)), NULL)) * sc; sc *= 0.62f; }
            o[0] = m; o[1] = p.x; o[2] = p.y; o[3] = p.z; o[4] = n.x; o[5] = n.y; o[6] = n.z; o[7] = clampf(sh, 0, 1); o[8] = clampf(1 - 0.75f * ao, 0, 1);
        }
    }
}

int main(int argc, char **argv) {
    if (argc < 3) return 1;
    FILE *f = fopen(argv[1], "rb"); if (!f) return 2;
    float h[16]; if (fread(h, 4, 16, f) != 16) return 3;
    W = h[0]; H = h[1]; ppu = h[2]; camx = h[3]; camy = h[4]; camd = h[5]; Ldir = norm(V(h[6], h[7], h[8])); shk = h[9]; NR = h[10]; NP = h[11];
    N0 = NR; R0 = malloc(sizeof(Rec) * NR); PT = malloc(16 * (NP + 1));
    if (fread(R0, sizeof(Rec), NR, f) != (size_t)NR) return 4;
    if (NP && fread(PT, 16, NP, f) != (size_t)NP) return 5;
    fclose(f);
    RG = malloc(sizeof(Rec) * NR); int open[16], no = 0;
    for (int i = 0; i < N0; i++) {
        int op = (int)R0[i].op; if (op == PAINT) continue;
        RG[NG] = R0[i];
        if (op == PUSH) open[no++] = NG;
        if (op == POP_ADD || op == POP_SUB || op == POP_INT) { int s = open[--no]; RG[s].skip = NG - s; }
        NG++;
    }
    out = malloc((size_t)W * H * 36);
    int nt = 14; pthread_t th[32];
    for (int i = 0; i < nt; i++) pthread_create(th + i, NULL, work, NULL);
    for (int i = 0; i < nt; i++) pthread_join(th[i], NULL);
    f = fopen(argv[2], "wb"); fwrite(out, 36, (size_t)W * H, f); fclose(f);
    return 0;
}
