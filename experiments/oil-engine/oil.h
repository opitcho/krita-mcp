// SPDX-License-Identifier: GPL-3.0-or-later
// Experiment: a small oil paint engine. Our own code, written from scratch. Ideas from published work
// (Baxter et al. 2004, "IMPaSTo"; Chen et al. 2015, "Wetbrush"): paint is a height field, paint moves
// in both directions between brush and canvas, and light comes from the height. No code was copied.
//
// The brush is a comb of bristle strips across the stroke. Each strip carries an amount of paint, a colour,
// and its own length. The comb is swept over the canvas in small steps. Every pixel it passes gives and takes paint.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace oil {

struct Pen { float x, y, p; };
struct Color { float c[3]; };                 // pigment space, see pigment()

struct Stroke {
    std::vector<Pen> pens;
    float size = 60;
    Color color{};
    uint32_t seed = 1;
    float load = 1;                           // how much paint is on the brush: 0.2 dry, 1 normal, 1.6 heavy
    float mix = .3f;                          // how much it mixes with wet paint below: 0 covers, 1 blends
};

inline float clamp(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
inline float step(float a, float b, float v) { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }
inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
inline float bell(float v) { return std::exp(-v * v); }

// Pigments absorb light, so mixing averages absorption, not light: yellow and blue give green.
// 1/sqrt(reflectance) lies between a plain average and the darker Kubelka-Munk average.
inline float toLinear(float s) { return s <= .04045f ? s / 12.92f : std::pow((s + .055f) / 1.055f, 2.4f); }
inline float toSrgb(float l) { l = clamp(l, 0, 1); return l <= .0031308f ? l * 12.92f : 1.055f * std::pow(l, 1 / 2.4f) - .055f; }
// Real paints reflect a little of the neighbouring colours too, so three overlapping bands are used instead of plain RGB.
inline Color pigment(float r, float g, float b)
{
    r = toLinear(r); g = toLinear(g); b = toLinear(b);
    const float v[3] = {.95f * r + .05f * g, .75f * g + .25f * b, .87f * b + .13f * g}; Color k;
    for (int i = 0; i < 3; ++i) k.c[i] = 1 / std::sqrt(std::max(.004f, v[i]));
    return k;
}
inline void unpigment(const Color &k, float *rgb)      // back to linear RGB
{
    const float r = 1 / (k.c[0] * k.c[0]), g = 1 / (k.c[1] * k.c[1]), b = 1 / (k.c[2] * k.c[2]), det = .75f * .87f - .25f * .13f;
    rgb[1] = std::max(0.f, (.87f * g - .25f * b) / det); rgb[2] = std::max(0.f, (.75f * b - .13f * g) / det); rgb[0] = std::max(0.f, (r - .05f * rgb[1]) / .95f);
}
inline Color blend(const Color &a, const Color &b, float t) { return {{mixf(a.c[0], b.c[0], t), mixf(a.c[1], b.c[1], t), mixf(a.c[2], b.c[2], t)}}; }

// Smooth noise from -1 to 1. The same seed always gives the same numbers.
inline float lattice(int x, int y, uint32_t s) { uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + s * 2246822519u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; return float(h & 0xffffff) / 8388607.5f - 1; }
inline float noise(float x, float y, uint32_t s)
{
    const float fx = std::floor(x), fy = std::floor(y); const int X = int(fx), Y = int(fy);
    float u = x - fx, v = y - fy; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
    return mixf(mixf(lattice(X, Y, s), lattice(X + 1, Y, s), u), mixf(lattice(X, Y + 1, s), lattice(X + 1, Y + 1, s), u), v);
}

struct Cell { float h = 0; Color top{{1, 1, 1}}, deep{{1, 1, 1}}; };     // wet paint: thickness, colour on top and below

class Canvas
{
public:
    int w, h;
    float weave;                              // height of the canvas threads, in pixels
    std::vector<Cell> cells;
    Canvas(int w_, int h_, float scale) : w(w_), h(h_), weave(.38f * scale), cells(size_t(w_) * h_), m_scale(scale) {}

    float thread(int x, int y) const          // the woven cloth
    {
        const float k = 6.2832f / (4.2f * m_scale), wob = .6f * noise(x * .02f / m_scale, y * .02f / m_scale, 91);
        const float a = std::sin(x * k + wob + .8f * noise(x * .1f / m_scale, y * .015f / m_scale, 92)), b = std::sin(y * k - wob + .8f * noise(x * .015f / m_scale, y * .1f / m_scale, 93));
        return weave * (.4f * std::max(a, b) + .3f * noise(x * .5f / m_scale, y * .5f / m_scale, 94) + .35f * noise(x * .16f / m_scale, y * .16f / m_scale, 95));
    }
    void paint(const Stroke &s);
    // Colour with light for one area: straight alpha, 8 bit RGBA. k canvas cells in each direction make one pixel.
    std::vector<unsigned char> image(int x0, int y0, int wide, int high, int k, float azimuth = 2.2f) const;

private:
    float m_scale;
    void add(int x, int y, float amount, const Color &c)
    {
        if (x < 0 || y < 0 || x >= w || y >= h || amount <= 0) return;
        Cell &p = cells[size_t(y) * w + x];
        p.deep = blend(p.deep, c, amount / (p.h + amount));
        p.top = p.h < .1f ? c : blend(p.top, c, 1 - std::exp(-amount / (.5f * m_scale)));
        p.h += amount;
    }
    void drop(float x, float y, float want, const Color &c)          // raises the paint around a point up to a height
    {
        const int X = int(std::floor(x)), Y = int(std::floor(y)); const float u = x - X, v = y - Y;
        for (int k = 0; k < 4; ++k) {
            const int px = X + (k & 1), py = Y + (k >> 1); if (px < 0 || py < 0 || px >= w || py >= h) continue;
            add(px, py, (want - cells[size_t(py) * w + px].h) * ((k & 1) ? u : 1 - u) * ((k >> 1) ? v : 1 - v) * .8f, c);
        }
    }
    void settle(int x0, int y0, int x1, int y1, int rounds);
};

inline void Canvas::paint(const Stroke &s)
{
    // 1. The line in steps of one pixel, with a smooth direction.
    struct P { float x, y, p, dx, dy; };
    std::vector<P> line;
    for (size_t i = 0; i + 1 < s.pens.size(); ++i) {
        const Pen &a = s.pens[i], &b = s.pens[i + 1];
        const int n = std::max(1, int(std::ceil(std::hypot(b.x - a.x, b.y - a.y))));
        for (int k = 0; k < n; ++k) { const float t = float(k) / n; line.push_back({mixf(a.x, b.x, t), mixf(a.y, b.y, t), mixf(a.p, b.p, t), 0, 0}); }
    }
    if (line.size() < 4) return;
    const int N = int(line.size()), look = std::max(2, int(s.size * .12f));
    for (int i = 0; i < N; ++i) {
        const P &a = line[std::max(0, i - look)], &b = line[std::min(N - 1, i + look)];
        const float d = std::max(1e-3f, std::hypot(b.x - a.x, b.y - a.y)); line[i].dx = (b.x - a.x) / d; line[i].dy = (b.y - a.y) / d;
    }

    // 2. The brush. Lengths are fractions of its width W.
    const float W = s.size, film = std::max(.020f * W, .55f * m_scale);
    const uint32_t q = s.seed * 7919u + 13;
    const int J = int(W * 1.16f) + 2;
    struct Strip { float load, reach, spill, lag, lift, begin; Color color, source; };
    std::vector<Strip> comb(J);
    for (int j = 0; j < J; ++j) {
        const float v = (j - (J - 1) * .5f) / W;                        // -0.58 to 0.58
        Strip &b = comb[j];
        b.load = s.load * clamp(1 + .55f * noise(v * 5, 3, q) + .35f * noise(v * 17, 5, q), .15f, 2);
        b.reach = .22f + .20f * noise(v * 6, 11, q) + .22f * noise(v * 26, 12, q) + .16f * noise(v * W * .45f, 13, q) + 1.1f * std::pow(std::fabs(v) * 1.82f, 12.f);
        b.spill = 0;
        b.lag = W * (.05f * noise(v * 7, 14, q) + .07f * noise(v * 24, 15, q) + .04f * noise(v * 60, 16, q));      // bristles start and end at different places
        b.begin = W * clamp(.05f + .06f * noise(v * 4, 19, q) + .012f * noise(v * 15, 20, q) + .25f * v * v, 0, .2f);
        b.lift = clamp(.16f + .16f * noise(v * 8, 17, q) + .16f * noise(v * 31, 18, q), 0, .5f);
        const float tone = 1 + .05f * noise(v * 9, 21, q) + .03f * noise(v * 40, 22, q);      // never mixed perfectly
        b.source = {{s.color.c[0] * tone, s.color.c[1] * tone, s.color.c[2] * tone}}; b.color = b.source;
    }

    // 3. Paint squeezed out where a loaded brush lands (way = -1), or stops while it is still pressed (way = 1).
    auto squeeze = [&](const P &c, float way, float strength, uint32_t seed) {
        if (strength < .03f) return;
        const int R = int(W * .85f);
        for (int y = int(c.y) - R; y <= int(c.y) + R; ++y) for (int x = int(c.x) - R; x <= int(c.x) + R; ++x) {
            const float ox = x - c.x, oy = y - c.y, u = way * (ox * c.dx + oy * c.dy) / W, v = (-ox * c.dy + oy * c.dx) / W;
            const float bend = .05f * noise(v * 5, 1, seed) + .025f * noise(v * 14, 2, seed) - .22f * v * v;
            const float wu = u + .04f * noise(u * 9, v * 9, seed + 5), wv = v + .05f * noise(u * 7, v * 7, seed + 6);
            const float wall = bell((wu - bend) / (.055f + .02f * noise(v * 6, 4, seed))) * step(.60f, .46f, std::fabs(wv));
            const float rim = bell((std::fabs(wv) - .5f) / .045f) * step(-.55f, -.02f, wu) * step(.10f, .0f, wu - bend);
            const float inside = step(-.34f, -.06f, wu) * step(.05f, -.05f, wu - bend) * step(.56f, .46f, std::fabs(wv));
            float a = wall + .75f * rim + .22f * inside;
            if (a < .01f) continue;
            const float fold = 1 - std::fabs(noise(wu * 11 + 3 * wv, wv * 6 - 4 * wu, seed + 7)), fine = 1 - std::fabs(noise(wu * 26, wv * 13, seed + 8));
            a *= .45f + .75f * fold * fold + .25f * fine;
            const int j = int(clamp(v * W + (J - 1) * .5f, 0, float(J - 1)));
            add(x, y, a * strength * .105f * W, comb[j].color);
        }
    };
    squeeze(line[0], -1, step(.5f, 1.6f, s.load) * step(.15f, .7f, line[0].p) * (.75f + .45f * noise(1, 2, q)), q + 100);

    // 4. The sweep. Every pixel between two positions of the comb is visited once.
    const float still = step(.35f, .7f, line[N - 1].p);                 // still pressed at the end, or lifted
    const float runs = 7.5f * W;                                        // the brush empties over about eight widths
    std::vector<float> flow(J);
    for (int i = 0; i + 1 < N; ++i) {
        const P &a = line[i], &b = line[i + 1];
        const float S = i / W, mx = (a.x + b.x) * .5f, my = (a.y + b.y) * .5f;
        float nx = -a.dy - b.dy, ny = a.dx + b.dx; const float nl = std::max(1e-3f, std::hypot(nx, ny)); nx /= nl; ny /= nl;
        const bool wide = std::fabs(nx) > std::fabs(ny);
        const float major = wide ? nx : ny, minor = wide ? ny : nx, m0 = wide ? mx : my, o0 = wide ? my : mx, far = (.58f * W + 2) * std::fabs(major);
        for (int m = int(std::floor(m0 - far)); m <= int(std::ceil(m0 + far)); ++m) {
            const int o = int(std::floor(o0 + (m - m0) / major * minor));
            for (int e = o - 1; e <= o + 2; ++e) {
                const int x = wide ? m : e, y = wide ? e : m;
                if (x < 0 || y < 0 || x >= w || y >= h) continue;
                if ((x - a.x) * a.dx + (y - a.y) * a.dy < 0 || (x - b.x) * b.dx + (y - b.y) * b.dy >= 0) continue;
                const float v = ((x - mx) * nx + (y - my) * ny) / W;
                const float wander = v + .018f * noise(S * .9f, v * 3, q + 30) + .006f * noise(S * 4, v * 9, q + 31);
                const int j = int(std::lround(wander * W + (J - 1) * .5f));
                if (j < 0 || j >= J) continue;
                Strip &br = comb[j];
                Cell &p = cells[size_t(y) * w + x];

                // Bristle marks: coarse, middle and fine furrows that start, stop and drift. Some areas stay smooth.
                const float vw = wander + .05f * noise(S * .55f, v * 2, q + 32);
                const float rough = step(.0f, .75f, noise(v * 3.2f, S * .9f, q + 40) + .5f * noise(v * 9, S * 1.7f, q + 41));
                const float mark = .34f * noise(vw * 6, S * .7f, q + 42) + rough * (.75f * noise(vw * 21, S * 1.1f, q + 43) + .5f * noise(vw * 52, S * 1.8f, q + 44)) + (.05f + .12f * rough) * noise(vw * W * .45f, S * 3, q + 45);
                // Thick paint sticks and slips, and leaves short slanted folds behind the bristles.
                const float line1 = noise(S * 1.1f + v * 1.3f, v * 2.6f - S * .5f, q + 60), where = noise(S * 1.4f, v * 3, q + 61);
                const float fold = step(.30f, .55f, where) * step(.35f, .7f, S) * (line1 > 0 ? bell(line1 / .035f) : bell(line1 / .13f)) * (.6f + .5f * noise(S * 11, v * 11, q + 62));

                // Does this bristle touch? Long ones reach first; paint on the brush fills the valleys of the cloth.
                const float full = std::min(1.f, br.load), relief = thread(x, y) / weave * std::exp(-p.h / (1.2f * weave));
                if (i < br.begin) continue;
                const float soft = step(0, .12f, (i - br.begin) / W), press = line[std::clamp(int(i + 2 * br.lag * step(.3f, 1.2f, S)), 0, N - 1)].p;
                const float touch = step(-.07f, .11f, 1.25f * press - br.reach * (1.45f - .5f * full) + .22f * relief - .2f + .35f * full - .75f * (1 - full) * (1 - full)) * mixf(step(0, .10f, float(N - 1 - i) / W - br.lift), 1, still);
                if (touch <= 0) continue;

                // Take: paint that is higher than the gap under the bristle is pushed along.
                const float gap = film * clamp(1 + .9f * mark, .12f, 3) * (1.35f - .6f * press), take = touch * (.15f + .40f * soft) * std::max(0.f, p.h - gap);
                if (take > 0) {
                    br.color = blend(br.color, p.top, (.25f + .75f * s.mix) * take / (take + film * 26 * (.25f + br.load)));
                    br.load += .6f * take / film / runs; br.spill += .8f * take * soft;
                    p.h -= take; p.top = blend(p.top, p.deep, .25f);
                }
                // Give: what the brush carries, more under ridges than in furrows. Pushed paint falls behind unevenly.
                const float put = touch * film * clamp(1 + 1.05f * mark, .10f, 3) * std::pow(clamp(br.load, 0, 2.2f), .8f) / (1 + .55f * p.h / film);
                float extra = 0;
                if (br.spill > film * 1.2f) { extra = br.spill * clamp(.05f + .06f * noise(v * 9, S * 1.6f, q + 46), 0, 1) * touch; br.spill -= extra; }
                const float give = put + extra + fold * touch * film * 2.6f * full; const bool on = p.h > .05f * film;
                const float wet = on ? clamp(p.h / (p.h + .8f * give), 0, .75f) * clamp(.42f + .5f * noise(vw * 19, S * .8f, q + 47) + .3f * noise(vw * 6, S * .6f, q + 48), 0, 1) * std::min(1.f, .15f + 1.1f * s.mix) : 0;   // streaks of the paint below
                const Color c = blend(br.color, p.top, wet);
                p.deep = blend(p.deep, c, give / (p.h + give + 1e-6f)); p.top = on ? blend(p.top, c, clamp(1.6f * give / film, 0, 1)) : c; p.h += give;
                br.load = std::max(0.f, br.load - put / film / runs);
                br.color = blend(br.color, br.source, .035f * full * 60 / W);
            }
        }
        // Paint on the brush creeps sideways, and is squeezed out at both edges as a raised lip.
        for (int j = 0; j < J; ++j) flow[j] = comb[j].load;
        for (int j = 1; j + 1 < J; ++j) comb[j].load += .04f * (flow[j - 1] + flow[j + 1] - 2 * flow[j]);
        for (int side = -1; side <= 1; side += 2) {
            float mean = 0, spill = 0; const int band = std::max(2, int(W * .10f)), edge = int((J - 1) * .5f + side * .42f * W);
            for (int k = 0; k < band; ++k) { Strip &t = comb[int((J - 1) * .5f + side * (.5f * W - k))]; mean += t.load / band; spill += t.spill / band; t.spill *= .985f; }
            const float burst = std::max(.12f, .5f + .7f * noise(S * 2.6f, side * 7.f, q + 50) + .6f * noise(S * 8, side * 9.f, q + 51));
            const float amount = (step(.35f, 1.0f, mean) * .085f * W + .10f * spill) * burst * step(.2f, .6f, a.p) * mixf(step(.05f, .3f, float(N - i) / W), 1, still);
            if (amount < .02f * film) continue;
            const float r = std::max(.8f * m_scale, W * (.024f + .012f * noise(S * 5, side * 3.f, q + 52))), at = side * W * (.515f + .022f * noise(S * 2.4f, side * 5.f, q + 53) + .016f * noise(S * 9, side * 5.f, q + 54) + .006f * noise(S * 30, side * 5.f, q + 55));
            for (float o = -2.4f * r; o <= 2.4f * r; o += 1) {
                const float want = amount * bell(o / r);
                drop(a.x - a.dy * (at + o), a.y + a.dx * (at + o), want, comb[edge].color);
                drop((a.x + b.x - (a.dy + b.dy) * (at + o)) * .5f, (a.y + b.y + (a.dx + b.dx) * (at + o)) * .5f, want, comb[edge].color);
            }
        }
    }
    float left = 0; for (const Strip &b : comb) left += b.load / J;
    squeeze(line[N - 1], 1, step(.3f, 1.1f, left) * step(.35f, .9f, line[N - 1].p), q + 200);
    float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
    for (const P &p : line) { x0 = std::min(x0, p.x); y0 = std::min(y0, p.y); x1 = std::max(x1, p.x); y1 = std::max(y1, p.y); }
    settle(int(x0 - W), int(y0 - W), int(x1 + W), int(y1 + W), 3);
}

// Thick paint keeps its shape, but the sharpest edges sink.
inline void Canvas::settle(int x0, int y0, int x1, int y1, int rounds)
{
    x0 = std::max(1, x0); y0 = std::max(1, y0); x1 = std::min(w - 2, x1); y1 = std::min(h - 2, y1);
    if (x1 <= x0 || y1 <= y0) return;
    const int cw = x1 - x0 + 1; std::vector<float> d(size_t(cw) * (y1 - y0 + 1));
    for (int r = 0; r < rounds; ++r) {
        for (int y = y0; y <= y1; ++y) for (int x = x0; x <= x1; ++x) {
            const size_t i = size_t(y) * w + x; const float c = cells[i].h; float sum = 0;
            for (const long o : {-1l, 1l, -long(w), long(w)}) { const float n = cells[i + o].h; if (c > 0 && n > 0) { const float t = n - c; sum += t * (std::fabs(t) > .7f * m_scale * .5f ? .21f : .07f); } }
            d[size_t(y - y0) * cw + x - x0] = sum;
        }
        for (int y = y0; y <= y1; ++y) for (int x = x0; x <= x1; ++x) { float &v = cells[size_t(y) * w + x].h; v = std::max(0.f, v + d[size_t(y - y0) * cw + x - x0]); }
    }
}

inline std::vector<unsigned char> Canvas::image(int x0, int y0, int wide, int high, int k, float az) const
{
    const int edge = int(16 * m_scale), X0 = x0 * k - edge, Y0 = y0 * k - edge, WW = wide * k + 2 * edge, HH = high * k + 2 * edge;
    std::vector<float> z(size_t(WW) * HH);
    for (int y = 0; y < HH; ++y) for (int x = 0; x < WW; ++x) {
        const int cx = std::clamp(x + X0, 0, w - 1), cy = std::clamp(y + Y0, 0, h - 1); const float p = cells[size_t(cy) * w + cx].h;
        z[size_t(y) * WW + x] = p + (p < 9 * weave ? thread(cx, cy) * std::exp(-p / (2.5f * weave)) : 0);
    }
    const float el = .82f, lx = std::cos(az) * std::cos(el), ly = -std::sin(az) * std::cos(el), lz = std::sin(el), hz = lz + 1, hl = std::sqrt(lx * lx + ly * ly + hz * hz);
    auto at = [&](int x, int y) { return z[size_t(std::clamp(y, 0, HH - 1)) * WW + std::clamp(x, 0, WW - 1)]; };
    std::vector<unsigned char> out(size_t(wide) * high * 4);
    for (int oy = 0; oy < high; ++oy) for (int ox = 0; ox < wide; ++ox) {
        float sum[4] = {0, 0, 0, 0};
        for (int sy = 0; sy < k; ++sy) for (int sx = 0; sx < k; ++sx) {
            const int x = ox * k + sx + edge, y = oy * k + sy + edge, cx = x + X0, cy = y + Y0;
            if (cx < 0 || cy < 0 || cx >= w || cy >= h) continue;
            const Cell &p = cells[size_t(cy) * w + cx]; const float here = at(x, y);
            float shade = 0;                                           // the shadow of thicker paint towards the light
            for (int n = 1; n <= 14; ++n) { const float d = n * m_scale * .9f, rise = at(int(x + std::cos(az) * d), int(y - std::sin(az) * d)) - here - d * std::tan(el) * .9f; shade = std::max(shade, rise / (1.5f * m_scale)); }
            shade = clamp(shade, 0, 1) * .55f;
            const float body = step(.05f, .75f, p.h / m_scale), a = std::max(body, body + (1 - body) * shade * .6f);       // thick paint also throws a shadow on the bare canvas
            if (a <= 0) continue;
            const float gx = (at(x + 1, y) - at(x - 1, y)) * .5f, gy = (at(x, y + 1) - at(x, y - 1)) * .5f, nl = 1 / std::sqrt(1 + gx * gx + gy * gy);
            const float dif = std::max(0.f, (-gx * lx - gy * ly + lz) * nl), hf = std::max(0.f, (-gx * lx - gy * ly + hz) * nl / hl);
            const float lit = (.30f + .70f * dif / lz) * (1 - shade), gloss = (.22f * std::pow(hf, 120.f) + .02f * std::pow(hf, 16.f)) * (1 - shade) * body;
            float rgb[3]; unpigment(p.top, rgb);
            for (int c = 0; c < 3; ++c) sum[c] += clamp(rgb[c] * lit + gloss, 0, 1) * body;
            sum[3] += a;
        }
        unsigned char *o = &out[(size_t(oy) * wide + ox) * 4];
        for (int c = 0; c < 3; ++c) o[c] = sum[3] > 0 ? (unsigned char)std::lround(255 * toSrgb(sum[c] / sum[3])) : 0;
        o[3] = (unsigned char)std::lround(255 * sum[3] / (k * k));
    }
    return out;
}
} // namespace oil
