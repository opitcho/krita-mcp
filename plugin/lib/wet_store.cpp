// SPDX-License-Identifier: GPL-3.0-or-later
#include "wet_store.h"
#include "core.h"

#include <QCoreApplication>
#include <QDataStream>
#include <QMap>
#include <QMutex>
#include <QPointer>
#include <QTimer>
#include <thread>

#include <kis_annotation.h>
#include <kis_painter.h>
#include <KoColorSpace.h>

namespace wet {

std::atomic<qint64> Tile::alive{0};
Tile::Tile(size_t bytes) : data(bytes) { alive += qint64(bytes); }
Tile::~Tile() { alive -= qint64(data.size()); }
qint64 bytes() { return Tile::alive; }

namespace {
const qint64 MOST_BYTES = 384ll << 20;    // older states are dropped above this
const int MOST_STATES = 24;               // for each layer
const char *const KEY = "krita-mcp/paint/";

struct State {
    quint64 stamp = 0; Paint paint; int turn = 0;
    KisPaintDeviceSP shown;               // the pixels that belong to it. Shares its memory with the layer
};
struct Layer { QList<State> states; bool readFile = false, saved = true; };
QMap<QUuid, QMap<QUuid, Layer>> memory;   // document -> layer
QMap<const KisPaintDevice *, LiveSP> copies;
QMap<QString, const Engine *> engines;
QMutex lock(QMutex::Recursive);
int turns = 0;

inline size_t tileBytes(const Engine *e) { return size_t(SIDE) * SIDE * e->channels * (e->half ? 2 : 4); }

std::shared_ptr<const Tile> encode(const Engine *e, const std::vector<float> &cells)
{
    if (std::all_of(cells.begin(), cells.end(), [](float v) { return v == 0; })) return nullptr;
    auto t = std::make_shared<Tile>(tileBytes(e));
    if (e->half) { auto *o = reinterpret_cast<__fp16 *>(t->data.data()); for (size_t i = 0; i < cells.size(); ++i) o[i] = __fp16(cells[i]); }
    else memcpy(t->data.data(), cells.data(), t->data.size());
    return t;
}

// Numbers that are alike lie together, which makes the file four times smaller.
QByteArray pack(const State &s)
{
    const Paint &p = s.paint; QByteArray body; int count = 0; QByteArray index;
    { QDataStream o(&index, QIODevice::WriteOnly); for (size_t i = 0; i < p.tiles.size(); ++i) if (p.tiles[i]) { o << qint32(i); ++count; } }
    const int word = p.engine->half ? 2 : 4, step = p.engine->channels * word, cells = SIDE * SIDE;
    body.resize(int(count * tileBytes(p.engine))); char *to = body.data();
    for (int b = 0; b < step; ++b) for (const auto &t : p.tiles) if (t) for (int c = 0; c < cells; ++c) *to++ = t->data[size_t(c) * step + b];
    QByteArray out; QDataStream o(&out, QIODevice::WriteOnly);
    o << qint32(1) << QByteArray(p.engine->id) << qint32(p.engine->channels) << qint32(p.engine->fine) << p.engine->half << qint32(p.w) << qint32(p.h)
      << s.stamp << p.note << index << qCompress(body, 1);
    return out;
}

bool unpack(const QByteArray &data, State &s)
{
    QDataStream in(data); qint32 version, channels, fine, w, h; bool half; QByteArray id, index, body;
    in >> version; if (version != 1) return false;
    in >> id >> channels >> fine >> half >> w >> h >> s.stamp >> s.paint.note >> index >> body;
    const Engine *e = engines.value(id);
    if (in.status() != QDataStream::Ok || !e || e->channels != channels || e->fine != fine || e->half != half || w <= 0 || h <= 0 || w > 200000 || h > 200000) return false;
    const QByteArray note = s.paint.note; s.paint = Paint(e, QSize(w / fine, h / fine)); s.paint.note = note;
    body = qUncompress(body); const int count = index.size() / 4, step = channels * (half ? 2 : 4), cells = SIDE * SIDE;
    if (size_t(body.size()) != count * tileBytes(e)) return false;
    std::vector<std::shared_ptr<Tile>> made; QDataStream at(index);
    for (int k = 0; k < count; ++k) { qint32 i; at >> i; if (i < 0 || size_t(i) >= s.paint.tiles.size()) return false; made.push_back(std::make_shared<Tile>(tileBytes(e))); s.paint.tiles[i] = made.back(); }
    const char *from = body.constData();
    for (int b = 0; b < step; ++b) for (auto &t : made) for (int c = 0; c < cells; ++c) t->data[size_t(c) * step + b] = *from++;
    return true;
}

// Pixels that somebody else changed become dry and flat. `before` is what the paint looked like.
void repair(Paint &p, KisPaintDeviceSP before, KisPaintDeviceSP now)
{
    const QSize size = p.pixels(); const QRect all(QPoint(), size);
    const QRect area = ((before ? before->extent() : QRect()) | now->extent() | p.area()) & all;
    if (area.isEmpty()) return;
    const QImage a = before ? before->convertToQImage(nullptr, area).convertToFormat(QImage::Format_ARGB32) : p.engine->look(p, area);
    const QImage b = now->convertToQImage(nullptr, area).convertToFormat(QImage::Format_ARGB32);
    Work work(p); const int f = p.engine->fine;
    for (int y = 0; y < area.height(); ++y) {
        const QRgb *q = reinterpret_cast<const QRgb *>(a.constScanLine(y)), *r = reinterpret_cast<const QRgb *>(b.constScanLine(y));
        for (int x = 0; x < area.width(); ++x) {
            if (q[x] == r[x] || (qAlpha(q[x]) == 0 && qAlpha(r[x]) == 0)) continue;
            if (qAbs(qAlpha(q[x]) - qAlpha(r[x])) <= 1 && qAbs(qRed(q[x]) - qRed(r[x])) <= 1 && qAbs(qGreen(q[x]) - qGreen(r[x])) <= 1 && qAbs(qBlue(q[x]) - qBlue(r[x])) <= 1) continue;
            for (int k = 0; k < f * f; ++k) {
                float *c = work.cell((x + area.x()) * f + k % f, (y + area.y()) * f + k / f);
                std::fill(c, c + p.engine->channels, 0.f); if (qAlpha(r[x])) p.engine->flatten(c, r[x]);
            }
        }
    }
    work.store();
}

void dropOld()
{
    while (Tile::alive > MOST_BYTES) {
        Layer *from = nullptr;
        for (auto &d : memory) for (auto &l : d) if (l.states.size() > 1 && (!from || l.states.first().turn < from->states.first().turn)) from = &l;
        if (!from) return;
        from->states.removeFirst();
    }
}

const State *newestShown(const Layer &l, KisPaintDeviceSP device, const QSize &size)
{
    const quint64 stamp = stampOf(device, size);
    for (int i = l.states.size() - 1; i >= 0; --i) if (l.states[i].stamp == stamp && l.states[i].paint.pixels() == size) return &l.states[i];
    return nullptr;
}

bool storeLayer(KisImageSP image, const QUuid &layer)       // false: the image is busy, try again
{
    KisNodeSP node = KisLayerUtils::findNodeByUuid(image->root(), layer);
    State state;
    {
        QMutexLocker l(&lock); Layer &known = memory[image->root()->uuid()][layer];
        if (known.saved || known.states.isEmpty()) return true;
        if (!node || !node->paintDevice()) { known.saved = true; return true; }
        if (!image->tryBarrierLock()) return false;
        const State *now; { AtFrame at(node->paintDevice(), image, 0); now = newestShown(known, node->paintDevice(), image->size()); }
        image->unlock();
        state = now ? *now : known.states.last(); known.saved = true;
    }
    const QString key = KEY + layer.toString();
    image->addAnnotation(KisAnnotationSP(new KisAnnotation(key, "krita-mcp", pack(state))));
    return true;
}

void storeSoon(const QUuid &doc, const QUuid &layer, int wait)
{
    QMetaObject::invokeMethod(qApp, [doc, layer, wait] {
        QTimer::singleShot(wait, qApp, [doc, layer] {
            try { if (!storeLayer(imageOf(doc.toString()), layer)) storeSoon(doc, layer, 500); }
            catch (const std::exception &) {}                // closed in the meantime
        });
    }, Qt::QueuedConnection);
}
} // namespace

void add(const Engine *e) { QMutexLocker l(&lock); engines[e->id] = e; }
const Engine *engineNamed(const QString &id) { QMutexLocker l(&lock); return engines.value(id); }

Paint::Paint(const Engine *e, const QSize &p)
    : engine(e), w(p.width() * e->fine), h(p.height() * e->fine), across((w + SIDE - 1) / SIDE), down((h + SIDE - 1) / SIDE), tiles(size_t(across) * down) {}
bool Paint::empty() const { return std::none_of(tiles.begin(), tiles.end(), [](const auto &t) { return bool(t); }); }
QRect Paint::area() const
{
    QRect r;
    for (size_t i = 0; i < tiles.size(); ++i) if (tiles[i]) r |= QRect(int(i) % across, int(i) / across, 1, 1);
    if (r.isEmpty()) return r;
    const int f = engine->fine, s = SIDE;
    return QRect(QPoint(r.x() * s / f, r.y() * s / f), QPoint((r.right() + 1) * s / f, (r.bottom() + 1) * s / f)) & QRect(QPoint(), pixels());
}
void Paint::decode(int t, float *out) const
{
    const size_t n = size_t(SIDE) * SIDE * engine->channels;
    if (!tiles[t]) { std::fill(out, out + n, 0.f); return; }
    if (engine->half) { const auto *in = reinterpret_cast<const __fp16 *>(tiles[t]->data.data()); for (size_t i = 0; i < n; ++i) out[i] = float(in[i]); }
    else memcpy(out, tiles[t]->data.data(), n * 4);
}
void Paint::read(const QRect &r, float *out) const
{
    const int n = engine->channels; std::fill(out, out + size_t(r.width()) * r.height() * n, 0.f);
    const QRect in = r & QRect(0, 0, w, h); if (in.isEmpty()) return;
    std::vector<float> cells(size_t(SIDE) * SIDE * n);
    for (int ty = in.top() / SIDE; ty <= in.bottom() / SIDE; ++ty) for (int tx = in.left() / SIDE; tx <= in.right() / SIDE; ++tx) {
        const int t = ty * across + tx; if (!tiles[t]) continue;
        decode(t, cells.data());
        const QRect part = in & QRect(tx * SIDE, ty * SIDE, SIDE, SIDE);
        for (int y = part.top(); y <= part.bottom(); ++y)
            memcpy(out + (size_t(y - r.y()) * r.width() + part.left() - r.x()) * n, &cells[(size_t(y - ty * SIDE) * SIDE + part.left() - tx * SIDE) * n], size_t(part.width()) * n * 4);
    }
}

void Work::open(int t) { m_open[t].reset(new std::vector<float>(size_t(SIDE) * SIDE * n)); m_paint.decode(t, m_open[t]->data()); }
std::vector<int> Work::openTiles() const { std::vector<int> r; for (size_t i = 0; i < m_open.size(); ++i) if (m_open[i]) r.push_back(int(i)); return r; }
void Work::store(const std::function<float(int, int)> &share, void (*mix)(float *, const float *, float))
{
    std::vector<float> before(share ? size_t(SIDE) * SIDE * n : 0);
    for (size_t t = 0; t < m_open.size(); ++t) {
        if (!m_open[t]) continue;
        if (share) {
            m_paint.decode(int(t), before.data()); const int X = int(t) % m_paint.across * SIDE, Y = int(t) / m_paint.across * SIDE;
            for (int c = 0; c < SIDE * SIDE; ++c) {
                const float s = share(X + c % SIDE, Y + c / SIDE); if (s >= 1) continue;
                float *now = &(*m_open[t])[size_t(c) * n]; const float *old = &before[size_t(c) * n];
                if (s <= 0) std::copy(old, old + n, now); else mix(now, old, s);
            }
        }
        m_paint.tiles[t] = encode(m_paint.engine, *m_open[t]); m_open[t].reset();
    }
}
Work::Kept Work::keep(const QRect &cells)
{
    Kept k; const QRect in = cells & QRect(0, 0, w, h); if (in.isEmpty()) return k;
    for (int ty = in.top() / SIDE; ty <= in.bottom() / SIDE; ++ty) for (int tx = in.left() / SIDE; tx <= in.right() / SIDE; ++tx) {
        const int t = ty * m_paint.across + tx;
        k.tiles.emplace_back(t, m_open[t] ? std::unique_ptr<std::vector<float>>(new std::vector<float>(*m_open[t])) : nullptr);
    }
    return k;
}
void Work::putBack(Kept &&k) { for (auto &t : k.tiles) m_open[t.first] = std::move(t.second); }

quint64 stampOf(KisPaintDeviceSP device, const QSize &size)
{
    const QRect area = device->extent() & QRect(QPoint(), size); quint64 sum = quint64(size.width()) << 32 | quint64(size.height());
    if (area.isEmpty()) return sum;
    const int depth = int(device->pixelSize()), band = 64; std::vector<quint8> row(size_t(area.width()) * band * depth);
    for (int y = area.top(); y <= area.bottom(); y += band) {
        const int rows = qMin(band, area.bottom() + 1 - y); device->readBytes(row.data(), QRect(area.left(), y, area.width(), rows));
        if (depth == 4) {
            const quint32 *p = reinterpret_cast<const quint32 *>(row.data());
            for (int j = 0; j < rows; ++j) for (int i = 0; i < area.width(); ++i, ++p) {
                if (!(*p >> 24)) continue;                   // a transparent pixel is nothing, whatever its colour
                quint64 h = (quint64(*p) << 32 | (quint32(y + j) * 65537u + quint32(area.left() + i))) * 0x9E3779B97F4A7C15ull; h ^= h >> 29; sum += h * 0xBF58476D1CE4E5B9ull;
            }
        } else for (size_t i = 0, n = size_t(area.width()) * rows * depth; i < n; ++i) sum = (sum ^ row[i]) * 0x100000001B3ull;
    }
    return sum;
}

Paint of(KisPaintDeviceSP device, KisImageSP image, const QUuid &layer, const Engine *engine, int frame)
{
    const QSize size = image->size(); Paint fresh(engine, size);
    if (frame != 0) { repair(fresh, nullptr, device); return fresh; }
    QMutexLocker l(&lock); Layer &known = memory[image->root()->uuid()][layer];
    if (known.states.isEmpty() && !known.readFile) {
        known.readFile = true; State s; const KisAnnotationSP a = image->annotation(KEY + layer.toString());
        if (a && unpack(a->annotation(), s)) known.states << s;
    }
    if (const State *s = newestShown(known, device, size)) {
        if (s->paint.engine == engine) return s->paint;
        fresh.note = s->paint.note;
    } else if (!known.states.isEmpty() && known.states.last().paint.engine == engine && known.states.last().paint.pixels() == size) {
        Paint p = known.states.last().paint; repair(p, known.states.last().shown, device); return p;
    }
    repair(fresh, nullptr, device);
    return fresh;
}

void remember(KisPaintDeviceSP device, KisImageSP image, const QUuid &layer, const Paint &paint, int frame)
{
    if (frame != 0) return;
    State s; s.stamp = stampOf(device, image->size()); s.paint = paint; s.shown = new KisPaintDevice(*device);
    const QUuid doc = image->root()->uuid(); bool soon;
    {
        QMutexLocker l(&lock); Layer &known = memory[doc][layer]; s.turn = ++turns; known.readFile = true;
        for (int i = known.states.size() - 1; i >= 0; --i) if (known.states[i].stamp == s.stamp) known.states.removeAt(i);
        known.states << s; while (known.states.size() > MOST_STATES) known.states.removeFirst();
        soon = known.saved; known.saved = false; dropOld();
    }
    if (soon) storeSoon(doc, layer, 1500);
}

Picture picture(Live &live)
{
    Picture p; if (live.dirty.isEmpty()) return p;
    const int m = live.paint.engine->reach; p.area = live.dirty.adjusted(-m, -m, m, m) & QRect(QPoint(), live.paint.pixels()); live.dirty = QRect();
    if (!p.area.isEmpty()) p.image = live.paint.engine->look(live.paint, p.area);
    return p;
}
void show(const Picture &p, KisPaintDeviceSP device) { if (!p.area.isEmpty()) device->convertFromQImage(p.image, nullptr, p.area.x(), p.area.y()); }

void attach(const KisPaintDevice *d, LiveSP live) { QMutexLocker l(&lock); copies[d] = live; }
LiveSP attached(const KisPaintDevice *d) { QMutexLocker l(&lock); return copies.value(d); }
void detach(const KisPaintDevice *d) { QMutexLocker l(&lock); copies.remove(d); }

QList<QUuid> layersWithPaint(KisImageSP image)
{
    QMutexLocker l(&lock); QList<QUuid> found = memory.value(image->root()->uuid()).keys(); const QString key = KEY;
    for (auto a = image->beginAnnotations(); a != image->endAnnotations(); ++a)
        if ((*a)->type().startsWith(key)) { const QUuid id((*a)->type().mid(key.size())); if (!found.contains(id)) found << id; }
    return found;
}
void storeInDocument(KisImageSP image)
{
    QList<QUuid> layers; { QMutexLocker l(&lock); layers = memory.value(image->root()->uuid()).keys(); }
    for (const QUuid &one : layers) need(storeLayer(image, one), "busy");
}
void forgetClosed()
{
    QList<QUuid> open; for (const auto &d : KisPart::instance()->documents()) if (d && d->image()) open << d->image()->root()->uuid();
    QMutexLocker l(&lock); for (const QUuid &doc : memory.keys()) if (!open.contains(doc)) memory.remove(doc);
}

} // namespace wet
