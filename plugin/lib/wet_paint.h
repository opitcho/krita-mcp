// SPDX-License-Identifier: GPL-3.0-or-later
// Paint in cells, for the engines. Needs only Qt, so an engine can also be tried without Krita.
#pragma once
#include <QByteArray>
#include <QImage>
#include <QRect>
#include <atomic>
#include <functional>
#include <memory>
#include <vector>

namespace wet {

class Paint;

// What an engine has to say about its paint. Cells are floats while they are painted, and may be stored as halves.
struct Engine {
    const char *id;                       // Krita's name of the engine
    int channels;                         // numbers in a cell. A cell that is all 0 has no paint
    int fine;                             // cells for each pixel, in each direction
    bool half;                            // keep the numbers in 2 bytes instead of 4. They are rounded after every stroke
    int reach;                            // how many pixels away a changed cell can change the picture
    QImage (*look)(const Paint &, const QRect &pixels);          // the picture of an area: ARGB32
    void (*flatten)(float *cell, QRgb pixel);                    // dry, flat paint that looks like this pixel
};

const int SIDE = 64;                      // cells in a row of a tile

struct Tile {
    explicit Tile(size_t bytes);
    ~Tile();
    std::vector<char> data;
    static std::atomic<qint64> alive;     // bytes in all tiles
};

size_t tileBytes(const Engine *engine);

// The paint of a layer. A copy costs almost nothing: tiles are shared until they change.
class Paint
{
public:
    Paint() = default;
    Paint(const Engine *e, const QSize &pixels);
    const Engine *engine = nullptr;
    int w = 0, h = 0, across = 0, down = 0;           // size in cells and in tiles
    std::vector<std::shared_ptr<const Tile>> tiles;   // null: no paint
    QByteArray note;                                  // settings of the look, for the engine to read
    QSize pixels() const { return engine ? QSize(w / engine->fine, h / engine->fine) : QSize(); }
    bool empty() const;
    QRect area() const;                               // pixels of all tiles that are not empty
    void read(const QRect &cells, float *out) const;  // row by row; 0 outside
    void decode(int tile, float *out) const;          // a whole tile, SIDE * SIDE cells
};

// Paint while a stroke changes it: float cells, opened tile by tile.
class Work
{
public:
    explicit Work(Paint &paint) : m_paint(paint), m_open(paint.tiles.size()), w(paint.w), h(paint.h), n(paint.engine->channels) {}
    float *cell(int x, int y)                         // must be inside
    {
        const int t = (y / SIDE) * m_paint.across + x / SIDE;
        if (!m_open[t]) open(t);
        return m_open[t]->data() + ((y % SIDE) * SIDE + x % SIDE) * n;
    }
    // Rounds and stores. `share` says how much of the change of a cell counts, 0 to 1; without it, all of it.
    // `mix` puts a part of a change into a cell: mix(cell, before, share).
    using Share = std::function<float(int x, int y)>;
    using Mix = void (*)(float *, const float *, float);
    void store(const Share &share = {}, Mix mix = nullptr);
    // The same into another paint, for the tiles that touch `cells`. This stroke can go on.
    void storeTo(Paint &to, const QRect &cells, const Share &share = {}, Mix mix = nullptr) const;
    // For a stroke that goes on: a copy of the open tiles in an area, and back again.
    struct Kept { std::vector<std::pair<int, std::unique_ptr<std::vector<float>>>> tiles; };
    Kept keep(const QRect &cells);
    void putBack(Kept &&kept);
    std::vector<int> openTiles() const;
private:
    void open(int t);
    Paint &m_paint;
    std::vector<std::unique_ptr<std::vector<float>>> m_open;
public:
    const int w, h, n;
};

} // namespace wet
