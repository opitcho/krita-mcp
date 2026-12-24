// SPDX-License-Identifier: GPL-3.0-or-later
// Renders strokes without Krita. usage: render <strokes.txt> <out.rgba>
// First line: width height fineness. Then one line for each stroke: size r g b seed load mix count x y p x y p ...
#include "oil.h"
#include <chrono>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
int main(int, char **v)
{
    using clock = std::chrono::steady_clock; auto since = [](clock::time_point t) { return std::chrono::duration<double>(clock::now() - t).count() * 1000; };
    std::ifstream in(v[1]); std::string row; int w, h, k; in >> w >> h >> k; std::getline(in, row);
    oil::Canvas canvas(w * k, h * k, float(k)); int n = 0; double worst = 0, all = 0;
    while (std::getline(in, row)) {
        std::istringstream s(row); oil::Stroke o; float r, g, b; int count; if (!(s >> o.size >> r >> g >> b >> o.seed >> o.load >> o.mix >> count)) continue;
        o.size *= k; o.color = oil::pigment(r, g, b); while (count--) { oil::Pen p; s >> p.x >> p.y >> p.p; p.x *= k; p.y *= k; o.pens.push_back(p); }
        const auto t = clock::now(); canvas.paint(o); const double d = since(t); all += d; worst = std::max(worst, d); ++n;
    }
    const auto t = clock::now(); const auto lit = canvas.light(); std::vector<unsigned char> out(size_t(w) * h * 4);
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        float c[4] = {0, 0, 0, 0};
        for (int a = 0; a < k; ++a) for (int b = 0; b < k; ++b) { const float *p = &lit[(size_t(y * k + a) * w * k + x * k + b) * 4]; for (int i = 0; i < 3; ++i) c[i] += p[i] * p[3]; c[3] += p[3]; }
        for (int i = 0; i < 3; ++i) out[(size_t(y) * w + x) * 4 + i] = (unsigned char)std::lround(255 * oil::toSrgb(c[3] > 0 ? c[i] / c[3] : 0));
        out[(size_t(y) * w + x) * 4 + 3] = (unsigned char)std::lround(255 * c[3] / (k * k));
    }
    std::ofstream(v[2], std::ios::binary).write((char *)out.data(), long(out.size()));
    std::printf("%d strokes, %.1f ms each (longest %.1f), light %.0f ms\n", n, all / std::max(1, n), worst, since(t));
}
