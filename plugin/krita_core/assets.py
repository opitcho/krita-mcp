# SPDX-License-Identifier: GPL-3.0-or-later
"""Pictures and masks that strokes need to be painted again. They are kept in the .kra by their checksum."""
import hashlib
import os
import tempfile

from . import store
from .common import strokes as st
from .errors import ToolError

LARGEST = 200_000_000       # bytes of one file
_folder = None


def keep(doc, data):
    """Put a file in the drawing, once. Returns its checksum."""
    if len(data) > LARGEST:
        raise ToolError(f"The picture is too large to keep in the drawing. The most is {LARGEST // 1_000_000} MB.")
    checksum = hashlib.sha1(data).hexdigest()
    if store.read(doc, st.image_key(checksum)) is None:
        store.write(doc, st.image_key(checksum), data)
    return checksum


def keep_file(doc, path):
    with open(path, "rb") as f:
        return keep(doc, f.read(LARGEST + 1))


def has(doc, checksum):
    return isinstance(checksum, str) and st.image_key(checksum) in doc.annotationTypes()


def _path(name):
    """A file in a folder of this Krita. The library reads pictures from files."""
    global _folder
    if _folder is None or not os.path.isdir(_folder):
        _folder = tempfile.mkdtemp(prefix="krita-core-images-")
    return os.path.join(_folder, name + ".png")


def file(doc, checksum):
    """The kept picture as a file."""
    path = _path(str(checksum))
    if not os.path.isfile(path):
        data = store.read(doc, st.image_key(checksum)) if isinstance(checksum, str) else None
        if data is None:
            raise ToolError(f"The picture {checksum} of this section is missing in the file.")
        with open(path, "wb") as f:
            f.write(data)
    return path


def _save(image):
    """Write a QImage to a new file. Returns its bytes."""
    path = _path("new")
    if not image.save(path, "PNG", 80):
        raise ToolError("A picture could not be written to the temporary folder.")
    with open(path, "rb") as f:
        return f.read()


def _load(path):
    from PyQt5.QtGui import QImage
    image = QImage(path)
    if image.isNull():
        raise ToolError("A picture of this section cannot be read.")
    return image


def _transform(rows):
    """Three rows of three numbers as a QTransform, which multiplies from the other side."""
    from PyQt5.QtGui import QTransform
    return QTransform(*(rows[row][column] for column in range(3) for row in range(3)))


def rows_of(matrix):
    a, b, c, d, e, f = matrix
    return [[a, c, e], [b, d, f], [0, 0, 1]]


def mask_file(doc, stroke):
    """The mask a stroke was painted through, at the place where it is now. None if it had none."""
    if not stroke.get("inside"):
        return None
    if not stroke.get("inside_matrix"):
        return file(doc, stroke["inside"])
    name = hashlib.sha1(f"{stroke['inside']} {stroke['inside_matrix']}".encode()).hexdigest()
    path = _path(name)
    if not os.path.isfile(path):
        _moved_mask(_load(file(doc, stroke["inside"])), rows_of(stroke["inside_matrix"])).save(path, "PNG", 80)
    return path


def _moved_mask(mask, rows):
    """White, which paints nothing, comes in from outside."""
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QImage, QPainter
    moved = QImage(mask.size(), QImage.Format_RGB32)
    moved.fill(Qt.white)
    painter = QPainter(moved)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.setTransform(_transform(rows))
    painter.drawImage(0, 0, mask)
    painter.end()
    return moved.convertToFormat(QImage.Format_Grayscale8)


def fitted_mask(doc, stroke, rows):
    """For four corners: a new mask, because perspective does not fit in a matrix of six numbers."""
    return keep(doc, _save(_moved_mask(_load(mask_file(doc, stroke)), rows)))


def both_masks(doc, one, other):
    """A mask that is dark only where both are. Both are files."""
    from PyQt5.QtGui import QImage, QPainter
    result = _load(one).convertToFormat(QImage.Format_RGB32)
    painter = QPainter(result)
    painter.setCompositionMode(QPainter.CompositionMode_Lighten)
    painter.drawImage(0, 0, _load(other).convertToFormat(QImage.Format_RGB32))
    painter.end()
    return keep(doc, _save(result.convertToFormat(QImage.Format_Grayscale8)))


def fitted_picture(path, rows, canvas):
    """A picture in perspective. Returns (bytes of a PNG, [x, y], [width, height]). `rows` maps its pixels to the drawing."""
    from PyQt5.QtCore import QRectF, Qt
    from PyQt5.QtGui import QImage, QPainter
    image, transform = _load(path), _transform(rows)
    place = transform.mapRect(QRectF(image.rect())).toAlignedRect()
    limit = max(canvas[2], canvas[3]) * 4
    if place.width() > limit or place.height() > limit or place.isEmpty():
        raise ToolError("The corners are too far apart, or too close together, for a picture in this section.")
    result = QImage(place.size(), QImage.Format_ARGB32_Premultiplied)
    result.fill(Qt.transparent)
    painter = QPainter(result)
    painter.setRenderHints(QPainter.SmoothPixmapTransform | QPainter.Antialiasing)
    painter.translate(-place.x(), -place.y())
    painter.setTransform(transform, True)
    painter.drawImage(0, 0, image)
    painter.end()
    return _save(result.convertToFormat(QImage.Format_ARGB32)), [place.x(), place.y()], [place.width(), place.height()]


def pixels_file(node):
    """The pixels of a layer as a picture file, and its place. For layers without stored strokes."""
    from PyQt5.QtGui import QImage
    if node.colorModel() != "RGBA" or node.colorDepth() != "U8":
        raise ToolError("This layer has no stored strokes, and its colours are not RGB with 8 bits, so it cannot be moved with edit.")
    box = node.bounds()
    data = bytes(node.pixelData(box.x(), box.y(), box.width(), box.height()))
    image = QImage(data, box.width(), box.height(), box.width() * 4, QImage.Format_ARGB32)
    name = hashlib.sha1(data).hexdigest()
    if not image.save(_path(name), "PNG", 80):
        raise ToolError("The pixels of the layer could not be written to the temporary folder.")
    return _path(name), [box.x(), box.y()]


def times(second, first):
    """Two matrices of three rows as one: `first` and then `second`."""
    return [[sum(second[i][k] * first[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def is_mask_of(path, width, height):
    image = _load(path)
    return image.width() == width and image.height() == height



def temporary(data):
    """Bytes as a file for one job, not kept in the drawing."""
    path = _path(hashlib.sha1(data).hexdigest())
    with open(path, "wb") as f:
        f.write(data)
    return path


# ---- masks of Krita ----

def selection_from(path):
    """A Selection from a grey picture. Dark means selected."""
    from PyQt5.QtGui import QImage
    image = _load(path).convertToFormat(QImage.Format_Grayscale8)
    image.invertPixels()
    return _selection(image, 0, 0)


def _selection(image, x, y):
    """A Selection from a grey picture in which light means selected."""
    from krita import Selection
    bits, width = image.constBits(), image.width()
    bits.setsize(image.byteCount())
    data, row = bytes(bits), image.bytesPerLine()       # Qt adds bytes at the end of a row
    data = b"".join(data[i * row:i * row + width] for i in range(image.height()))
    made = Selection()
    made.setPixelData(data, x, y, width, image.height())
    return made


def moved_selection(old, rows, canvas):
    """A copy of a Selection that is moved in the same way as the paint under it."""
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QImage, QPainter
    x, y, width, height = canvas
    data = bytes(old.pixelData(x, y, width, height))
    before = QImage(data, width, height, width, QImage.Format_Grayscale8)
    after = QImage(width, height, QImage.Format_RGB32)
    after.fill(Qt.black)
    painter = QPainter(after)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.setTransform(_transform(rows))
    painter.drawImage(0, 0, before)
    painter.end()
    return _selection(after.convertToFormat(QImage.Format_Grayscale8), x, y)
