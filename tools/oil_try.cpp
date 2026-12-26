// SPDX-License-Identifier: GPL-3.0-or-later
// Paints a list of strokes with plugin/lib/oil.cpp, without Krita. usage: oil_try <strokes.txt> <out.png> [look JSON]
// The file: width height, then strokes: size colour seed load mix count, and x y pressure for each point. Between them
// "set taper .5" (or length, relief, round, grain, opacity, colors #a,#b) holds until it is changed.
#include "oil.h"
#include <QColor>
#include <chrono>
#include <cstdio>
#include <fstream>
int main(int argc, char **argv)
{
    std::ifstream in(argv[1]); int w, h; in >> w >> h; QImage out(w, h, QImage::Format_ARGB32); std::string word; oil::Brush all; out.fill(QColor("#f3efe4"));
    wet::Paint paint(&oil::ENGINE, QSize(w, h)); if (argc > 3) paint.note = argv[3];
    const auto now = [] { return std::chrono::steady_clock::now(); }; auto t = now(); double painting = 0, looking = 0; int n = 0;
    const auto flush = [&] { auto t0 = now(); const QImage top = oil::ENGINE.look(paint, QRect(0, 0, w, h)); looking += std::chrono::duration<double, std::milli>(now() - t0).count();
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) { const QRgb a = top.pixel(x, y), b = out.pixel(x, y); const float s = qAlpha(a) / 255.f; const auto m = [&](int p, int q) { return int(p * s + q * (1 - s) + .5f); }; out.setPixel(x, y, qRgb(m(qRed(a), qRed(b)), m(qGreen(a), qGreen(b)), m(qBlue(a), qBlue(b)))); } };
    while (in >> word) {
        if (word == "back") { std::string c; in >> c; out.fill(QColor(c.c_str())); continue; }
        if (word == "layer") { flush(); const QByteArray note = paint.note; paint = wet::Paint(&oil::ENGINE, QSize(w, h)); paint.note = note; continue; }
        if (word == "set") {
            std::string key, v; in >> key >> v;
            if (key == "colors") { all.more.clear(); for (const QString &one : QString::fromStdString(v).split(',')) if (one.startsWith('#')) { const QColor c(one); all.more.push_back(oil::pigment(c.redF(), c.greenF(), c.blueF())); } continue; }
            float &to = key == "taper" ? all.taper : key == "round" ? all.round : key == "grain" ? all.grain : key == "opacity" ? all.opacity : key == "length" ? all.length : all.relief; to = std::stof(v); continue;
        }
        oil::Brush b = all; std::string c; size_t k = 0; b.size = std::stof(word); in >> c >> b.seed >> b.load >> b.mix >> k; b.size *= oil::FINE; const QColor q(c.c_str()); b.color = oil::pigment(q.redF(), q.greenF(), q.blueF());
        auto t0 = now(); oil::Sweep s(b); while (k--) { oil::Pen p; in >> p.x >> p.y >> p.p; p.x *= oil::FINE; p.y *= oil::FINE; s.add(p); }
        wet::Work work(paint); s.run(work, true); work.store(); painting += std::chrono::duration<double, std::milli>(now() - t0).count(); ++n;
    }
    flush(); out.save(argv[2]);
    std::printf("%d strokes, %.1f ms each, look %.0f ms, paint %.0f MB\n", n, painting / std::max(1, n), looking, wet::Tile::alive / 1048576.0);
}
