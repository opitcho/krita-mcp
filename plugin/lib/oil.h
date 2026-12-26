// SPDX-License-Identifier: GPL-3.0-or-later
// Oil paint. Our own code. Ideas from published work (Baxter and others 2004, "IMPaSTo"; Chen and others 2015,
// "Wetbrush"): paint is a height field, paint moves in both directions between brush and canvas, and relief is
// drawn from the height. No code was copied.
//
// The brush is a comb of bristle strips across the stroke. Each strip carries an amount of paint, a colour, and
// its own length. The comb is swept over the canvas in steps of one cell. Every cell it passes gives and takes.
// The wall where a loaded brush lands, the raised edges and the folds are placed by rules, not by flow.
#pragma once
#include "wet_paint.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <memory>
#include <vector>

namespace oil {

const int FINE = 2;                       // cells for each pixel, in each direction
const float SCALE = FINE;

struct Pen { float x, y, p; };            // in cells
struct Color { float c[3]; };             // pigment space, see pigment()
struct Cell { float h; Color top, deep; float dry; };
// h: thickness of the wet paint. top, deep: its colour above and below. dry: how much dry, flat paint is under it
// (0 to 1); then `deep` is the colour of that dry paint. The colours of a cell without paint mean nothing.
static_assert(sizeof(Cell) == 8 * sizeof(float), "a cell is 8 numbers");

struct Brush {
    float size = 120;                     // in cells
    Color color{};
    uint32_t seed = 1;
    float load = 1;                       // how much paint is on it: 0.2 dry, 1 normal, 1.6 heavy
    float mix = .3f;                      // 0 covers wet paint, 1 drags much of it along
    float length = 7.5f;                  // brush widths until it is empty
    float bristles = 40;                  // tufts across the brush: few and coarse, or many and fine
    float relief = 1;                     // thickness of the film and depth of the furrows
    float taper = 0;                      // how much the width follows the pressure: 0 not, 1 all of it
    float round = 0;                      // the start and the end: 0 a straight edge, 1 half a circle
    float grain = 0;                      // 1: the paint catches only on the threads of the canvas, also over other paint
    float opacity = 1;                    // below 1: a thin film, and the paint below shows through
    std::vector<Color> more;              // other colours on the same brush, side by side with the first
    bool erase = false;                   // scrape paint off, down to the canvas
};

// How thickness is shown. The default adds no light: thick paint is a lighter or darker version of its own colour.
struct Look {
    float relief = 1;                     // 0 flat, 1 normal
    float shine = 0;                      // wet highlights in the colour of the lamp. 0: none
    float from = 126;                     // where the lamp is: degrees, 0 right, 90 above, 180 left
    float lamp[3] = {1, 1, 1};            // linear colour
};

inline float clamp(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
inline float step(float a, float b, float v) { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }
inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
inline float bell(float v) { return v > 4 || v < -4 ? 0 : std::exp(-v * v); }

// Pigments absorb light, so mixing averages absorption, not light: yellow and blue give green.
// 1/sqrt(reflectance) lies between a plain average and the darker Kubelka-Munk average.
inline float toLinear(float s) { return s <= .04045f ? s / 12.92f : std::pow((s + .055f) / 1.055f, 2.4f); }
inline float toSrgb(float l) { l = clamp(l, 0, 1); return l <= .0031308f ? l * 12.92f : 1.055f * std::pow(l, 1 / 2.4f) - .055f; }
// Real paints reflect a little of the neighbouring colours too, so three overlapping bands are used, not plain RGB.
inline Color pigment(float r, float g, float b)
{
    r = toLinear(r); g = toLinear(g); b = toLinear(b);
    const float v[3] = {.95f * r + .05f * g, .75f * g + .25f * b, .87f * b + .13f * g}; Color k;
    for (int i = 0; i < 3; ++i) k.c[i] = 1 / std::sqrt(std::max(.0012f, v[i]));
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

const float WEAVE = .38f * SCALE;         // height of the canvas threads, in cells
inline float thread(int x, int y)         // the woven cloth
{
    const float k = 6.2832f / (4.2f * SCALE), wob = .6f * noise(x * .02f / SCALE, y * .02f / SCALE, 91);
    const float a = std::sin(x * k + wob + .8f * noise(x * .1f / SCALE, y * .015f / SCALE, 92)), b = std::sin(y * k - wob + .8f * noise(x * .015f / SCALE, y * .1f / SCALE, 93));
    return WEAVE * (.22f * std::max(a, b) + .42f * noise(x * .5f / SCALE, y * .5f / SCALE, 94) + .35f * noise(x * .16f / SCALE, y * .16f / SCALE, 95));
}

// How high the cloth is at a point, about -1 to 1, for paint that only catches on the threads. Linen: every thread has
// its own height, and is thick in some places and thin in others. It dips a little where another thread crosses over it.
inline float yarn(float across, float along, int other, uint32_t seed)
{
    const int n = int(std::floor(across)); const float off = 2 * (across - n) - 1;                       // -1 to 1 over the thread
    const float slub = noise(along * .16f, n * 7.3f, seed), wide = clamp(.72f + .34f * slub + .16f * lattice(n, 3, seed), .3f, 1.15f);
    const float over = ((n + other) & 1 ? 1.f : -1.f) * std::sin(3.14159f * (along - std::floor(along)));
    return 1 - off * off / (wide * wide) + .20f * over + .38f * lattice(n, 5, seed) + .45f * slub + .28f * noise(along * .55f, n * 3.1f, seed + 1);
}
inline float cloth(int x, int y)
{
    const float px = x / SCALE, py = y / SCALE, T = 3.1f;
    const float X = px / T + 1.3f * noise(px * .017f, py * .017f, 91) + .35f * noise(px * .06f, py * .025f, 92), Y = py / T + 1.3f * noise(px * .017f, py * .017f, 93) + .35f * noise(px * .025f, py * .06f, 97);
    const float warp = yarn(X, Y, int(std::floor(Y)), 98) - .22f, weft = yarn(Y, X, int(std::floor(X)) + 1, 99);      // the threads across lie a little higher
    const float top = std::max(warp, weft) + .25f * std::max(0.f, std::min(warp, weft));
    return .85f * top - .72f + .30f * noise(px * .10f, py * .10f, 95) + .30f * noise(px * .03f, py * .03f, 96) + .10f * noise(px * .7f, py * .7f, 94);
}

// One stroke. Points can come one after the other, as from a pen. The end of a brush stroke looks different from
// its middle, so `run(false)` stops one brush width before the last point, and `run(true)` paints the end.
class Sweep
{
public:
    explicit Sweep(const Brush &b);
    void add(const Pen &p);
    // Paints what is possible now. Returns the cells that changed.
    // With `trial` the caller takes everything back afterwards: a preview of the end while the pen is still down.
    QRect run(wet::Work &w, bool end, bool trial = false);
    bool started() const { return !m_line.empty(); }
    QRect rest() const;                    // the cells that the end of the stroke can still change
private:
    struct P { float x, y, p, dx, dy; };
    struct Strip { float load, reach, spill, lag, lift, begin; Color color, source; };
    void point(float x, float y, float p);
    void turn(int from, int to);
    float width(float p) const { return b.taper <= 0 ? 1 : std::max(mixf(1, .06f + .94f * p, b.taper), std::min(1.f, 2.5f / W)); }      // as a part of the size
    float bow(float v) const { return b.round <= 0 ? 0 : b.round * (1 - std::sqrt(std::max(0.f, 1 - 4 * v * v))); }                   // how far the edge of a round end lies behind its middle, 0 to 1
    void film_(Cell &p, float a, float put, const Color &c);
    void squeeze(wet::Work &w, const P &c, float way, float strength, uint32_t seed);
    void sweep(wet::Work &w, int i, int last, float still);
    void amount(wet::Work &w, int x, int y, float amount, const Color &c);
    void drop(wet::Work &w, float x, float y, float want, const Color &c);
    void settle(wet::Work &w);
    void touched(wet::Work &w, int x, int y);
    Cell *at(wet::Work &w, int x, int y) const { return reinterpret_cast<Cell *>(w.cell(x, y)); }

    Brush b; float W, film; uint32_t q; int J, look, hold;
    std::vector<P> m_line; std::vector<Strip> m_comb; std::vector<float> m_flow;
    Pen m_last{0, 0, 0}; bool m_any = false; float m_gone = 0, m_most = 0;      // length since the last point of the line
    int m_done = 0; bool m_landed = false, m_trial = false; float m_short = 1, m_tip = 0;      // m_short: below 1 in strokes shorter than the brush is wide
    int m_x0 = 1 << 30, m_y0 = 1 << 30, m_x1 = -1, m_y1 = -1;       // changed since the last run
    using Marks = std::vector<uint8_t>;
    std::vector<std::shared_ptr<Marks>> m_marks;                    // the cells this stroke changed, by tile
};

QImage picture(const wet::Paint &paint, const QRect &pixels, const Look &look);
Look readLook(const QByteArray &note);                                          // from JSON
void blendCells(float *now, const float *before, float share);                 // for masks
extern const wet::Engine ENGINE;

} // namespace oil
