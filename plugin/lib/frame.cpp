// SPDX-License-Identifier: GPL-3.0-or-later
// core_frame: animation frames of one layer. Each call is one step for undo.
#include "core.h"

#include <kis_keyframe_channel.h>
#include <kis_undo_adapter.h>
#include <kundo2command.h>

CORE_API char *core_frame(const char *docId, const char *layerId, int frame, const char *what)
{
    return guarded([&]() -> QJsonObject {
        KisImageSP image = imageOf(docId);
        KisNodeSP node = nodeOf(image, layerId);
        const QString action = what;
        need(frame >= 0, "a frame is 0 or more");
        if (!image->tryBarrierLock()) return QJsonObject{{"done", false}, {"busy", true}};
        KisKeyframeChannel *channel = node->getKeyframeChannel(KisKeyframeChannel::Raster.id(), true);
        auto *command = new KUndo2Command(kundo2_noi18n("Agent"));
        const int active = channel->activeKeyframeTime(frame);
        if (action == "blank") channel->addKeyframe(frame, command);                       // an empty drawing
        else if (action == "copy" && active != frame) channel->copyKeyframe(active, frame, command);
        else if (action == "remove" && channel->keyframeAt(frame)) channel->removeKeyframe(frame, command);
        image->unlock();
        if (command->childCount()) image->undoAdapter()->addCommand(command); else delete command;
        node->setDirty();
        return QJsonObject{{"done", true}, {"frame", frame}};
    });
}
