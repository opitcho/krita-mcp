// SPDX-License-Identifier: GPL-3.0-or-later
// Renders a scene without Krita: render <scene.txt> <out.ppm> [threads]. One item per line:
//   canvas W H | dry | wait N | tilt X Y | stroke/fill/lift SIZE COLOUR PIGMENT WET DRYNESS SEED N x y p ...   (COLOUR: #rrggbb or paint_name)
#include "../../plugin/lib/water.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
int main(int argc, char **argv)
{
    if (argc < 3) return 1;
    water::threads(argc > 3 ? atoi(argv[3]) : 4); std::ifstream in(argv[1]); std::string line; std::unique_ptr<water::Sheet> s; const auto t0 = std::chrono::steady_clock::now(); double most = 0;
    while (std::getline(in, line)) {
        std::istringstream l(line); std::string w; if (!(l >> w)) continue; const auto t = std::chrono::steady_clock::now();
        if (w == "canvas") { int a, b; l >> a >> b; s.reset(new water::Sheet(a, b)); }
        else if (w == "dry") s->dry();
        else if (w == "wait") { int n; l >> n; s->wait(n); }
        else if (w == "tilt") { float x, y; l >> x >> y; s->tilt(x, y); }
        else {
            water::Stroke k; k.kind = w == "fill" ? water::Stroke::Fill : w == "lift" ? water::Stroke::Lift : water::Stroke::Line; std::string c; int n; l >> k.size >> c >> k.pigment >> k.wet >> k.dryness >> k.seed >> n;
            if (c[0] == '#') { const long v = strtol(c.c_str() + 1, nullptr, 16); k.mix = water::mixOf((v >> 16) / 255.f, ((v >> 8) & 255) / 255.f, (v & 255) / 255.f); } else { for (char &x : c) if (x == '_') x = ' '; k.mix = water::mixOf(c); }
            k.lines.emplace_back(n); for (auto &p : k.lines[0]) l >> p.x >> p.y >> p.p; s->paint(k); s->wait(2);
        }
        s->round(); most = std::max(most, std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count());
    }
    s->dry(); const double all = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    const auto px = s->pixels({0, 0, s->width(), s->height()}); std::ofstream o(argv[2], std::ios::binary); o << "P6\n" << s->width() << " " << s->height() << "\n255\n";
    for (size_t i = 0; i < px.size(); i += 4) for (int k = 0; k < 3; ++k) { const int white[3] = {250, 248, 241}; const int v = px[i + 3] * px[i + k] + (255 - px[i + 3]) * 255; o.put(char((long(v) * white[k] / 255 + 127) / 255)); }
    printf("%.2f s, %ld steps, longest item %.2f s\n", all, s->steps, most);
}
