// SPDX-License-Identifier: GPL-3.0-or-later
// Oil paint (oil.h) as a brush engine of Krita. It is added to Krita's list of engines while Krita runs, so it
// works by hand and through core_paint like any other engine.
//
// For core_paint it changes only the paint of the hidden copy. The job makes the pixels once, at the end.
// By hand the pixels follow the pen: the stroke goes on where it was, and only its end is painted again.
#include "core.h"
#include "oil.h"
#include "wet_store.h"

#include <QBuffer>
#include <QDir>
#include <QSet>
#include <QElapsedTimer>
#include <QFormLayout>
#include <QDoubleSpinBox>
#include <QPainter>
#include <memory>

#include <KisGlobalResourcesInterface.h>
#include <KisOptimizedBrushOutline.h>
#include <KisResourceModel.h>
#include <KisRunnableStrokeJobData.h>
#include <KoColor.h>
#include <KoCompositeOpRegistry.h>
#include <KoResourceLoadResult.h>
#include <KoResourcePaths.h>
#include <kis_distance_information.h>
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
#include <kis_raster_keyframe_channel.h>
#include <kis_selection.h>
#include <lager/state.hpp>

namespace {

const char *const BRUSH = "o) Oil";
struct Setting { const char *key; double normal, low, high; const char *says; };
const Setting SETTINGS[] = {{"Oil/size", 60, 2, 1000, "Size"}, {"Oil/load", 1, .1, 2, "Paint on the brush"}, {"Oil/length", 7.5, .5, 100, "Brush widths until it is empty"},
                            {"Oil/mix", .3, 0, 1, "Mixes with wet paint"}, {"Oil/bristles", 40, 4, 400, "Tufts of bristles"}, {"Oil/relief", 1, 0, 2, "Thickness"},
                            {"Oil/taper", 0, 0, 1, "Narrower when pressed lightly"}, {"Oil/round", 0, 0, 1, "Round start and end"}, {"Oil/grain", 0, 0, 1, "Catches on the canvas"},
                            {"Oil/opacity", 1, .02, 1, "Covers: below 1 a thin film"}};
double value(const KisPropertiesConfiguration *s, const char *key) { for (const Setting &one : SETTINGS) if (!qstrcmp(one.key, key)) return qBound(one.low, s->getDouble(key, one.normal), one.high); return 0; }

class OilSettings : public KisPaintOpSettings
{
public:
    explicit OilSettings(KisResourcesInterfaceSP r) : KisPaintOpSettings(r) {}
    OilSettings(const OilSettings &) = default;
    KisPaintOpSettingsSP clone() const override { return new OilSettings(*this); }
    void setPaintOpSize(qreal v) override { setProperty("Oil/size", v); }
    qreal paintOpSize() const override { return value(this, "Oil/size"); }
    void setPaintOpAngle(qreal) override {}
    qreal paintOpAngle() const override { return 0; }
    bool paintIncremental() override { return true; }
    bool needsAsynchronousUpdates() const override { return true; }
    KisOptimizedBrushOutline brushOutline(const KisPaintInformation &info, const OutlineMode &mode, qreal zoom) override
    {
        if (!mode.isVisible) return KisPaintOpSettings::brushOutline(info, mode, zoom);
        KisOptimizedBrushOutline o = ellipseOutline(paintOpSize(), paintOpSize(), 1, 0); o.translate(info.pos()); return o;
    }
};

class OilOp : public KisPaintOp
{
public:
    OilOp(const KisPaintOpSettingsSP s, KisPainter *painter, KisNodeSP node, KisImageSP image)
        : KisPaintOp(painter), m_device(painter->device()), m_image(image), m_node(node)
    {
        m_brush.size = float(s->paintOpSize()) * oil::FINE; m_brush.load = float(value(s.data(), "Oil/load")); m_brush.length = float(value(s.data(), "Oil/length"));
        m_brush.mix = float(value(s.data(), "Oil/mix")); m_brush.bristles = float(value(s.data(), "Oil/bristles")); m_brush.relief = float(value(s.data(), "Oil/relief"));
        m_brush.taper = float(value(s.data(), "Oil/taper")); m_brush.round = float(value(s.data(), "Oil/round")); m_brush.grain = float(value(s.data(), "Oil/grain")); m_brush.opacity = float(value(s.data(), "Oil/opacity"));
        for (const QString &one : s->getString("Oil/colors").split(',', Qt::SkipEmptyParts)) { const QColor o(one); m_brush.more.push_back(oil::pigment(o.redF(), o.greenF(), o.blueF())); }
        m_brush.erase = painter->compositeOpId() == COMPOSITE_ERASE;
        QColor c; painter->paintColor().toQColor(&c); m_brush.color = oil::pigment(c.redF(), c.greenF(), c.blueF());
        if (KisSelectionSP chosen = painter->selection()) m_mask = chosen->projection();
        m_live = wet::attached(m_device.data()); m_hidden = bool(m_live);
        if (m_hidden || !image || !node) return;
        if (KisRasterKeyframeChannel *frames = m_device->keyframeChannel()) m_frame = qMax(0, frames->activeKeyframeTime(m_device->defaultBounds()->currentTime()));
        m_live = std::make_shared<wet::Live>(); m_live->paint = wet::of(m_device, image, node->uuid(), &oil::ENGINE, m_frame); m_shown = m_live->paint;
    }
    ~OilOp() override
    {
        if (m_hidden) {
            if (m_brush.size > 0 && m_begun) { ready(); m_live->dirty |= pixels(m_sweep->run(*m_work, true)); m_work->store(share(), oil::blendCells); }
        } else if (m_work) wet::remember(m_device, m_image, m_node->uuid(), m_shown, m_frame);       // as it is on the screen
    }
    void paintLine(const KisPaintInformation &a, const KisPaintInformation &b, KisDistanceInformation *) override { if (!m_begun) push(a); push(b); }
    std::pair<int, bool> doAsynchronousUpdate(QVector<KisRunnableStrokeJobData *> &) override
    {
        if (m_hidden || !m_live || !m_new) return {40, false};
        QElapsedTimer t; t.start(); follow(); return {qBound(15, int(t.elapsed()) * 2, 400), false};              // milliseconds until the next update
    }
protected:
    KisSpacingInformation paintAt(const KisPaintInformation &i) override { push(i); return KisSpacingInformation(1.0); }
    KisSpacingInformation updateSpacingImpl(const KisPaintInformation &) const override { return KisSpacingInformation(1.0); }
private:
    static QRect pixels(const QRect &cells) { return cells.isEmpty() ? QRect() : QRect(QPoint(cells.left() / oil::FINE, cells.top() / oil::FINE), QPoint(cells.right() / oil::FINE, cells.bottom() / oil::FINE)); }
    void push(const KisPaintInformation &i)
    {
        if (!m_live) return;
        if (!m_begun) { if (i.randomSource()) m_brush.seed = uint32_t(i.randomSource()->generate()); m_sweep.reset(new oil::Sweep(m_brush)); }
        m_begun = m_new = true; m_sweep->add({float(i.pos().x()) * oil::FINE, float(i.pos().y()) * oil::FINE, float(i.pressure())});
    }
    void ready() { if (!m_work) m_work.reset(new wet::Work(m_live->paint)); }
    // How much of a cell may change: the selection, read once.
    wet::Work::Share share()
    {
        if (!m_mask) return {};
        const QSize s = m_live->paint.pixels();
        if (m_chosen.isEmpty()) { m_chosen.resize(s.width() * s.height()); m_mask->readBytes(reinterpret_cast<quint8 *>(m_chosen.data()), 0, 0, s.width(), s.height()); }
        return [this, s](int x, int y) { x /= oil::FINE; y /= oil::FINE; return x < s.width() && y < s.height() ? quint8(m_chosen[y * s.width() + x]) / 255.f : 0.f; };
    }
    void follow()
    {
        m_new = false; ready();
        const QRect sure = m_sweep->run(*m_work, false), end = m_sweep->rest();
        auto kept = m_work->keep(end); oil::Sweep rest = *m_sweep; const QRect trial = rest.run(*m_work, true, true);
        m_work->storeTo(m_shown, sure | trial | m_trial, share(), oil::blendCells); m_work->putBack(std::move(kept));
        wet::Live view; view.paint = m_shown; view.dirty = pixels(sure | trial | m_trial); m_trial = trial;
        const wet::Picture p = wet::picture(view); if (p.area.isEmpty()) return;
        wet::show(p, m_device); painter()->addDirtyRect(p.area);
    }
    KisPaintDeviceSP m_device, m_mask; KisImageSP m_image; KisNodeSP m_node; QByteArray m_chosen;
    oil::Brush m_brush; std::unique_ptr<oil::Sweep> m_sweep; std::unique_ptr<wet::Work> m_work;
    wet::LiveSP m_live; wet::Paint m_shown; QRect m_trial; int m_frame = 0; bool m_hidden = false, m_begun = false, m_new = false;
};

// The page in Krita's brush editor.
class OilWidget : public KisPaintOpConfigWidget
{
public:
    explicit OilWidget(QWidget *parent) : KisPaintOpConfigWidget(parent), m_size(lager::make_state(60.0, lager::automatic_tag{})), m_limits(lager::make_state(limits(), lager::automatic_tag{}))
    {
        auto *form = new QFormLayout(this);
        for (const Setting &s : SETTINGS) {
            auto *box = new QDoubleSpinBox(this); box->setRange(s.low, s.high); box->setDecimals(s.high > 50 ? 0 : 2); box->setSingleStep(s.high > 50 ? 1 : .1); box->setValue(s.normal);
            connect(box, QOverload<double>::of(&QDoubleSpinBox::valueChanged), this, [this] { if (!m_quiet) Q_EMIT sigConfigurationItemChanged(); });
            form->addRow(s.says, box); m_boxes << box;
        }
    }
    static KisPaintopLodLimitations limits() { KisPaintopLodLimitations l; l.blockers << KoID("oil", "Oil paint"); return l; }
    void setConfiguration(const KisPropertiesConfigurationSP c) override { m_quiet = true; m_kept = c; int i = 0; for (const Setting &s : SETTINGS) m_boxes[i++]->setValue(value(c.data(), s.key)); m_quiet = false; }
    void writeConfiguration(KisPropertiesConfigurationSP c) const override
    {
        if (m_kept) for (const auto &k : m_kept->getPropertiesKeys()) c->setProperty(k, m_kept->getProperty(k));
        int i = 0; for (const Setting &s : SETTINGS) c->setProperty(s.key, m_boxes[i++]->value());
        c->setProperty("paintop", oil::ENGINE.id);
    }
    KisPropertiesConfigurationSP configuration() const override { KisPropertiesConfigurationSP c = new OilSettings(KisGlobalResourcesInterface::instance()); writeConfiguration(c); return c; }
    KisPaintopLodLimitations lodLimitations() const override { return limits(); }
    lager::reader<KisPaintopLodLimitations> lodLimitationsReader() const override { return m_limits; }
    lager::reader<qreal> effectiveBrushSize() const override { return m_size; }
private:
    KisPropertiesConfigurationSP m_kept; QVector<QDoubleSpinBox *> m_boxes; bool m_quiet = false;
    lager::state<qreal, lager::automatic_tag> m_size; lager::state<KisPaintopLodLimitations, lager::automatic_tag> m_limits;
};

class OilFactory : public KisPaintOpFactory
{
public:
    KisPaintOp *createOp(const KisPaintOpSettingsSP s, KisPainter *p, KisNodeSP n, KisImageSP i) override { return new OilOp(s, p, n, i); }
    QString id() const override { return oil::ENGINE.id; }
    QString name() const override { return "Oil"; }
    QString category() const override { return categoryStable(); }
    bool lodSizeThresholdSupported() const override { return false; }
    QList<KoResourceLoadResult> prepareLinkedResources(const KisPaintOpSettingsSP, KisResourcesInterfaceSP) override { return {}; }
    QList<KoResourceLoadResult> prepareEmbeddedResources(const KisPaintOpSettingsSP, KisResourcesInterfaceSP) override { return {}; }
    KisPaintOpSettingsSP createSettings(KisResourcesInterfaceSP r) override { return new OilSettings(r); }
    KisPaintOpConfigWidget *createConfigWidget(QWidget *parent, KisResourcesInterfaceSP, KoCanvasResourcesInterfaceSP) override { return new OilWidget(parent); }
};

// The picture of the brush in Krita's list, painted with it.
QImage icon()
{
    wet::Paint paint(&oil::ENGINE, QSize(200, 200));
    const char *colors[] = {"#c9a03a", "#24508c", "#b8452a"}; int n = 0;
    for (const char *name : colors) {
        oil::Brush b; b.size = 62 * oil::FINE; b.seed = uint32_t(7 + n); const QColor c(name); b.color = oil::pigment(c.redF(), c.greenF(), c.blueF());
        oil::Sweep s(b); for (int i = 0; i <= 20; ++i) s.add({(18 + i * 8.2f) * oil::FINE, (42 + n * 56 + 10 * std::sin(i * .35f + n)) * oil::FINE, i < 13 ? .8f : .8f - (i - 13) * .09f});
        wet::Work w(paint); s.run(w, true); w.store(); ++n;
    }
    QImage out(200, 200, QImage::Format_ARGB32); out.fill(QColor("#f3efe4")); QPainter p(&out); p.drawImage(0, 0, oil::ENGINE.look(paint, QRect(0, 0, 200, 200))); return out;
}
} // namespace

// When Krita makes its list of resources again, for example after an update, it does that before this library is loaded.
// It does not know the engine yet and leaves out every brush that uses it. The files are still there, so they are added here.
void addLostBrushes()
{
    KisResourceModel model(ResourceType::PaintOpPresets);
    KisResourceModel all(ResourceType::PaintOpPresets); all.setResourceFilter(KisResourceModel::ShowAllResources);
    QSet<QString> known;
    for (int i = 0; i < all.rowCount(); ++i) known << all.data(all.index(i, 0), Qt::UserRole + KisAbstractResourceModel::Filename).toString();
    const QDir folder(KoResourcePaths::getAppDataLocation() + "/" + ResourceType::PaintOpPresets);
    for (const QString &name : folder.entryList({"*.kpp"}, QDir::Files)) {
        if (known.contains(name)) continue;
        QFile file(folder.filePath(name)); if (!file.open(QIODevice::ReadOnly)) continue;
        QByteArray data = file.readAll(); file.close();
        QBuffer in(&data); in.open(QIODevice::ReadOnly);
        KisPaintOpPreset preset(name);
        if (!preset.loadFromDevice(&in, KisGlobalResourcesInterface::instance()) || !wet::engineNamed(preset.paintOp().id())) continue;
        // Krita does not import over a file that is not in its list, so the file steps aside for a moment.
        const QString aside = file.fileName() + ".aside";
        if (!QFile::rename(file.fileName(), aside)) continue;
        in.seek(0);
        if (model.importResource(name, &in, false)) QFile::remove(aside);
        else if (!QFile::exists(file.fileName())) QFile::rename(aside, file.fileName());
    }
}

void addOilEngine()
{
    wet::add(&oil::ENGINE);
    auto *engines = KisPaintOpRegistry::instance();
    if (!engines->contains(oil::ENGINE.id)) engines->add(oil::ENGINE.id, new OilFactory());
}

void addOilBrush()
{
    auto *engines = KisPaintOpRegistry::instance();
    KisResourceModel model(ResourceType::PaintOpPresets);
    if (!model.resourcesForName(BRUSH).isEmpty()) return;
    KisPaintOpPresetSP p(new KisPaintOpPreset("oil.kpp"));
    auto settings = engines->createSettings(KoID(oil::ENGINE.id), KisGlobalResourcesInterface::instance()); settings->setProperty("paintop", oil::ENGINE.id);
    p->setSettings(settings); p->setPaintOp(KoID(oil::ENGINE.id, "Oil"));
    for (const Setting &s : SETTINGS) p->settings()->setProperty(s.key, s.normal);
    p->settings()->setProperty("paintop", oil::ENGINE.id); p->setName(BRUSH); p->setImage(icon()); p->setValid(true);
    QBuffer file; file.open(QIODevice::WriteOnly); need(p->saveToDevice(&file), "the oil brush could not be saved");
    QByteArray data = file.data(); QBuffer in(&data); in.open(QIODevice::ReadOnly);
    need(model.importResource("o)_Oil.kpp", &in, true), "Krita refused the oil brush");
}
