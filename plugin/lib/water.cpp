// SPDX-License-Identifier: GPL-3.0-or-later
// A watercolour sheet. Our own code. Ideas from published work: water inside the paper with a limit for each spot
// (Curtis et al. 1997), spots that hold the front back (Chu and Tai 2005, "MoXi").
//
// Each pixel holds: water on the paper, water in the paper, and for each pigment how much floats and how much has
// settled. Dry paint is kept as the light it swallows, so layers add up and are see-through.
// One step moves water and pigment between pixels that are 1, 2, 4 or 8 apart, in turn along the rows and columns and
// along the diagonals. All flows are worked out first and then applied, so the number of threads changes nothing.
#include "water.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <condition_variable>
#include <cstring>
#include <functional>
#include <map>
#include <mutex>
#include <sstream>
#include <thread>

namespace water {
namespace {
typedef std::vector<float> F;
const int PAD = 24, TILE = 64;                               // empty border around the sheet; size of a square of work

float clamp(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
float smooth(float a, float b, float v) { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }
float linear(float s) { return s <= .04045f ? s / 12.92f : std::pow((s + .055f) / 1.055f, 2.4f); }
float screen(float l) { l = clamp(l, 0, 1); return l <= .0031308f ? l * 12.92f : 1.055f * std::pow(l, 1 / 2.4f) - .055f; }

// Numbers that look random but depend only on the place and the seed.
float lattice(int x, int y, uint32_t s) { uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + s * 2246822519u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; return float(h & 0xffffff) / float(0xffffff); }
float noise(float x, float y, uint32_t s)
{
    const float fx = std::floor(x), fy = std::floor(y); const int X = int(fx), Y = int(fy); float u = x - fx, v = y - fy; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
    const float a = lattice(X, Y, s), b = lattice(X + 1, Y, s), c = lattice(X, Y + 1, s), e = lattice(X + 1, Y + 1, s);
    return (a + (b - a) * u) * (1 - v) + (c + (e - c) * u) * v;
}

// A few threads that wait for work. Every job is cut in the same pieces, whatever the number of threads.
class Pool
{
public:
    static Pool &get() { static Pool *p = new Pool; return *p; }          // never deleted: Krita may still paint while it closes
    int count = 4;
    void run(int n, const std::function<void(int)> &f)
    {
        if (n <= 0) return;
        std::lock_guard<std::mutex> one(m_one);
        while (int(m_threads.size()) < count - 1) m_threads.emplace_back([this] { loop(); });
        { std::lock_guard<std::mutex> l(m_lock); m_f = &f; m_n = n; m_next = 0; m_left = n; ++m_round; }
        if (n > 1) m_wake.notify_all();
        work(&f, n);
        std::unique_lock<std::mutex> l(m_lock); m_done.wait(l, [this] { return m_left == 0 && m_busy == 0; }); m_f = nullptr;
    }
private:
    void work(const std::function<void(int)> *f, int n) { int did = 0; for (int i; (i = m_next++) < n; ++did) (*f)(i); std::lock_guard<std::mutex> l(m_lock); m_left -= did; if (m_left == 0) m_done.notify_all(); }
    void loop()
    {
        long seen = 0;
        for (;;) {
            const std::function<void(int)> *f; int n;
            { std::unique_lock<std::mutex> l(m_lock); m_wake.wait(l, [&] { return m_round != seen && m_f; }); seen = m_round; f = m_f; n = m_n; ++m_busy; }
            work(f, n);
            { std::lock_guard<std::mutex> l(m_lock); --m_busy; } m_done.notify_all();
        }
    }
    std::vector<std::thread> m_threads; std::mutex m_lock, m_one; std::condition_variable m_wake, m_done;
    const std::function<void(int)> *m_f = nullptr; int m_n = 0, m_left = 0, m_busy = 0; std::atomic<int> m_next{0}; long m_round = 0;
};

// The paper. It is the same for every sheet of one size, so all layers of a drawing lie on the same paper.
struct Paper { F grain, limit, hold, pull; };                 // height 0 to 1; water a spot can take; how full its neighbour must be to break in; how fast an edge dries
std::shared_ptr<const Paper> paperFor(int w, int h)
{
    static std::mutex lock; static std::map<std::pair<int, int>, std::weak_ptr<const Paper>> known; std::lock_guard<std::mutex> l(lock);
    if (auto p = known[{w, h}].lock()) return p;
    auto p = std::make_shared<Paper>(); for (F *f : {&p->grain, &p->limit, &p->hold, &p->pull}) f->resize(size_t(w) * h);
    Pool::get().run((h + 31) / 32, [&](int part) {
        for (int y = part * 32; y < std::min(h, part * 32 + 32); ++y) for (int x = 0; x < w; ++x) {
            auto turned = [&](float a, float size, uint32_t s) { const float c = std::cos(a), n = std::sin(a); return noise((x * c - y * n) / size + 500, (x * n + y * c) / size + 500, s); };
            const size_t i = size_t(y) * w + x;
            p->grain[i] = smooth(.25f, .75f, .30f * turned(.5f, 2.1f, 1) + .30f * turned(1.2f, 2.9f, 2) + .25f * turned(2.2f, 4.7f, 3) + .15f * turned(.9f, 1.3f, 4));
            const float soft = .55f * turned(.3f, 26, 5) + .30f * turned(1.1f, 11, 6) + .15f * turned(1.9f, 5, 7);
            // Lines along which the paper soaks badly. Water stops at them and breaks through between them.
            const float wx = x + 22 * turned(.2f, 34, 8), wy = y + 22 * turned(1.7f, 34, 9);
            const float line1 = 1 - std::fabs(2 * noise(wx / 17.f, wy / 17.f, 10) - 1), line2 = 1 - std::fabs(2 * noise(wx / 7.5f + 90, wy / 7.5f, 11) - 1);
            p->limit[i] = .20f + .26f * smooth(.25f, .75f, soft);
            const float fan = noise((x + .6f * wx) / 24.f, (y + .6f * wy) / 24.f, 14);
            p->hold[i] = clamp(.20f + .34f * smooth(.25f, .75f, .6f * fan + .4f * soft) + .50f * smooth(.62f, .95f, line1) + .22f * smooth(.70f, .97f, line2), .05f, 1.1f);
            p->pull[i] = std::pow(smooth(.18f, .82f, .7f * turned(.8f, 95, 12) + .3f * turned(2.0f, 33, 13)), 2.2f);
        }
    });
    known[{w, h}] = p; return p;
}

Paint make(const char *name, const char *hex, float sink, float grain, float edge, float lift)
{
    Paint p; p.name = name; p.sink = sink; p.grain = grain; p.edge = edge; p.lift = lift; unsigned v = 0; sscanf(hex + 1, "%x", &v);
    for (int k = 0; k < 3; ++k) p.absorb[k] = -std::log(std::max(.006f, linear(((v >> (16 - 8 * k)) & 255) / 255.f))); return p;
}
// Three even paints, each of which swallows one part of the light. Together they give any colour.
Paint even(int k) { Paint p; p.name = "even " + std::to_string(k); for (int i = 0; i < 3; ++i) p.absorb[i] = i == k; p.sink = .9f; p.grain = .8f; p.edge = 1; p.lift = .7f; return p; }
} // namespace

void threads(int n) { Pool::get().count = std::max(1, n); }

// sink: how fast it settles. grain: how much it likes the hollows. edge: how strongly it gathers where water ends. lift: how easily it comes off.
const std::vector<Paint> &paints()
{
    static const std::vector<Paint> all = {
        make("ultramarine", "#2b3f9e", 1.3f, 2.1f, .55f, 1.0f), make("cobalt blue", "#2f62b5", 1.2f, 1.8f, .6f, .9f), make("cerulean", "#3f8fb8", 1.4f, 2.4f, .4f, 1.0f),
        make("phthalo blue", "#0f5fa6", .45f, 0, 1.6f, .10f), make("viridian", "#2f8a6c", 1.3f, 1.9f, .6f, .9f), make("sap green", "#5b7a2a", .8f, .7f, 1.1f, .4f),
        make("hansa yellow", "#f2c61d", .8f, .4f, 1.0f, .5f), make("yellow ochre", "#cf9a3c", 1.1f, 1.2f, .7f, .8f), make("raw umber", "#7a5a34", 1.2f, 1.7f, .7f, .8f),
        make("burnt sienna", "#a2512a", 1.0f, 1.1f, .8f, .7f), make("cadmium red", "#d4382a", 1.0f, .9f, .8f, .6f), make("quinacridone rose", "#c22f63", .5f, 0, 1.5f, .15f),
        make("alizarin crimson", "#8f1f35", .6f, .2f, 1.4f, .25f), make("dioxazine violet", "#4b2a80", .5f, 0, 1.6f, .12f), make("neutral tint", "#3b3a44", .7f, .3f, 1.3f, .3f),
        make("lamp black", "#26262a", .9f, 1.0f, .9f, .4f)};
    return all;
}
const Paint *paintNamed(const std::string &name) { for (const Paint &p : paints()) if (p.name == name) return &p; return nullptr; }
Mix mixOf(const std::string &paint) { Mix m; if (const Paint *p = paintNamed(paint)) m.parts.push_back({*p, 1.f}); return m; }
Mix mixOf(float r, float g, float b)
{
    const float want[3] = {-std::log(std::max(.0008f, linear(r))), -std::log(std::max(.0008f, linear(g))), -std::log(std::max(.0008f, linear(b)))};
    // The named paint that can take over the largest part without spoiling the colour. It brings its grain with it.
    const Paint *best = nullptr; float share = 0, most = 0;
    for (const Paint &p : paints()) {
        float a = 9, sum = 0, all = 0; for (int k = 0; k < 3; ++k) { if (p.absorb[k] > .02f) a = std::min(a, want[k] / p.absorb[k]); sum += p.absorb[k]; all += want[k]; }
        const float part = all > .05f ? a * sum / all : 0; if (part > most) { most = part; best = &p; share = a; }
    }
    Mix m; float rest[3] = {want[0], want[1], want[2]};
    if (best && most > .45f) { share *= .7f; m.parts.push_back({*best, share}); for (int k = 0; k < 3; ++k) rest[k] = std::max(0.f, rest[k] - share * best->absorb[k]); }
    for (int k = 0; k < 3; ++k) m.parts.push_back({even(k), rest[k]});
    return m;
}

struct Sheet::Data {
    int w, h, P, Q, TX, TY;                                  // size; size with border; number of squares
    std::shared_ptr<const Paper> paper;
    F water, soak, dry[3], ease;                             // on the paper, in the paper, dry paint as swallowed light, how easily that lifts (times amount)
    struct Slot { Paint paint; bool used = false; F floats, settled; } slot[8];
    std::vector<uint8_t> ban;                                // with border: 1 where water may not go
    std::vector<uint8_t> film, damp, moved;                  // squares with water on them, in them; squares that changed since round()
    float tx = 0, ty = 0; int clock = 0; Area touched{1 << 30, 1 << 30, 0, 0};
    F fa, fb, ma, mb, next, drink, conc[8]; std::vector<uint8_t> two, one; std::vector<int> l2, l1;           // room to work in, not part of the state

    Data(int w_, int h_) : w(w_), h(h_), P(w_ + 2 * PAD), Q(h_ + 2 * PAD), TX((P + TILE - 1) / TILE), TY((Q + TILE - 1) / TILE), paper(paperFor(P, Q))
    { for (F *f : {&water, &soak, &dry[0], &dry[1], &dry[2], &ease}) f->assign(size_t(P) * Q, 0.f); film.assign(TX * TY, 0); damp.assign(TX * TY, 0); moved.assign(TX * TY, 0); }
    void touch(int x0, int y0, int x1, int y1) { for (int y = std::max(0, y0 + PAD) / TILE; y <= std::min(Q - 1, y1 - 1 + PAD) / TILE; ++y) for (int x = std::max(0, x0 + PAD) / TILE; x <= std::min(P - 1, x1 - 1 + PAD) / TILE; ++x) moved[y * TX + x] = 1; touched = {std::min(touched.x0, x0), std::min(touched.y0, y0), std::max(touched.x1, x1), std::max(touched.y1, y1)}; }
    void room() { for (F *f : {&fa, &fb, &ma, &mb, &next, &drink}) if (f->empty()) f->assign(size_t(P) * Q, 0.f); for (int k = 0; k < 8; ++k) if (slot[k].used && conc[k].empty()) conc[k].assign(size_t(P) * Q, 0.f); }
    template <class T> void square(int t, T f) const           // f(first pixel, count) for each row of a square, inside the sheet
    {
        const int x0 = std::max(PAD, t % TX * TILE), x1 = std::min(PAD + w, t % TX * TILE + TILE), y0 = std::max(PAD, t / TX * TILE), y1 = std::min(PAD + h, t / TX * TILE + TILE);
        if (x0 < x1) for (int y = y0; y < y1; ++y) f(size_t(y) * P + x0, x1 - x0);
    }
    int find(const Paint &p)                                   // the place of a pigment in the wet paint, or -1
    {
        for (int k = 0; k < 8; ++k) if (slot[k].used && slot[k].paint.name == p.name) return k;
        // Three places stay free for the even paints, so any colour can always be painted.
        const bool isEven = p.name.compare(0, 5, "even ") == 0; int taken = 0; for (auto &s : slot) taken += s.used && s.paint.name.compare(0, 5, "even ") != 0;
        if (!isEven && taken >= 5) return -1;
        for (int k = 0; k < 8; ++k) if (!slot[k].used) { slot[k].paint = p; slot[k].used = true; slot[k].floats.assign(size_t(P) * Q, 0.f); slot[k].settled.assign(size_t(P) * Q, 0.f); return k; }
        return -1;
    }
    void step(); void soakStep(); void paint(const Stroke &s); void dryPaint();
};

// Water in the paper: it creeps to neighbours that are less full, if it is full enough to get past what holds it. It also dries.
void Sheet::Data::soakStep()
{
    std::vector<int> list; for (int t = 0; t < TX * TY; ++t) if (damp[t]) list.push_back(t);
    if (list.empty()) return;
    room(); const float *L = paper->limit.data(), *H = paper->hold.data(); const bool slant = clock / 2 % 2; const int A = slant ? P + 1 : 1, B = slant ? P - 1 : P;
    std::vector<uint8_t> grow(TX * TY, 0); for (int t : list) for (int dy = -1; dy <= 1; ++dy) for (int dx = -1; dx <= 1; ++dx) { const int x = t % TX + dx, y = t / TX + dy; if (x >= 0 && y >= 0 && x < TX && y < TY) grow[y * TX + x] = 1; }
    list.clear(); for (int t = 0; t < TX * TY; ++t) if (grow[t]) list.push_back(t);
    const float *s = soak.data();
    Pool::get().run(int(list.size()), [&](int n) { square(list[n], [&](size_t o, int c) {
        for (int j = 0; j < c; ++j) {
            const size_t i = o + j; const float me = s[i] / L[i]; float v = s[i];
            for (const long D : {long(A), long(B), -long(A), -long(B)}) { const float you = s[i + D] / L[i + D], d = you - me; const float at = d > 0 ? you - H[i] - 2.2f * std::max(0.f, .35f - me) : me - H[i + D] - 2.2f * std::max(0.f, .35f - you); if (at > 0) v += .17f * d * L[i] * std::min(1.f, 5 * at); }
            next[i] = std::max(0.f, (water[i] > 0 ? v : v * .9925f) - .0001f);
        }
    }); });
    Pool::get().run(int(list.size()), [&](int n) { float most = 0; square(list[n], [&](size_t o, int c) { for (int j = 0; j < c; ++j) { soak[o + j] = next[o + j] > .004f ? next[o + j] : 0; most = std::max(most, soak[o + j]); } }); damp[list[n]] = most > 0; moved[list[n]] = 1; });
}

void Sheet::Data::step()
{
    static const int far[8] = {1, 4, 2, 8, 1, 4, 2, 8};
    const int S = far[clock % 8]; const bool slant = (clock / 8 + clock) % 2; ++clock;
    if (clock % 2 == 0) soakStep();
    l1.clear(); l2.clear(); two.assign(TX * TY, 0); one.assign(TX * TY, 0); bool any = false;
    for (int t = 0; t < TX * TY; ++t) if (film[t]) { any = true; for (int dy = -2; dy <= 2; ++dy) for (int dx = -2; dx <= 2; ++dx) { const int x = t % TX + dx, y = t / TX + dy; if (x < 0 || y < 0 || x >= TX || y >= TY) continue; two[y * TX + x] = 1; if (std::abs(dx) < 2 && std::abs(dy) < 2) one[y * TX + x] = 1; } }
    if (!any) return;
    for (int t = 0; t < TX * TY; ++t) { if (two[t]) l2.push_back(t); if (one[t]) l1.push_back(t); }
    room();
    const long A = slant ? long(S) * P + S : S, B = slant ? long(S) * P - S : long(S) * P;       // the two neighbours that a pixel gives to or takes from
    const float reach = slant ? .17f : .24f, thin = slant ? .032f : .045f, deep = slant ? .060f : .085f;                      // diagonal neighbours are further away
    const float leanA = (slant ? tx + ty : tx) * S, leanB = (slant ? ty - tx : ty) * S;
    int kinds[8], K = 0; for (int k = 0; k < 8; ++k) if (slot[k].used) kinds[K++] = k;
    const float *W = water.data(), *G = paper->grain.data(), *Lm = paper->limit.data(), *H = paper->hold.data(), *Pl = paper->pull.data(), *So = soak.data(); const uint8_t *Bn = ban.empty() ? nullptr : ban.data();
    const bool creep = S <= 2;                                 // the border of the water only moves in small steps
    Pool::get().run(int(l2.size()), [&](int n) { square(l2[n], [&](size_t o, int c) {
        for (int q = 0; q < K; ++q) { const float *a = slot[kinds[q]].floats.data() + o, *w0 = W + o; float *__restrict z = conc[kinds[q]].data() + o; for (int j = 0; j < c; ++j) z[j] = w0[j] > 1e-4f ? a[j] / w0[j] : 0.f; }
        auto flows = [&](long D, float lean, float *__restrict f, float *__restrict m) {
            const float *w1 = W + o, *w2 = w1 + D, *wm = w1 + D / 2, *g1 = G + o, *g2 = g1 + D, *s1 = So + o, *s2 = s1 + D, *l1_ = Lm + o, *l2_ = l1_ + D, *h1 = H + o, *h2 = h1 + D, *p1 = Pl + o; f += o; m += o;
            const float half = S > 1 ? 1.f : 0.f;
            for (int j = 0; j < c; ++j) {
                const float wi = w1[j], wj = w2[j], sum = wi + wj, dp = wi - wj + .05f * std::min(1.f, sum) * (g1[j] - g2[j]) + lean * std::min(1.f, sum * sum);
                const bool on = dp > 0; const float up = on ? wi : wj, to = on ? wj : wi, full = on ? s2[j] / l2_[j] : s1[j] / l1_[j], held = on ? h2[j] : h1[j];
                // Onto wet paper freely; onto damp paper where it is full enough; onto dry paper only when a puddle pushes.
                const float open = std::min(1.f, std::max(0.f, (full - held) * 6)) * std::min(1.f, .06f + 2.6f * (1 - held) * (1 - held)), push = S == 1 && up > 1.7f + held ? .5f : 0.f;
                const float gate = to > 1e-4f ? 1.f : creep ? std::max(open, push) : 0.f;
                const float most = up * .2f, v = reach * dp * std::min(up, 1.f) * gate, path = half * (wm[j] > 1e-4f ? 0.f : 1.f);
                f[j] = path > 0 ? 0.f : std::min(most, std::max(-most, v)); const float w = std::min(wi, wj), swim = std::min(1.f, std::max(0.f, (w - .15f) * 2));
                // In deep water paint swims far and loses its shape, further in some places than in others. In a thin film it hardly moves.
                m[j] = path > 0 ? 0.f : w * (thin + deep * swim * (.5f + .9f * p1[j]));
            }
            if (Bn) for (int j = 0; j < c; ++j) if (Bn[o + j] || Bn[o + j + D]) f[j] = m[j] = 0;
        };
        flows(A, leanA, fa.data(), ma.data()); flows(B, leanB, fb.data(), mb.data());
    }); });
    // A square is written by one thread; it reads only old water, old paint (conc) and the flows.
    Pool::get().run(int(l1.size()), [&](int n) { square(l1[n], [&](size_t o, int c) {
        const float *w0 = W + o, *ra = fa.data() + o, *la = ra - A, *rb = fb.data() + o, *lb = rb - B, *g = G + o, *pl = Pl + o, *s0 = So + o, *lm = Lm + o; float *__restrict nw = next.data() + o, *__restrict in = drink.data() + o; float rim[TILE];
        for (int j = 0; j < c; ++j) {
            // Where dry paper is near, water is lost faster: into the paper and into the air. New water flows there and brings paint.
            const float *p = w0 + j, *s = s0 + j, *l = lm + j; auto dryAt = [&](long D) { return p[D] > 0 ? 0.f : 1 - std::min(1.f, s[D] / l[D] * 1.5f); };
            rim[j] = .5f * (dryAt(1) + dryAt(-1) + dryAt(P) + dryAt(-P)) + .3f * (dryAt(3) + dryAt(-3) + dryAt(3 * P) + dryAt(-3 * P));
        }
        for (int j = 0; j < c; ++j) {
            float w = w0[j] + la[j] - ra[j] + lb[j] - rb[j]; in[j] = w > 0 ? std::min(.5f * w, .06f * std::max(0.f, lm[j] - s0[j])) : 0.f;
            const float away = rim[j] > 0 ? (w > .10f ? .0062f + .017f * rim[j] * (.02f + 1.35f * pl[j]) * std::min(1.f, w) : .0028f) : .0062f;
            w = w - in[j] - away; nw[j] = w > .004f ? w : 0.f;
        }
        for (int q = 0; q < K; ++q) {
            const int k = kinds[q]; const Paint &t = slot[k].paint; const float *z = conc[k].data() + o, *mr = ma.data() + o, *ml = mr - A, *md = mb.data() + o, *mu = md - B;
            float *__restrict a = slot[k].floats.data() + o, *__restrict s = slot[k].settled.data() + o; const float sink = t.sink * .0048f, low = t.sink * t.grain * .0038f, stick = t.edge * .040f, up = std::max(.45f, t.lift) * .022f, keep = .30f * std::max(-.6f, t.grain - 1);
            for (int j = 0; j < c; ++j) {
                const float me = z[j], a1 = z[j + A], a0 = z[j - A], b1 = z[j + B], b0 = z[j - B];
                float v = a[j] - ra[j] * (ra[j] > 0 ? me : a1) + la[j] * (la[j] > 0 ? a0 : me) - rb[j] * (rb[j] > 0 ? me : b1) + lb[j] * (lb[j] > 0 ? b0 : me)
                        + mr[j] * (a1 - me) + ml[j] * (a0 - me) + md[j] * (b1 - me) + mu[j] * (b0 - me);
                v = v > 0 ? v : 0.f;
                const float hollow = 1 - g[j], fall = std::min(.9f, sink + low * hollow * (.36f + .85f * pl[j]) + stick * rim[j] * (.03f + 1.15f * pl[j]));
                const float rise = rim[j] > 0 ? 0.f : up * std::min(nw[j], 1.f) * std::max(.25f, 1 + keep * (.4f + .7f * pl[j]) * (.55f - hollow));
                const float down = nw[j] > 0 ? v * fall * (1 - .6f * std::min(1.f, nw[j]) * (rim[j] > 0 ? 0.f : 1.f)) - s[j] * rise : v;
                a[j] = v - down; s[j] += down;
            }
        }
    }); });
    Pool::get().run(int(l1.size()), [&](int n) {
        float most = 0; bool wetIn = damp[l1[n]];
        square(l1[n], [&](size_t o, int c) { for (int j = 0; j < c; ++j) { water[o + j] = next[o + j]; soak[o + j] += drink[o + j]; most = std::max(most, next[o + j]); wetIn |= drink[o + j] > 0; } });
        film[l1[n]] = most > 0; damp[l1[n]] = wetIn;
    });
    for (int t : l1) touch(t % TX * TILE - PAD, t / TX * TILE - PAD, t % TX * TILE - PAD + TILE, t / TX * TILE - PAD + TILE);
}

// The brush. Its mark gets narrower where it lands and lifts, hairs end at different places, and it runs empty.
void Sheet::Data::paint(const Stroke &s)
{
    struct Point { float x, y, p, a; }; std::vector<Point> line; float length = 0;
    const float reach = s.size * .62f + 5; float bx0 = 1e9f, by0 = 1e9f, bx1 = -1e9f, by1 = -1e9f;
    for (const auto &l : s.lines) for (const Pen &p : l) { bx0 = std::min(bx0, p.x); by0 = std::min(by0, p.y); bx1 = std::max(bx1, p.x); by1 = std::max(by1, p.y); }
    const int x0 = std::max(0, int(bx0 - reach)), y0 = std::max(0, int(by0 - reach)), x1 = std::min(w, int(bx1 + reach) + 2), y1 = std::min(h, int(by1 + reach) + 2);
    if (s.lines.empty() || x0 >= x1 || y0 >= y1) return;
    const int cw = x1 - x0, ch = y1 - y0; F cover(size_t(cw) * ch, 0.f), along, side; const uint32_t q = s.seed * 7919u + 13;
    if (s.kind == Stroke::Fill) {
        F mask(size_t(cw) * ch, 0.f);
        Pool::get().run((ch + 31) / 32, [&](int part) {
            std::vector<std::pair<float, int>> cut;
            for (int y = part * 32; y < std::min(ch, part * 32 + 32); ++y) for (int sub = 0; sub < 4; ++sub) {
                const float Y = y + y0 + (sub + .5f) / 4; cut.clear();
                for (const auto &l : s.lines) for (size_t k = 0; k < l.size(); ++k) { const Pen &a = l[k], &b = l[(k + 1) % l.size()]; if ((a.y <= Y) != (b.y <= Y)) cut.push_back({a.x + (Y - a.y) / (b.y - a.y) * (b.x - a.x) - x0, a.y <= Y ? 1 : -1}); }
                std::sort(cut.begin(), cut.end()); int turn = 0;
                for (size_t k = 0; k + 1 < cut.size(); ++k) { turn += cut[k].second; if (turn) for (int x = std::max(0, int(cut[k].first)); x < std::min(cw, int(cut[k + 1].first) + 1); ++x) mask[size_t(y) * cw + x] += .25f * clamp(std::min(x + 1.f, cut[k + 1].first) - std::max(float(x), cut[k].first), 0, 1); }
            }
        });
        const float wild = std::min(6.f, .02f * std::min(cw, ch) + 1.5f);                 // a hand is never exact
        for (int y = 0; y < ch; ++y) for (int x = 0; x < cw; ++x) {
            const float X = x + x0, Y = y + y0; const int ox = x + int(std::lround((noise(X / 38, Y / 38, 21) - .5f) * 2 * wild + (noise(X / 7, Y / 7, 22) - .5f) * 3)), oy = y + int(std::lround((noise(X / 38, Y / 38, 23) - .5f) * 2 * wild + (noise(X / 7, Y / 7, 24) - .5f) * 3));
            cover[size_t(y) * cw + x] = ox < 0 || oy < 0 || ox >= cw || oy >= ch ? 0 : std::min(1.f, mask[size_t(oy) * cw + ox]);
        }
    } else {
        for (const Pen &p : s.lines[0]) { if (!line.empty()) length += std::hypot(p.x - line.back().x, p.y - line.back().y); line.push_back({p.x, p.y, p.p, length}); }
        if (line.size() == 1) line.push_back({line[0].x + .01f, line[0].y, line[0].p, .01f});
        const bool drawn = length > 1.2f * s.size && s.kind != Stroke::Fill;
        const float thinner = .15f + .85f * smooth(3, 8, length / s.size);              // a long line ends in a point, a broad stroke keeps its width
        for (Point &p : line) if (drawn) p.p *= 1 - thinner * (1 - (.55f + .45f * smooth(0, .5f * s.size, p.a)) * (.30f + .70f * smooth(0, 1.1f * s.size, length - p.a)));
        along.assign(cover.size(), 0.f); side.assign(cover.size(), 0.f); F near(cover.size(), 1e9f);
        for (size_t k = 0; k + 1 < line.size(); ++k) {
            const Point &a = line[k], &b = line[k + 1]; const float dx = b.x - a.x, dy = b.y - a.y, L2 = std::max(1e-6f, dx * dx + dy * dy), L = std::sqrt(L2), ra = s.size * .5f * (.10f + .90f * a.p), rb = s.size * .5f * (.10f + .90f * b.p), m = std::max(ra, rb) * 1.25f + 4;
            for (int y = std::max(y0, int(std::min(a.y, b.y) - m)); y < std::min(y1, int(std::max(a.y, b.y) + m) + 1); ++y) for (int x = std::max(x0, int(std::min(a.x, b.x) - m)); x < std::min(x1, int(std::max(a.x, b.x) + m) + 1); ++x) {
                const float raw = ((x - a.x) * dx + (y - a.y) * dy) / L2, t = clamp(raw, 0, 1), ex = x - a.x - t * dx, ey = y - a.y - t * dy, r = std::max(.6f, ra + (rb - ra) * t), dist = std::sqrt(ex * ex + ey * ey), v = ((x - a.x) * -dy + (y - a.y) * dx) / L / r;
                const size_t i = size_t(y - y0) * cw + x - x0; if (dist / r >= near[i]) continue;
                near[i] = dist / r; along[i] = a.a + t * L; side[i] = v;
                // The border: uneven paper, and at both ends hairs of different length.
                const bool end = (k == 0 && raw < 0) || (k + 2 == line.size() && raw > 1);
                const float loose = std::min(9.f, .20f * r) * (noise(x / 11.f, y / 11.f, q + 1) - .5f) + std::min(4.f, .10f * r) * (noise(x / 4.f, y / 4.f, 25) - .5f) + (end && drawn ? r * .7f * thinner * (noise(v * 3.5f + 40, 0, q + 2) - .45f) : 0);
                const float rag = s.kind == Stroke::Lift ? std::min(5.f, 1.2f + .16f * r) * (noise(x / 9.f, y / 9.f, q + 5) - .5f) * 1.6f + (paper->grain[size_t(y + PAD) * P + x + PAD] - .5f) * std::min(4.f, .8f + .12f * r) : 0;      // the brush lifts unevenly, and less from the hollows
                cover[i] = s.kind == Stroke::Lift ? 1 - smooth(r - std::min(.75f * r, 3 + .13f * r), r + .5f, dist + rag) * (1 - (drawn ? .55f * smooth(.45f, .8f, noise(along[i] / 38, v * .8f + 20, q + 6)) : 0)) : 1 - smooth(-.8f, .8f, dist - r + 1 + loose);
            }
        }
    }
    std::vector<std::pair<int, float>> put;            // place in the wet paint, amount
    if (s.kind != Stroke::Lift) for (auto &m : s.mix.parts) if (m.second > .001f && s.pigment > 0) {
        const int k = find(m.first); if (k >= 0) { put.push_back({k, m.second * s.pigment}); continue; }
        for (int e = 0; e < 3; ++e) { const int n = find(even(e)); if (n >= 0) put.push_back({n, m.second * s.pigment * m.first.absorb[e]}); }      // no room: the same colour, but even
    }
    const float broken = clamp(s.dryness + .9f * smooth(.55f, .1f, s.wet), 0, 1); const uint8_t *Bn = ban.empty() ? nullptr : ban.data();
    Pool::get().run((ch + 31) / 32, [&](int part) { for (int y = part * 32; y < std::min(ch, part * 32 + 32); ++y) for (int x = 0; x < cw; ++x) {
        const size_t c0 = size_t(y) * cw + x, i = size_t(y + y0 + PAD) * P + x + x0 + PAD; float c = cover[c0]; if (c <= 0 || (Bn && Bn[i])) continue;
        if (s.kind == Stroke::Lift) {
            const float take = s.pigment * c, all = dry[0][i] + dry[1][i] + dry[2][i], easy = all > 0 ? std::min(1.f, ease[i] / all) : 0; water[i] *= 1 - take;
            for (Slot &t : slot) if (t.used) { t.floats[i] *= 1 - take; t.settled[i] *= 1 - take * std::min(1.f, .35f + t.paint.lift); }
            for (F &d : dry) d[i] *= 1 - take * easy; ease[i] *= 1 - take * easy; continue;
        }
        float wetness = s.wet;
        if (s.kind == Stroke::Line) {
            const float run = along[c0] / (s.size * (9 + .1f * std::min(200.f, s.size)));      // a big brush holds more
            wetness *= 1 - .45f * smooth(.15f, 1.1f, run);
            const float dryNow = std::min(1.f, broken + .55f * smooth(.75f, 1.8f, run) * smooth(1.6f, .8f, s.wet));
            if (dryNow > 0) {              // a brush with little water: hairs part, and only the tops of the paper are touched
                const float v = side[c0] * s.size * .5f, hair = .6f * noise(v * .42f + 90, along[c0] / 130, q + 3) + .4f * noise(v * 1.1f + 30, along[c0] / 45, q + 4), top = paper->grain[i];
                c *= smooth(0, .16f, .55f * top + .75f * hair + .25f * (1 - std::fabs(side[c0])) - (.05f + 1.05f * dryNow)); if (c <= 0) continue;
            }
        }
        const float want = wetness * c, more = std::max(0.f, want - water[i]), swap = put.empty() ? 0.f : .25f * c;           // clear water moves paint, it does not remove it
        for (Slot &t : slot) if (t.used) { float C = 0; for (auto &p : put) if (&slot[p.first] == &t) C += p.second / std::max(.05f, s.wet); float &a = t.floats[i]; a += (C * water[i] - a) * swap + C * more; }
        water[i] += more; if (more > 0) soak[i] = std::max(soak[i], .35f * paper->limit[i] * c);
    } });
    if (s.kind != Stroke::Lift) for (int ty_ = (y0 + PAD) / TILE; ty_ <= (y1 - 1 + PAD) / TILE; ++ty_) for (int tx_ = (x0 + PAD) / TILE; tx_ <= (x1 - 1 + PAD) / TILE; ++tx_) film[ty_ * TX + tx_] = damp[ty_ * TX + tx_] = 1;
    touch(x0, y0, x1, y1);
}

void Sheet::Data::dryPaint()                                  // what is left becomes dry paint
{
    bool any = false; for (Slot &t : slot) any |= t.used; if (any) touch(0, 0, w, h);
    for (Slot &t : slot) if (t.used) {
        Pool::get().run(TX * TY, [&](int n) { square(n, [&](size_t o, int c) { for (int j = 0; j < c; ++j) { const float a = t.settled[o + j] + t.floats[o + j]; if (a <= 0) continue; float all = 0; for (int k = 0; k < 3; ++k) { dry[k][o + j] += a * t.paint.absorb[k]; all += a * t.paint.absorb[k]; } ease[o + j] += all * t.paint.lift; } }); });
        t.used = false; F().swap(t.settled); F().swap(t.floats);
    }
    std::fill(water.begin(), water.end(), 0.f); std::fill(soak.begin(), soak.end(), 0.f); std::fill(film.begin(), film.end(), 0); std::fill(damp.begin(), damp.end(), 0); clock = 0; tx = ty = 0;
    for (F *f : {&fa, &fb, &ma, &mb, &next, &drink}) F().swap(*f); for (F &f : conc) F().swap(f);
}

// ---- the sheet ----

Sheet::Sheet(int w, int h) : d(new Data(w, h)) {}
Sheet::Sheet(const Sheet &o) : steps(o.steps), d(new Data(*o.d)) {}
Sheet::~Sheet() {}
int Sheet::width() const { return d->w; }
int Sheet::height() const { return d->h; }
void Sheet::allow(std::vector<uint8_t> mask)
{
    d->ban.clear(); if (mask.empty()) return;
    d->ban.assign(size_t(d->P) * d->Q, 1); for (int y = 0; y < d->h; ++y) for (int x = 0; x < d->w; ++x) d->ban[size_t(y + PAD) * d->P + x + PAD] = mask[size_t(y) * d->w + x] < 128;
}
void Sheet::tilt(float x, float y) { d->tx = clamp(x, -.2f, .2f); d->ty = clamp(y, -.2f, .2f); }
void Sheet::paint(const Stroke &s) { d->paint(s); }
void Sheet::wait(int n) { for (; n > 0 && wet(); --n) { d->step(); ++steps; } }
bool Sheet::wet() const { for (uint8_t t : d->film) if (t) return true; for (uint8_t t : d->damp) if (t) return true; return false; }
void Sheet::dry()
{
    auto film = [this] { for (uint8_t t : d->film) if (t) return true; return false; };
    for (int k = 0; k < 1500 && film(); ++k) { d->step(); ++steps; }
    d->dryPaint();
}
Area Sheet::changed()
{
    Area a = d->touched; d->touched = {1 << 30, 1 << 30, 0, 0}; if (a.empty()) return {0, 0, 0, 0};
    return {std::max(0, a.x0), std::max(0, a.y0), std::min(d->w, a.x1), std::min(d->h, a.y1)};
}
std::vector<uint8_t> Sheet::pixels(const Area &a) const
{
    std::vector<uint8_t> out(size_t(std::max(0, a.x1 - a.x0)) * std::max(0, a.y1 - a.y0) * 4, 0);
    Pool::get().run((a.y1 - a.y0 + 31) / 32, [&](int part) { for (int y = a.y0 + part * 32; y < std::min(a.y1, a.y0 + part * 32 + 32); ++y) for (int x = a.x0; x < a.x1; ++x) {
        const size_t i = size_t(y + PAD) * d->P + x + PAD, n[4] = {i - 1, i + 1, i - d->P, i + d->P}; auto soft = [&](const F &f) { return .64f * f[i] + .09f * (f[n[0]] + f[n[1]] + f[n[2]] + f[n[3]]); };      // no stairs at the edges
        float D[3] = {soft(d->dry[0]), soft(d->dry[1]), soft(d->dry[2])};
        for (const Data::Slot &t : d->slot) if (t.used) { const float v = soft(t.settled) + soft(t.floats); for (int k = 0; k < 3; ++k) D[k] += v * t.paint.absorb[k]; }
        if (D[0] + D[1] + D[2] < .002f) continue;
        float c[3], low = 1; for (int k = 0; k < 3; ++k) { c[k] = screen(std::exp(-D[k])); low = std::min(low, c[k]); }
        const int alpha = std::min(255, int(std::ceil((1 - low) * 255))); if (!alpha) continue;
        uint8_t *o = &out[(size_t(y - a.y0) * (a.x1 - a.x0) + x - a.x0) * 4]; const float al = alpha / 255.f;
        for (int k = 0; k < 3; ++k) o[k] = uint8_t(clamp((c[k] - (1 - al)) / al, 0, 1) * 255 + .5f);
        o[3] = uint8_t(alpha);
    } });
    return out;
}
void Sheet::fromPixels(const Area &a, const uint8_t *px)
{
    for (int y = a.y0; y < a.y1; ++y) for (int x = a.x0; x < a.x1; ++x) {
        const uint8_t *p = px + (size_t(y - a.y0) * (a.x1 - a.x0) + x - a.x0) * 4; const size_t i = size_t(y + PAD) * d->P + x + PAD; const float al = p[3] / 255.f; float all = 0;
        for (int k = 0; k < 3; ++k) { const float v = -std::log(std::max(.004f, linear(p[k] / 255.f * al + 1 - al))); d->dry[k][i] = std::max(0.f, v); all += d->dry[k][i]; }
        d->ease[i] = .6f * all;
    }
}
void Sheet::get(int x, int y, int n, float *c) const
{
    const size_t o = size_t(y + PAD) * d->P + x + PAD; const F *f[6] = {&d->water, &d->soak, &d->dry[0], &d->dry[1], &d->dry[2], &d->ease};
    for (int j = 0; j < n; ++j) for (int k = 0; k < 6; ++k) c[j * CHANNELS + k] = (*f[k])[o + j];
    for (int k = 0; k < 8; ++k) { const Data::Slot &t = d->slot[k]; for (int j = 0; j < n; ++j) { c[j * CHANNELS + 6 + 2 * k] = t.used ? t.floats[o + j] : 0; c[j * CHANNELS + 7 + 2 * k] = t.used ? t.settled[o + j] : 0; } }
}
void Sheet::set(int x, int y, int n, const float *c)
{
    const size_t o = size_t(y + PAD) * d->P + x + PAD; F *f[6] = {&d->water, &d->soak, &d->dry[0], &d->dry[1], &d->dry[2], &d->ease};
    for (int j = 0; j < n; ++j) for (int k = 0; k < 6; ++k) (*f[k])[o + j] = c[j * CHANNELS + k];
    for (int k = 0; k < 8; ++k) if (d->slot[k].used) for (int j = 0; j < n; ++j) { d->slot[k].floats[o + j] = c[j * CHANNELS + 6 + 2 * k]; d->slot[k].settled[o + j] = c[j * CHANNELS + 7 + 2 * k]; }
    for (int j = 0; j < n; ++j) if (c[j * CHANNELS] > 0 || c[j * CHANNELS + 1] > 0) { const int t = (y + PAD) / TILE * d->TX + (x + j + PAD) / TILE; if (c[j * CHANNELS] > 0) d->film[t] = 1; d->damp[t] = 1; }
}
std::string Sheet::note() const
{
    std::ostringstream o; o.precision(9); o << RULES << ' ' << d->clock << ' ' << d->tx << ' ' << d->ty;
    for (int k = 0; k < 8; ++k) if (d->slot[k].used) { const Paint &p = d->slot[k].paint; o << '\n' << k; for (float v : {p.absorb[0], p.absorb[1], p.absorb[2], p.sink, p.grain, p.edge, p.lift}) o << ' ' << v; o << ' ' << p.name; }
    return o.str();
}
bool Sheet::setNote(const std::string &note)
{
    std::istringstream all(note); std::string line; if (!std::getline(all, line)) return false;
    std::istringstream l(line); int rules; if (!(l >> rules >> d->clock >> d->tx >> d->ty) || rules != RULES) return false;
    while (std::getline(all, line)) {
        std::istringstream i(line); int k; Paint p; if (!(i >> k >> p.absorb[0] >> p.absorb[1] >> p.absorb[2] >> p.sink >> p.grain >> p.edge >> p.lift) || k < 0 || k > 7) return false;
        std::getline(i >> std::ws, p.name); Data::Slot &t = d->slot[k]; t.paint = p; t.used = true; t.floats.assign(size_t(d->P) * d->Q, 0.f); t.settled = t.floats;
    }
    return true;
}
void Sheet::round()
{
    std::vector<F *> f = {&d->water, &d->soak, &d->dry[0], &d->dry[1], &d->dry[2], &d->ease}; for (auto &t : d->slot) if (t.used) { f.push_back(&t.floats); f.push_back(&t.settled); }
    std::vector<int> list; for (int t = 0; t < d->TX * d->TY; ++t) if (d->moved[t]) list.push_back(t);
    Pool::get().run(int(list.size()), [&](int n) { for (F *one : f) d->square(list[n], [&](size_t o, int c) { float *v = one->data() + o; for (int j = 0; j < c; ++j) v[j] = float(__fp16(v[j])); }); });
    std::fill(d->moved.begin(), d->moved.end(), 0);
}
} // namespace water
