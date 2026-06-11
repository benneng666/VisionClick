#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QList>

#include "stepdata.h"
#include "ocrengine.h"
#include "executor.h"
#include "automation.h"

QT_BEGIN_NAMESPACE
class QListWidget;
class QListWidgetItem;
class QPlainTextEdit;
class QPushButton;
class QComboBox;
class QSpinBox;
class QLineEdit;
class QLabel;
class QGroupBox;
class QFormLayout;
QT_END_NAMESPACE

namespace VisionClick {

// ----------主窗口：左侧步骤列表+参数编辑，右侧按钮栏，底部日志
class MainWindow : public QMainWindow
{
    Q_OBJECT
public:
    MainWindow(QWidget* parent = nullptr);
    ~MainWindow();

private slots:
    // 工具栏按钮
    void onNewFlow();
    void onOpenFlow();
    void onSaveFlow();
    void onStart();
    void onPauseResume();
    void onStop();
    void onPickRegion();     // 点击后鼠标拖拽选区
    void onPickPoint();      // 点击后鼠标点选坐标

    // 步骤列表
    void onAddStep();
    void onDelStep();
    void onStepChanged(int row);

    // 操作列表
    void onAddAction();
    void onDelAction();
    void onActionChanged(int row);

    // 日志
    void appendLog(const QString& msg);

    // 执行完成
    void onExecutionFinished(bool completed);

    // 全局热键回调（C 函数风格，由 HotkeyManager 调用）
    static void hotkeyCallback(void* userData, int hotkeyId);
    void handleHotkey(int hotkeyId);

private:
    void buildUi();
    void loadConfig();
    void saveConfig();

    // 加载/保存 JSON 流程文件
    bool loadFlow(const QString& path);
    bool saveFlow(const QString& path);

    // 把当前步骤列表刷新到 UI
    void refreshStepList();
    void refreshActionList();
    void refreshStepParamsUi(int stepIndex);
    void refreshActionParamsUi(int actionIndex);

    // 当用户修改参数时同步回数据模型
    void syncStepParamsFromUi();
    void syncActionParamsFromUi();

    // ---------- 数据模型（内存中的流程）
    QList<Step> m_steps;
    int m_currentStepIndex = -1;
    int m_currentActionIndex = -1;

    // ---------- UI 控件
    QListWidget*    m_stepList = nullptr;
    QListWidget*    m_actionList = nullptr;
    QPlainTextEdit* m_logView = nullptr;

    // 步骤参数编辑区
    QLineEdit*      m_stepNameEdit = nullptr;
    QSpinBox*       m_stepDelaySpin = nullptr;
    QSpinBox*       m_roiXSpin = nullptr;
    QSpinBox*       m_roiYSpin = nullptr;
    QSpinBox*       m_roiWSpin = nullptr;
    QSpinBox*       m_roiHSpin = nullptr;
    QPushButton*    m_pickRegionBtn = nullptr;

    // 操作参数编辑区
    QComboBox*      m_actionTypeCombo = nullptr;
    QSpinBox*       m_actionDelaySpin = nullptr;
    QFormLayout*    m_actionParamsLayout = nullptr;  // 动态参数区

    // 执行控制按钮
    QPushButton*    m_startBtn = nullptr;
    QPushButton*    m_pauseBtn = nullptr;
    QPushButton*    m_stopBtn = nullptr;
    QLabel*         m_statusLabel = nullptr;

    // ---------- 执行引擎与 OCR
    ExecutorThread* m_executor = nullptr;
    std::unique_ptr<OcrEngine> m_ocr;
    bool m_isPaused = false;

    // ---------- 配置
    int m_globalDelayMs = 100;

    // ---------- 全局热键
    HotkeyManager* m_hotkey = nullptr;
};

} // namespace VisionClick

#endif // MAINWINDOW_H
