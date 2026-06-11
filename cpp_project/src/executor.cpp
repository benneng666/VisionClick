#include "executor.h"
#include "automation.h"

#include <QDebug>
#include <QVariant>
#include <QImage>
#include <QRect>

namespace VisionClick {

ExecutorThread::ExecutorThread(QObject* parent)
    : QThread(parent)
{
}

ExecutorThread::~ExecutorThread()
{
    requestStop();
    if (!isFinished()) {
        m_wake.wakeAll();
        wait(2000);
    }
}

void ExecutorThread::setSteps(const QList<Step>& steps, int globalDelayMs)
{
    QMutexLocker lk(&m_mutex);
    m_steps = steps;
    m_globalDelayMs = globalDelayMs;
}

void ExecutorThread::setOcrEngine(OcrEngine* engine)
{
    m_ocr = engine;
}

void ExecutorThread::requestStop()
{
    QMutexLocker lk(&m_mutex);
    m_stopFlag = true;
    m_pauseFlag = false;
    m_wake.wakeAll();
}

void ExecutorThread::requestPause()
{
    QMutexLocker lk(&m_mutex);
    m_pauseFlag = true;
}

void ExecutorThread::requestResume()
{
    QMutexLocker lk(&m_mutex);
    m_pauseFlag = false;
    m_wake.wakeAll();
}

void ExecutorThread::sleepOrCancel(int ms)
{
    if (ms <= 0) return;
    int elapsed = 0;
    const int step = 20;
    while (elapsed < ms) {
        {
            QMutexLocker lk(&m_mutex);
            if (m_stopFlag) return;
            if (m_pauseFlag) m_wake.wait(&m_mutex, ULONG_MAX);
        }
        int sleepMs = qMin(step, ms - elapsed);
        Automation::sleep(sleepMs);
        elapsed += sleepMs;
    }
}

void ExecutorThread::run()
{
    // 读取一次 steps 的副本，避免与 UI 线程并发
    QList<Step> steps;
    int globalDelayMs = 100;
    {
        QMutexLocker lk(&m_mutex);
        steps = m_steps;
        globalDelayMs = m_globalDelayMs;
        m_stopFlag = false;
        m_pauseFlag = false;
    }

    bool completed = true;

    for (int i = 0; i < steps.size(); ++i) {
        {
            QMutexLocker lk(&m_mutex);
            if (m_stopFlag) { completed = false; break; }
            if (m_pauseFlag) m_wake.wait(&m_mutex, ULONG_MAX);
        }

        const Step& step = steps[i];
        emit stepStarted(step.name);
        emit logMessage(QStringLiteral("开始执行步骤 %1: %2").arg(i + 1).arg(step.name));

        for (int j = 0; j < step.actions.size(); ++j) {
            {
                QMutexLocker lk(&m_mutex);
                if (m_stopFlag) break;
            }
            const Action& action = step.actions[j];
            emit actionStarted(actionTypeToString(action.type));
            emit logMessage(QStringLiteral("  执行操作 %1: %2")
                                .arg(j + 1).arg(actionTypeToString(action.type)));

            try {
                executeAction(action, step);
            } catch (const std::exception& e) {
                emit logMessage(QStringLiteral("  操作异常: %1").arg(e.what()));
                emit ocrFailed(QString::fromUtf8(e.what()));
                // 停止
                completed = false;
                requestStop();
                break;
            }

            emit actionFinished(actionTypeToString(action.type));
            sleepOrCancel(action.delayAfterMs > 0 ? action.delayAfterMs : globalDelayMs);
        }

        {
            QMutexLocker lk(&m_mutex);
            if (m_stopFlag) { completed = false; break; }
        }

        emit stepFinished(step.name);
        emit logMessage(QStringLiteral("步骤完成: %1").arg(step.name));
        sleepOrCancel(step.delayAfterStepMs > 0 ? step.delayAfterStepMs : globalDelayMs);
    }

    emit executionFinished(completed);
}

// -------- 单个 Action 分发 --------
void ExecutorThread::executeAction(const Action& action, const Step& step)
{
    switch (action.type) {
        case ActionType::OCR:            execOcr(action, step); break;
        case ActionType::CLICK:          execClick(action, step); break;
        case ActionType::INPUT:          execInput(action, step); break;
        case ActionType::COPY:           execCopy(); break;
        case ActionType::PASTE:          execPaste(); break;
        case ActionType::COPY_OCR_RESULT:execCopyOcrResult(); break;
        case ActionType::WAIT:           execWait(action); break;
    }
}

// --- OCR ---
void ExecutorThread::execOcr(const Action& action, const Step& step)
{
    if (!m_ocr) {
        emit logMessage("OCR 引擎未初始化");
        m_lastOcrResults.clear();
        return;
    }

    QString scope = action.params.value("scope", "region").toString();
    QRect roi;
    if (scope == "fullscreen" || !step.hasRoi()) {
        roi = Automation::screenGeometry();
    } else {
        roi = step.roiRect();
    }

    QImage img = Automation::screenshot(roi);
    if (img.isNull()) {
        emit logMessage("截图失败，OCR 跳过");
        m_lastOcrResults.clear();
        return;
    }

    emit logMessage(QStringLiteral("OCR 识别区域: (%1,%2)-(%3,%4)")
                        .arg(roi.x()).arg(roi.y()).arg(roi.width()).arg(roi.height()));

    m_lastOcrResults = m_ocr->recognize(img);

    // 把 box 坐标从 ROI 内偏移换算到屏幕坐标
    for (OcrResult& r : m_lastOcrResults) {
        for (QPoint& p : r.box) { p += roi.topLeft(); }
    }

    emit logMessage(QStringLiteral("OCR 识别到 %1 行").arg(m_lastOcrResults.size()));
    for (const OcrResult& r : m_lastOcrResults) {
        emit logMessage(QStringLiteral("  - \"%1\"  置信度=%2  中心=(%3,%4)")
                            .arg(r.text).arg(r.confidence, 0, 'f', 2)
                            .arg(r.center().x()).arg(r.center().y()));
    }
}

// --- Click ---
void ExecutorThread::execClick(const Action& action, const Step& step)
{
    QString targetSource = action.params.value("target_source", "region_center").toString();
    QString clickType    = action.params.value("click_type", "single").toString();
    int longPressMs      = action.params.value("long_press_ms", 1000).toInt();

    int x = 0, y = 0;

    if (targetSource == "absolute") {
        x = action.params.value("x", 0).toInt();
        y = action.params.value("y", 0).toInt();
    } else if (targetSource == "ocr_result") {
        // 点击 OCR 结果第一条的中心；如果有 text_match 则匹配文本
        QString textMatch = action.params.value("text_match").toString();
        if (!m_lastOcrResults.isEmpty()) {
            const OcrResult* target = &m_lastOcrResults.first();
            if (!textMatch.isEmpty()) {
                for (const OcrResult& r : m_lastOcrResults) {
                    if (r.text.contains(textMatch)) { target = &r; break; }
                }
            }
            x = target->center().x();
            y = target->center().y();
        } else {
            emit logMessage("无 OCR 结果可用，改为区域中心");
            if (step.hasRoi()) { QPoint c = step.roiRect().center(); x = c.x(); y = c.y(); }
        }
    } else { // region_center
        if (step.hasRoi()) { QPoint c = step.roiRect().center(); x = c.x(); y = c.y(); }
        else { QRect s = Automation::screenGeometry(); x = s.center().x(); y = s.center().y(); }
    }

    // 滑动
    if (clickType == "slide") {
        int ex = action.params.value("end_x", x).toInt();
        int ey = action.params.value("end_y", y).toInt();
        int duration = action.params.value("duration_ms", 500).toInt();
        emit logMessage(QStringLiteral("  滑动: (%1,%2) -> (%3,%4)").arg(x).arg(y).arg(ex).arg(ey));
        Automation::slide(x, y, ex, ey, duration);
    } else {
        emit logMessage(QStringLiteral("  点击: (%1,%2) type=%3").arg(x).arg(y).arg(clickType));
        Automation::click(x, y, clickType, longPressMs);
    }
}

// --- Input ---
void ExecutorThread::execInput(const Action& action, const Step& step)
{
    QString inputPosition = action.params.value("input_position", "region_center").toString();
    QString textSource    = action.params.value("text_source", "custom").toString();

    // 1) 定位并点击焦点
    int x = 0, y = 0;
    if (inputPosition == "absolute") {
        x = action.params.value("x", 0).toInt();
        y = action.params.value("y", 0).toInt();
    } else if (inputPosition == "ocr_result" && !m_lastOcrResults.isEmpty()) {
        x = m_lastOcrResults.first().center().x();
        y = m_lastOcrResults.first().center().y();
    } else {
        if (step.hasRoi()) { QPoint c = step.roiRect().center(); x = c.x(); y = c.y(); }
        else { QRect s = Automation::screenGeometry(); x = s.center().x(); y = s.center().y(); }
    }
    Automation::click(x, y, "single");
    Automation::sleep(100);

    // 2) 输入文本
    QString text;
    if (textSource == "clipboard") {
        text = Automation::clipboardGetText();
    } else if (textSource == "ocr_result") {
        for (const OcrResult& r : m_lastOcrResults) text += r.text + " ";
    } else {
        text = action.params.value("text").toString();
    }

    emit logMessage(QStringLiteral("  输入文本: \"%1\"").arg(text.left(40)));
    if (!text.isEmpty()) Automation::writeText(text, 50);
}

// --- Copy ---
void ExecutorThread::execCopy()
{
    emit logMessage("  复制当前选区到剪贴板 (Ctrl+C)");
    Automation::copySelection();
    Automation::sleep(150);
    emit logMessage(QStringLiteral("  剪贴板内容: \"%1\"").arg(Automation::clipboardGetText().left(60)));
}

// --- Paste ---
void ExecutorThread::execPaste()
{
    emit logMessage("  粘贴剪贴板内容 (Ctrl+V)");
    Automation::pasteClipboard();
}

// --- Copy OCR result ---
void ExecutorThread::execCopyOcrResult()
{
    QString all;
    for (const OcrResult& r : m_lastOcrResults) all += r.text + "\n";
    emit logMessage(QStringLiteral("  复制 OCR 结果到剪贴板 (%1 行)").arg(m_lastOcrResults.size()));
    Automation::clipboardSetText(all);
}

// --- Wait ---
void ExecutorThread::execWait(const Action& action)
{
    int ms = action.params.value("ms", 1000).toInt();
    emit logMessage(QStringLiteral("  等待 %1 ms").arg(ms));
    sleepOrCancel(ms);
}

} // namespace VisionClick
