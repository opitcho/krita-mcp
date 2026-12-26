// SPDX-License-Identifier: GPL-3.0-or-later
// core_paint starts painting on a hidden copy of a layer. core_place puts the result in the drawing.
#include "core.h"
#include "water_job.h"
#include "wet_store.h"

#include <QElapsedTimer>
#include <QImage>
#include <QMap>
#include <QPainter>
#include <QPainterPath>
#include <QtMath>
#include <QRandomGenerator>
#include <QSharedPointer>
#include <cstring>
#include <future>
#include <random>
#include <type_traits>

#include <KisAsynchronousStrokeUpdateHelper.h>
#include <KisFreehandStrokeInfo.h>
#include <KisGlobalResourcesInterface.h>
#include <KisRequiredResourcesOperators.h>
#include <KisResourceModel.h>
#include <KisResourceTypes.h>
#include <KoCanvasResourceProvider.h>
#include <KoCanvasResourcesIds.h>
#include <KoColor.h>
#include <KoCompositeOpRegistry.h>
#include <freehand_stroke.h>
#include <kis_algebra_2d.h>
#include <kis_distance_information.h>
#include <kis_gaussian_kernel.h>
#include <kis_paint_information.h>
#include <kis_paint_layer.h>
#include <kis_painter.h>
#include <kis_paintop_preset.h>
#include <kis_paintop_settings.h>
#include <kis_resources_snapshot.h>
#include <kis_surrogate_undo_adapter.h>
#include <kis_tile_data.h>
#include <kis_datamanager.h>
#include <kis_pixel_selection.h>
#include <kis_selection.h>
#include <kis_transaction.h>
#include <kis_undo_adapter.h>
#include <kundo2command.h>
#include <commands/kis_image_commands.h>

namespace {

// A stroke that is ready to be painted.
struct Prepared {
    KisStrokeStrategy *strategy = nullptr;
    QVector<KisPaintInformation> pens;
    ~Prepared() { delete strategy; }        // only if it was never started; Krita deletes the others
};

struct Job {
    QString doc, layer;
    int frame = 0;
    int seen = 0;              // state of the real layer when the copy was made
    QString mark;              // the same for core_seen, from before the copy was made
    QJsonObject json;          // kept, to paint again if the real layer changes
    KisImageSP hidden;
    KisPaintLayerSP copy;
    KisSelectionSP inside;     // null: paint everywhere
    QMap<QString, KisSelectionSP> masks;    // masks of single items, by path
    QRect only;                // empty: the whole layer. Otherwise only this area changes
    QVector<QSharedPointer<Prepared>> prepared;     // one for each item, null for fills and pictures
    QMap<QString, KisPaintOpPresetSP> brushes;      // by name: a copy of the brush that has its tip and pattern with it
    int next = 0;              // the first item that was not handed to Krita yet
    std::shared_ptr<WaterRun> water; int waterItems = 0;                    // watercolour that is being painted on its own thread
    wet::Paint paint; bool wet = false;                                     // the wet state behind the pixels of the copy, if the last item was watercolour
    QMap<QString, std::shared_ptr<std::vector<uint8_t>>> waterMasks;
    // For engines whose paint is more than pixels (wet_store.h). Strokes change the paint; the pixels are made
    // once, before something else paints and at the end.
    const wet::Engine *engine = nullptr;
    wet::LiveSP live;
    bool behind = false, foreign = false;      // the pixels are older than the paint; or something else painted
    std::shared_ptr<std::future<wet::Picture>> looking;
};

QMap<int, Job> jobs;
QMap<int, KisPaintDeviceSP> snapshots;     // pixels from before each placed job, for undo
int lastJob = 0, lastSnapshot = 0;

// A hidden image may only be deleted when Krita has stopped painting on it.
QList<Job> stopped;
void sweep()
{
    for (int i = stopped.size() - 1; i >= 0; --i)
        if (stopped[i].hidden->isIdle() && !stopped[i].looking) { wet::detach(stopped[i].copy->paintDevice().data()); stopped.removeAt(i); }
        else if (stopped[i].looking && stopped[i].looking->wait_for(std::chrono::seconds(0)) == std::future_status::ready) stopped[i].looking.reset();
}
void stop(int id) { if (jobs.contains(id)) stopped << jobs.take(id); }

// Krita takes random numbers, such as the place of the paper grain, from Qt's shared generator. Qt
// refuses to seed that generator, so its state is written directly.
void setSharedRandom(quint32 seed)
{
    static_assert(std::is_trivially_copyable<std::mt19937>::value, "the state must be plain data");
    QRandomGenerator *shared = QRandomGenerator::global();
    const QRandomGenerator fresh(seed);
    memcpy(static_cast<void *>(shared), &fresh, sizeof(QRandomGenerator));
}

// Krita reads the shared generator twice for a stroke: when the stroke is created, and when it begins
// on another thread, where tips with random speckles are made. Both start from the seed. Afterwards
// the generator gets a fresh state, so the user's own strokes stay random.
class SeededStroke : public FreehandStrokeStrategy
{
public:
    SeededStroke(quint32 seed, KisResourcesSnapshotSP resources, const KisDistanceInformation &start)
        : FreehandStrokeStrategy((setSharedRandom(seed), resources), new KisFreehandStrokeInfo(start), kundo2_noi18n("Agent"))
        , m_seed(seed) { forget(); }
protected:
    void initStrokeCallback() override { setSharedRandom(m_seed); FreehandStrokeStrategy::initStrokeCallback(); }
    void finishStrokeCallback() override { FreehandStrokeStrategy::finishStrokeCallback(); forget(); }
private:
    static void forget() { setSharedRandom(QRandomGenerator::system()->generate()); }
    quint32 m_seed;
};

// The brush as Krita holds it. Only to read from: a stroke paints with a copy, from presetNamed.
KisPaintOpPresetSP presetShared(const QString &name)
{
    static QMap<QString, KisPaintOpPresetSP> cache;
    if (!cache.contains(name)) {
        KisResourceModel model(ResourceType::PaintOpPresets);
        for (const QString &n : {name, QString(name).replace(' ', '_'), QString(name).replace('_', ' ')}) {
            const auto found = model.resourcesForName(n);
            if (!found.isEmpty()) { cache[name] = found.first().dynamicCast<KisPaintOpPreset>(); break; }
        }
    }
    need(cache.value(name), "there is no brush with this name");
    return cache.value(name);
}

KisPaintOpPresetSP presetNamed(const QString &name)
{
    return presetShared(name)->clone().dynamicCast<KisPaintOpPreset>();
}

// The engine of a brush, if it keeps more than pixels.
const wet::Engine *engineOf(const QJsonObject &item)
{
    if (item["kind"].toString() != "stroke") return nullptr;
    const QString id = presetShared(item["preset"].toString())->paintOp().id();
    return id == WATER ? nullptr : wet::engineNamed(id);             // watercolour runs on its own thread, see feedWater
}

// Dark means paint.
KisSelectionSP readMask(const QString &path, KisImageSP image)
{
    QImage mask = QImage(path).convertToFormat(QImage::Format_Grayscale8);
    need(!mask.isNull(), "the mask cannot be read");
    need(mask.size() == image->size(), "the mask must have the size of the document");
    mask.invertPixels();
    KisSelectionSP selection = new KisSelection();
    for (int y = 0; y < mask.height(); ++y)
        selection->pixelSelection()->writeBytes(mask.constScanLine(y), 0, y, mask.width(), 1);
    selection->updateProjection();
    return selection;
}

// An item can have a mask of its own, because the strokes of a layer were painted in different calls.
KisSelectionSP maskFor(Job &job, const QJsonObject &item)
{
    const QString path = item["inside"].toString();
    if (path.isEmpty()) return job.inside;
    if (!job.masks.contains(path)) job.masks[path] = readMask(path, job.hidden);
    return job.masks[path];
}

// Making a stroke takes numbers from the shared random generator, and so does painting one. So all strokes
// of a job are made before the first one is painted. Otherwise the two would mix, in a new way each time.
QSharedPointer<Prepared> prepareStroke(Job &job, const QJsonObject &s)
{
    // A brush looks up its tip and its pattern in Krita's database, which takes longer than everything else here.
    // So one copy for each name looks them up, and the strokes of the job are copies of that copy.
    KisPaintOpPresetSP &withTip = job.brushes[s["preset"].toString()];
    if (!withTip) {
        withTip = presetNamed(s["preset"].toString());
        KisRequiredResourcesOperators::createLocalResourcesSnapshot(withTip.data(), KisGlobalResourcesInterface::instance());
    }
    KisPaintOpPresetSP preset = withTip->clone().dynamicCast<KisPaintOpPreset>();
    preset->settings()->setPaintOpSize(s["size"].toDouble());
    // Like Krita's slider, this goes into the brush as well: some brushes only look there.
    const bool oil = preset->paintOp().id() == "oilpaint";
    if (oil) {                                           // a stroke can change the brush for itself, and its opacity is a thinner film
        const QJsonObject own = s["oil"].toObject(); auto settings = preset->settings();
        for (auto i = own.begin(); i != own.end(); ++i) {
            QStringList colors; for (const auto &c : i.value().toArray()) colors << c.toString();
            settings->setProperty("Oil/" + i.key(), i.value().isArray() ? QVariant(colors.join(',')) : i.value().toVariant());
        }
        settings->setProperty("Oil/opacity", settings->getDouble("Oil/opacity", 1) * s["opacity"].toDouble(1));
    }
    const double opacity = oil ? 1 : s["opacity"].toDouble(1) * preset->settings()->paintOpOpacity();
    preset->settings()->setPaintOpOpacity(opacity);

    const KoColorSpace *cs = job.hidden->colorSpace();
    KoCanvasResourceProvider provider;                   // ours, not the one of the user's window
    provider.setForegroundColor(KoColor(QColor(s["color"].toString()), cs));
    provider.setBackgroundColor(KoColor(Qt::white, cs));
    provider.setResource(KoCanvasResource::Opacity, opacity);
    provider.setResource(KoCanvasResource::CurrentEffectiveCompositeOp,
                         s["erase"].toBool() ? COMPOSITE_ERASE : preset->settings()->paintOpCompositeOp());
    provider.setResource(KoCanvasResource::EraserMode, s["erase"].toBool());
    provider.setResource(KoCanvasResource::EffectiveZoom, 1.0);

    KisResourcesSnapshotSP resources = new KisResourcesSnapshot(job.hidden, job.copy, &provider, nullptr, {job.copy}, preset);

    if (KisSelectionSP mask = maskFor(job, s)) resources->setSelectionOverride(mask);

    QVector<KisPaintInformation> pens;
    for (const auto &v : s["pens"].toArray()) {
        const QJsonArray p = v.toArray();
        pens << KisPaintInformation(QPointF(p[0].toDouble(), p[1].toDouble()), p[2].toDouble(),
                                    p[3].toDouble(), p[4].toDouble(), 0, 0, 1, p[5].toDouble(), 0);
    }
    need(!pens.isEmpty(), "a stroke needs at least one point");

    // Without a start, Krita counts the way from the corner of the picture to the first point as part of the stroke.
    double direction = 0;
    for (const auto &p : pens)
        if (p.pos() != pens[0].pos()) { direction = KisAlgebra2D::directionBetweenPoints(pens[0].pos(), p.pos(), 0); break; }
    const KisDistanceInformation startsHere(pens[0].pos(), direction);
    QSharedPointer<Prepared> stroke(new Prepared);
    stroke->pens = pens;
    stroke->strategy = new SeededStroke(quint32(s["seed"].toDouble()), resources, startsHere);
    return stroke;
}

void paintStroke(Job &job, Prepared &stroke)
{
    const QVector<KisPaintInformation> &pens = stroke.pens;
    KisStrokeId id = job.hidden->startStroke(stroke.strategy);
    stroke.strategy = nullptr;                           // it belongs to Krita now
    if (pens.size() == 1) job.hidden->addJob(id, new FreehandStrokeStrategy::Data(0, pens[0]));
    for (int i = 1; i < pens.size(); ++i)
        job.hidden->addJob(id, new FreehandStrokeStrategy::Data(0, pens[i - 1], pens[i]));
    // Krita renders brush marks in the background. This asks for the last ones before the stroke ends.
    job.hidden->addJob(id, new KisAsynchronousStrokeUpdateHelper::UpdateData(true));
    job.hidden->endStroke(id);
}

// Puts a finished picture of one item on the copy, through the mask.
void stamp(Job &job, KisPaintDeviceSP from, const QJsonObject &o)
{
    const QRect area = from->exactBounds() & job.hidden->bounds();
    if (area.isEmpty()) return;
    KisPainter painter(job.copy->paintDevice());
    if (KisSelectionSP mask = maskFor(job, o)) painter.setSelection(mask);
    painter.setOpacityF(o["opacity"].toDouble(1));
    painter.setCompositeOpId(o["blend"].toString("normal"));
    painter.bitBlt(area.topLeft(), from, area);
}

void paintFill(Job &job, const QJsonObject &o)
{
    QPainterPath path;
    path.setFillRule(Qt::WindingFill);
    for (const auto &contour : o["contours"].toArray()) {
        QPolygonF polygon;
        for (const auto &p : contour.toArray()) polygon << QPointF(p.toArray()[0].toDouble(), p.toArray()[1].toDouble());
        path.addPolygon(polygon);
        path.closeSubpath();
    }
    KisPaintDeviceSP shape = new KisPaintDevice(job.copy->paintDevice()->colorSpace());
    KisPainter painter(shape);
    painter.setFillStyle(KisPainter::FillStyleForegroundColor);
    painter.setPaintColor(KoColor(QColor(o["color"].toString()), shape->colorSpace()));
    painter.setAntiAliasPolygonFill(true);
    painter.fillPainterPath(path);
    painter.end();
    const double soften = o["soften"].toDouble();
    if (soften > 0) {
        const int m = qCeil(soften * 2) + 2;
        KisGaussianKernel::applyGaussian(shape, shape->exactBounds().adjusted(-m, -m, m, m), soften, soften, QBitArray(), nullptr);
    }
    stamp(job, shape, o);
}

void paintImage(Job &job, const QJsonObject &o)
{
    QImage png(o["png"].toString());
    need(!png.isNull(), "the picture cannot be read");
    const QJsonArray m = o["matrix"].toArray();
    need(m.size() == 6, "a matrix has six numbers");
    QTransform t(m[0].toDouble(), m[1].toDouble(), m[2].toDouble(), m[3].toDouble(), m[4].toDouble(), m[5].toDouble());
    // Qt skips pixels when it shrinks a lot, so the picture is first made smaller by averaging.
    const double sx = std::hypot(t.m11(), t.m12()), sy = std::hypot(t.m21(), t.m22());
    need(sx > 0 && sy > 0, "the picture would have no size");
    if (sx < 1 || sy < 1) {
        const QSize small(qMax(1, qRound(png.width() * qMin(1.0, sx))), qMax(1, qRound(png.height() * qMin(1.0, sy))));
        t = QTransform::fromScale(double(png.width()) / small.width(), double(png.height()) / small.height()) * t;
        png = png.scaled(small, Qt::IgnoreAspectRatio, Qt::SmoothTransformation);
    }
    const QRect area = t.mapRect(QRectF(png.rect())).toAlignedRect() & job.hidden->bounds();
    if (area.isEmpty()) return;
    QImage placed(area.size(), QImage::Format_ARGB32_Premultiplied);
    placed.fill(Qt::transparent);
    QPainter q(&placed);
    q.setRenderHints(QPainter::SmoothPixmapTransform | QPainter::Antialiasing);
    q.translate(-area.topLeft());
    q.setTransform(t, true);
    q.drawImage(0, 0, png);
    q.end();
    KisPaintDeviceSP device = new KisPaintDevice(job.copy->paintDevice()->colorSpace());
    device->convertFromQImage(placed.convertToFormat(QImage::Format_ARGB32), nullptr, area.x(), area.y());
    stamp(job, device, o);
}

// ---- watercolour: strokes and fills with a brush of that engine, and time passing between them

bool isWater(const QJsonObject &o)
{
    static QMap<QString, bool> known; const QString kind = o["kind"].toString(), name = o["preset"].toString();
    if (kind == "wait" || kind == "dry" || kind == "tilt") return true;
    if ((kind != "stroke" && kind != "fill") || name.isEmpty()) return false;
    if (!known.contains(name)) known[name] = presetShared(name)->paintOp().id() == WATER;
    return known[name];
}

WaterItem waterItem(Job &job, const QJsonObject &o)
{
    WaterItem i; const QString kind = o["kind"].toString();
    if (kind == "wait") { i.what = WaterItem::Wait; i.steps = qBound(0, o["steps"].toInt(), 5000); }
    else if (kind == "dry") i.what = WaterItem::Dry;
    else if (kind == "tilt") { i.what = WaterItem::Tilt; i.x = float(o["x"].toDouble() * .008); i.y = float(o["y"].toDouble() * .008); }       // degrees
    else { i.stroke = waterStroke(presetNamed(o["preset"].toString())->settings().data(), o); need(!i.stroke.lines.empty() && !i.stroke.lines[0].empty(), "a stroke needs at least one point"); }
    QString path = o["inside"].toString(); if (path.isEmpty()) path = job.json["inside"].toString();
    if (path.isEmpty()) return i;
    auto &mask = job.waterMasks[path];
    if (!mask) {
        QImage m = QImage(path).convertToFormat(QImage::Format_Grayscale8); need(!m.isNull() && m.size() == job.hidden->size(), "the mask cannot be read, or has another size"); m.invertPixels();
        mask = std::make_shared<std::vector<uint8_t>>(size_t(m.width()) * m.height()); for (int y = 0; y < m.height(); ++y) memcpy(mask->data() + size_t(y) * m.width(), m.constScanLine(y), size_t(m.width()));
    }
    i.mask = mask; return i;
}

// Returns true when all watercolour items from `next` on are painted. They are painted together, on another thread.
bool feedWater(Job &job, const QJsonArray &items)
{
    if (!job.water) {
        if (!job.hidden->isIdle()) return false;
        std::vector<WaterItem> list; for (int i = job.next; i < items.size() && isWater(items[i].toObject()); ++i) list.push_back(waterItem(job, items[i].toObject()));
        KisPaintDeviceSP device = job.copy->paintDevice(); job.waterItems = int(list.size());
        if (!job.wet) job.paint = job.next == 0 && !job.json["clear"].toBool() ? wet::of(device, imageOf(job.doc), QUuid(job.layer), waterEngine(), job.frame)
                                : device->exactBounds().isEmpty() ? wet::Paint(waterEngine(), job.hidden->size()) : wet::of(device, job.hidden, QUuid(), waterEngine(), -1);       // -1: only from the pixels, dry
        job.water = std::make_shared<WaterRun>(job.paint, std::move(list)); return false;
    }
    if (!job.water->done()) return false;
    const WaterResult r = job.water->take(); job.water.reset(); job.paint = r.paint; job.wet = true; job.next += job.waterItems;
    if (!r.area.isEmpty()) job.copy->paintDevice()->convertFromQImage(r.picture, nullptr, r.area.x(), r.area.y());
    return true;
}

// Makes the pixels of the paint, on other threads. True when they are up to date.
bool look(Job &job)
{
    if (!job.behind && !job.looking) return true;
    if (!job.hidden->isIdle()) return false;
    if (!job.looking) {
        wet::LiveSP live = job.live;
        job.looking = std::make_shared<std::future<wet::Picture>>(std::async(std::launch::async, [live] { return wet::picture(*live); }));
        job.behind = false;
    }
    if (job.looking->wait_for(std::chrono::seconds(0)) != std::future_status::ready) return false;
    wet::show(job.looking->get(), job.copy->paintDevice()); job.looking.reset();
    job.live->shown = new KisPaintDevice(*job.copy->paintDevice());
    return true;
}

// Hands items to Krita for a few milliseconds, so that the window never freezes.
// Fills and pictures wait until the strokes before them are finished. Returns true when all is painted.
bool feed(Job &job)
{
    const QJsonArray items = job.json["items"].toArray();
    QElapsedTimer clock;
    clock.start();
    while (job.prepared.size() < items.size()) {
        if (clock.elapsed() >= 12) return false;
        const QJsonObject o = items[job.prepared.size()].toObject();
        job.prepared << (o["kind"].toString() == "stroke" && !isWater(o) ? prepareStroke(job, o) : QSharedPointer<Prepared>());
    }
    // A brush that picks up the colours of other layers needs their picture to be ready before its first stroke.
    // Without this, the pixels depend on whether the making of the strokes took longer than the making of that picture.
    if (job.next == 0 && job.hidden->root()->childCount() > 1 && !job.hidden->isIdle()) return false;
    while (job.next < items.size() && clock.elapsed() < 12) {
        const QJsonObject o = items[job.next].toObject();
        const QString kind = o["kind"].toString();
        if (isWater(o)) { if (!feedWater(job, items)) return false; continue; }
        job.wet = false;
        if (job.engine) {
            const wet::Engine *mine = engineOf(o);
            if (mine) {
                if (job.foreign) { if (!job.hidden->isIdle()) return false; wet::follow(*job.live, job.copy->paintDevice()); job.foreign = false; }
                job.behind = true;
            } else { if (!look(job)) return false; job.foreign = true; }
        }
        if (kind == "stroke") {
            paintStroke(job, *job.prepared[job.next]);
        } else {
            if (!job.hidden->isIdle()) return false;
            if (kind == "fill") paintFill(job, o);
            else if (kind == "image") paintImage(job, o);
            else need(false, "unknown kind of item");
        }
        ++job.next;
    }
    return job.next == items.size() && job.hidden->isIdle() && look(job);
}

// Some smudge brushes also pick up the colours of other layers.
bool readsOtherLayers(const Job &job)
{
    for (const auto &item : job.json["items"].toArray()) {
        const QJsonObject o = item.toObject();
        if (o["kind"].toString() == "stroke" && presetShared(o["preset"].toString())->settings()->getBool("MergedPaint")) return true;
    }
    return false;
}

// Everything visible under a layer, as one picture. Layers above it are left out, so a brush
// cannot smear lines that lie on top of the paint.
KisPaintDeviceSP everythingBelow(KisImageSP image, KisNodeSP node)
{
    QList<KisNodeSP> path;
    for (KisNodeSP n = node; n && n->parent(); n = n->parent()) path.prepend(n);
    KisPaintDeviceSP below = new KisPaintDevice(image->colorSpace());
    KisPainter painter(below);
    for (KisNodeSP step : path)
        for (KisNodeSP n = step->parent()->firstChild(); n && n != step; n = n->nextSibling()) {
            KisPaintDeviceSP pixels = n->projection();
            if (!n->visible() || !pixels || !n->inherits("KisLayer")) continue;
            painter.setOpacityU8(n->opacity());
            painter.setCompositeOpId(n->compositeOpId());
            painter.bitBlt(image->bounds().topLeft(), pixels, image->bounds());
        }
    return below;
}

// A text that is another one after every change of the pixels. Krita counts every time that something asks to write.
QString markOf(KisPaintDeviceSP device)
{
    return QString("%1 %2").arg(quintptr(device.data())).arg(device->sequenceNumber());
}

void start(Job &job)
{
    KisImageSP image = imageOf(job.doc);
    KisPaintDeviceSP real = nodeOf(image, job.layer)->paintDevice();
    job.mark = markOf(real);                 // first, because looking at a frame changes it
    const QJsonArray only = job.json["area"].toArray();
    if (only.size() == 4) job.only = QRect(only[0].toInt(), only[1].toInt(), only[2].toInt(), only[3].toInt());
    KisPaintDeviceSP device;
    const bool clear = job.json["clear"].toBool();
    if (clear && job.only.isEmpty()) {
        device = new KisPaintDevice(real->colorSpace());
    } else {
        AtFrame at(real, image, job.frame);
        device = new KisPaintDevice(*real);              // shares unchanged pixels, so this is cheap
        if (clear) device->clear(job.only);
    }
    job.next = 0;
    job.prepared.clear();
    job.brushes.clear();
    job.water.reset(); job.wet = false; job.paint = wet::Paint();
    if (job.copy) wet::detach(job.copy->paintDevice().data());
    job.hidden = new KisImage(nullptr, image->width(), image->height(), image->colorSpace(), "krita-mcp hidden");
    // Krita renders brush marks on several threads, and animated tips take random numbers while they
    // are rendered. With one thread the order is fixed, so the same strokes always give the same pixels.
    job.hidden->setWorkingThreadsLimit(1);
    job.copy = new KisPaintLayer(job.hidden, "copy", OPACITY_OPAQUE_U8, device);
    if (readsOtherLayers(job))
        job.hidden->addNode(new KisPaintLayer(job.hidden, "below", OPACITY_OPAQUE_U8, everythingBelow(image, nodeOf(image, job.layer))));
    job.hidden->addNode(job.copy);
    // Krita mixes the layers of the hidden image again after every dab, and nobody looks at that picture: the copy is
    // its only layer, and the pixel engine reads nothing but the layer. Other engines can look at the whole picture.
    bool onlyPixelEngine = job.hidden->root()->childCount() == 1;
    for (const auto &item : job.json["items"].toArray()) {
        const QJsonObject o = item.toObject();
        if (isWater(o) || (o["kind"].toString() == "stroke" && presetShared(o["preset"].toString())->paintOp().id() != "paintbrush")) onlyPixelEngine = false;
    }
    if (onlyPixelEngine) job.hidden->disableDirtyRequests();
    job.engine = nullptr; job.live.reset(); job.looking.reset(); job.behind = job.foreign = false;
    for (const auto &item : job.json["items"].toArray()) {
        const wet::Engine *one = engineOf(item.toObject()); if (!one) continue;
        need(!job.engine || one == job.engine, "one call cannot paint with oil and with watercolour. Use two sections");
        job.engine = one;
    }
    if (job.engine) for (const auto &item : job.json["items"].toArray()) need(!isWater(item.toObject()), "one section cannot have both oil and watercolour. Use two sections");
    if (job.engine) {
        need(job.only.isEmpty(), "this paint cannot be repainted in parts");
        job.live = std::make_shared<wet::Live>();
        if (clear) { job.live->paint = wet::Paint(job.engine, image->size()); job.live->paint.note = wet::lookOf(image); }
        else { AtFrame at(real, image, job.frame); job.live->paint = wet::of(real, image, QUuid(job.layer), job.engine, job.frame); }
        job.live->shown = new KisPaintDevice(*job.copy->paintDevice());
        wet::attach(job.copy->paintDevice().data(), job.live);
    }
    job.seen = real->sequenceNumber();       // last, because looking at a frame changes it
    if (job.hidden->root()->childCount() > 1) job.hidden->refreshGraphAsync();
    const QString inside = job.json["inside"].toString();
    job.inside = inside.isEmpty() ? nullptr : readMask(inside, job.hidden);
}

// Replaces an area of one frame. The change becomes a part of the step for undo.
void put(KisPaintDeviceSP from, KisPaintDeviceSP real, const QRect &area, KUndo2Command *step)
{
    KisTransaction t(kundo2_noi18n("Agent"), real, step);
    KisPainter::copyAreaOptimized(area.topLeft(), from, real, area);
    t.endAndTake();      // the record of the change now belongs to the step
}

// The parts of an area in which two layers can have other pixels. A copy of a layer shares the memory of every
// tile of 64 x 64 pixels until something writes to the tile, so only tiles with other memory count. Krita then
// mixes the layers again only there. For the whole area of a layer that takes seconds, in a large drawing
// with many layers. Call it inside AtFrame.
QVector<QRect> changedParts(KisPaintDeviceSP made, KisPaintDeviceSP real, const QRect &area)
{
    if (area.isEmpty() || made->x() != real->x() || made->y() != real->y() || made->pixelSize() != real->pixelSize()) return {area};
    const int W = KisTileData::WIDTH, H = KisTileData::HEIGHT;
    KisDataManagerSP one = made->dataManager(), other = real->dataManager();
    const bool sameEmpty = made->defaultPixel() == real->defaultPixel();
    auto same = [&](int col, int row) {
        bool isOne = false, isOther = false;
        KisTileSP a = one->getReadOnlyTileLazy(col, row, isOne), b = other->getReadOnlyTileLazy(col, row, isOther);
        return (!isOne && !isOther) ? sameEmpty : a->tileData() == b->tileData();
    };
    auto down = [](int v, int by) { return v >= 0 ? v / by : -((-v + by - 1) / by); };
    const QRect inside = area.translated(-real->x(), -real->y());
    const int col0 = down(inside.left(), W), col1 = down(inside.right(), W), row0 = down(inside.top(), H), row1 = down(inside.bottom(), H);
    QVector<QRect> parts;
    QMap<QPair<int, int>, int> above;       // the runs of the row above: (first column, last column) -> where in parts
    for (int row = row0; row <= row1; ++row) {
        QMap<QPair<int, int>, int> here;
        for (int col = col0; col <= col1; ++col) {
            if (same(col, row)) continue;
            const int first = col;
            while (col < col1 && !same(col + 1, row)) ++col;
            const QPair<int, int> run(first, col);
            if (above.contains(run)) {
                here[run] = above[run];
                parts[here[run]].setBottom((row + 1) * H - 1);
            } else {
                here[run] = parts.size();
                parts << QRect(first * W, row * H, (col - first + 1) * W, H);
            }
        }
        above = here;
    }
    for (QRect &part : parts) part = part.translated(real->x(), real->y()) & area;
    return parts;
}

int keep(KisPaintDeviceSP real)      // call it inside AtFrame
{
    snapshots[++lastSnapshot] = new KisPaintDevice(*real);
    return lastSnapshot;
}

} // namespace

CORE_API char *core_paint(const char *text)
{
    return guarded([&]() -> QJsonObject {
        sweep();
        wet::forgetClosed();
        Job job;
        job.json = QJsonDocument::fromJson(text).object();
        job.doc = job.json["doc"].toString();
        job.layer = job.json["layer"].toString();
        job.frame = job.json["frame"].toInt();
        for (const auto &item : job.json["items"].toArray())
            if (item.toObject()["kind"].toString() == "stroke") presetShared(item.toObject()["preset"].toString());
        start(job);
        jobs[++lastJob] = job;
        return {{"job", lastJob}, {"seen", job.mark}};
    });
}

// For a caller that makes a checksum of a layer before core_paint: when core_paint answers the same "seen" as
// this did before the checksum, the copy has the pixels of the checksum.
CORE_API char *core_seen(const char *docId, const char *layerId)
{
    return guarded([&]() -> QJsonObject {
        KisPaintDeviceSP real = nodeOf(imageOf(docId), layerId)->paintDevice();
        need(real, "this layer has no pixels");
        return {{"seen", markOf(real)}};
    });
}

// Places finished jobs of one document together, as one step for undo. Either all are placed or none.
CORE_API char *core_place(const char *text)
{
    QList<int> ids;
    for (const auto &v : QJsonDocument::fromJson(text).array()) ids << v.toInt();
    char *out = guarded([&]() -> QJsonObject {
        sweep();
        need(!ids.isEmpty(), "no job was named");
        for (int id : ids) {
            need(jobs.contains(id), "there is no such job");
            need(jobs[id].doc == jobs[ids[0]].doc, "the jobs belong to different documents");
        }
        // One job after the other, also after a cancelled one, because they share the random generator.
        if (!stopped.isEmpty()) return {{"done", false}};
        for (int id : ids)
            if (!feed(jobs[id])) return {{"done", false}};

        KisImageSP image = imageOf(jobs[ids[0]].doc);
        if (!image->tryBarrierLock()) return {{"done", false}, {"busy", true}};          // the user is drawing
        struct Unlock { KisImageSP i; ~Unlock() { i->unlock(); } };
        QJsonArray areas, kept;
        QList<QPair<KisNodeSP, QVector<QRect>>> dirty;
        {
            Unlock unlock{image};
            bool again = false;
            for (int id : ids) {
                KisPaintDeviceSP real = nodeOf(image, jobs[id].layer)->paintDevice();
                if (real->sequenceNumber() != jobs[id].seen) { start(jobs[id]); again = true; }  // paint on the new pixels
            }
            if (again) return {{"done", false}, {"again", true}};
            auto *step = new KUndo2Command(kundo2_noi18n("Agent"));
            for (int id : ids) {
                Job &job = jobs[id];
                KisNodeSP node = nodeOf(image, job.layer);
                KisPaintDeviceSP real = node->paintDevice(), made = job.copy->paintDevice();
                AtFrame at(real, image, job.frame);
                const QRect area = job.only.isEmpty() ? made->extent() | real->extent() : job.only;
                kept << keep(real);
                dirty << qMakePair(node, changedParts(made, real, area));      // before put, which makes them share memory
                put(made, real, area, step);
                if (job.wet) wet::remember(real, image, node->uuid(), job.paint, job.frame);
                if (job.engine) {
                    if (job.foreign) wet::follow(*job.live, made);
                    wet::remember(real, image, node->uuid(), job.live->paint, job.frame);
                }
                areas << toArray(area);
            }
            image->undoAdapter()->addCommand(step);
        }
        for (auto &d : dirty) if (!d.second.isEmpty()) d.first->setDirty(d.second);
        for (int id : ids) stop(id);
        return {{"done", true}, {"areas", areas}, {"snapshots", kept}};
    });
    if (QByteArray(out).startsWith("{\"error\"")) for (int id : ids) stop(id);
    return out;
}

CORE_API char *core_cancel(int id)
{
    return guarded([&]() -> QJsonObject { stop(id); sweep(); return {{"cancelled", id}}; });
}

// action: "keep" returns a new id, "restore" puts the pixels of an id back as one step, "drop" frees them.
CORE_API char *core_snapshot(const char *docId, const char *layerId, int frame, const char *action, int id)
{
    return guarded([&]() -> QJsonObject {
        const QString what = action;
        if (what == "drop") { snapshots.remove(id); return {{"done", true}}; }
        KisImageSP image = imageOf(docId);
        KisNodeSP node = nodeOf(image, layerId);
        KisPaintDeviceSP real = node->paintDevice();
        if (what == "restore") need(snapshots.contains(id), "there is no such snapshot");
        else need(what == "keep", "the action must be keep, restore or drop");
        if (!image->tryBarrierLock()) return {{"done", false}, {"busy", true}};
        QVector<QRect> parts;
        QJsonObject out{{"done", true}};
        {
            AtFrame at(real, image, frame);
            if (what == "keep") {
                out["snapshot"] = keep(real);
            } else {
                const QRect area = snapshots[id]->extent() | real->extent();
                auto *step = new KUndo2Command(kundo2_noi18n("Agent undo"));
                if (!area.isEmpty()) parts = changedParts(snapshots[id], real, area);
                put(snapshots[id], real, area, step);
                image->undoAdapter()->addCommand(step);
                out["area"] = toArray(area);
            }
        }
        image->unlock();
        if (!parts.isEmpty()) node->setDirty(parts);
        return out;
    });
}

// Changes how the paint of the whole drawing is shown, and shows it again. No stroke is painted.
// Replies with the layers that changed and a snapshot of each.
CORE_API char *core_look(const char *docId, const char *text)
{
    return guarded([&]() -> QJsonObject {
        KisImageSP image = imageOf(docId);
        QJsonObject how = QJsonDocument::fromJson(wet::lookOf(image)).object(), given = QJsonDocument::fromJson(text).object();
        for (auto i = given.begin(); i != given.end(); ++i) how[i.key()] = i.value();          // the rest stays
        const QByteArray note = QJsonDocument(how).toJson(QJsonDocument::Compact);
        if (!image->tryBarrierLock()) return {{"done", false}, {"busy", true}};
        QJsonArray layers, areas, kept; QList<QPair<KisNodeSP, QRect>> dirty;
        auto *step = new KUndo2Command(kundo2_noi18n("Agent: light"));
        for (const QUuid &id : wet::layersWithPaint(image)) {
            KisNodeSP node = KisLayerUtils::findNodeByUuid(image->root(), id); if (!node || !node->paintDevice()) continue;
            KisPaintDeviceSP real = node->paintDevice(); AtFrame at(real, image, 0);
            const wet::Engine *engine = wet::engineOf(image, id); if (!engine || !qstrcmp(engine->id, WATER)) continue;       // watercolour has no light
            wet::Live live; live.paint = wet::of(real, image, id, engine, 0); live.paint.note = note; live.dirty = live.paint.area();
            if (live.dirty.isEmpty()) continue;
            KisPaintDeviceSP made = new KisPaintDevice(*real); wet::show(wet::picture(live), made);
            const QRect area = made->extent() | real->extent(); kept << keep(real); put(made, real, area, step);
            wet::remember(real, image, id, live.paint, 0);
            layers << id.toString(); areas << toArray(area); dirty << qMakePair(node, area);
        }
        wet::setLook(image, note); image->unlock();
        if (step->childCount()) image->undoAdapter()->addCommand(step); else delete step;
        for (auto &d : dirty) d.first->setDirty(d.second);
        return {{"done", true}, {"layers", layers}, {"areas", areas}, {"snapshots", kept}};
    });
}

// Puts all paint into the document, so that saving the file saves it.
CORE_API char *core_store_paint(const char *docId)
{
    return guarded([&]() -> QJsonObject {
        try { wet::storeInDocument(imageOf(docId)); }
        catch (const std::exception &e) { if (!qstrcmp(e.what(), "busy")) return {{"done", false}, {"busy", true}}; throw; }
        return {{"done", true}, {"megabytes", double(wet::bytes()) / 1048576}};
    });
}

// Adds our engines and their brushes to Krita.
void addOilEngine();
void addOilBrush();
void addLostBrushes();
void addWaterBrush();
CORE_API char *core_engines()
{
    return guarded([]() -> QJsonObject { addOilEngine(); addWaterEngine(); addLostBrushes(); addOilBrush(); addWaterBrush(); return {{"done", true}}; });
}

CORE_API char *core_info()
{
    return guarded([]() -> QJsonObject {
        return QJsonObject{{"built_for", QString("5.3.5 (git 1706bc8)")}};
    });
}

CORE_API void core_free(char *text) { delete[] text; }
