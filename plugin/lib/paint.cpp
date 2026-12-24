// SPDX-License-Identifier: GPL-3.0-or-later
// core_paint starts painting on a hidden copy of a layer. core_place puts the result in the drawing.
#include "core.h"

#include <QMap>
#include <QRandomGenerator>
#include <cstring>
#include <random>
#include <type_traits>

#include <KisAsynchronousStrokeUpdateHelper.h>
#include <KisFreehandStrokeInfo.h>
#include <KisResourceModel.h>
#include <KisResourceTypes.h>
#include <KoCanvasResourceProvider.h>
#include <KoCanvasResourcesIds.h>
#include <KoColor.h>
#include <KoCompositeOpRegistry.h>
#include <freehand_stroke.h>
#include <kis_algebra_2d.h>
#include <kis_distance_information.h>
#include <kis_paint_information.h>
#include <kis_paint_layer.h>
#include <kis_painter.h>
#include <kis_paintop_preset.h>
#include <kis_paintop_settings.h>
#include <kis_resources_snapshot.h>
#include <kis_surrogate_undo_adapter.h>
#include <kis_transaction.h>
#include <commands/kis_image_commands.h>

namespace {

struct Job {
    QString doc, layer;
    int frame = 0;
    int seen = 0;              // state of the real layer when the copy was made
    QJsonObject json;          // kept, to paint again if the real layer changes
    KisImageSP hidden;
    KisPaintLayerSP copy;
};

QMap<int, Job> jobs;
int lastJob = 0;

// Krita takes the random numbers of a stroke, such as the place of the paper grain, from Qt's shared
// generator when the stroke is created. Qt refuses to seed that generator, so its state is written
// directly. The user's own strokes stay random, because it gets a fresh state right after.
void setSharedRandom(quint32 seed)
{
    static_assert(std::is_trivially_copyable<std::mt19937>::value, "the state must be plain data");
    QRandomGenerator *shared = QRandomGenerator::global();
    const QRandomGenerator fresh(seed);
    memcpy(static_cast<void *>(shared), &fresh, sizeof(QRandomGenerator));
}

KisPaintOpPresetSP presetNamed(const QString &name)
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
    return cache.value(name)->clone().dynamicCast<KisPaintOpPreset>();
}

void paintStroke(Job &job, const QJsonObject &s)
{
    KisPaintOpPresetSP preset = presetNamed(s["preset"].toString());
    preset->settings()->setPaintOpSize(s["size"].toDouble());

    const KoColorSpace *cs = job.hidden->colorSpace();
    KoCanvasResourceProvider provider;                   // ours, not the one of the user's window
    provider.setForegroundColor(KoColor(QColor(s["color"].toString()), cs));
    provider.setBackgroundColor(KoColor(Qt::white, cs));
    provider.setResource(KoCanvasResource::Opacity, s["opacity"].toDouble(1) * preset->settings()->paintOpOpacity());
    provider.setResource(KoCanvasResource::CurrentEffectiveCompositeOp,
                         s["erase"].toBool() ? COMPOSITE_ERASE : preset->settings()->paintOpCompositeOp());
    provider.setResource(KoCanvasResource::EraserMode, s["erase"].toBool());
    provider.setResource(KoCanvasResource::EffectiveZoom, 1.0);

    KisResourcesSnapshotSP resources = new KisResourcesSnapshot(job.hidden, job.copy, &provider, nullptr, {job.copy}, preset);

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
    setSharedRandom(quint32(s["seed"].toInt()));
    auto *strategy = new FreehandStrokeStrategy(resources, new KisFreehandStrokeInfo(startsHere), kundo2_noi18n("agent"));
    setSharedRandom(QRandomGenerator::system()->generate());

    KisStrokeId id = job.hidden->startStroke(strategy);
    if (pens.size() == 1) job.hidden->addJob(id, new FreehandStrokeStrategy::Data(0, pens[0]));
    for (int i = 1; i < pens.size(); ++i)
        job.hidden->addJob(id, new FreehandStrokeStrategy::Data(0, pens[i - 1], pens[i]));
    // Krita renders brush marks in the background. This asks for the last ones before the stroke ends.
    job.hidden->addJob(id, new KisAsynchronousStrokeUpdateHelper::UpdateData(true));
    job.hidden->endStroke(id);
}

void start(Job &job)
{
    KisImageSP image = imageOf(job.doc);
    KisPaintDeviceSP real = nodeOf(image, job.layer)->paintDevice();
    KisPaintDeviceSP device;
    if (job.json["clear"].toBool()) {
        device = new KisPaintDevice(real->colorSpace());
    } else {
        AtFrame at(real, image, job.frame);
        device = new KisPaintDevice(*real);              // shares unchanged pixels, so this is cheap
    }
    job.seen = real->sequenceNumber();
    job.hidden = new KisImage(nullptr, image->width(), image->height(), image->colorSpace(), "krita-mcp hidden");
    job.copy = new KisPaintLayer(job.hidden, "copy", OPACITY_OPAQUE_U8, device);
    job.hidden->addNode(job.copy);
    for (const auto &item : job.json["items"].toArray()) {
        const QJsonObject o = item.toObject();
        need(o["kind"].toString() == "stroke", "only strokes are supported so far");
        paintStroke(job, o);
    }
}

} // namespace

CORE_API char *core_paint(const char *text)
{
    return guarded([&]() -> QJsonObject {
        Job job;
        job.json = QJsonDocument::fromJson(text).object();
        job.doc = job.json["doc"].toString();
        job.layer = job.json["layer"].toString();
        job.frame = job.json["frame"].toInt();
        start(job);
        jobs[++lastJob] = job;
        return {{"job", lastJob}};
    });
}

CORE_API char *core_place(int id)
{
    return guarded([&]() -> QJsonObject {
        need(jobs.contains(id), "there is no such job");
        Job &job = jobs[id];
        if (!job.hidden->isIdle()) return {{"done", false}};
        KisImageSP image = imageOf(job.doc);
        KisNodeSP node = nodeOf(image, job.layer);
        KisPaintDeviceSP real = node->paintDevice();
        if (!image->tryBarrierLock()) return {{"done", false}, {"busy", true}};      // the user is drawing
        if (real->sequenceNumber() != job.seen) {                                    // the layer changed: paint again
            image->unlock();
            start(job);
            return {{"done", false}, {"again", true}};
        }
        KisPaintDeviceSP made = job.copy->paintDevice();
        QRect area;
        {
            AtFrame at(real, image, job.frame);
            area = made->extent() | real->extent();
            KisTransaction t(kundo2_noi18n("Agent"), real);
            KisPainter::copyAreaOptimized(area.topLeft(), made, real, area);
            t.commit(image->undoAdapter());
        }
        image->unlock();
        node->setDirty(area);
        jobs.remove(id);
        return {{"done", true}, {"area", toArray(area)}};
    });
}

CORE_API char *core_cancel(int id)
{
    return guarded([&]() -> QJsonObject { return {{"cancelled", QJsonValue(jobs.remove(id) > 0)}}; });
}

CORE_API char *core_info()
{
    return guarded([]() -> QJsonObject {
        return QJsonObject{{"built_for", QString("5.3.5 (git 1706bc8)")}};
    });
}

CORE_API void core_free(char *text) { delete[] text; }
