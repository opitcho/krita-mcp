// SPDX-License-Identifier: GPL-3.0-or-later
// Paint that is more than pixels: thickness and unlit colour for oil, water and pigment for watercolour.
//
// Krita's layer only holds the picture. The paint behind it is kept here, for each document and layer. An engine
// changes the paint, and a separate step, its `look`, makes the pixels from it.
//
// How paint and pixels stay together: every state of the paint is kept with a stamp of the pixels it belongs to.
// Whoever wants to paint asks for the paint of the pixels that are there now. So Ctrl+Z, redo, the tool `undo`
// and reopening all find the right paint without a hook in Krita. When somebody else changed some pixels (a fill,
// a filter, the eraser), those pixels become dry, flat paint, and the rest stays as it was.
//
// Krita has a hook for such data (KisInterstrokeData). It is not used: Krita does not copy it with a layer, and
// throws it away at the first change by another tool, so hidden copies and repairs would need all of this as well.
//
// Only frame 0 has a memory. Other frames start from their pixels at every call.
#pragma once
#include <QByteArray>
#include <QImage>
#include <QRect>
#include <atomic>
#include <functional>
#include <memory>
#include <vector>

#include <kis_image.h>
#include <kis_paint_device.h>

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
void add(const Engine *engine);           // makes it known, so that saved paint can be read
const Engine *engineNamed(const QString &id);

const int SIDE = 64;                      // cells in a row of a tile

struct Tile {
    explicit Tile(size_t bytes);
    ~Tile();
    std::vector<char> data;
    static std::atomic<qint64> alive;     // bytes in all tiles
};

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
    void store(const std::function<float(int x, int y)> &share = {}, void (*mix)(float *, const float *, float) = nullptr);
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

// Paint that is being changed, together with the layer (or the hidden copy) that shows it.
struct Live {
    Paint paint;
    QRect dirty;                          // pixels whose look is out of date
};
using LiveSP = std::shared_ptr<Live>;

// The paint of the pixels that are on `device` now. `image` and `layer` say whose memory to use; frame 0 only.
Paint of(KisPaintDeviceSP device, KisImageSP image, const QUuid &layer, const Engine *engine, int frame);
// The device shows this paint now. Remembers both, and soon also in the document, for the .kra.
void remember(KisPaintDeviceSP device, KisImageSP image, const QUuid &layer, const Paint &paint, int frame);
// Makes the picture of everything dirty. `picture` can run on any thread; `show` puts it on the device.
struct Picture { QImage image; QRect area; };
Picture picture(Live &live);
void show(const Picture &p, KisPaintDeviceSP device);

// Hidden copies of core_paint: an engine finds the paint of the copy here, and leaves the look to the job.
void attach(const KisPaintDevice *device, LiveSP live);
LiveSP attached(const KisPaintDevice *device);
void detach(const KisPaintDevice *device);

void storeInDocument(KisImageSP image);   // now, before the file is saved. On the main thread
void forgetClosed();                      // frees the paint of documents that are closed
QList<QUuid> layersWithPaint(KisImageSP image);
quint64 stampOf(KisPaintDeviceSP device, const QSize &pixels);
qint64 bytes();

} // namespace wet
