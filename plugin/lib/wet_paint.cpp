// SPDX-License-Identifier: GPL-3.0-or-later
#include "wet_paint.h"

#include <algorithm>
#include <cstring>

namespace wet {

std::atomic<qint64> Tile::alive{0};
Tile::Tile(size_t bytes) : data(bytes) { alive += qint64(bytes); }
Tile::~Tile() { alive -= qint64(data.size()); }

size_t tileBytes(const Engine *e) { return size_t(SIDE) * SIDE * e->channels * (e->half ? 2 : 4); }

namespace {
std::shared_ptr<const Tile> encode(const Engine *e, const std::vector<float> &cells)
{
    if (std::all_of(cells.begin(), cells.end(), [](float v) { return v == 0; })) return nullptr;
    auto t = std::make_shared<Tile>(tileBytes(e));
    if (e->half) { auto *o = reinterpret_cast<__fp16 *>(t->data.data()); for (size_t i = 0; i < cells.size(); ++i) o[i] = __fp16(cells[i]); }
    else memcpy(t->data.data(), cells.data(), t->data.size());
    return t;
}

} // namespace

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
void Work::storeTo(Paint &to, const QRect &cells, const Share &share, Mix mix) const
{
    const size_t size = size_t(SIDE) * SIDE * n; std::vector<float> before(share ? size : 0), now;
    for (size_t t = 0; t < m_open.size(); ++t) {
        const int X = int(t) % m_paint.across * SIDE, Y = int(t) / m_paint.across * SIDE;
        if (!m_open[t] || !cells.intersects(QRect(X, Y, SIDE, SIDE))) continue;
        if (!share) { to.tiles[t] = encode(m_paint.engine, *m_open[t]); continue; }
        now = *m_open[t]; m_paint.decode(int(t), before.data());
        for (int c = 0; c < SIDE * SIDE; ++c) {
            const float s = share(X + c % SIDE, Y + c / SIDE); if (s >= 1) continue;
            float *mine = &now[size_t(c) * n]; const float *old = &before[size_t(c) * n];
            if (s <= 0) std::copy(old, old + n, mine); else mix(mine, old, s);
        }
        to.tiles[t] = encode(m_paint.engine, now);
    }
}
void Work::store(const Share &share, Mix mix)
{
    Paint done = m_paint; storeTo(done, QRect(0, 0, w, h), share, mix); m_paint.tiles = std::move(done.tiles);
    for (auto &t : m_open) t.reset();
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

} // namespace wet
