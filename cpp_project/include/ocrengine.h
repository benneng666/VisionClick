#ifndef OCRENGINE_H
#define OCRENGINE_H

#include <QImage>
#include <QString>
#include <QList>
#include <QPoint>
#include <QRect>
#include <QString>
#include <memory>

namespace VisionClick {

// OCR 单条识别结果：四边形包围盒
struct OcrResult {
    QList<QPoint> box;   // 四边形四个角点（左上/任意顺序由具体实现填充
    QString text;
    float confidence = 0.0f;

    // 辅助：返回包围盒的最小外接矩形
    QRect boundingRect() const;
    // 辅助：返回包围盒中心
    QPoint center() const;
};

// -------- OcrEngine 抽象接口：上层业务只依赖这个接口，不依赖具体实现（ncnn/其它）
class OcrEngine
{
public:
    virtual ~OcrEngine() = default;

    // 初始化（可多次调用；实现内部应保证仅首次调用后才真正初始化
    virtual bool init(const QString& modelDir) = 0;

    // 是否已初始化
    virtual bool isInitialized() const = 0;

    // 对整张图做 OCR，返回按阅读顺序排序后的结果列表
    virtual QList<OcrResult> recognize(const QImage& image) = 0;

    // 错误信息（初始化/识别失败时可读取
    virtual QString lastError() const = 0;
};

// 工厂：创建一个基于 ncnn + PaddleOCR mobile 的默认实现
// 调用者接管所有权
std::unique_ptr<OcrEngine> createNcnnPaddleOcrEngine();

} // namespace VisionClick

#endif // OCRENGINE_H
