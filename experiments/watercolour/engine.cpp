// SPDX-License-Identifier: GPL-3.0-or-later
// A small watercolour simulation. Experiment, not a part of the product.
// usage: engine in.txt out.ppm [threads]     (see scenes.py for the input)
//
// Every pixel has: water on the surface, dampness in the paper, pigment floating in the water, pigment
// that settled but can still be lifted, and dry pigment. Pigment is stored as optical density of linear
// red, green and blue. Densities add up, so layers are see-through and yellow over blue gives green.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <functional>
#include <iostream>
#include <string>
#include <thread>
#include <vector>
using namespace std;
typedef vector<float> F;

int W, H, threads = 4;
long stepsDone = 0; double cellsDone = 0;
F paper, blot, water, damp, cx[3], fx, fy, wx, wy, cover, along, side;
F fl[3], se[3], dry[3];                       // floating, settled, dry pigment
int bx0, by0, bx1, by1;                       // the area where something is wet

// Very small numbers make a processor slow, so they count as zero.
static void fast()
{
#ifdef __aarch64__
    uint64_t r; __asm__ volatile("mrs %0, fpcr" : "=r"(r)); r |= 1u << 24; __asm__ volatile("msr fpcr, %0" : : "r"(r));
#endif
}
static inline float rnd(uint32_t x, uint32_t y, uint32_t s)
{
    uint32_t h = x * 374761393u + y * 668265263u + s * 2246822519u;
    h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
    return (h & 0xffffff) / float(0xffffff);
}
static float noise(float x, float y, uint32_t s)
{
    int ix = floor(x), iy = floor(y); float u = x - ix, v = y - iy; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
    float a = rnd(ix, iy, s), b = rnd(ix + 1, iy, s), c = rnd(ix, iy + 1, s), d = rnd(ix + 1, iy + 1, s);
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v;
}
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }

void rows(int y0, int y1, const function<void(int, int)> &f)
{
    int n = y1 - y0; if (n <= 0) return;
    if (threads < 2 || n < 64) { f(y0, y1); return; }
    vector<thread> t;
    for (int i = 0; i < threads; ++i) t.emplace_back([&f](int a, int b) { fast(); f(a, b); }, y0 + n * i / threads, y0 + n * (i + 1) / threads);
    for (auto &x : t) x.join();
}

// One moment of time. Water moves between pixels that are 1, 2, 4 or 8 apart, in turn, so that it gets far
// in few steps. It cannot jump over a dry line, because the pixel halfway must be wet too.
// All flows are worked out first and then applied, so the number of threads does not matter.
void step()
{
    static const int far[] = {1, 4, 2, 8, 1, 2, 4, 8};
    const int S = far[stepsDone % 8], M = S / 2;
    int x0 = max(8, bx0 - S), y0 = max(8, by0 - S), x1 = min(W - 8, bx1 + S), y1 = min(H - 8, by1 + S);
    if (x0 >= x1 || y0 >= y1) return;
    const float flow = .24f, valley = .05f, spread = .045f, evaporate = .0032f, edge = .016f;
    rows(y0 - S, y1 + S, [&](int a, int b) {
        for (int y = a; y < b; ++y) for (int i = y * W + x0 - S, e = y * W + x1 + S; i < e; ++i) {
            float q = water[i] > 1e-4f ? 1 / water[i] : 0;
            for (int k = 0; k < 3; ++k) cx[k][i] = fl[k][i] * q;
        }
    });
    // The same few sums for every pixel, without jumps, so the compiler can do several pixels at once.
    const float *wa = water.data(), *da = damp.data(), *pa = paper.data(), *bl = blot.data();
    auto flows = [&](int y, int D, int h, float *__restrict f, float *__restrict mix) {
        const int b = y * W + x0 - S, n = x1 - x0 + S;
        const float *w1 = wa + b, *w2 = w1 + D, *wm = w1 + h, *d1 = da + b, *d2 = d1 + D, *p1 = pa + b, *p2 = p1 + D, *b1 = bl + b, *b2 = b1 + D;
        f += b; mix += b;
        for (int i = 0; i < n; ++i) {
            float wi = w1[i], wj = w2[i], sum = wi + wj;
            float dp = wi - wj + valley * min(1.f, sum) * (p1[i] - p2[i]);
            bool ahead = dp > 0;
            float up = ahead ? wi : wj, to = ahead ? wj : wi, dt = ahead ? d2[i] : d1[i], bt = ahead ? b2[i] : b1[i];
            // The border of the water stays where it is on dry paper, but damp paper lets it through, in uneven places.
            float open = min(1.f, (dt - .25f - .45f * bt) * 3), push = up > 1.5f + bt ? .3f : 0.f;
            float gate = to > 1e-4f ? 1.f : open > 0 ? open : push;
            float m = flow * dp * min(up, 1.f) * (.25f + 1.45f * bt) * gate, most = up * .2f;
            m = min(most, max(-most, m));
            bool path = h == 0 || wm[i] > 1e-4f;
            f[i] = path ? m : 0.f; mix[i] = path ? spread * min(wi, wj) * (.3f + 1.4f * b1[i]) : 0.f;
        }
    };
    rows(y0 - S, y1, [&](int a, int b) { for (int y = a; y < b; ++y) { flows(y, S, M, fx.data(), wx.data()); flows(y, S * W, M * W, fy.data(), wy.data()); } });
    const int V = S * W, n = x1 - x0;
    static vector<int> first, last; first.assign(H, W); last.assign(H, 0);
    static F next, wide; next.resize(size_t(W) * H); wide.resize(size_t(W) * H);
    // Water and dampness first, into new places, because the pigment still needs the old values.
    rows(y0, y1, [&](int a, int b) {
        for (int y = a; y < b; ++y) {
            const int o = y * W + x0; const float *R = &fx[o], *L = R - S, *D = &fy[o], *U = D - V, *w0 = wa + o, *d = da + o;
            float *__restrict nw = &next[o], *__restrict nv = &wide[o];
            for (int i = 0; i < n; ++i) {
                float w = w0[i] + L[i] - R[i] + U[i] - D[i];
                float never = (d[i - S] < .1f ? 1.f : 0.f) + (d[i + S] < .1f ? 1.f : 0.f) + (d[i - V] < .1f ? 1.f : 0.f) + (d[i + V] < .1f ? 1.f : 0.f);
                // At the border water evaporates faster, and new water flows there and brings pigment: a dark edge.
                // The border itself stays wet to the end, because rough paper holds it in place.
                float away = never > 0 ? (w > .12f ? evaporate + edge * never : evaporate * .5f) : evaporate;
                w = w > 0 ? w - away : 0.f;
                nw[i] = w > .004f ? w : 0.f; nv[i] = never;
            }
            for (int k = 0; k < 3; ++k) {
                const float *c = &cx[k][o], *mr = &wx[o], *ml = mr - S, *md = &wy[o], *mu = md - V, *g = pa + o, *t = bl + o;
                float *__restrict p = &fl[k][o], *__restrict s = &se[k][o];
                for (int i = 0; i < n; ++i) {
                    float cr = c[i + S], cl = c[i - S], cd = c[i + V], cu = c[i - V], me = c[i], w = nw[i];
                    float q = p[i] - R[i] * (R[i] > 0 ? me : cr) + L[i] * (L[i] > 0 ? cl : me) - D[i] * (D[i] > 0 ? me : cd) + U[i] * (U[i] > 0 ? cu : me)
                            + mr[i] * (cr - me) + ml[i] * (cl - me) + md[i] * (cd - me) + mu[i] * (cu - me);
                    q = max(q, 0.f);
                    // Pigment settles a little faster in the valleys of the paper, and sticks where the water ends.
                    float settle = .0024f + .0014f * (1 - g[i]) + (.012f + .045f * t[i]) * nv[i] / (S + 1), lift = nv[i] > 0 ? 0.f : .010f * min(w, 1.f);
                    float down = w > 0 ? q * settle - s[i] * lift : q;
                    p[i] = q - down; s[i] += down;
                }
            }
        }
    });
    rows(y0, y1, [&](int a, int b) {
        for (int y = a; y < b; ++y) {
            const int o = y * W + x0; float *__restrict w = &water[o], *__restrict d = &damp[o]; const float *nw = &next[o];
            for (int i = 0; i < n; ++i) { d[i] = nw[i] > 0 || w[i] > 0 ? min(1.f, max(.4f, d[i] + .01f)) : d[i] * .9985f; w[i] = nw[i]; }
            int l = 0, r = n; while (l < r && w[l] <= 0) ++l; while (r > l && w[r - 1] <= 0) --r;
            if (l < r) { first[y] = x0 + l; last[y] = x0 + r; }
        }
    });
    cellsDone += double(x1 - x0) * (y1 - y0); ++stepsDone;
    bx0 = W; bx1 = 0; int top = H, end = 0;
    for (int y = y0; y < y1; ++y) if (last[y] > first[y]) { bx0 = min(bx0, first[y]); bx1 = max(bx1, last[y]); top = min(top, y); end = y + 1; }
    by0 = top; by1 = end;
}

struct Pen { float x, y, p; };
struct Stroke { string kind; float size, color[3], strength, wet; int seed, wait; vector<Pen> pens; };

void paint(const Stroke &s)
{
    float reach = s.size / 2 + 4; int x0 = W, y0 = H, x1 = 0, y1 = 0; double length = 0;
    for (auto &p : s.pens) { x0 = min(x0, int(p.x - reach)); y0 = min(y0, int(p.y - reach)); x1 = max(x1, int(p.x + reach) + 1); y1 = max(y1, int(p.y + reach) + 1); }
    x0 = max(8, x0); y0 = max(8, y0); x1 = min(W - 8, x1); y1 = min(H - 8, y1);
    if (x0 >= x1 || y0 >= y1) return;
    for (int y = y0; y < y1; ++y) fill(cover.begin() + y * W + x0, cover.begin() + y * W + x1, 0.f);
    size_t n = s.pens.size();
    if (s.kind == "fill") {                                                   // a closed shape, painted in one go
        F &mask = along; vector<float> cut;
        for (int y = y0; y < y1; ++y) {
            fill(mask.begin() + y * W + x0, mask.begin() + y * W + x1, 0.f);
            for (int q = 0; q < 4; ++q) {
                float Y = y + (q + .5f) / 4; cut.clear();
                for (size_t k = 0; k < n; ++k) { Pen a = s.pens[k], b = s.pens[(k + 1) % n]; if ((a.y <= Y) != (b.y <= Y)) cut.push_back(a.x + (Y - a.y) / (b.y - a.y) * (b.x - a.x)); }
                sort(cut.begin(), cut.end());
                for (size_t k = 0; k + 1 < cut.size(); k += 2)
                    for (int x = max(x0, int(cut[k])); x < min(x1, int(cut[k + 1]) + 1); ++x) mask[y * W + x] += .25f * clamp01(min(x + 1.f, cut[k + 1]) - max(float(x), cut[k]));
            }
        }
        for (int y = y0; y < y1; ++y) for (int x = x0; x < x1; ++x) {         // a hand is never exact
            int i = y * W + x, X = x + (blot[i] - .5f) * 7, Y = y + (blot[min(W * H - 1, i + 37 * W + 91)] - .5f) * 7;
            cover[i] = X < x0 || Y < y0 || X >= x1 || Y >= y1 ? 0 : mask[Y * W + X];
        }
    }
    else for (size_t k = 0; k + 1 < n || k == 0; ++k) {
        Pen a = s.pens[k], b = s.pens[min(k + 1, n - 1)];
        float dx = b.x - a.x, dy = b.y - a.y, L2 = dx * dx + dy * dy, L = sqrt(L2);
        float ra = s.size / 2 * (.12f + .88f * a.p), rb = s.size / 2 * (.12f + .88f * b.p), m = max(ra, rb) + 3;
        for (int y = max(y0, int(min(a.y, b.y) - m)); y < min(y1, int(max(a.y, b.y) + m) + 1); ++y)
            for (int x = max(x0, int(min(a.x, b.x) - m)); x < min(x1, int(max(a.x, b.x) + m) + 1); ++x) {
                float t = L2 > 0 ? clamp01(((x - a.x) * dx + (y - a.y) * dy) / L2) : 0, ex = x - a.x - t * dx, ey = y - a.y - t * dy;
                float r = ra + (rb - ra) * t, d = sqrt(ex * ex + ey * ey);
                float wobble = (blot[y * W + x] - .5f) * min(6.f, .16f * r) + (paper[y * W + x] - .5f) * 1.4f;
                float c = s.kind == "lift" ? 1 - smooth(r * .45f, r, d) : 1 - smooth(-.8f, .8f, d - r + 1 + wobble);
                int i = y * W + x;
                if (c > cover[i]) { cover[i] = c; along[i] = length + t * L; side[i] = L > 0 ? (ex * -dy + ey * dx) / L / max(r, 1.f) : 0; }
            }
        length += L;
        if (n == 1) break;
    }
    rows(y0, y1, [&](int a, int b) {
        for (int y = a; y < b; ++y) for (int x = x0; x < x1; ++x) {
            int i = y * W + x; float c = cover[i]; if (c <= 0) continue;
            if (s.kind == "lift") {                                           // a clean, damp brush takes paint away
                float take = 1 - s.strength * c; water[i] *= take;
                for (int k = 0; k < 3; ++k) { fl[k][i] *= take; se[k][i] *= take; dry[k][i] *= take; }
                continue;
            }
            if (s.wet < .35f) {                                               // a dry brush touches only the tops of the paper
                float run = along[i] / max(1.0, length), hair = noise(side[i] * s.size * .16f + 50, along[i] * .006f, s.seed + 7);
                float touch = paper[i] * .62f + hair * .55f - (.42f + .30f * run + .5f * (.35f - s.wet) - .1f);
                c *= smooth(0, .10f, touch); if (c <= 0) continue;
                for (int k = 0; k < 3; ++k) se[k][i] += s.color[k] * s.strength * c * .8f;
                water[i] = max(water[i], .06f * c); continue;
            }
            float want = s.wet * c * (1 + .25f * (blot[i] - .5f)), more = max(0.f, want - water[i]), swap = .30f * c;
            for (int k = 0; k < 3; ++k) {
                float C = s.color[k] * s.strength;
                fl[k][i] += (C * water[i] - fl[k][i]) * swap + C * more;
            }
            water[i] += more;
        }
    });
    if (s.kind != "lift") { bx0 = min(bx0, x0); by0 = min(by0, y0); bx1 = max(bx1, x1); by1 = max(by1, y1); }
    for (int k = 0; k < s.wait; ++k) step();
}

void dryAll()
{
    for (int k = 0; k < 1500 && bx0 < bx1; ++k) step();
    for (int k = 0; k < 3; ++k) for (int i = 0; i < W * H; ++i) { dry[k][i] += se[k][i] + fl[k][i]; se[k][i] = fl[k][i] = 0; }
    fill(damp.begin(), damp.end(), 0.f); fill(water.begin(), water.end(), 0.f);
    bx0 = W; by0 = H; bx1 = by1 = 0;
}

float toLinear(float c) { return c <= .04045f ? c / 12.92f : pow((c + .055f) / 1.055f, 2.4f); }
float toScreen(float c) { return c <= .0031308f ? c * 12.92f : 1.055f * pow(c, 1 / 2.4f) - .055f; }

int main(int argc, char **argv)
{
    fast(); ifstream in(argv[1]); if (argc > 3) threads = atoi(argv[3]);
    string word; int seed = 1; auto t0 = chrono::steady_clock::now(); double painting = 0;
    while (in >> word) {
        auto t = chrono::steady_clock::now();
        if (word == "canvas") {
            in >> W >> H >> seed; size_t n = size_t(W) * H;
            for (F *f : {&paper, &blot, &water, &damp, &fx, &fy, &wx, &wy, &cover, &along, &side, &fl[0], &fl[1], &fl[2], &se[0], &se[1], &se[2], &dry[0], &dry[1], &dry[2], &cx[0], &cx[1], &cx[2]}) f->assign(n, 0.f);
            rows(0, H, [&](int a, int b) { for (int y = a; y < b; ++y) for (int x = 0; x < W; ++x) {
                auto turned = [&](float a, float size, int k) { return noise((x * cos(a) - y * sin(a)) / size + 500, (x * sin(a) + y * cos(a)) / size + 500, seed + k); };
                float bump = .30f * turned(.5f, 3.4f, 0) + .30f * turned(1.2f, 4.6f, 1) + .25f * turned(2.2f, 7.5f, 2) + .15f * turned(.9f, 1.8f, 6);
                paper[y * W + x] = smooth(.25f, .75f, bump);
                blot[y * W + x] = smooth(.2f, .8f, .5f * noise(x / 31.f, y / 31.f, seed + 3) + .3f * noise(x / 13.f, y / 13.f, seed + 4) + .2f * noise(x / 5.f, y / 5.f, seed + 5));
            } });
            bx0 = W; by0 = H; bx1 = by1 = 0;
        } else if (word == "dry") dryAll();
        else if (word == "wait") { int n; in >> n; while (n-- > 0) step(); }
        else {
            Stroke s; s.kind = word; size_t n; in >> s.size >> s.color[0] >> s.color[1] >> s.color[2] >> s.strength >> s.wet >> s.seed >> s.wait >> n;
            for (float &c : s.color) c = -log(max(.006f, toLinear(c)));
            s.pens.resize(n); for (auto &p : s.pens) in >> p.x >> p.y >> p.p;
            paint(s);
        }
        painting += chrono::duration<double>(chrono::steady_clock::now() - t).count();
    }
    dryAll();
    vector<unsigned char> out(size_t(W) * H * 3); const float white[3] = {.965f, .945f, .895f};
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) {
        int i = y * W + x; float slope = paper[i] - paper[max(0, y - 1) * W + max(0, x - 1)];
        for (int k = 0; k < 3; ++k) out[i * 3 + k] = 255 * clamp01(toScreen(white[k] * (1 - .05f * slope) * exp(-dry[k][i]))) + .5f;
    }
    ofstream o(argv[2], ios::binary); o << "P6\n" << W << " " << H << "\n255\n"; o.write((char *)out.data(), out.size());
    fprintf(stderr, "%.2f s, %ld steps, %.1f ns per pixel and step\n", chrono::duration<double>(chrono::steady_clock::now() - t0).count(), stepsDone, painting * 1e9 / max(1.0, cellsDone));
}
