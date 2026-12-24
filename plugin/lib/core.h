// SPDX-License-Identifier: GPL-3.0-or-later
// Shared helpers of the C++ library. Everything here runs on Krita's main thread.
#pragma once
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QUuid>
#include <functional>
#include <stdexcept>

#include <KisDocument.h>
#include <KisPart.h>
#include <kis_default_bounds.h>
#include <kis_image.h>
#include <kis_layer_utils.h>
#include <kis_paint_device.h>

#define CORE_API extern "C" __attribute__((visibility("default")))

inline void need(bool ok, const char *text) { if (!ok) throw std::runtime_error(text); }

inline char *reply(const QJsonObject &o) { return qstrdup(QJsonDocument(o).toJson(QJsonDocument::Compact).constData()); }

// Runs f and turns every exception into {"error": ...}. Nothing may escape into Python.
inline char *guarded(const std::function<QJsonObject()> &f)
{
    try { return reply(f()); }
    catch (const std::exception &e) { return reply({{"error", QString::fromUtf8(e.what())}}); }
    catch (...) { return reply({{"error", "unknown C++ error"}}); }
}

inline QJsonArray toArray(const QRect &r) { return {r.x(), r.y(), r.width(), r.height()}; }

// Copies of a file share layer ids, so the document is found by its root node first.
inline KisImageSP imageOf(const QString &docId)
{
    for (const auto &d : KisPart::instance()->documents())
        if (d && d->image() && d->image()->root()->uuid() == QUuid(docId)) return d->image();
    throw std::runtime_error("the document is not open");
}

inline KisNodeSP nodeOf(KisImageSP image, const QString &layerId)
{
    KisNodeSP n = KisLayerUtils::findNodeByUuid(image->root(), QUuid(layerId));
    need(n && n->paintDevice(), "the layer does not exist or cannot be painted on");
    return n;
}

// Makes a paint device look at one frame, whatever frame the user looks at.
// Krita's transactions remember the frame they were made on, so undo works too.
class AtFrame
{
    struct Bounds : KisDefaultBounds {
        Bounds(KisImageWSP image, int frame) : KisDefaultBounds(image), m_frame(frame) {}
        int currentTime() const override { return m_frame; }
        int m_frame;
    };
public:
    AtFrame(KisPaintDeviceSP device, KisImageSP image, int frame) : m_device(device), m_old(device->defaultBounds())
    { m_device->setDefaultBounds(new Bounds(image, frame)); }
    ~AtFrame() { m_device->setDefaultBounds(m_old); }
    AtFrame(const AtFrame &) = delete;
private:
    KisPaintDeviceSP m_device;
    KisDefaultBoundsBaseSP m_old;
};
