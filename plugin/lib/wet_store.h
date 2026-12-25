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
#include "wet_paint.h"

#include <QUuid>

#include <kis_image.h>
#include <kis_paint_device.h>

namespace wet {

void add(const Engine *engine);           // makes it known, so that saved paint can be read
const Engine *engineNamed(const QString &id);
qint64 bytes();                           // memory of all paint

// Paint that is being changed, together with the layer (or the hidden copy) that shows it.
struct Live {
    Paint paint;
    QRect dirty;                          // pixels whose look is out of date
    KisPaintDeviceSP shown;               // the pixels after the last look, to find what others changed since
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
void follow(Live &live, KisPaintDeviceSP device);       // others painted on the device: their pixels become dry paint

// How all paint of a drawing is shown, as JSON that the engines read. Kept in the document.
QByteArray lookOf(KisImageSP image);
void setLook(KisImageSP image, const QByteArray &note);

void storeInDocument(KisImageSP image);   // now, before the file is saved. On the main thread
void forgetClosed();                      // frees the paint of documents that are closed
QList<QUuid> layersWithPaint(KisImageSP image);
const Engine *engineOf(KisImageSP image, const QUuid &layer);       // null: this layer has no paint
quint64 stampOf(KisPaintDeviceSP device, const QSize &pixels);

} // namespace wet
