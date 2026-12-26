// SPDX-License-Identifier: GPL-3.0-or-later
// core_brush makes a new brush from an installed one. core_presets lists brushes and their settings.
#include "core.h"
#include "water.h"

#include <QBuffer>
#include <QFile>
#include <QDomDocument>
#include <QFileInfo>
#include <QImage>
#include <QPainter>
#include <QRegularExpression>
#include <QSet>
#include <algorithm>
#include <cmath>

#include <KisCurveOptionData.h>
#include <KisDynamicSensorIds.h>
#include <KisGlobalResourcesInterface.h>
#include <KisResourceModel.h>
#include <KisResourceTypes.h>
#include <KisTextureOptionData.h>
#include <KoCanvasResourceProvider.h>
#include <KoColorSpaceRegistry.h>
#include <KoCompositeOpRegistry.h>
#include <KoPattern.h>
#include <kis_brush_based_paintop_settings.h>
#include <kis_brush_option.h>
#include <kis_imagepipe_brush.h>
#include <kis_no_size_paintop_settings.h>
#include <kis_paintop_config_widget.h>
#include <kis_paintop_factory.h>
#include <kis_paintop_preset.h>
#include <kis_paintop_registry.h>
#include <kis_paintop_settings.h>
#include <kis_pipebrush_parasite.h>

namespace {

const int LARGEST_TIP = 512;           // pixels. Krita stores every tip inside the brush file too
const int DEFAULT_DISTANCE = 1000;     // pixels of stroke that a "_by_distance" curve covers

// ---- Names

// Krita builds many settings in the same way: a strength, and curves that make it follow the pen.
// For size, spacing and angle, Krita keeps the plain value in the tip and only the curves here.
struct CurveSetting { QString plain, krita; double most; };
const QVector<CurveSetting> CURVE_SETTINGS = {
    {"size", "Size", 1}, {"spacing", "Spacing", 1}, {"angle", "Rotation", 1}, {"opacity", "Opacity", 1},
    {"flow", "Flow", 1}, {"scatter", "Scatter", 5}, {"relief", "LightnessStrength", 1}, {"relief", "PaintThickness", 1},
    {"smudge", "SmudgeRate", 1}, {"color_rate", "ColorRate", 1}, {"texture_strength", "Texture/Strength/", 1}};

const QMap<QString, QString> OTHER_SETTINGS = {
    {"blend", "CompositeOp"}, {"texture_scale", "Texture/Pattern/Scale"}, {"over_thick", "PaintThicknessThicknessMode"},
    {"mix_with", "MergedPaint"}, {"bristles", "HairyBristle/density"}, {"paint_load", "HairyInk/inkAmount"}, {"soak", "HairyInk/soak"},
    {"water", "Water/water"}, {"pigment", "Water/pigment"}, {"dryness", "Water/dryness"}, {"paint", "Water/paint"}};      // watercolour

// "tip_order" lives in the tip file. "distance" is the length of the "_by_distance" curves.
const QStringList PLAIN = {"size", "spacing", "angle", "opacity", "flow", "scatter", "relief", "smudge", "color_rate", "blend",
                           "texture_scale", "texture_strength", "over_thick", "mix_with", "bristles", "paint_load", "soak", "tip_order", "distance",
                           "load", "length", "mix", "taper", "round", "grain", "water", "pigment", "dryness", "paint"};

const char *const OLD_STRENGTH = "Texture/Pattern/Strength";       // older brushes still carry it

// The settings of our own oil paint (oil_op.cpp), with their limits.
struct OilSetting { const char *plain, *krita; double low, high; };
const OilSetting OIL_SETTINGS[] = {{"size", "Oil/size", 2, 1000}, {"load", "Oil/load", .1, 2}, {"length", "Oil/length", .5, 100}, {"mix", "Oil/mix", 0, 1},
                                   {"bristles", "Oil/bristles", 4, 400}, {"relief", "Oil/relief", 0, 2},
                                   {"taper", "Oil/taper", 0, 1}, {"round", "Oil/round", 0, 1}, {"grain", "Oil/grain", 0, 1}, {"opacity", "Oil/opacity", .02, 1}};

const QMap<QString, KisParasite::SelectionMode> TIP_ORDER = {
    {"random", KisParasite::Random}, {"in turn", KisParasite::Incremental},
    {"pressure", KisParasite::Pressure}, {"direction", KisParasite::Angular}};

const QMap<QString, QString> FOLLOWS = {{"pressure", "pressure"}, {"distance", "distance"}, {"speed", "speed"},
                                        {"direction", "drawingangle"}, {"tilt", "declination"}, {"random", "fuzzy"}};

const QMap<QString, QString> ENGINES = {{"paintbrush", "pixel"}, {"colorsmudge", "smudge"}, {"hairybrush", "bristle"},
    {"mypaintbrush", "MyPaint"}, {"spraybrush", "spray"}, {"deformbrush", "deform"}, {"sketchbrush", "sketch"},
    {"roundmarker", "quick"}, {"hatchingbrush", "hatching"}, {"gridbrush", "grid"}, {"experimentbrush", "shape"},
    {"duplicate", "clone"}, {"curvebrush", "curve"}, {"particlebrush", "particle"}, {"tangentnormal", "tangent normal"}, {"watercolour", "watercolour"}, {"oilpaint", "oil"}};

QString engineName(const QString &id) { return ENGINES.value(id, id); }

// What a curve follows, in Krita's words. The angle follows the direction of the tilt, everything else how far the pen leans.
QString sensorFor(const QString &setting, const QString &follows)
{
    if (setting == "angle" && follows == "tilt") return TiltDirectionId.id();
    return FOLLOWS.value(follows, follows);
}

struct Refused : std::runtime_error {
    Refused(const QString &text, const QStringList &c = {}) : std::runtime_error(text.toStdString()), closest(c) {}
    QStringList closest;
};
void check(bool ok, const QString &text, const QStringList &closest = {}) { if (!ok) throw Refused(text, closest); }

int editDistance(const QString &a, const QString &b)
{
    QVector<int> row(b.size() + 1);
    for (int j = 0; j <= b.size(); ++j) row[j] = j;
    for (int i = 1; i <= a.size(); ++i) {
        int diagonal = row[0];
        row[0] = i;
        for (int j = 1; j <= b.size(); ++j) {
            const int old = row[j];
            row[j] = std::min({old + 1, row[j - 1] + 1, diagonal + (a[i - 1] == b[j - 1] ? 0 : 1)});
            diagonal = old;
        }
    }
    return row.last();
}

QStringList closestTo(const QString &wanted, const QStringList &names)
{
    const QString w = wanted.toLower();
    QVector<QPair<int, QString>> ranked;
    for (const QString &n : names) {
        const QString l = n.toLower();
        const int d = editDistance(w, l);
        if (d <= qMax(2, w.size() / 3)) ranked << qMakePair(d, n);
        else if (w.size() > 2 && l.contains(w)) ranked << qMakePair(d + 100, n);
    }
    std::sort(ranked.begin(), ranked.end());
    QStringList out;
    for (int i = 0; i < ranked.size() && out.size() < 3; ++i)
        if (!out.contains(ranked[i].second)) out << ranked[i].second;
    return out;
}

// ---- Krita's resources

KisResourcesInterfaceSP resourcesInKrita() { return KisGlobalResourcesInterface::instance(); }

QStringList brushNames(KisResourceModel::ResourceFilter filter)
{
    KisResourceModel model(ResourceType::PaintOpPresets);
    model.setResourceFilter(filter);
    QStringList names;
    for (int i = 0; i < model.rowCount(); ++i)
        names << model.data(model.index(i, 0), Qt::UserRole + KisAbstractResourceModel::Name).toString();
    return names;
}

// The highest version of a brush made by agents, or 0. Deleted ones count, so a number never returns with another look.
int latestVersion(const QString &name, KisResourceModel::ResourceFilter filter)
{
    int latest = 0;
    const QString start = QString(name).replace('_', ' ') + "@";
    for (QString n : brushNames(filter))
        if (n.replace('_', ' ').startsWith(start, Qt::CaseInsensitive)) latest = qMax(latest, n.mid(start.size()).toInt());
    return latest;
}

KisPaintOpPresetSP brushNamed(const QString &name)
{
    KisResourceModel model(ResourceType::PaintOpPresets);
    const QString newest = QString("%1@%2").arg(name).arg(latestVersion(name, KisResourceModel::ShowActiveResources));
    for (const QString &n : {name, QString(name).replace(' ', '_'), QString(name).replace('_', ' '), newest}) {
        const auto found = model.resourcesForName(n);
        KisPaintOpPresetSP preset = found.isEmpty() ? KisPaintOpPresetSP() : found.first().dynamicCast<KisPaintOpPreset>();
        if (preset && preset->settings()) return preset;
    }
    throw Refused("there is no brush named \"" + name + "\"", closestTo(name, brushNames(KisResourceModel::ShowActiveResources)));
}

// Saves data as a new file in Krita's resource folder and reads it back, exactly as Krita does after a restart.
KoResourceSP import(const QString &type, const QString &name, const QString &ending, QByteArray data)
{
    KisResourceModel model(type);
    const QString file = QString(name).replace(QRegularExpression("[^\\w@().-]"), "_");
    QString free = file + ending;
    for (int i = 2; model.importWillOverwriteResource(free); ++i) free = QString("%1_%2%3").arg(file).arg(i).arg(ending);
    QBuffer buffer(&data);
    buffer.open(QIODevice::ReadOnly);
    KoResourceSP made = model.importResource(free, &buffer, false);
    check(made && made->valid(), "Krita could not save " + free);
    return made;
}

// ---- Values

bool isTrue(const QVariant &v) { return v.toString() == "true"; }

// Settings read from a file are text, new ones have a type. This makes both comparable, and nice to read.
QJsonValue plainValue(const QVariant &v)
{
    const QString s = v.toString();
    if (s == "true" || s == "false") return s == "true";
    bool number = false;
    const double d = s.toDouble(&number);
    return number ? QJsonValue(std::round(d * 1e6) / 1e6) : QJsonValue(s);
}

double numberIn(const QString &name, const QJsonValue &v, double least, double most)
{
    check(v.isDouble() && v.toDouble() >= least && v.toDouble() <= most,
          QString("%1 must be a number from %2 to %3").arg(name).arg(least).arg(most));
    return v.toDouble();
}

QString choiceIn(const QString &name, const QJsonValue &v, const QStringList &choices)
{
    check(choices.contains(v.toString()), name + " must be one of: " + choices.join(", "), closestTo(v.toString(), choices));
    return v.toString();
}

// Returns a curve in Krita's form. Krita itself does not check, and a curve that goes back breaks its arithmetic.
// Between points Krita draws a smooth curve, which can swing far past them: "0,1; 0.1,0.4; 1,0.4" would touch 0.
// With "straight", every point becomes a corner, so the curve goes straight from point to point.
QString curveIn(const QString &name, const QString &text, bool straight = false)
{
    const QString wrong = name + " must be a curve such as \"0,0.3; 1,1\": at least two pairs of numbers from 0 to 1, the first number of each pair rising";
    QString out;
    double last = -1;
    const QStringList pairs = text.split(';', Qt::SkipEmptyParts);
    int count = 0;
    for (const QString &pair : pairs) {
        if (pair.trimmed().isEmpty()) continue;
        const QStringList p = pair.split(',');
        bool okX = false, okY = false;
        const double x = p.value(0).trimmed().toDouble(&okX), y = p.value(1).trimmed().toDouble(&okY);
        const bool corner = p.size() == 3 && p[2].trimmed() == "is_corner";
        check((p.size() == 2 || corner) && okX && okY && x > last && x <= 1 && y >= 0 && y <= 1, wrong);
        out += QString("%1,%2%3;").arg(x).arg(y).arg(corner || straight ? ",is_corner" : "");
        last = x;
        ++count;
    }
    check(count >= 2, wrong);
    return out;
}

void checkBlend(const QString &name, const QString &id)
{
    QStringList known;
    for (const KoID &op : KoCompositeOpRegistry::instance().getCompositeOps()) known << op.id();
    check(known.contains(id), QString("%1: Krita has no blend mode \"%2\"").arg(name, id), closestTo(id, known));
}

void checkSensors(const QString &name, const QString &xml)
{
    QDomDocument doc;
    check(doc.setContent(xml), name + " must be XML, as in the settings of an installed brush");
    KisCurveOptionData option{KoID("Size")};
    QStringList known;
    for (const auto *s : option.sensors()) known << s->id.id();
    QList<QDomElement> found;
    if (doc.documentElement().attribute("id") != SensorsListId.id()) found << doc.documentElement();
    const QDomNodeList children = doc.documentElement().elementsByTagName("ChildSensor");
    for (int i = 0; i < children.size(); ++i) found << children.at(i).toElement();
    check(!found.isEmpty(), name + " follows nothing");
    for (const QDomElement &e : found) {
        check(known.contains(e.attribute("id")), QString("%1: Krita cannot follow \"%2\"").arg(name, e.attribute("id")), closestTo(e.attribute("id"), known));
        for (const char *length : {"length", "duration"})
            check(!e.hasAttribute(length) || e.attribute(length).toInt() > 0, name + ": the length must be above 0");
        if (!e.firstChildElement("curve").isNull()) curveIn(name, e.firstChildElement("curve").text());
    }
}

// Krita trusts its own settings. Wrong ones can stop the program, so they are checked before they get there.
QVariant kritaValue(const QString &name, const QJsonValue &v, const QVariant &old)
{
    check(v.isBool() || v.isDouble() || v.isString(), name + " must be a number, a text, true or false");
    if (old.isValid()) {
        const QJsonValue was = plainValue(old);
        check(was.type() == v.type() || was.toString("x").isEmpty(),
              QString("%1 must be %2").arg(name, was.isBool() ? "true or false" : was.isDouble() ? "a number" : "a text"));
    }
    if (name.endsWith("Sensor")) checkSensors(name, v.toString());
    if (name.endsWith("commonCurve") || name.endsWith("DepletionCurve")) return curveIn(name, v.toString());
    if (name.endsWith("CompositeOp")) checkBlend(name, v.toString());
    if (name == "Texture/Pattern/Scale") numberIn(name, v, 0.01, 20);
    if (name == "HairyInk/inkAmount") numberIn(name, v, 2, 100000);
    if (name == "KisPrecisionOption/precisionLevel") numberIn(name, v, 1, 5);
    if (name.endsWith("Value")) numberIn(name, v, 0, 10);
    if (name.endsWith("json")) check(QJsonDocument::fromJson(v.toString().toUtf8()).object()["settings"].isObject(), name + " must be a MyPaint brush: a JSON object with \"settings\"");
    if (name.endsWith("brush_definition")) {
        QDomDocument doc;
        check(doc.setContent(v.toString()) && KisBrush::fromXMLLoadResult(doc.documentElement(), resourcesInKrita()).resource(),
              name + " must be the XML of a tip that is installed");
    }
    return v.toVariant();
}

// ---- What an engine can do

// The settings window of an engine writes every setting that the engine knows. It is never shown.
const QSet<QString> &settingsOf(const QString &engine)
{
    static QMap<QString, QSet<QString>> cache;
    if (!cache.contains(engine)) {
        KoCanvasResourceProvider provider;
        QScopedPointer<KisPaintOpConfigWidget> window(KisPaintOpRegistry::instance()->value(engine)->createConfigWidget(
            nullptr, resourcesInKrita(), provider.canvasResourcesInterface()));
        KisPaintOpPreset empty;                                 // the window only writes to the settings of a brush
        empty.setSettings(KisPaintOpRegistry::instance()->createSettings(KoID(engine), resourcesInKrita()));
        KisPaintOpSettingsSP all = empty.settings();
        window->writeConfigurationSafe(all);
        if (all->hasProperty("Texture/Strength/Value")) {       // the rest is only written when the texture is on
            KisTextureOptionData texture;
            texture.isEnabled = true;
            texture.write(all.data());
        }
        const QStringList names = all->getPropertiesKeys();
        cache[engine] = QSet<QString>(names.begin(), names.end());
    }
    return cache[engine];
}

const KisBrushBasedPaintOpSettings *withTip(const KisPaintOpSettings *s) { return dynamic_cast<const KisBrushBasedPaintOpSettings *>(s); }

// Krita's name of a setting with curves, in this engine. Empty if the engine does not have it.
CurveSetting curveSetting(const QString &plain, const QString &engine)
{
    for (const CurveSetting &c : CURVE_SETTINGS)
        if (c.plain == plain && settingsOf(engine).contains(c.krita + "Value")) return c;
    return {};
}

KisCurveOptionData curvesOf(const CurveSetting &c, const KisPaintOpSettings *s)
{
    const bool always = c.krita == "Opacity" || c.krita == "Flow";       // Krita has no switch for these two
    KisCurveOptionData option(KoID(c.krita), always ? KisKritaSensorPack::Checkability::NotCheckable : KisKritaSensorPack::Checkability::Checkable,
                              std::nullopt, {0.0, c.most});
    option.read(s);
    return option;
}

bool heightTip(const KisPaintOpSettings *s)
{
    const KisBrushSP tip = withTip(s) ? withTip(s)->brush() : nullptr;
    return tip && tip->brushApplication() == LIGHTNESSMAP;
}

// Every setting of a brush: plain names where they exist, Krita's names for the rest.
QJsonObject describe(const KisPaintOpPresetSP &preset)
{
    KisPaintOpSettings *s = preset->settings().data();
    const QString engine = preset->paintOp().id();
    QMap<QString, QVariant> all = s->getProperties();
    for (const char *hidden : {"paintop", "Texture/Pattern/Pattern", "Texture/Pattern/PatternMD5", "Texture/Pattern/PatternMD5Sum",
                               "Texture/Pattern/PatternFileName", "Texture/Pattern/Name", "Texture/Pattern/MaximumOffsetX",
                               "Texture/Pattern/MaximumOffsetY", "requiredBrushFile", "requiredBrushFilesList"})
        all.remove(hidden);                                     // Krita's own bookkeeping
    QJsonObject out;
    if (engine == "oilpaint") { for (const OilSetting &o : OIL_SETTINGS) out[o.plain] = std::round(s->getDouble(o.krita, QString(o.plain) == "opacity") * 1000) / 1000; return out; }
    if (!dynamic_cast<KisNoSizePaintOpSettings *>(s)) out["size"] = std::round(s->paintOpSize() * 1000) / 1000;
    if (withTip(s) && withTip(s)->brush()) {
        const KisBrushSP tip = withTip(s)->brush();
        out["spacing"] = std::round((tip->autoSpacingActive() ? tip->autoSpacingCoeff() : tip->spacing()) * 1000) / 1000;
        out["angle"] = std::round(kisRadiansToDegrees(tip->angle()) * 100) / 100;
        if (!tip->filename().isEmpty()) out["tip"] = tip->filename();
        if (auto pipe = tip.dynamicCast<KisImagePipeBrush>())
            for (auto o = TIP_ORDER.begin(); o != TIP_ORDER.end(); ++o)
                if (pipe->parasite().selection[0] == o.value()) out["tip_order"] = o.key();
    }
    if (s->getBool("Texture/Pattern/Enabled")) out["texture"] = QFileInfo(s->getString("Texture/Pattern/PatternFileName")).fileName();

    for (const CurveSetting &c : CURVE_SETTINGS) {
        if (!settingsOf(engine).contains(c.krita + "Value")) continue;
        const KisCurveOptionData option = curvesOf(c, s);
        const bool shown = c.plain == "relief" ? heightTip(s) : c.plain != "texture_strength" || s->getBool("Texture/Pattern/Enabled");
        if (shown && !out.contains(c.plain)) out[c.plain] = option.isChecked ? std::round(option.strengthValue * 1e4) / 1e4 : c.plain == "scatter" ? 0.0 : 1.0;
        for (const KisSensorData *sensor : option.sensors()) {
            if (!shown || !option.isChecked || !option.useCurve || !sensor->isActive) continue;
            QString follows = sensor->id.id();
            for (const QString &f : FOLLOWS.keys()) if (sensorFor(c.plain, f) == follows) { follows = f; break; }
            out[c.plain + "_by_" + follows] = option.useSameCurve ? option.commonCurve : sensor->curve;
            if (follows == "distance") out["distance"] = option.sensorStruct().sensorDistance.length;
        }
        for (const char *end : {"Value", "Sensor", "UseCurve", "UseSameCurve", "commonCurve"}) all.remove(c.krita + end);
        all.remove("Pressure" + c.krita);
    }
    all.remove(OLD_STRENGTH);
    if (engine == "mypaintbrush") out["opacity"] = s->paintOpOpacity();

    for (auto o = OTHER_SETTINGS.begin(); o != OTHER_SETTINGS.end(); ++o) {
        const QVariant v = all.take(o.value());
        if (!v.isValid()) continue;
        if (o.key() == "over_thick") out[o.key()] = v.toInt() == 1 ? "replace" : "add";
        else if (o.key() == "mix_with") out[o.key()] = isTrue(v) ? "all" : "own layer";
        else out[o.key()] = plainValue(v);
    }
    for (auto a = all.begin(); a != all.end(); ++a) out[a.key()] = plainValue(a.value());
    return out;
}

// ---- Pictures

QImage loadPicture(const QString &path)
{
    QImage image(path);
    check(!image.isNull(), "cannot read the picture " + path);
    return image;
}

// Every tip gets the same square canvas, because Krita needs tips of one size. Dark is paint, or light is high.
QVector<QImage> loadTips(const QStringList &paths, bool height)
{
    QVector<QImage> images;
    int side = 1;
    for (const QString &path : paths) {
        QImage image = loadPicture(path);
        check(!height || image.hasAlphaChannel(), path + " needs an alpha channel, because a height tip shows with it where paint is");
        images << image.convertToFormat(QImage::Format_ARGB32);
        side = qMax(side, qMax(image.width(), image.height()));
    }
    const double scale = qMin(1.0, double(LARGEST_TIP) / side);
    side = qRound(side * scale);
    for (QImage &image : images) {
        QImage canvas(side, side, QImage::Format_ARGB32);
        canvas.fill(Qt::transparent);
        const QImage small = scale == 1.0 ? image : image.scaled((QSizeF(image.size()) * scale).toSize().expandedTo({1, 1}), Qt::IgnoreAspectRatio, Qt::SmoothTransformation);
        QPainter(&canvas).drawImage((side - small.width()) / 2, (side - small.height()) / 2, small);
        bool any = false;
        for (int y = 0; y < side; ++y) {
            auto *line = reinterpret_cast<QRgb *>(canvas.scanLine(y));
            for (int x = 0; x < side; ++x) {
                any = any || (qAlpha(line[x]) > 0 && (height || qGray(line[x]) < 255));
                if (height) line[x] = qRgba(qGray(line[x]), qGray(line[x]), qGray(line[x]), qAlpha(line[x]));
            }
        }
        check(any, "a tip has no paint in it");
        image = canvas;
    }
    return images;
}

QByteArray tipFile(const QString &name, const QVector<QImage> &images, bool height, KisParasite::SelectionMode order)
{
    QVector<KisPaintDeviceSP> kept;
    QVector<KisPaintDevice *> devices;
    for (const QImage &image : images) {
        KisPaintDeviceSP device = new KisPaintDevice(KoColorSpaceRegistry::instance()->rgb8());
        device->convertFromQImage(image, nullptr);
        kept << device;
        devices << device.data();
    }
    const int side = images[0].width();
    QScopedPointer<KisGbrBrush> tip(devices.size() == 1 ? new KisGbrBrush(kept[0], 0, 0, side, side)
                                                        : new KisImagePipeBrush(name, side, side, {devices}, {order}));
    tip->setName(name);
    if (!height) tip->makeMaskImage(false);
    QBuffer buffer;
    buffer.open(QIODevice::WriteOnly);
    check(tip->saveToDevice(&buffer), "Krita could not save the tip");
    return buffer.data();
}

// ---- Changing a copy

struct Change {
    KisPaintOpPresetSP preset;
    QString engine;
    QJsonObject noEffect;

    KisPaintOpSettings *settings() const { return preset->settings().data(); }
    bool has(const QString &krita) const { return settingsOf(engine).contains(krita); }
    void none(const QString &name, const QString &why) { noEffect[name] = why; }
    void missing(const QString &name) { none(name, QString("the %1 engine has no such setting").arg(engineName(engine))); }

    template <typename F> void editTip(F f)
    {
        KisBrushOptionProperties option;
        option.readOptionSetting(settings(), resourcesInKrita(), nullptr);
        KisBrushSP tip = f(option.brush());
        option.setBrush(tip);
        option.writeOptionSetting(settings());
    }

    // The new tip takes over the size, spacing and angle of the old one.
    void setTip(KisBrushSP tip, bool height, bool samePictures = false)
    {
        editTip([&](KisBrushSP old) {
            tip = tip->clone().dynamicCast<KisBrush>();
            if (old) {
                tip->setSpacing(old->spacing());
                tip->setAutoSpacing(old->autoSpacingActive(), old->autoSpacingCoeff());
                tip->setAngle(old->angle());
                tip->setUserEffectiveSize(old->userEffectiveSize());
            }
            tip->setBrushApplication(height ? LIGHTNESSMAP : ALPHAMASK);
            // the average height keeps the chosen color; higher is lighter, lower is darker
            auto *colorful = dynamic_cast<KisColorfulBrush *>(tip.data());
            const auto *before = dynamic_cast<const KisColorfulBrush *>(old.data());
            if (colorful) colorful->setAutoAdjustMidPoint(height);
            if (colorful && before && samePictures) {
                colorful->setAutoAdjustMidPoint(before->autoAdjustMidPoint());
                colorful->setAdjustmentMidPoint(before->adjustmentMidPoint());
                colorful->setBrightnessAdjustment(before->brightnessAdjustment());
                colorful->setContrastAdjustment(before->contrastAdjustment());
            }
            return tip;
        });
        settings()->setProperty("requiredBrushFile", tip->filename());
        settings()->setProperty("requiredBrushFilesList", tip->filename());
    }

    void setTexture(KoPatternSP pattern)
    {
        KisTextureOptionData texture;
        texture.read(settings());
        texture.textureData = KisEmbeddedTextureData::fromPattern(pattern);
        texture.isEnabled = true;
        // Dark is paint. "Subtract" takes paint away where the picture is light, all others keep it there.
        texture.invert = texture.texturingMode != KisTextureOptionData::SUBTRACT;
        // The base tuned these for its own picture.
        texture.brightness = 0;
        texture.contrast = 1;
        texture.neutralPoint = 0.5;
        texture.cutOffPolicy = 0;
        texture.write(settings());
        settings()->removeProperty("Texture/Pattern/Pattern");               // the old picture, inside old brushes
        settings()->setProperty("Texture/Pattern/MaximumOffsetX", pattern->width());
        settings()->setProperty("Texture/Pattern/MaximumOffsetY", pattern->height());
    }

    void setCurve(const QString &name, const CurveSetting &c, const QString &follows, const QString &curve, int distance)
    {
        KisCurveOptionData option = curvesOf(c, settings());
        const bool wasOn = option.isChecked && option.useCurve;
        KisSensorData *wanted = nullptr;
        QStringList known = FOLLOWS.keys();
        for (KisSensorData *s : option.sensors()) {
            if (!wasOn) s->isActive = false;
            else if (option.useSameCurve && s->isActive) s->curve = option.commonCurve;
            if (s->id.id() == sensorFor(c.plain, follows)) wanted = s;
            known << s->id.id();
        }
        check(wanted, QString("%1: Krita cannot follow \"%2\"").arg(name, follows), closestTo(follows, known));
        if (wanted->id.id() == DistanceId.id()) {
            int &length = option.sensorStruct().sensorDistance.length;
            if (distance > 0) length = distance;
            else if (!wasOn || !wanted->isActive) length = DEFAULT_DISTANCE;
        }
        wanted->isActive = true;
        wanted->curve = curve;
        option.isChecked = option.useCurve = true;
        option.useSameCurve = false;
        option.write(settings());
    }

    void setStrength(const CurveSetting &c, double value)
    {
        KisCurveOptionData option = curvesOf(c, settings());
        if (!option.isChecked) option.useCurve = false;                      // turn it on as a fixed value
        option.isChecked = true;
        option.strengthValue = value;
        option.write(settings());
    }

    void setPlain(const QString &name, const QJsonValue &v)
    {
        if (name == "water" || name == "pigment" || name == "dryness" || name == "paint") {
            const QString krita = OTHER_SETTINGS[name]; if (!has(krita)) return missing(name);
            if (name != "paint") { settings()->setProperty(krita, numberIn(name, v, 0, name == "water" ? 5 : name == "pigment" ? 4 : 1)); return; }
            QStringList all; for (const auto &p : water::paints()) all << QString::fromStdString(p.name);
            check(v.toString().isEmpty() || all.contains(v.toString()), "paint: there is no paint named \"" + v.toString() + "\"", closestTo(v.toString(), all));
            settings()->setProperty(krita, v.toString()); return;
        }
        KisPaintOpSettings *s = settings();
        auto *tipped = dynamic_cast<KisBrushBasedPaintOpSettings *>(s);
        const CurveSetting curve = curveSetting(name, engine);
        if (engine == "oilpaint") {
            for (const OilSetting &o : OIL_SETTINGS) if (name == o.plain) { s->setProperty(o.krita, numberIn(name, v, o.low, o.high)); return; }
            return missing(name);
        }
        if (name == "size") {
            const double size = numberIn(name, v, 0.1, 10000);
            if (dynamic_cast<KisNoSizePaintOpSettings *>(s)) missing(name); else s->setPaintOpSize(size);
        } else if (name == "spacing") {
            const double spacing = numberIn(name, v, 0.01, 10);
            if (!tipped || engine == "hairybrush") return missing(name);
            editTip([&](KisBrushSP tip) { if (tip) { tip->setAutoSpacing(false, 1.0); tip->setSpacing(spacing); } return tip; });
        } else if (name == "angle") {
            const double angle = numberIn(name, v, -360, 360);
            if (tipped) tipped->setPaintOpAngle(angle); else missing(name);
        } else if (name == "opacity") {
            const double opacity = numberIn(name, v, 0, 1);
            if (engine == "mypaintbrush") s->setPaintOpOpacity(opacity);
            else if (curve.krita.isEmpty()) missing(name);
            else setStrength(curve, opacity);
        } else if (name == "relief") {
            const double relief = numberIn(name, v, 0, 1);
            if (curve.krita.isEmpty()) return missing(name);
            if (!heightTip(s)) return none(name, "the tip is not a height map");
            setStrength(curve, relief);
        } else if (name == "texture_strength") {
            const double strength = numberIn(name, v, 0, 1);
            if (curve.krita.isEmpty()) missing(name);
            else if (!s->getBool("Texture/Pattern/Enabled")) none(name, "this brush has no texture");
            else setStrength(curve, strength);
        } else if (!curve.plain.isEmpty()) {
            setStrength(curve, numberIn(name, v, 0, curve.most));
        } else if (name == "blend") {
            checkBlend(name, v.toString());
            s->setProperty("CompositeOp", v.toString());
        } else if (name == "texture_scale") {
            const double scale = numberIn(name, v, 0.01, 20);
            if (!has("Texture/Pattern/Scale")) missing(name);
            else if (!s->getBool("Texture/Pattern/Enabled")) none(name, "this brush has no texture");
            else s->setProperty("Texture/Pattern/Scale", scale);
        } else if (name == "over_thick") {
            const bool replace = choiceIn(name, v, {"add", "replace"}) == "replace";
            const CurveSetting thick = curveSetting("relief", engine);
            if (thick.krita != "PaintThickness") return missing(name);
            if (!heightTip(s)) return none(name, "the tip is not a height map");
            if (!curvesOf(thick, s).isChecked) setStrength(thick, 1);        // Krita reads the choice only when this is on
            s->setProperty("PaintThicknessThicknessMode", replace ? 1 : 2);
        } else if (name == "mix_with") {
            const bool all = choiceIn(name, v, {"all", "own layer"}) == "all";
            if (!has("MergedPaint")) missing(name);
            else if (all && heightTip(s)) none(name, "Krita ignores it for thick paint");
            else s->setProperty("MergedPaint", all);
        } else if (name == "bristles") {
            const double density = numberIn(name, v, 1, 100);
            if (has("HairyBristle/density")) s->setProperty("HairyBristle/density", density); else missing(name);
        } else if (name == "paint_load") {
            const double load = numberIn(name, v, 2, 100000);
            if (!has("HairyInk/inkAmount")) return missing(name);
            s->setProperty("HairyInk/inkAmount", int(load));
            s->setProperty("HairyInk/enabled", true);
            s->setProperty("HairyInk/useOpacity", true);                     // the paint fades when it runs out
            s->setProperty("HairyInk/useWeights", false);                    // the weights keep it opaque until the last moment
        } else if (name == "soak") {
            check(v.isBool(), "soak must be true or false");
            if (!has("HairyInk/soak")) return missing(name);
            s->setProperty("HairyInk/soak", v.toBool());
            if (v.toBool()) s->setProperty("HairyInk/enabled", true);        // Krita soaks only when paint can run out
        } else {
            missing(name);                                                   // flow, scatter, smudge, color_rate in other engines
        }
    }

    // Krita keeps many settings of options that are switched off.
    QString switchedOff(const QString &name) const
    {
        const KisPaintOpSettings *s = settings();
        const auto off = [&](const QString &key) { return !s->getBool(key); };
        const QMap<QString, QString> groups = {{"Texture/", "Texture/Pattern/Enabled"}, {"MaskingBrush/", "MaskingBrush/Enabled"},
                                               {"HairyInk/", "HairyInk/enabled"}, {"Scattering/", "PressureScatter"},
                                               {"PaintOpSettings/rate", "PaintOpSettings/isAirbrushing"}};
        for (auto g = groups.begin(); g != groups.end(); ++g)
            if (name.startsWith(g.key()) && name != g.value() && off(g.value())) return g.value();
        for (const char *end : {"UseSameCurve", "commonCurve", "curveMode", "Sensor", "UseCurve", "Value"}) {
            if (!name.endsWith(end)) continue;
            const QString option = name.left(name.size() - int(strlen(end)));
            const QString option_on = option.startsWith("MaskingBrush/Preset/") ? QString(option).insert(20, "Pressure") : "Pressure" + option;
            const bool always = option.endsWith("Opacity") || option.endsWith("Flow");
            if (!always && s->hasProperty(option_on) && off(option_on)) return option_on;
            if (!QByteArray(end).startsWith("Value") && !name.endsWith("UseCurve") && !s->getBool(option + "UseCurve", true)) return option + "UseCurve";
            return {};
        }
        return {};
    }
};

// Sorts the settings, and refuses unknown names before anything is made.
struct Wanted {
    QMap<QString, QJsonValue> plain, krita;
    struct Curve { QString name, setting, follows, curve; };
    QVector<Curve> curves;
};

Wanted sortSettings(const QJsonObject &settings, const KisPaintOpPresetSP &base, Change &change)
{
    Wanted w;
    const QString engine = base->paintOp().id();
    for (auto it = settings.begin(); it != settings.end(); ++it) {
        const QString name = it.key();
        const int by = name.indexOf("_by_");
        const QString setting = name.left(by), follows = name.mid(by + 4);
        const bool curved = std::any_of(CURVE_SETTINGS.begin(), CURVE_SETTINGS.end(), [&](const CurveSetting &c) { return c.plain == setting; });
        if (PLAIN.contains(name)) { w.plain[name] = it.value(); continue; }
        if (by > 0 && curved) { w.curves << Wanted::Curve{name, setting, follows, curveIn(name, it.value().toString(), true)}; continue; }
        check(name != "paintop", "the engine comes from the base brush and cannot be changed");
        const QVariant old = base->settings()->getProperties().value(name);
        if (old.isValid() || settingsOf(engine).contains(name)) { w.krita[name] = it.value(); continue; }
        QStringList known = PLAIN + settingsOf(engine).values() + base->settings()->getPropertiesKeys();
        for (const CurveSetting &c : CURVE_SETTINGS) for (const QString &f : FOLLOWS.keys()) known << c.plain + "_by_" + f;
        known.removeDuplicates();
        QStringList others = KisPaintOpRegistry::instance()->keys();
        const bool elsewhere = std::any_of(others.begin(), others.end(), [&](const QString &e) { return settingsOf(e).contains(name); });
        check(elsewhere, "there is no brush setting named \"" + name + "\"", closestTo(name, known));
        change.missing(name);
    }
    return w;
}

QJsonObject makeBrush(const QJsonObject &in)
{
    const QString name = in["name"].toString().simplified().replace('_', ' ');
    check(!name.isEmpty() && name.size() <= 80, "a brush needs a name of at most 80 characters");
    check(!name.contains('@') && !name.contains('/'), "the name cannot contain @ or /");
    const KisPaintOpPresetSP base = brushNamed(in["base"].toString());

    check(in["settings"].isObject() || in["settings"].isNull() || in["settings"].isUndefined(), "settings must be an object of names and values");

    Change change;
    change.preset = base->clone().dynamicCast<KisPaintOpPreset>();
    change.engine = base->paintOp().id();
    KisPaintOpSettings *s = change.settings();
    Wanted wanted = sortSettings(in["settings"].toObject(), base, change);

    // Everything that can be refused is tried on a copy first, so a refused call leaves nothing behind.
    const bool newTip = !in["tip"].isNull() && !in["tip"].isUndefined();
    const bool newTexture = !in["texture"].isNull() && !in["texture"].isUndefined();
    const bool height = choiceIn("tip_is", in["tip_is"].isNull() || in["tip_is"].isUndefined() ? QJsonValue("ink") : in["tip_is"], {"ink", "height"}) == "height";
    QVector<QImage> tips;
    if (newTip) {
        QStringList paths;
        for (const auto &p : in["tip"].toArray()) paths << p.toString();
        check(paths.size() >= 1 && paths.size() <= 8, "tip must be a list of 1 to 8 pictures");
        tips = loadTips(paths, height);
    }
    QImage grain;
    if (newTexture) grain = loadPicture(in["texture"].toString()).convertToFormat(QImage::Format_Grayscale8);
    const QString order = wanted.plain.contains("tip_order") ? choiceIn("tip_order", wanted.plain.take("tip_order"), TIP_ORDER.keys()) : QString();
    const int distance = wanted.plain.contains("distance") ? int(numberIn("distance", wanted.plain.take("distance"), 1, 1000000)) : 0;

    const auto applySettings = [&](Change &c) {
        for (auto p = wanted.plain.begin(); p != wanted.plain.end(); ++p) c.setPlain(p.key(), p.value());
        for (const Wanted::Curve &w : wanted.curves) {
            const CurveSetting setting = curveSetting(w.setting, c.engine);
            if (setting.krita.isEmpty()) c.missing(w.name);
            else if (w.setting == "relief" && !heightTip(c.settings())) c.none(w.name, "the tip is not a height map");
            else if (w.setting == "texture_strength" && !c.settings()->getBool("Texture/Pattern/Enabled")) c.none(w.name, "this brush has no texture");
            else c.setCurve(w.name, setting, w.follows, w.curve, distance);
        }
        for (auto k = wanted.krita.begin(); k != wanted.krita.end(); ++k)
            if (k.key() == OLD_STRENGTH) c.none(k.key(), "Krita no longer reads it. Use texture_strength");
            else c.settings()->setProperty(k.key(), kritaValue(k.key(), k.value(), c.settings()->getProperties().value(k.key())));
    };
    Change trial = change;
    trial.preset = base->clone().dynamicCast<KisPaintOpPreset>();
    applySettings(trial);

    const int version = latestVersion(name, KisResourceModel::ShowAllResources) + 1;
    const QString full = QString("%1@%2").arg(name).arg(version);

    if (newTip) {
        if (!withTip(s)) {
            change.missing("tip");
        } else {
            const QByteArray data = tipFile(full, tips, height, TIP_ORDER.value(order, KisParasite::Random));
            change.setTip(import(ResourceType::Brushes, full, tips.size() > 1 ? ".gih" : ".gbr", data).dynamicCast<KisBrush>(), height);
        }
    }
    if (!order.isEmpty() && !(newTip && tips.size() > 1 && withTip(s))) {
        KisImagePipeBrushSP pipe = withTip(s) && withTip(s)->brush() ? withTip(s)->brush()->clone().dynamicCast<KisImagePipeBrush>() : nullptr;
        if (!pipe) {
            change.none("tip_order", "this brush has only one tip");
        } else {
            // The order is part of the tip file, so the base's tips are saved again with another order.
            const bool wasHeight = pipe->brushApplication() == LIGHTNESSMAP;
            KisImagePipeBrushSP file = resourcesInKrita()->source<KisBrush>(ResourceType::Brushes).bestMatch(pipe->md5Sum(), pipe->filename(), "")->clone().dynamicCast<KisImagePipeBrush>();
            KisPipeBrushParasite parasite = file->parasite();
            parasite.selection[0] = TIP_ORDER[order];
            file->setParasite(parasite);
            QBuffer buffer;
            buffer.open(QIODevice::WriteOnly);
            check(file->saveToDevice(&buffer), "Krita could not save the tip");
            change.setTip(import(ResourceType::Brushes, full, ".gih", buffer.data()).dynamicCast<KisBrush>(), wasHeight, true);
        }
    }
    if (newTexture) {
        if (!change.has("Texture/Pattern/Enabled")) {
            change.missing("texture");
        } else {
            QBuffer buffer;
            buffer.open(QIODevice::WriteOnly);
            check(grain.save(&buffer, "PNG"), "Krita could not save the texture");
            change.setTexture(import(ResourceType::Patterns, full, ".png", buffer.data()).dynamicCast<KoPattern>());
        }
    }
    applySettings(change);
    if (distance > 0) {
        bool used = false;
        for (const CurveSetting &c : CURVE_SETTINGS) {
            if (!change.has(c.krita + "Value")) continue;
            KisCurveOptionData option = curvesOf(c, s);
            if (!option.isChecked || !option.useCurve || !option.sensorStruct().sensorDistance.isActive) continue;
            option.sensorStruct().sensorDistance.length = distance;
            option.write(s);
            used = true;
        }
        if (!used) change.none("distance", "no setting of this brush follows the distance");
    }
    // The old smudge engine cannot use a tip with its own light and dark. Krita's window switches in the same way.
    if (change.engine == "colorsmudge" && withTip(s)->brush() && withTip(s)->brush()->brushApplication() != ALPHAMASK)
        s->setProperty("SmudgeRateUseNewEngine", true);

    change.preset->setName(full);
    QBuffer file;
    file.open(QIODevice::WriteOnly);
    check(change.preset->saveToDevice(&file), "Krita could not save the brush");
    const auto made = import(ResourceType::PaintOpPresets, full, ".kpp", file.data()).dynamicCast<KisPaintOpPreset>();
    check(made, "Krita could not read the new brush");
    for (const auto &r : made->linkedResources(resourcesInKrita()))
        check(r.type() != KoResourceLoadResult::FailedLink, "the new brush misses its picture " + r.signature().filename);

    const QJsonObject before = describe(base), after = describe(made);
    QJsonObject changed;
    for (const QString &key : before.keys() + after.keys())
        // Krita adds and drops settings of its own when it saves. They are only news if they were asked for.
        if (before[key] != after[key] && !key.endsWith("brush_definition") && ((before.contains(key) && after.contains(key)) || PLAIN.contains(key.section("_by_", 0, 0)) || key == "tip" || key == "texture" || wanted.krita.contains(key)))
            changed[key] = QJsonArray{before.contains(key) ? before[key] : QJsonValue(), after.contains(key) ? after[key] : QJsonValue()};
    for (const QString &key : in["settings"].toObject().keys()) {
        if (change.noEffect.contains(key)) continue;
        const QString off = wanted.krita.contains(key) ? change.switchedOff(key) : QString();
        if (!off.isEmpty()) change.none(key, off + " is off");
        else if (!changed.contains(key) && after.contains(key)) change.none(key, "the base brush already has this value");
    }
    return {{"name", made->name()}, {"version", version}, {"changed", changed}, {"no_effect", change.noEffect}};
}

QJsonObject presets(const QJsonObject &in)
{
    if (!in["name"].toString().isEmpty()) {
        const KisPaintOpPresetSP preset = brushNamed(in["name"].toString());
        return {{"brush", QJsonObject{{"name", preset->name()}, {"engine", engineName(preset->paintOp().id())}, {"settings", describe(preset)}}}};
    }
    const QStringList words = in["search"].toString().replace('_', ' ').split(' ', Qt::SkipEmptyParts);
    KisResourceModel model(ResourceType::PaintOpPresets);
    QJsonArray found;
    for (int i = 0; i < model.rowCount(); ++i) {
        const QModelIndex row = model.index(i, 0);
        const QString name = model.data(row, Qt::UserRole + KisAbstractResourceModel::Name).toString().replace('_', ' ');
        if (!std::all_of(words.begin(), words.end(), [&](const QString &w) { return name.contains(w, Qt::CaseInsensitive); })) continue;
        const auto preset = model.resourceForIndex(row).dynamicCast<KisPaintOpPreset>();
        if (preset && preset->settings()) found << QJsonObject{{"name", preset->name()}, {"engine", engineName(preset->paintOp().id())}};
    }
    return {{"brushes", found}};
}

// "save" writes a brush with its tips and texture to a file. "load" adds such a file to Krita, unless the brush is there.
QJsonObject brushFile(const QJsonObject &in)
{
    const QString name = in["name"].toString(), path = in["path"].toString();
    QFile file(path);
    if (in["action"].toString() == "save") {
        const KisPaintOpPresetSP preset = brushNamed(name)->clone().dynamicCast<KisPaintOpPreset>();
        check(file.open(QIODevice::WriteOnly) && preset->saveToDevice(&file), "the brush could not be written to a file");
        return {{"name", preset->name()}};
    }
    check(in["action"].toString() == "load", "the action must be save or load");
    if (!KisResourceModel(ResourceType::PaintOpPresets).resourcesForName(name).isEmpty()) return {{"name", name}};
    check(file.open(QIODevice::ReadOnly), "the brush file cannot be read");
    const auto made = import(ResourceType::PaintOpPresets, name, ".kpp", file.readAll()).dynamicCast<KisPaintOpPreset>();
    check(made && made->name() == name, "the brush file holds another brush");
    for (const auto &r : made->linkedResources(resourcesInKrita()))
        check(r.type() != KoResourceLoadResult::FailedLink, "the brush misses its picture " + r.signature().filename);
    return {{"name", name}};
}

char *answer(const char *text, QJsonObject (*f)(const QJsonObject &))
{
    return guarded([&]() -> QJsonObject {
        try {
            const QJsonDocument doc = QJsonDocument::fromJson(text);
            check(doc.isObject(), "the request is not a JSON object");
            return f(doc.object());
        } catch (const Refused &e) {
            QJsonObject out{{"error", QString::fromUtf8(e.what())}};
            if (!e.closest.isEmpty()) out["closest"] = QJsonArray::fromStringList(e.closest);
            return out;
        }
    });
}

} // namespace

CORE_API char *core_brush(const char *text) { return answer(text, makeBrush); }

CORE_API char *core_presets(const char *text) { return answer(text, presets); }

CORE_API char *core_brush_file(const char *text) { return answer(text, brushFile); }
