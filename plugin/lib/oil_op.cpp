// SPDX-License-Identifier: GPL-3.0-or-later
// Experiment: our oil paint as a real Krita brush engine. It is added to Krita's list of engines while Krita
// runs, so it works by hand and through core_paint like any other engine. Not finished: see the README of the experiment.
#include "core.h"
#include "oil.h"

#include <QBuffer>
#include <QElapsedTimer>
#include <QImage>
#include <QVBoxLayout>
#include <QLabel>
#include <memory>

#include <KisGlobalResourcesInterface.h>
#include <KisResourceModel.h>
#include <KisOptimizedBrushOutline.h>
#include <KisRunnableStrokeJobData.h>
#include <KoColor.h>
#include <KoResourceLoadResult.h>
#include <kis_distance_information.h>
#include <kis_paint_information.h>
#include <kis_painter.h>
#include <kis_paintop.h>
#include <kis_paintop_config_widget.h>
#include <kis_paintop_factory.h>
#include <kis_paintop_lod_limitations.h>
#include <lager/state.hpp>
#include <kis_paintop_preset.h>
#include <kis_paintop_registry.h>
#include <kis_paintop_settings.h>
#include <kis_random_source.h>

namespace {

const int FINE = 2;                          // canvas cells for each pixel, in each direction

// The wet paint of a layer. Krita's own layer holds only the lit colours.
struct Wet { std::shared_ptr<oil::Canvas> canvas; int seen = 0; };
QMap<const KisPaintDevice *, Wet> wetLayers;
QMutex wetLock;

KisOptimizedBrushOutline at(KisOptimizedBrushOutline o, const QPointF &p) { o.translate(p); return o; }

class OilSettings : public KisPaintOpSettings
{
public:
    explicit OilSettings(KisResourcesInterfaceSP r) : KisPaintOpSettings(r) {}
    OilSettings(const OilSettings &) = default;
    KisPaintOpSettingsSP clone() const override { return new OilSettings(*this); }
    void setPaintOpSize(qreal v) override { setProperty("Oil/size", v); }
    qreal paintOpSize() const override { return getDouble("Oil/size", 60); }
    void setPaintOpAngle(qreal) override {}
    qreal paintOpAngle() const override { return 0; }
    bool paintIncremental() override { return true; }
    bool needsAsynchronousUpdates() const override { return true; }
    KisOptimizedBrushOutline brushOutline(const KisPaintInformation &info, const OutlineMode &mode, qreal zoom) override
    { return mode.isVisible ? at(ellipseOutline(paintOpSize(), paintOpSize() * .15, 1, 0), info.pos()) : KisPaintOpSettings::brushOutline(info, mode, zoom); }
};

// Collects the points of a stroke. When Krita asks for an update, the whole stroke so far is painted again
// on the paint from before it. That is simple and exact, but slow for very long strokes by hand.
class OilOp : public KisPaintOp
{
public:
    OilOp(const KisPaintOpSettingsSP settings, KisPainter *painter, KisImageSP image) : KisPaintOp(painter), m_device(painter->device()), m_bounds(image->bounds())
    {
        m_stroke.size = float(settings->paintOpSize()) * FINE; m_stroke.load = float(settings->getDouble("Oil/load", 1)); m_stroke.mix = float(settings->getDouble("Oil/mix", .3));
        QColor c; painter->paintColor().toQColor(&c); m_stroke.color = oil::pigment(c.redF(), c.greenF(), c.blueF());
        QMutexLocker l(&wetLock); Wet &wet = wetLayers[m_device.data()];
        if (!wet.canvas || wet.seen != m_device->sequenceNumber()) wet.canvas = fromPixels();       // another tool painted here, or undo was used
        m_canvas = wet.canvas; m_before = m_canvas->cells;
    }
    void paintLine(const KisPaintInformation &a, const KisPaintInformation &b, KisDistanceInformation *) override { if (m_stroke.pens.empty()) push(a); push(b); }
    std::pair<int, bool> doAsynchronousUpdate(QVector<KisRunnableStrokeJobData *> &) override { QElapsedTimer t; t.start(); paintAll(); return {qMax(40, int(t.elapsed()) * 6), false}; }      // milliseconds until the next update
protected:
    KisSpacingInformation paintAt(const KisPaintInformation &i) override { push(i); return KisSpacingInformation(1.0); }
    KisSpacingInformation updateSpacingImpl(const KisPaintInformation &) const override { return KisSpacingInformation(1.0); }
private:
    void push(const KisPaintInformation &i)
    {
        if (m_stroke.pens.empty() && i.randomSource()) m_stroke.seed = uint32_t(i.randomSource()->generate());
        m_stroke.pens.push_back({float(i.pos().x()) * FINE, float(i.pos().y()) * FINE, float(i.pressure())}); m_new = true;
    }
    std::shared_ptr<oil::Canvas> fromPixels() const
    {
        auto c = std::make_shared<oil::Canvas>(m_bounds.width() * FINE, m_bounds.height() * FINE, float(FINE));
        const QRect area = m_device->exactBounds() & m_bounds; if (area.isEmpty()) return c;
        const QImage old = m_device->convertToQImage(nullptr, area).convertToFormat(QImage::Format_ARGB32);
        for (int y = 0; y < old.height() * FINE; ++y) for (int x = 0; x < old.width() * FINE; ++x) {
            const QColor p = old.pixelColor(x / FINE, y / FINE); oil::Cell &cell = c->cells[size_t(y + area.y() * FINE) * c->w + x + area.x() * FINE];
            cell.h = float(p.alphaF()) * .8f * FINE; cell.top = cell.deep = oil::pigment(p.redF(), p.greenF(), p.blueF());
        }
        return c;
    }
    void paintAll()
    {
        if (!m_new || m_stroke.pens.size() < 2) return;
        m_new = false; m_canvas->cells = m_before; m_canvas->paint(m_stroke);
        float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
        for (const auto &p : m_stroke.pens) { x0 = std::min(x0, p.x); y0 = std::min(y0, p.y); x1 = std::max(x1, p.x); y1 = std::max(y1, p.y); }
        const int m = int(m_stroke.size * .9f / FINE) + 18;
        const QRect r = QRectF(QPointF(x0, y0) / FINE, QPointF(x1, y1) / FINE).toAlignedRect().adjusted(-m, -m, m, m) & m_bounds;
        if (r.isEmpty()) return;
        const auto lit = m_canvas->image(r.x(), r.y(), r.width(), r.height(), FINE);
        m_device->convertFromQImage(QImage(lit.data(), r.width(), r.height(), r.width() * 4, QImage::Format_RGBA8888).convertToFormat(QImage::Format_ARGB32), nullptr, r.x(), r.y());
        painter()->addDirtyRect(r);
        QMutexLocker l(&wetLock); wetLayers[m_device.data()].seen = m_device->sequenceNumber();
    }
    KisPaintDeviceSP m_device; QRect m_bounds; oil::Stroke m_stroke; std::shared_ptr<oil::Canvas> m_canvas; std::vector<oil::Cell> m_before; bool m_new = false;
};

class OilWidget : public KisPaintOpConfigWidget
{
public:
    explicit OilWidget(QWidget *parent) : KisPaintOpConfigWidget(parent), m_size(lager::make_state(60.0, lager::automatic_tag{})), m_limits(lager::make_state(KisPaintopLodLimitations(), lager::automatic_tag{}))
    { auto *l = new QVBoxLayout(this); l->addWidget(new QLabel("Oil paint (experiment): size, Oil/load and Oil/mix")); }
    void setConfiguration(const KisPropertiesConfigurationSP c) override { m_kept = c; }
    void writeConfiguration(KisPropertiesConfigurationSP c) const override { if (m_kept) for (const auto &k : m_kept->getPropertiesKeys()) c->setProperty(k, m_kept->getProperty(k)); }
    KisPropertiesConfigurationSP configuration() const override { KisPropertiesConfigurationSP c = new OilSettings(KisGlobalResourcesInterface::instance()); writeConfiguration(c); return c; }
    KisPaintopLodLimitations lodLimitations() const override { return KisPaintopLodLimitations(); }
    lager::reader<KisPaintopLodLimitations> lodLimitationsReader() const override { return m_limits; }
    lager::reader<qreal> effectiveBrushSize() const override { return m_size; }
private:
    KisPropertiesConfigurationSP m_kept; lager::state<qreal, lager::automatic_tag> m_size; lager::state<KisPaintopLodLimitations, lager::automatic_tag> m_limits;
};

class OilFactory : public KisPaintOpFactory
{
public:
    KisPaintOp *createOp(const KisPaintOpSettingsSP s, KisPainter *p, KisNodeSP, KisImageSP i) override { return new OilOp(s, p, i); }
    QString id() const override { return "oilpaint"; }
    QString name() const override { return "Oil paint"; }
    QString category() const override { return categoryStable(); }
    bool lodSizeThresholdSupported() const override { return false; }
    QList<KoResourceLoadResult> prepareLinkedResources(const KisPaintOpSettingsSP, KisResourcesInterfaceSP) override { return {}; }
    QList<KoResourceLoadResult> prepareEmbeddedResources(const KisPaintOpSettingsSP, KisResourcesInterfaceSP) override { return {}; }
    KisPaintOpSettingsSP createSettings(KisResourcesInterfaceSP r) override { return new OilSettings(r); }
    KisPaintOpConfigWidget *createConfigWidget(QWidget *parent, KisResourcesInterfaceSP, KoCanvasResourcesInterfaceSP) override { return new OilWidget(parent); }
};
} // namespace

// Adds the engine and one brush that uses it.
CORE_API char *core_oil_engine()
{
    return guarded([]() -> QJsonObject {
        auto *engines = KisPaintOpRegistry::instance();
        if (!engines->contains("oilpaint")) engines->add("oilpaint", new OilFactory());
        KisResourceModel model(ResourceType::PaintOpPresets);
        const QString name = "Oil paint experiment";
        if (model.resourcesForName(name).isEmpty()) {
            KisPaintOpPresetSP p(new KisPaintOpPreset("oil.kpp"));
            { auto fresh = engines->createSettings(KoID("oilpaint"), KisGlobalResourcesInterface::instance()); fresh->setProperty("paintop", "oilpaint"); p->setSettings(fresh); }
            p->setPaintOp(KoID("oilpaint", "Oil paint")); auto s = p->settings(); s->setProperty("paintop", "oilpaint"); s->setPaintOpSize(60); s->setProperty("Oil/load", 1.0); s->setProperty("Oil/mix", .3);
            p->setName(name); QImage icon(200, 200, QImage::Format_ARGB32); icon.fill(QColor("#b8452a")); p->setImage(icon); p->setValid(true);
            QBuffer file; file.open(QIODevice::WriteOnly); need(p->saveToDevice(&file), "the brush could not be saved");
            QByteArray data = file.data(); QBuffer in(&data); in.open(QIODevice::ReadOnly);
            need(model.importResource("oil_paint_experiment.kpp", &in, true), "Krita refused the brush");
        }
        return QJsonObject{{"brush", name}, {"engines", engines->keys().size()}};
    });
}
