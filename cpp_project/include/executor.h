#ifndef EXECUTOR_H
#define EXECUTOR_H

#include <QThread>
#include <QList>
#include <QString>
#include <QVariantMap>
#include <QRect>
#include <QMutex>
#include <QWaitCondition>

#include "stepdata.h"
#include "ocrengine.h"

namespace VisionClick {

// 执行引擎：在一个独立线程里运行步骤列表，支持开始/暂停/恢复/停止
// 与 Python 版 ExecutorThread 对应

class ExecutorThread : public QThread
{
    Q_OBJECT
public:
    explicit ExecutorThread(QObject* parent = nullptr);
    ~ExecutorThread() override;

    // 设置要执行的步骤列表和全局默认等待毫秒
    void setSteps(const QList<Step>& steps, int globalDelayMs = 100);

    // 注入 OCR 引擎（外部创建，注入进来，不接管所有权
    void setOcrEngine(OcrEngine* engine);

    // 线程控制（线程安全，可在任意线程调用
    void requestStop();
    void requestPause();
    void requestResume();

signals:
    void logMessage(const QString& msg);
    void stepStarted(const QString& name);
    void stepFinished(const QString& name);
    void actionStarted(const QString& type);
    void actionFinished(const QString& type);
    void ocrFailed(const QString& reason);    // OCR 失败（上层可选择停止或继续
    void executionFinished(bool completed);

protected:
    void run() override;

private:
    QList<Step> m_steps;
    int m_globalDelayMs = 100;
    OcrEngine* m_ocr = nullptr;

    QMutex m_mutex;
    QWaitCondition m_wake;
    bool m_stopFlag = false;
    bool m_pauseFlag = false;

    // 执行上下文：OCR 识别结果缓存在这里，供后续 click/input 引用
    QList<OcrResult> m_lastOcrResults;

    // 执行单个 Action
    void executeAction(const Action& action, const Step& step);
    void sleepOrCancel(int ms);

    // 原子操作（各自实现
    void execOcr(const Action& action, const Step& step);
    void execClick(const Action& action, const Step& step);
    void execInput(const Action& action, const Step& step);
    void execCopy();
    void execPaste();
    void execCopyOcrResult();
    void execWait(const Action& action);
};

} // namespace VisionClick

#endif // EXECUTOR_H
