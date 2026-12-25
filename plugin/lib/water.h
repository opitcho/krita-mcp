// SPDX-License-Identifier: GPL-3.0-or-later
// Watercolour, simulated: water on the paper, water inside the paper, and up to 8 pigments that float, settle and dry.
// No Krita and no Qt here, so it can be tried alone (tests/water/render.cpp). The rules are explained in water.cpp.
#pragma once
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

namespace water {

const int CHANNELS = 22;             // water on and in the paper, dry paint (3), how easily it lifts, 8 paints that float and have settled
const int RULES = 1;                 // stored with every stroke. A change that gives other pixels needs a new number

// How a pigment behaves. 1 is ordinary. absorb: how much red, green and blue light one full layer swallows.
struct Paint { std::string name; float absorb[3]; float sink = 1, grain = 1, edge = 1, lift = 1; };
const std::vector<Paint> &paints();                          // the named paints
const Paint *paintNamed(const std::string &name);            // null if there is none

// What is on the brush: a named paint, or any colour (made of one suitable paint and an even rest).
struct Mix { std::vector<std::pair<Paint, float>> parts; };
Mix mixOf(const std::string &paint);
Mix mixOf(float red, float green, float blue);               // 0 to 1, as on the screen

struct Pen { float x, y, p; };
struct Stroke {
    enum Kind { Line, Fill, Lift } kind = Line;              // Lift: a clean damp brush that takes paint away
    float size = 40, pigment = 1, wet = 1.2f, dryness = 0;   // wet: 0.1 nearly dry, 1.2 usual, 3 a puddle. dryness: broken marks
    uint32_t seed = 1;
    Mix mix;
    std::vector<std::vector<Pen>> lines;                     // one line, or the contours of a fill
};
struct Area { int x0, y0, x1, y1; bool empty() const { return x0 >= x1 || y0 >= y1; } };

class Sheet
{
public:
    Sheet(int width, int height);
    Sheet(const Sheet &);
    ~Sheet();
    int width() const, height() const;
    void allow(std::vector<uint8_t> mask);                   // width * height, 0: water never goes there. Empty: everywhere
    void tilt(float x, float y);                             // the paper leans: water runs right (x) and down (y). 0.05 is a lot
    void paint(const Stroke &s);
    void wait(int steps);                                    // time passes. A step is the only clock
    void dry();                                              // until everything is dry
    bool wet() const;                                        // is there water, on or in the paper?
    Area changed();                                          // since the last call, in pixels
    std::vector<uint8_t> pixels(const Area &a) const;        // straight RGBA. Over white, or multiplied, it is the painted paper
    void fromPixels(const Area &a, const uint8_t *rgba);     // dry paint from a picture
    // The whole state: CHANNELS numbers for each pixel, and a note about clock, tilt and the wet paints.
    void get(int x, int y, int count, float *cells) const;
    void set(int x, int y, int count, const float *cells);
    std::string note() const;
    bool setNote(const std::string &note);                   // before `set`. False if other rules made it
    void round();                                            // to the precision of the store, so that stopping and going on changes nothing
    long steps = 0;                                          // how many were computed, for measuring
private:
    struct Data; std::unique_ptr<Data> d;
};
void threads(int n);
} // namespace water
