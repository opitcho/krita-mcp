// SPDX-License-Identifier: GPL-3.0-or-later
// Watercolour in a job of core_paint. The strokes are painted on a thread of their own, never on Krita's main thread.
#pragma once
#include "water.h"
#include "wet_store.h"

#include <QImage>
#include <QJsonObject>
#include <atomic>
#include <memory>

#include <kis_paintop_settings.h>

const char *const WATER = "watercolour";                     // Krita's name of the engine

struct WaterItem { enum { Stroke, Wait, Dry, Tilt } what = Stroke; water::Stroke stroke; int steps = 0; float x = 0, y = 0; std::shared_ptr<std::vector<uint8_t>> mask; };
water::Stroke waterStroke(const KisPaintOpSettings *s, const QJsonObject &o);      // from the settings of a brush and an item of a job
struct WaterResult { wet::Paint paint; QImage picture; QRect area; };              // the wet state, and how it looks when it is dry
WaterResult paintWater(const wet::Paint &before, const std::vector<WaterItem> &items, const std::atomic<bool> &stop);
const wet::Engine *waterEngine();
void addWaterEngine();                                       // to Krita's list of brush engines

class WaterRun
{
public:
    WaterRun(wet::Paint before, std::vector<WaterItem> items);
    ~WaterRun() { m->stop = true; }
    bool done() const { return m->done; }
    WaterResult take();                                      // throws what went wrong
private:
    struct Shared { std::atomic<bool> stop{false}, done{false}; std::string error; WaterResult result; };
    std::shared_ptr<Shared> m;
};
