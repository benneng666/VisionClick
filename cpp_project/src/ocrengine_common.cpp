#include "ocrengine.h"
#include <algorithm>

namespace VisionClick {

QRect OcrResult::boundingRect() const
{
    if (box.isEmpty()) return QRect();
    int minX = box[0].x(), maxX = box[0].x();
    int minY = box[0].y(), maxY = box[0].y();
    for (const QPoint& p : box) {
        if (p.x() < minX) minX = p.x();
        if (p.x() > maxX) maxX = p.x();
        if (p.y() < minY) minY = p.y();
        if (p.y() > maxY) maxY = p.y();
    }
    return QRect(minX, minY, maxX - minX + 1, maxY - minY + 1);
}

QPoint OcrResult::center() const
{
    QRect r = boundingRect();
    return r.center();
}

} // namespace VisionClick
