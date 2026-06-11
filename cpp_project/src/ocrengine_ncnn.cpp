// ncnn PaddleOCR 实现
// ==================================================================
// 说明：本文件提供两个构建模式：
//   1) 默认模式（未定义 VISIONCLICK_WITH_NCNN）：Stub 实现。
//      不会链接 ncnn，所有识别返回空列表。用于项目初次编译/UI 调试。
//   2) 完整模式（定义 VISIONCLICK_WITH_NCNN）：真正调用 ncnn 推理。
//      需要在 CMakeLists.txt 里添加 ncnn 头文件/库，并放置模型文件
//      <modelDir>/ch_ppocr_mobile_v2.0_det.{param,bin}
//      <modelDir>/ch_ppocr_mobile_v2.0_rec.{param,bin}
//      <modelDir>/ppocr_keys_v1.txt
//
// ncnn PaddleOCR 完整推理实现骨架在文件末尾注释中给出，
// 用户在配置好 ncnn 后把注释部分打开（或替换为自己的实现）即可。
// ==================================================================

#include "ocrengine.h"
#include <QDir>
#include <QFile>
#include <QTextStream>
#include <QImage>
#include <mutex>
#include <QDebug>

namespace VisionClick {

namespace {

class NcnnPaddleOcrEngineImpl : public OcrEngine
{
public:
    bool init(const QString& modelDir) override
    {
        std::lock_guard<std::mutex> lk(m_mutex);
        if (m_initialized) return true;

        m_modelDir = QDir::cleanPath(modelDir);
#ifdef VISIONCLICK_WITH_NCNN
        // TODO: 真正的 ncnn 初始化代码，参考文件末尾注释中的骨架
        m_errorMsg.clear();
        m_initialized = true;
#else
        // Stub：仅检查目录是否存在，不加载模型
        if (!QDir(m_modelDir).exists()) {
            m_errorMsg = QStringLiteral("OCR 模型目录不存在: %1").arg(m_modelDir);
            qWarning() << m_errorMsg;
            // 即使目录不存在也不中断运行，只是识别返回空
        }
        m_initialized = true;
#endif
        return m_initialized;
    }

    bool isInitialized() const override { return m_initialized; }

    QList<OcrResult> recognize(const QImage& image) override
    {
        QList<OcrResult> out;
        if (!m_initialized || image.isNull()) return out;

#ifdef VISIONCLICK_WITH_NCNN
        // TODO: 真正的推理调用
#else
        // Stub: 返回空列表
        Q_UNUSED(image);
#endif
        return out;
    }

    QString lastError() const override { return m_errorMsg; }

private:
    mutable std::mutex m_mutex;
    bool m_initialized = false;
    QString m_modelDir;
    QString m_errorMsg;
};

} // namespace

std::unique_ptr<OcrEngine> createNcnnPaddleOcrEngine()
{
    return std::make_unique<NcnnPaddleOcrEngineImpl>();
}

/* =======================================================================
 * ncnn PaddleOCR mobile 完整推理骨架（启用 VISIONCLICK_WITH_NCNN 时参考）
 * =======================================================================
 * 依赖：
 *   - ncnn (>= 20240410，编译时开启 OpenMP)
 *   - 模型文件（需自己下载并放在 models/）：
 *       ch_ppocr_mobile_v2.0_det.param / .bin   (文本检测)
 *       ch_ppocr_mobile_v2.0_rec.param / .bin   (文本识别)
 *       ppocr_keys_v1.txt                       (字典)
 *
 * 推荐下载：PaddleOCR 官方提供的 mobile 模型转换为 ncnn 格式。
 * 可在 GitHub 上搜 "PaddleOCR-ncnn" 或 "ncnn ch_ppocr_mobile" 获取现成转换版本。
 *
 * 伪代码（真实实现请参考 ncnn 官方示例或 PaddleOCR2NCNN 项目）：
 *
 *   #include <net.h>
 *   #include <mat.h>
 *
 *   class NcnnPaddleOcrEngineImpl {
 *       ncnn::Net det_net, rec_net;
 *       QStringList dict;
 *
 *       bool init(const QString& modelDir) {
 *           det_net.opt.num_threads = 4;
 *           det_net.opt.use_vulkan_compute = false;
 *           det_net.load_param((modelDir + "/ch_ppocr_mobile_v2.0_det.param").toStdString().c_str());
 *           det_net.load_model((modelDir + "/ch_ppocr_mobile_v2.0_det.bin").toStdString().c_str());
 *           // 同理 rec_net.load_param / load_model
 *           // 读取 ppocr_keys_v1.txt 到 dict
 *           return true;
 *       }
 *
 *       QList<OcrResult> recognize(const QImage& image) {
 *           // 1) QImage -> ncnn::Mat (RGB)
 *           // 2) det_net 推理 -> 得到多个文本框（四边形）
 *           // 3) 对每个文本框透视校正/裁剪 -> 子图
 *           // 4) rec_net 对每个子图推理 -> 字符序列 + 置信度
 *           // 5) 拼成 OcrResult 列表，按 y 坐标排序后返回
 *       }
 *   };
 * ======================================================================= */

} // namespace VisionClick
