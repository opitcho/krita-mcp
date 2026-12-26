// SPDX-License-Identifier: GPL-3.0-or-later
#include "oil.h"

#include <QColor>
#include <QJsonDocument>
#include <QJsonObject>
#include <thread>

namespace oil {

Sweep::Sweep(const Brush &brush) : b(brush)
{
    W = std::max(4.f, b.size); film = std::max(.020f * W, .55f * SCALE) * (.4f + .6f * b.relief); q = b.seed * 7919u + 13;
    J = int(W * 1.16f) + 2; look = std::max(2, int(W * .12f)); hold = int(W * .62f) + look + 2;
    m_comb.resize(J); m_flow.resize(J);
    const float tufts = clamp(b.bristles, 4, 400) / 40;
    for (int j = 0; j < J; ++j) {
        const float v = (j - (J - 1) * .5f) / W;                        // -0.58 to 0.58
        Strip &s = m_comb[j];
        s.load = b.load * clamp(1 + .55f * noise(v * 5, 3, q) + .35f * noise(v * 17 * tufts, 5, q), .15f, 2);
        s.reach = .22f + .20f * noise(v * 6, 11, q) + .22f * noise(v * 26 * tufts, 12, q) + .07f * noise(v * W * .45f, 13, q) + 1.1f * std::pow(std::fabs(v) * 1.82f, 12.f);
        s.spill = 0;
        s.lag = W * (.05f * noise(v * 7, 14, q) + .07f * noise(v * 24 * tufts, 15, q) + .04f * noise(v * 60, 16, q));     // bristles start and end at different places
        s.begin = W * clamp(.05f + .06f * noise(v * 4, 19, q) + .012f * noise(v * 15, 20, q) + .25f * v * v, 0, .2f);
        s.lift = clamp(.16f + .16f * noise(v * 8, 17, q) + .16f * noise(v * 31, 18, q), 0, .5f);
        const float tone = 1 + .05f * noise(v * 9, 21, q) + .03f * noise(v * 40, 22, q);     // never mixed perfectly
        const Color *from = &b.color;
        if (!b.more.empty()) {                                          // streaks: each colour has its part of the brush, with hairs of the others in it
            const int k = int(b.more.size()) + 1, at = int(clamp((v / 1.16f + .5f) * k + .9f * noise(v * 9, 23, q) + 1.3f * noise(v * 31, 24, q), 0, k - .01f));
            if (at) from = &b.more[at - 1];
        }
        s.source = {{from->c[0] * tone, from->c[1] * tone, from->c[2] * tone}}; s.color = s.source;
    }
}

// ---- the line: points one cell apart, whatever the distance of the pen points

void Sweep::point(float x, float y, float p) { m_line.push_back({x, y, p, 1, 0}); }

void Sweep::add(const Pen &p)
{
    m_most = std::max(m_most, p.p);
    if (!m_any) { m_any = true; m_last = p; point(p.x, p.y, p.p); m_gone = 0; return; }
    const float d = std::hypot(p.x - m_last.x, p.y - m_last.y);
    if (d < 1e-4f) { m_last.p = p.p; return; }
    float t = 1 - m_gone;
    for (; t <= d; t += 1) point(mixf(m_last.x, p.x, t / d), mixf(m_last.y, p.y, t / d), mixf(m_last.p, p.p, t / d));
    m_gone = d - (t - 1); m_last = p;
}

void Sweep::turn(int from, int to)
{
    const int N = int(m_line.size());
    for (int i = std::max(0, from); i < std::min(N, to); ++i) {
        const P &a = m_line[std::max(0, i - look)], &c = m_line[std::min(N - 1, i + look)];
        const float d = std::max(1e-3f, std::hypot(c.x - a.x, c.y - a.y)); m_line[i].dx = (c.x - a.x) / d; m_line[i].dy = (c.y - a.y) / d;
    }
}

QRect Sweep::rest() const
{
    float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
    for (size_t i = size_t(std::max(0, m_done - 1)); i < m_line.size(); ++i) { const P &p = m_line[i]; x0 = std::min(x0, p.x); y0 = std::min(y0, p.y); x1 = std::max(x1, p.x); y1 = std::max(y1, p.y); }
    const int m = int(W * .95f) + 4; if (x1 < x0) return QRect();
    return QRect(QPoint(int(x0) - m, int(y0) - m), QPoint(int(x1) + m, int(y1) + m));
}

QRect Sweep::run(wet::Work &w, bool end, bool trial)
{
    m_trial = trial; m_x0 = m_y0 = 1 << 30; m_x1 = m_y1 = -1;
    if (end && m_any && m_line.size() < 4) {                             // a dot: a very short dab
        Pen c = m_last; c.p = mixf(std::max(m_most, .75f), m_most, b.taper); m_line.clear(); const int n = std::max(4, int(W * .6f * width(c.p)));
        for (int i = 0; i < n; ++i) point(c.x + i - n * .5f, c.y, c.p);
    }
    else if (end && m_any && !m_landed && (b.round > 0 || b.taper > 0) && m_line.size() < size_t(.6f * W * width(m_most))) {       // a touch: as long as a dab, the way the pen went
        const P from = m_line.front(), to = m_line.back(); const float d = std::max(1e-3f, std::hypot(to.x - from.x, to.y - from.y)); const int n = std::max(4, int(.6f * W * width(m_most)));
        m_line.clear(); for (int i = 0; i < n; ++i) { const float s = i - n * .5f; point((from.x + to.x) * .5f + s * (to.x - from.x) / d, (from.y + to.y) * .5f + s * (to.y - from.y) / d, m_most); }
    }
    const int N = int(m_line.size()), stop = end ? N - 1 : N - 1 - hold;
    if (stop > m_done) {
        turn(m_done, end ? N : stop + 2);
        const auto quiet = [&](uint32_t s) { return .75f + .45f * noise(1, 2, s); };
        if (!m_landed) { m_landed = true; if (end) m_short = clamp(N / (1.5f * W), .1f, 1); m_tip = end ? std::min(.5f * W, .5f * N) : .5f * W; if (!b.erase) squeeze(w, m_line[0], -1, step(.5f, 1.6f, b.load) * step(.15f, .7f, m_line[0].p) * quiet(q) * .75f, q + 100); }
        const float still = end ? step(.35f, .7f, m_line[N - 1].p) : 1;  // still pressed at the end, or lifted
        for (; m_done < stop; ++m_done) sweep(w, m_done, end ? N : N + (1 << 20), still);
    }
    if (end && N && !b.erase) {
        float left = 0; for (const Strip &s : m_comb) left += s.load / J;
        squeeze(w, m_line[N - 1], 1, step(.3f, 1.1f, left) * step(.35f, .9f, m_line[N - 1].p), q + 200);
        if (!trial) settle(w);
    }
    return m_x1 < m_x0 ? QRect() : QRect(QPoint(m_x0, m_y0), QPoint(m_x1, m_y1));
}

void Sweep::touched(wet::Work &w, int x, int y)
{
    m_x0 = std::min(m_x0, x); m_y0 = std::min(m_y0, y); m_x1 = std::max(m_x1, x); m_y1 = std::max(m_y1, y);
    if (m_trial) return;
    const int across = (w.w + wet::SIDE - 1) / wet::SIDE;
    if (m_marks.empty()) m_marks.resize(size_t(across) * ((w.h + wet::SIDE - 1) / wet::SIDE));
    auto &t = m_marks[size_t(y / wet::SIDE) * across + x / wet::SIDE]; if (!t) t.reset(new Marks(wet::SIDE * wet::SIDE));
    (*t)[size_t(y % wet::SIDE) * wet::SIDE + x % wet::SIDE] = 1;
}

// ---- putting paint on the canvas

inline void under(Cell &p, float amount, const Color &c) { if (p.dry <= 0) p.deep = p.h > 0 ? blend(p.deep, c, amount / (p.h + amount)) : c; }

void Sweep::amount(wet::Work &w, int x, int y, float amount, const Color &c)
{
    if (x < 0 || y < 0 || x >= w.w || y >= w.h || amount <= 0) return;
    Cell &p = *at(w, x, y); under(p, amount, c);
    p.top = p.h < .1f ? c : blend(p.top, c, 1 - std::exp(-amount / (.5f * SCALE)));
    p.h += amount; touched(w, x, y);
}

void Sweep::drop(wet::Work &w, float x, float y, float want, const Color &c)          // raises the paint around a point up to a height
{
    const int X = int(std::floor(x)), Y = int(std::floor(y)); const float u = x - X, v = y - Y;
    for (int k = 0; k < 4; ++k) {
        const int px = X + (k & 1), py = Y + (k >> 1); if (px < 0 || py < 0 || px >= w.w || py >= w.h) continue;
        amount(w, px, py, (want - at(w, px, py)->h) * ((k & 1) ? u : 1 - u) * ((k >> 1) ? v : 1 - v) * .8f, c);
    }
}

// Paint squeezed out where a loaded brush lands (way = -1), or stops while it is still pressed (way = 1).
void Sweep::squeeze(wet::Work &w, const P &c, float way, float strength, uint32_t seed)
{
    strength *= 1 - std::min(1.f, 1.3f * b.grain); if (strength < .03f || b.opacity < 1) return;
    const float Wide = W, W = Wide * width(c.p); const int R = int(W * .85f);
    for (int y = std::max(0, int(c.y) - R); y <= std::min(w.h - 1, int(c.y) + R); ++y) for (int x = std::max(0, int(c.x) - R); x <= std::min(w.w - 1, int(c.x) + R); ++x) {
        const float ox = x - c.x, oy = y - c.y, u = way * (ox * c.dx + oy * c.dy) / W, v = (-ox * c.dy + oy * c.dx) / W;
        if (u < -.75f || u > .4f || std::fabs(v) > .72f) continue;
        const float bend = .05f * noise(v * 5, 1, seed) + .025f * noise(v * 14, 2, seed) - .22f * v * v - .5f * bow(clamp(v, -.5f, .5f));
        const float wu = u + .04f * noise(u * 9, v * 9, seed + 5), wv = v + .05f * noise(u * 7, v * 7, seed + 6);
        const float wall = bell((wu - bend) / (.055f + .02f * noise(v * 6, 4, seed))) * step(.60f, .46f, std::fabs(wv)) * clamp(.75f + .7f * noise(v * 4.3f, 9, seed), .1f, 1.3f);
        const float rim = bell((std::fabs(wv) - .5f) / .045f) * step(-.55f, -.02f, wu) * step(.10f, .0f, wu - bend);
        const float inside = step(-.34f, -.06f, wu) * step(.05f, -.05f, wu - bend) * step(.56f, .46f, std::fabs(wv));
        float a = wall + .75f * rim + .22f * inside;
        if (a < .01f) continue;
        const float fold = 1 - std::fabs(noise(wu * 11 + 3 * wv, wv * 6 - 4 * wu, seed + 7)), fine = 1 - std::fabs(noise(wu * 26, wv * 13, seed + 8));
        a *= .45f + .75f * fold * fold + .25f * fine;
        const int j = int(clamp(v * Wide + (J - 1) * .5f, 0, float(J - 1)));
        amount(w, x, y, a * strength * .105f * W * b.relief, m_comb[j].color);
    }
}

// A thin film: it lies over what is there like a glaze, and hardly adds thickness.
void Sweep::film_(Cell &p, float a, float put, const Color &c)
{
    const float before = step(.02f, .40f, p.h / SCALE), after = 1 - (1 - before) * (1 - a), t = before <= 0 ? 1 : a / std::max(1e-4f, after);
    under(p, put * a + 1e-6f, c);
    for (int k = 0; k < 3; ++k) p.top.c[k] = 1 / mixf(1 / (before <= 0 ? c : p.top).c[k], 1 / c.c[k], t);           // light is averaged here, so a light film also shows on dark paint
    if (before < .999f) p.h = std::max(p.h, SCALE * (.02f + .38f * (.5f - std::sin(std::asin(clamp(1 - 2 * after, -1, 1)) / 3))));      // the height that covers this much
    p.h += .15f * a * put * before;
}

// One step of the comb. Every cell between two positions is visited once. `last` is the number of points of the stroke.
void Sweep::sweep(wet::Work &w, int i, int last, float still)
{
    const float runs = std::max(.5f, b.length) * (W + 50), tufts = clamp(b.bristles, 4, 400) / 40, fineness = W * .45f, deepness = clamp(b.relief, 0, 2);
    const int known = int(m_line.size());
    const P &a = m_line[i], &c1 = m_line[i + 1];
    const float f = width((a.p + c1.p) * .5f), glaze = clamp(b.opacity, 0, 1); const bool thin = glaze < 1;
    const float S = i / W, mx = (a.x + c1.x) * .5f, my = (a.y + c1.y) * .5f, toEnd = float(last - 1 - i) / W;
    float nx = -a.dy - c1.dy, ny = a.dx + c1.dx; const float nl = std::max(1e-3f, std::hypot(nx, ny)); nx /= nl; ny /= nl;
    const bool wide = std::fabs(nx) > std::fabs(ny);
    const float major = wide ? nx : ny, minor = wide ? ny : nx, m0 = wide ? mx : my, o0 = wide ? my : mx, far = (.58f * W * f + 2) * std::fabs(major);
    for (int m = std::max(0, int(std::floor(m0 - far))); m <= std::min((wide ? w.w : w.h) - 1, int(std::ceil(m0 + far))); ++m) {
        const int o = int(std::floor(o0 + (m - m0) / major * minor));
        for (int e = o - 1; e <= o + 2; ++e) {
            const int x = wide ? m : e, y = wide ? e : m;
            if (x < 0 || y < 0 || x >= w.w || y >= w.h) continue;
            if ((x - a.x) * a.dx + (y - a.y) * a.dy < 0 || (x - c1.x) * c1.dx + (y - c1.y) * c1.dy >= 0) continue;
            const float v = ((x - mx) * nx + (y - my) * ny) / (W * f);
            const float wander = v + .018f * noise(S * .9f, v * 3, q + 30) + .006f * noise(S * 4, v * 9, q + 31);
            const int j = int(std::lround(wander * W + (J - 1) * .5f));
            if (j < 0 || j >= J) continue;
            Strip &br = m_comb[j]; const float tip = b.round > 0 ? m_tip * f * bow(clamp(v + .03f * noise(v * 21, 25, q), -.5f, .5f)) : 0;
            if (i < br.begin * m_short + tip) continue;
            Cell &p = *at(w, x, y);

            // Does this bristle touch? Long ones reach first; paint on the brush fills the valleys of the cloth.
            const float full = std::min(1.f, br.load), bare = p.dry > .5f ? 0 : std::exp(-p.h / (1.2f * WEAVE)), relief = bare > .02f ? thread(x, y) / WEAVE * bare : 0;
            const float soft = step(0, .12f * m_short, (i - br.begin * m_short - tip) / W), pen = m_line[std::clamp(int(i + 2 * br.lag * step(.3f, 1.2f, S)), 0, known - 1)].p, press = b.taper > 0 ? pen + b.taper * .75f * (1 - pen) : pen;       // a brush that narrows keeps its hairs together
            float touch = step(-.07f, .11f, 1.25f * press - br.reach * (1.45f - .5f * full) + .09f * relief - .12f + .35f * full - .95f * (1 - full) * (1 - full)) * mixf(step(0, .10f * m_short, toEnd - br.lift * m_short), 1, still);
            if (tip > 0) touch *= step(0, .05f * m_short, toEnd - tip / W);
            float caught = 1;                                            // how much of the paint the threads take here
            if (b.grain > 0 && touch > 0) { const float firm = clamp(press * (.35f + .65f * full), 0, 1); caught = mixf(1, step(-.42f, .42f, cloth(x, y) + 1.5f * firm - .95f + .25f * noise(v * 14, S * .8f, q + 80)), b.grain); touch *= caught; }
            if (thin && b.erase) touch *= glaze;
            if (touch <= 0) continue;
            if (b.erase) {
                p.h *= 1 - .97f * touch; p.dry *= 1 - .97f * touch; if (p.h < .02f && p.dry < .02f) p = Cell{};
                touched(w, x, y); continue;
            }

            // Bristle marks: coarse, middle and fine furrows that start, stop and drift. Some areas stay smooth.
            const float vw = wander + .05f * noise(S * .55f, v * 2, q + 32) + .012f * noise(S * 2.1f, v * 6, q + 33);
            const float rough = step(.0f, .75f, noise(v * 3.2f, S * .9f, q + 40) + .5f * noise(v * 9, S * 1.7f, q + 41));
            const float mark = deepness * (.34f * noise(vw * 6, S * .7f, q + 42) + rough * (.75f * noise(vw * 21 * tufts, S * 1.5f, q + 43) + .5f * noise(vw * 52 * tufts, S * 2.8f, q + 44)) + (.05f + .12f * rough) * noise(vw * fineness, S * 4.5f, q + 45));
            // Thick paint sticks and slips, and leaves short slanted folds behind the bristles.
            float fold = step(.30f, .55f, noise(S * 1.4f, v * 3, q + 61)) * step(.35f, .7f, S);
            if (fold > 0) { const float line = noise(S * 1.1f + v * 1.3f, v * 2.6f - S * .5f, q + 60); fold *= (line > 0 ? bell(line / .035f) : bell(line / .13f)) * (.6f + .5f * noise(S * 11, v * 11, q + 62)); }

            // Take: paint that is higher than the gap under the bristle is pushed along.
            const float gap = film * clamp(1 + .9f * mark, .12f, 3) * (1.35f - .6f * press), take = touch * (.15f + .40f * soft) * std::max(0.f, p.h - gap) * glaze;
            if (take > 0) {
                br.color = blend(br.color, p.top, (.25f + .75f * b.mix) * take / (take + film * 26 * (.25f + br.load)));
                br.load += .6f * take / film / runs; br.spill += .8f * take * soft;
                p.h -= take; p.top = blend(p.top, p.deep, .25f);
            }
            // Give: what the brush carries, more under ridges than in furrows. Pushed paint falls behind unevenly.
            const float put = touch * film * clamp(1 + 1.05f * mark, .22f, 3) * std::pow(clamp(br.load, 0, 2.2f), .55f) / (1 + .55f * p.h / film);
            float extra = 0;
            if (br.spill > film * 1.2f) { extra = br.spill * clamp(.05f + .06f * noise(v * 9, S * 1.6f, q + 46), 0, 1) * touch; br.spill -= extra; }
            const float give = put + extra + fold * touch * film * 2.6f * full * deepness; const bool on = p.h > .05f * film;
            // Two paints are not averaged. Each bristle lays down its own paint or what it dragged along, side by side.
            Color c = blend(br.source, br.color, .35f);
            if (on) {
                const float wet = clamp(p.h / (p.h + .8f * give), 0, .75f) * clamp(.42f + .5f * noise(vw * 19 * tufts, S * .8f, q + 47) + .3f * noise(vw * 6, S * .6f, q + 48), 0, 1) * std::min(1.f, .15f + 1.1f * b.mix);
                const float pick = .5f + .5f * noise(vw * W * .11f, S * .35f, q + 70) + .25f * noise(vw * W * .31f, S * 1.3f, q + 71);
                const float dragged = wet > 0 ? step(-.16f, .16f, wet * 1.5f - pick) : 0;
                if (dragged > 0) c = blend(c, blend(p.top, br.color, .15f), dragged);
            }
            if (thin || caught < .97f) { film_(p, std::min(1.f, (thin ? 1 : 1.35f) * glaze * touch) * clamp(1 + .35f * mark, .5f, 1.4f) * std::min(1.f, .35f + .65f * full), give, c); if (!thin) p.h += .7f * caught * give; }
            else { under(p, give + 1e-6f, c); p.top = on ? blend(p.top, c, clamp(1.6f * give / film, 0, 1)) : c; p.h += give; }
            touched(w, x, y);
            br.load = std::max(0.f, br.load - put * glaze / film / runs);
            br.color = blend(br.color, br.source, std::min(1.f, .035f * full * 60 / W));
        }
    }
    if (b.erase || thin) return;
    // Paint on the brush creeps sideways, and is squeezed out at both edges as a raised lip.
    for (int j = 0; j < J; ++j) m_flow[j] = m_comb[j].load;
    for (int j = 1; j + 1 < J; ++j) m_comb[j].load += .04f * (m_flow[j - 1] + m_flow[j + 1] - 2 * m_flow[j]);
    for (int side = -1; side <= 1; side += 2) {
        float mean = 0, spill = 0; const int band = std::max(2, int(W * .10f)), edge = int((J - 1) * .5f + side * .42f * W);
        for (int k = 0; k < band; ++k) { Strip &t = m_comb[std::clamp(int((J - 1) * .5f + side * (.5f * W - k)), 0, J - 1)]; mean += t.load / band; spill += t.spill / band; t.spill *= .985f; }
        const float burst = clamp(.42f + .8f * noise(S * 1.9f, side * 7.f, q + 50) + .6f * noise(S * 8, side * 9.f, q + 51), 0, 2);     // the lip comes and goes
        const float amount = (1 - std::min(1.f, 1.3f * b.grain)) * f * (step(.35f, 1.0f, mean) * .085f * W * b.relief + .10f * spill) * burst * step(.2f, .6f, a.p) * mixf(step(.05f, .3f, float(last - i) / W), 1, still) * (b.round > 0 ? step(.7f, 1.1f, i / (m_tip * f * b.round)) * step(.7f, 1.1f, (last - 1 - i) / (m_tip * f * b.round)) : 1);
        if (amount < .02f * film) continue;
        const float r = std::max(.8f * SCALE, W * (.024f + .012f * noise(S * 5, side * 3.f, q + 52)) * f), away = side * W * f * (.515f + .022f * noise(S * 2.4f, side * 5.f, q + 53) + .016f * noise(S * 9, side * 5.f, q + 54) + .006f * noise(S * 30, side * 5.f, q + 55));
        for (float o = -2.4f * r; o <= 2.4f * r; o += 1) {
            const float want = amount * bell(o / r);
            drop(w, a.x - a.dy * (away + o), a.y + a.dx * (away + o), want, m_comb[edge].color);
            drop(w, (a.x + c1.x - (a.dy + c1.dy) * (away + o)) * .5f, (a.y + c1.y + (a.dx + c1.dx) * (away + o)) * .5f, want, m_comb[edge].color);
        }
    }
}

// Thick paint keeps its shape, but the sharpest edges sink. Only in the cells of this stroke, so that
// the paint around it is not smoothed again by every stroke that passes.
void Sweep::settle(wet::Work &w)
{
    const int across = (w.w + wet::SIDE - 1) / wet::SIDE;
    std::vector<std::pair<Cell *, float>> change;
    for (int round = 0; round < 3; ++round) {
        change.clear();
        for (size_t t = 0; t < m_marks.size(); ++t) {
            if (!m_marks[t]) continue;
            const int X = int(t) % across * wet::SIDE, Y = int(t) / across * wet::SIDE;
            for (int k = 0; k < wet::SIDE * wet::SIDE; ++k) {
                if (!(*m_marks[t])[k]) continue;
                const int x = X + k % wet::SIDE, y = Y + k / wet::SIDE; if (x < 1 || y < 1 || x > w.w - 2 || y > w.h - 2) continue;
                Cell *p = at(w, x, y); if (p->h <= 0) continue;
                float sum = 0;
                for (const Cell *n : {at(w, x - 1, y), at(w, x + 1, y), at(w, x, y - 1), at(w, x, y + 1)}) if (n->h > 0) { const float d = n->h - p->h; sum += d * (std::fabs(d) > .35f * SCALE ? .21f : .07f); }
                change.emplace_back(p, sum);
            }
        }
        for (auto &c : change) c.first->h = std::max(0.f, c.first->h + c.second);
    }
}

// ---- the look

QImage picture(const wet::Paint &paint, const QRect &px, const Look &how)
{
    const int k = FINE, edge = int(16 * SCALE), WW = px.width() * k + 2 * edge, HH = px.height() * k + 2 * edge, X0 = px.x() * k - edge, Y0 = px.y() * k - edge;
    std::vector<float> raw(size_t(WW) * HH * 8); paint.read(QRect(X0, Y0, WW, HH), raw.data());
    const Cell *cells = reinterpret_cast<const Cell *>(raw.data());
    std::vector<float> z(size_t(WW) * HH);
    QImage out(px.size(), QImage::Format_ARGB32);
    const auto rows = [](int n, const std::function<void(int, int)> &f) {
        const int many = n < 48 ? 1 : 4; std::vector<std::thread> t;
        for (int i = 1; i < many; ++i) t.emplace_back(f, n * i / many, n * (i + 1) / many);
        f(0, n / many); for (auto &one : t) one.join();
    };
    const float up = 1.5f * how.relief;
    rows(HH, [&](int a, int e) {
        for (int y = a; y < e; ++y) for (int x = 0; x < WW; ++x) {
            const Cell &p = cells[size_t(y) * WW + x];
            z[size_t(y) * WW + x] = up * p.h + (p.h > 0 && p.h < 9 * WEAVE && p.dry < 1 ? how.relief * (1 - p.dry) * thread(x + X0, y + Y0) * std::exp(-p.h / (2.5f * WEAVE)) : 0);
        }
    });
    const float az = how.from * 3.14159265f / 180, el = .82f, lx = std::cos(az) * std::cos(el), ly = -std::sin(az) * std::cos(el), lz = std::sin(el), hz = lz + 1, hl = std::sqrt(lx * lx + ly * ly + hz * hz);
    const float cx = std::cos(az), cy = std::sin(az), slope = std::tan(el) * .9f, strength = std::min(1.f, how.relief);
    auto at = [&](int x, int y) { return z[size_t(std::clamp(y, 0, HH - 1)) * WW + std::clamp(x, 0, WW - 1)]; };
    rows(px.height(), [&](int a, int e) {
        for (int oy = a; oy < e; ++oy) {
            QRgb *to = reinterpret_cast<QRgb *>(out.scanLine(oy));
            for (int ox = 0; ox < px.width(); ++ox) {
                float sum[4] = {0, 0, 0, 0};
                for (int s = 0; s < k * k; ++s) {
                    const int x = ox * k + s % k + edge, y = oy * k + s / k + edge; const Cell &p = cells[size_t(y) * WW + x]; const float here = at(x, y);
                    float shade = 0;                                     // the shadow of thicker paint towards the light
                    if (strength > 0) for (int n = 1; n <= 14; ++n) { const float d = n * SCALE * .9f; shade = std::max(shade, (at(int(x + cx * d), int(y - cy * d)) - here - d * slope) / (1.5f * SCALE)); }
                    shade = clamp(shade, 0, 1) * .55f * strength;
                    const float body = step(.02f, .40f, p.h / SCALE), full = body + p.dry * (1 - body), alpha = full + (1 - full) * shade * .5f;       // thick paint also throws a shadow on the bare canvas
                    if (alpha <= 0) continue;
                    float rgb[3] = {0, 0, 0}, below[3];
                    if (body > 0) { unpigment(p.top, rgb); for (float &c : rgb) c *= body; }
                    if (p.dry > 0 && body < 1) { unpigment(p.deep, below); for (int c = 0; c < 3; ++c) rgb[c] += below[c] * p.dry * (1 - body); }
                    const float gx = (at(x + 1, y) - at(x - 1, y)) * .5f, gy = (at(x, y + 1) - at(x, y - 1)) * .5f, nl = 1 / std::sqrt(1 + gx * gx + gy * gy);
                    const float lit = (.30f + .70f * std::max(0.f, (-gx * lx - gy * ly + lz) * nl) / lz) * (1 - shade), tone = 1 + (lit - 1) * .65f;
                    float gloss = 0; if (how.shine > 0) { const float hf = std::max(0.f, (-gx * lx - gy * ly + hz) * nl / hl); gloss = how.shine * (.22f * std::pow(hf, 120.f) + .02f * std::pow(hf, 16.f)) * (1 - shade) * body; }
                    for (int c = 0; c < 3; ++c) sum[c] += clamp(rgb[c] * tone + gloss * how.lamp[c], 0, 1);
                    sum[3] += alpha;
                }
                const auto byte = [](float v) { return int(std::lround(255 * clamp(v, 0, 1))); };
                to[ox] = sum[3] > 0 ? qRgba(byte(toSrgb(sum[0] / sum[3])), byte(toSrgb(sum[1] / sum[3])), byte(toSrgb(sum[2] / sum[3])), byte(sum[3] / (k * k))) : 0;
            }
        }
    });
    return out;
}

// ---- what the store needs to know

static QImage lookOf(const wet::Paint &paint, const QRect &px) { return picture(paint, px, readLook(paint.note)); }
static void flatten(float *cell, QRgb c)
{
    Cell &p = *reinterpret_cast<Cell *>(cell); p.h = 0; p.dry = qAlpha(c) / 255.f;
    p.top = p.deep = pigment(qRed(c) / 255.f, qGreen(c) / 255.f, qBlue(c) / 255.f);
}
const wet::Engine ENGINE = {"oilpaint", 8, FINE, true, 14, lookOf, flatten};

Look readLook(const QByteArray &note)
{
    Look l; const QJsonObject o = QJsonDocument::fromJson(note).object();
    l.relief = float(o["relief"].toDouble(l.relief)); l.shine = float(o["shine"].toDouble(l.shine)); l.from = float(o["from"].toDouble(l.from));
    const QColor c(o["color"].toString("#ffffff")); l.lamp[0] = toLinear(c.redF()); l.lamp[1] = toLinear(c.greenF()); l.lamp[2] = toLinear(c.blueF());
    return l;
}

void blendCells(float *now, const float *before, float share)
{
    Cell &n = *reinterpret_cast<Cell *>(now); const Cell &b = *reinterpret_cast<const Cell *>(before);
    const auto mix = [&](Color &c, const Color &old, float mine, float theirs) { if (mine + theirs > 0) c = blend(old, c, mine / (mine + theirs)); };
    mix(n.top, b.top, n.h * share, b.h * (1 - share)); mix(n.deep, b.deep, (n.h + n.dry) * share, (b.h + b.dry) * (1 - share));
    n.h = mixf(b.h, n.h, share); n.dry = mixf(b.dry, n.dry, share);
}

} // namespace oil
