// SPDX-License-Identifier: GPL-3.0-or-later
// Watercolour in Krita: as items of core_paint, and as a brush engine that also works by hand.
//
// The layer always shows how the paint will look when it is dry. The wet state is kept behind it (wet_store.h), so
// the next stroke still lands in wet paint, until something says that it is dry.
#include "core.h"
#include "water_job.h"

#include <QBuffer>
#include <QDir>
#include <QElapsedTimer>
#include <QLabel>
#include <QVBoxLayout>
#include <thread>

#include <KisGlobalResourcesInterface.h>
#include <KisOptimizedBrushOutline.h>
#include <KisResourceLocator.h>
#include <KisResourceModel.h>
#include <KisRunnableStrokeJobData.h>
#include <KoColor.h>
#include <KoCompositeOpRegistry.h>
#include <KoResourceLoadResult.h>
#include <kis_distance_information.h>
#include <kis_image_animation_interface.h>
#include <kis_paint_information.h>
#include <kis_painter.h>
#include <kis_paintop.h>
#include <kis_paintop_config_widget.h>
#include <kis_paintop_factory.h>
#include <kis_paintop_lod_limitations.h>
#include <kis_paintop_preset.h>
#include <kis_paintop_registry.h>
#include <kis_paintop_settings.h>
#include <kis_random_source.h>
#include <lager/state.hpp>

namespace {
const char *const BRUSH = "w) Watercolour";

// ---- between the store and the sheet ----

QImage look(const wet::Paint &p, const QRect &area)
{
    QImage out(area.size(), QImage::Format_ARGB32); std::vector<float> row(size_t(area.width()) * water::CHANNELS); water::Sheet dry(area.width(), 1);
    for (int y = 0; y < area.height(); ++y) {
        p.read(QRect(area.x(), area.y() + y, area.width(), 1), row.data()); auto *o = reinterpret_cast<QRgb *>(out.scanLine(y));
        for (int x = 0; x < area.width(); ++x) {
            const float *c = &row[size_t(x) * water::CHANNELS] + 2; float low = 1, v[3];
            for (int k = 0; k < 3; ++k) { const float l = std::exp(-c[k]); v[k] = l <= .0031308f ? l * 12.92f : 1.055f * std::pow(l, 1 / 2.4f) - .055f; low = qMin(low, v[k]); }
            const float a = qMin(1.f, std::ceil((1 - low) * 255) / 255.f); auto part = [&](int k) { return a > 0 ? qBound(0, qRound((v[k] - 1 + a) / a * 255), 255) : 0; };
            o[x] = qRgba(part(0), part(1), part(2), qRound(a * 255));
        }
    }
    return out;
}
void flatten(float *cell, QRgb p)
{
    const float a = qAlpha(p) / 255.f; const int v[3] = {qRed(p), qGreen(p), qBlue(p)}; float all = 0;
    for (int k = 0; k < 3; ++k) { const float s = v[k] / 255.f * a + 1 - a, l = s <= .04045f ? s / 12.92f : std::pow((s + .055f) / 1.055f, 2.4f); cell[2 + k] = qMax(0.f, -std::log(qMax(.0008f, l))); all += cell[2 + k]; }
    cell[5] = .6f * all;
}
const wet::Engine engine = {WATER, water::CHANNELS, 1, true, 1, look, flatten};

std::unique_ptr<water::Sheet> sheetOf(const wet::Paint &p)
{
    std::unique_ptr<water::Sheet> s(new water::Sheet(p.w, p.h)); const bool same = p.note.isEmpty() || s->setNote(p.note.toStdString());
    std::vector<float> cells(size_t(wet::SIDE) * wet::SIDE * water::CHANNELS);
    for (size_t t = 0; t < p.tiles.size(); ++t) {
        if (!p.tiles[t]) continue;
        p.decode(int(t), cells.data()); const int x = int(t) % p.across * wet::SIDE, y = int(t) / p.across * wet::SIDE, w = qMin(wet::SIDE, p.w - x), h = qMin(wet::SIDE, p.h - y);
        if (!same) for (size_t i = 0; i < cells.size(); ++i) { const size_t k = i % water::CHANNELS; if (k < 2 || k > 5) cells[i] = 0; }          // other rules: only the dry paint is understood
        for (int j = 0; j < h; ++j) s->set(x, y + j, w, &cells[size_t(j) * wet::SIDE * water::CHANNELS]);
    }
    return s;
}
void storeSheet(const water::Sheet &s, const QRect &changed, wet::Paint &p)
{
    p.note = QByteArray::fromStdString(s.note()); const QRect in = changed & QRect(0, 0, p.w, p.h); if (in.isEmpty()) return;
    wet::Work work(p);
    for (int ty = in.top() / wet::SIDE; ty <= in.bottom() / wet::SIDE; ++ty) {
        for (int tx = in.left() / wet::SIDE; tx <= in.right() / wet::SIDE; ++tx) for (int j = 0; j < wet::SIDE && ty * wet::SIDE + j < p.h; ++j)
            s.get(tx * wet::SIDE, ty * wet::SIDE + j, qMin(wet::SIDE, p.w - tx * wet::SIDE), work.cell(tx * wet::SIDE, ty * wet::SIDE + j));
    }
    work.store();
}
QRect rect(const water::Area &a) { return a.empty() ? QRect() : QRect(a.x0, a.y0, a.x1 - a.x0, a.y1 - a.y0); }

WaterResult finish(std::unique_ptr<water::Sheet> sheet, const wet::Paint &before)
{
    WaterResult out; out.paint = before; out.area = rect(sheet->changed()); storeSheet(*sheet, out.area, out.paint);
    sheet->dry(); sheet->round(); out.area |= rect(sheet->changed());          // the picture shows it dry
    if (out.area.isEmpty()) return out;
    out.area = out.area.adjusted(-1, -1, 1, 1) & QRect(0, 0, before.w, before.h);
    const auto px = sheet->pixels({out.area.left(), out.area.top(), out.area.right() + 1, out.area.bottom() + 1});
    out.picture = QImage(px.data(), out.area.width(), out.area.height(), out.area.width() * 4, QImage::Format_RGBA8888).convertToFormat(QImage::Format_ARGB32);
    return out;
}
} // namespace

const wet::Engine *waterEngine() { return &engine; }

water::Stroke waterStroke(const KisPaintOpSettings *s, const QJsonObject &o)
{
    water::Stroke w; auto number = [&](const char *key, const char *setting, double other) { return o.contains(key) ? o[key].toDouble() : s->getDouble(setting, other); };
    w.kind = o["erase"].toBool() ? water::Stroke::Lift : o["kind"].toString() == "fill" ? water::Stroke::Fill : water::Stroke::Line;
    w.size = float(o.contains("size") ? o["size"].toDouble() : s->paintOpSize()); w.seed = quint32(o["seed"].toDouble(1));
    w.wet = float(qBound(.02, number("wet", "Water/water", 1.2), 5.0)); w.dryness = float(qBound(0.0, number("dryness", "Water/dryness", 0), 1.0));
    w.pigment = float(qBound(0.0, number("pigment", "Water/pigment", .8), 4.0) * o["opacity"].toDouble(1)); if (w.kind == water::Stroke::Lift) w.pigment = float(qBound(0.0, o["opacity"].toDouble(1), 1.0));
    const QString named = o.contains("paint") ? o["paint"].toString() : s->getString("Water/paint"); w.mix = water::mixOf(named.toStdString());
    if (w.mix.parts.empty()) { need(named.isEmpty(), "there is no paint with this name"); const QColor c(o["color"].toString()); w.mix = water::mixOf(float(c.redF()), float(c.greenF()), float(c.blueF())); }
    if (w.kind == water::Stroke::Fill) for (const auto &contour : o["contours"].toArray()) { w.lines.emplace_back(); for (const auto &p : contour.toArray()) w.lines.back().push_back({float(p.toArray()[0].toDouble()), float(p.toArray()[1].toDouble()), 1}); }
    else { w.lines.emplace_back(); for (const auto &p : o["pens"].toArray()) w.lines.back().push_back({float(p.toArray()[0].toDouble()), float(p.toArray()[1].toDouble()), float(p.toArray()[2].toDouble())}); }
    return w;
}

WaterResult paintWater(const wet::Paint &before, const std::vector<WaterItem> &items, const std::atomic<bool> &stop)
{
    auto sheet = sheetOf(before); sheet->changed(); std::shared_ptr<std::vector<uint8_t>> mask;
    for (const WaterItem &i : items) {
        if (stop) break;
        if (i.mask != mask) { mask = i.mask; sheet->allow(mask ? *mask : std::vector<uint8_t>()); }
        if (i.what == WaterItem::Stroke) { sheet->paint(i.stroke); sheet->wait(2); }
        else if (i.what == WaterItem::Tilt) sheet->tilt(i.x, i.y);
        else if (i.what == WaterItem::Dry) sheet->dry();
        else for (int k = 0; k < i.steps && !stop; k += 20) sheet->wait(qMin(20, i.steps - k));
        sheet->round();
    }
    return finish(std::move(sheet), before);
}

WaterRun::WaterRun(wet::Paint before, std::vector<WaterItem> items) : m(new Shared)
{
    std::thread([m = m, before = std::move(before), items = std::move(items)] {
        try { m->result = paintWater(before, items, m->stop); } catch (const std::exception &e) { m->error = e.what(); } catch (...) { m->error = "the watercolour could not be painted"; }
        m->done = true;
    }).detach();
}
WaterResult WaterRun::take() { if (!m->error.empty()) throw std::runtime_error(m->error); return std::move(m->result); }

// ---- by hand: a brush engine of Krita ----
namespace {
KisOptimizedBrushOutline at(KisOptimizedBrushOutline o, const QPointF &p) { o.translate(p); return o; }

class WaterSettings : public KisPaintOpSettings
{
public:
    explicit WaterSettings(KisResourcesInterfaceSP r) : KisPaintOpSettings(r) {}
    WaterSettings(const WaterSettings &) = default;
    KisPaintOpSettingsSP clone() const override { return new WaterSettings(*this); }
    void setPaintOpSize(qreal v) override { setProperty("Water/size", v); }
    qreal paintOpSize() const override { return getDouble("Water/size", 40); }
    void setPaintOpAngle(qreal) override {}
    qreal paintOpAngle() const override { return 0; }
    bool paintIncremental() override { return true; }
    bool needsAsynchronousUpdates() const override { return true; }
    KisOptimizedBrushOutline brushOutline(const KisPaintInformation &i, const OutlineMode &mode, qreal zoom) override { return mode.isVisible ? at(ellipseOutline(paintOpSize(), paintOpSize(), 1, 0), i.pos()) : KisPaintOpSettings::brushOutline(i, mode, zoom); }
};

// Collects the points. At every update the whole stroke so far is painted on the paper as it was before the stroke.
class WaterOp : public KisPaintOp
{
public:
    WaterOp(const KisPaintOpSettingsSP s, KisPainter *painter, KisNodeSP node, KisImageSP image) : KisPaintOp(painter), m_device(painter->device()), m_image(image), m_layer(node ? node->uuid() : QUuid()), m_frame(image->animationInterface()->currentTime())
    {
        QColor c; painter->paintColor().toQColor(&c); QJsonObject o{{"kind", "stroke"}, {"color", c.name()}, {"opacity", painter->opacityF()}, {"erase", painter->compositeOpId() == COMPOSITE_ERASE}};
        m_stroke = waterStroke(s.data(), o); m_stroke.lines.assign(1, {}); m_before = wet::of(m_device, image, m_layer, &engine, m_frame);
    }
    ~WaterOp() override { if (m_painted) wet::remember(m_device, m_image, m_layer, m_after, m_frame); }       // now the layer has its last pixels
    void paintLine(const KisPaintInformation &a, const KisPaintInformation &b, KisDistanceInformation *) override { if (m_stroke.lines[0].empty()) push(a); push(b); }
    std::pair<int, bool> doAsynchronousUpdate(QVector<KisRunnableStrokeJobData *> &) override { QElapsedTimer t; t.start(); paintAll(); return {qMax(60, int(t.elapsed()) * 3), false}; }
protected:
    KisSpacingInformation paintAt(const KisPaintInformation &i) override { push(i); return KisSpacingInformation(1.0); }
    KisSpacingInformation updateSpacingImpl(const KisPaintInformation &) const override { return KisSpacingInformation(1.0); }
private:
    void push(const KisPaintInformation &i)
    {
        if (m_stroke.lines[0].empty() && i.randomSource()) m_stroke.seed = uint32_t(i.randomSource()->generate());
        m_stroke.lines[0].push_back({float(i.pos().x()), float(i.pos().y()), float(i.pressure())}); m_new = true;
    }
    void paintAll()
    {
        if (!m_new) return;
        m_new = false; WaterItem item; item.stroke = m_stroke; WaterResult r = paintWater(m_before, {item}, m_stop); const QRect area = r.area | m_last; if (area.isEmpty()) return;
        m_device->convertFromQImage(r.picture, nullptr, r.area.x(), r.area.y()); m_last = r.area; m_after = r.paint; m_painted = true; painter()->addDirtyRect(area);
    }
    KisPaintDeviceSP m_device; KisImageWSP m_image; QUuid m_layer; int m_frame; water::Stroke m_stroke; wet::Paint m_before, m_after; QRect m_last; bool m_new = false, m_painted = false; std::atomic<bool> m_stop{false};
};

class WaterWidget : public KisPaintOpConfigWidget
{
public:
    explicit WaterWidget(QWidget *parent) : KisPaintOpConfigWidget(parent), m_size(lager::make_state(40.0, lager::automatic_tag{})), m_limits(lager::make_state(KisPaintopLodLimitations(), lager::automatic_tag{}))
    { auto *l = new QVBoxLayout(this); l->addWidget(new QLabel("Watercolour by krita-mcp. The paint stays wet between strokes.\nTo dry it, use \"Dry the paint\" in the Agent panel.\nOther brushes, such as a drier one, are made with make_brush.")); l->addStretch(); }
    void setConfiguration(const KisPropertiesConfigurationSP c) override { m_kept = c; }
    void writeConfiguration(KisPropertiesConfigurationSP c) const override
    {
        for (const char *k : {"Water/size", "Water/water", "Water/pigment", "Water/dryness", "Water/paint"}) if (!m_kept || !m_kept->hasProperty(k)) c->setProperty(k, "");
        if (m_kept) for (const auto &k : m_kept->getPropertiesKeys()) c->setProperty(k, m_kept->getProperty(k));
    }
    KisPropertiesConfigurationSP configuration() const override { KisPropertiesConfigurationSP c = new WaterSettings(KisGlobalResourcesInterface::instance()); writeConfiguration(c); return c; }
    KisPaintopLodLimitations lodLimitations() const override { return KisPaintopLodLimitations(); }
    lager::reader<KisPaintopLodLimitations> lodLimitationsReader() const override { return m_limits; }
    lager::reader<qreal> effectiveBrushSize() const override { return m_size; }
private:
    KisPropertiesConfigurationSP m_kept; lager::state<qreal, lager::automatic_tag> m_size; lager::state<KisPaintopLodLimitations, lager::automatic_tag> m_limits;
};

class WaterFactory : public KisPaintOpFactory
{
public:
    KisPaintOp *createOp(const KisPaintOpSettingsSP s, KisPainter *p, KisNodeSP n, KisImageSP i) override { return new WaterOp(s, p, n, i); }
    QString id() const override { return WATER; }
    QString name() const override { return "Watercolour"; }
    QString category() const override { return categoryStable(); }
    bool lodSizeThresholdSupported() const override { return false; }
    QList<KoResourceLoadResult> prepareLinkedResources(const KisPaintOpSettingsSP, KisResourcesInterfaceSP) override { return {}; }
    QList<KoResourceLoadResult> prepareEmbeddedResources(const KisPaintOpSettingsSP, KisResourcesInterfaceSP) override { return {}; }
    KisPaintOpSettingsSP createSettings(KisResourcesInterfaceSP r) override { return new WaterSettings(r); }
    KisPaintOpConfigWidget *createConfigWidget(QWidget *parent, KisResourcesInterfaceSP, KoCanvasResourcesInterfaceSP) override { return new WaterWidget(parent); }
};

QImage icon()
{
    water::Sheet s(200, 200); water::Stroke w; w.size = 90; w.wet = 1.5f; w.mix = water::mixOf("ultramarine"); w.lines = {{{45, 60, .8f}, {110, 95, 1}, {150, 150, .8f}}}; s.paint(w); w.mix = water::mixOf("quinacridone rose"); w.size = 60; w.lines = {{{60, 140, 1}, {120, 120, .9f}}}; s.wait(3); s.paint(w); s.dry();
    const auto px = s.pixels({0, 0, 200, 200}); QImage out(200, 200, QImage::Format_ARGB32); out.fill(Qt::white); QPainter p(&out); p.drawImage(0, 0, QImage(px.data(), 200, 200, 800, QImage::Format_RGBA8888)); return out;
}
} // namespace

// When Krita makes its list of brushes anew, for example after an update, it does not know our engine yet and leaves out
// the brushes that use it. Their files are still there, so they are added again.
void addLostBrushes(KisResourceModel &model)
{
    QDir folder(KisResourceLocator::instance()->resourceLocationBase() + "/" + ResourceType::PaintOpPresets);
    for (const QString &name : folder.entryList({"*.kpp"}, QDir::Files)) {
        if (!model.resourcesForFilename(name).isEmpty()) continue;
        QFile file(folder.filePath(name)); if (!file.open(QIODevice::ReadOnly)) continue;
        QByteArray data = file.readAll(); file.close(); QBuffer look(&data); look.open(QIODevice::ReadOnly);
        KisPaintOpPresetSP p(new KisPaintOpPreset(name)); if (!p->loadFromDevice(&look, KisGlobalResourcesInterface::instance()) || p->paintOp().id() != WATER) continue;
        const QString aside = folder.filePath(name + ".old"); QFile::remove(aside); if (!QFile::rename(folder.filePath(name), aside)) continue;       // Krita does not import over a file it does not know
        QBuffer in(&data); in.open(QIODevice::ReadOnly); if (model.importResource(name, &in, true)) QFile::remove(aside); else QFile::rename(aside, folder.filePath(name));
    }
}

void addWaterEngine() { wet::add(&engine); auto *all = KisPaintOpRegistry::instance(); if (!all->contains(WATER)) all->add(WATER, new WaterFactory()); }

// Adds the engine, and the one brush that uses it. Others are made from it with core_brush.
CORE_API char *core_water_engine()
{
    return guarded([]() -> QJsonObject {
        addWaterEngine(); KisResourceModel model(ResourceType::PaintOpPresets); addLostBrushes(model);
        if (model.resourcesForName(BRUSH).isEmpty()) {
            KisPaintOpPresetSP p(new KisPaintOpPreset("w_watercolour.kpp")); auto fresh = KisPaintOpRegistry::instance()->createSettings(KoID(WATER), KisGlobalResourcesInterface::instance()); fresh->setProperty("paintop", WATER); p->setSettings(fresh); p->setPaintOp(KoID(WATER, "Watercolour"));
            auto s = p->settings(); s->setProperty("paintop", WATER); s->setPaintOpSize(40); s->setProperty("Water/water", 1.2); s->setProperty("Water/pigment", .8); s->setProperty("Water/dryness", 0.0); s->setProperty("Water/paint", ""); p->setName(BRUSH); p->setImage(icon()); p->setValid(true);
            QBuffer file; file.open(QIODevice::WriteOnly); need(p->saveToDevice(&file), "the brush could not be saved"); QByteArray data = file.data(); QBuffer in(&data); in.open(QIODevice::ReadOnly); need(model.importResource("w_watercolour.kpp", &in, true), "Krita refused the brush");
        }
        return QJsonObject{{"brush", BRUSH}, {"rules", water::RULES}};
    });
}

// The paint of a layer is dry from now on. The picture stays as it is, because it always shows the dry paint.
CORE_API char *core_water_dry(const char *docId, const char *layerId)
{
    return guarded([&]() -> QJsonObject {
        KisImageSP image = imageOf(docId); KisNodeSP node = nodeOf(image, layerId); if (!image->tryBarrierLock()) return {{"done", false}, {"busy", true}};
        struct Unlock { KisImageSP i; ~Unlock() { i->unlock(); } } unlock{image}; KisPaintDeviceSP device = node->paintDevice(); AtFrame at(device, image, 0);
        wet::Paint p = wet::of(device, image, node->uuid(), &engine, 0); auto s = sheetOf(p); const bool wasWet = s->wet();
        if (wasWet) { s->changed(); s->dry(); s->round(); storeSheet(*s, QRect(0, 0, p.w, p.h), p); wet::remember(device, image, node->uuid(), p, 0); }
        return QJsonObject{{"done", true}, {"was_wet", wasWet}};
    });
}
