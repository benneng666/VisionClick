#include "mainwindow.h"

#include <QApplication>
#include <QWidget>
#include <QVBoxLayout>
#include <QHBoxLayout>
#include <QSplitter>
#include <QGroupBox>
#include <QToolBar>
#include <QMenuBar>
#include <QStatusBar>
#include <QListWidget>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QComboBox>
#include <QSpinBox>
#include <QLineEdit>
#include <QLabel>
#include <QFormLayout>
#include <QMessageBox>
#include <QFileDialog>
#include <QJsonDocument>
#include <QJsonArray>
#include <QJsonObject>
#include <QFile>
#include <QTimer>
#include <QDateTime>
#include <QInputDialog>
#include <QScreen>
#include <QWindow>
#include <QPainter>
#include <QKeyEvent>
#include <QDialog>
#include <QGuiApplication>

#include <memory>

namespace VisionClick {

// ======================================================================
// 一个全屏半透明遮罩窗口：用于 选区域 / 选点
// ======================================================================
class RegionPickDialog : public QDialog
{
public:
    enum Mode { REGION, POINT };

    explicit RegionPickDialog(Mode mode, QWidget* parent = nullptr)
        : QDialog(parent), m_mode(mode)
    {
        setWindowFlags(Qt::FramelessWindowHint | Qt::Tool | Qt::WindowStaysOnTopHint);
        setAttribute(Qt::WA_TranslucentBackground, true);
        setCursor(Qt::CrossCursor);

        // 铺满主屏
        QScreen* screen = QGuiApplication::primaryScreen();
        if (screen) {
            m_screenGeometry = screen->geometry();
            setGeometry(m_screenGeometry);
        }
        m_startPoint = QPoint(-1, -1);
    }

    QRect selectedRegion() const { return m_selected; }
    QPoint selectedPoint() const { return m_selected.topLeft(); }

protected:
    void paintEvent(QPaintEvent*) override
    {
        QPainter p(this);
        p.fillRect(rect(), QColor(0, 0, 0, 100));  // 半透明黑

        if (m_mode == REGION && m_startPoint.x() >= 0 && !m_currentPoint.isNull()) {
            QRect r = QRect(m_startPoint, m_currentPoint).normalized();
            p.fillRect(r, QColor(255, 255, 255, 60));
            p.setPen(QPen(QColor(255, 120, 0), 2));
            p.drawRect(r);
            p.setPen(Qt::white);
            p.drawText(r.topLeft() + QPoint(4, 16),
                       QStringLiteral("(%1,%2) %3x%4 (回车确认, Esc取消)")
                           .arg(r.x()).arg(r.y()).arg(r.width()).arg(r.height()));
        } else if (m_mode == POINT) {
            p.setPen(Qt::white);
            p.drawText(20, 30, QStringLiteral("点击鼠标左键选择坐标点, Esc 取消"));
        }
    }

    void mousePressEvent(QMouseEvent* e) override
    {
        if (e->button() != Qt::LeftButton) return;
        if (m_mode == REGION) {
            m_startPoint = e->pos();
            m_currentPoint = e->pos();
            update();
        } else {
            m_selected = QRect(e->pos(), QSize(1, 1));
            accept();
        }
    }

    void mouseMoveEvent(QMouseEvent* e) override
    {
        if (m_mode == REGION) {
            m_currentPoint = e->pos();
            update();
        }
    }

    void mouseReleaseEvent(QMouseEvent* e) override
    {
        if (m_mode == REGION && e->button() == Qt::LeftButton) {
            m_selected = QRect(m_startPoint, e->pos()).normalized();
            if (m_selected.width() > 2 && m_selected.height() > 2) accept();
        }
    }

    void keyPressEvent(QKeyEvent* e) override
    {
        if (e->key() == Qt::Key_Escape) reject();
        else if (e->key() == Qt::Key_Return || e->key() == Qt::Key_Enter) {
            if (m_mode == REGION && m_startPoint.x() >= 0) {
                m_selected = QRect(m_startPoint, m_currentPoint).normalized();
                accept();
            }
        }
    }

private:
    Mode m_mode;
    QRect m_screenGeometry;
    QPoint m_startPoint;
    QPoint m_currentPoint;
    QRect m_selected;
};

// ======================================================================
// MainWindow
// ======================================================================

MainWindow::MainWindow(QWidget* parent)
    : QMainWindow(parent)
{
    setWindowTitle(QStringLiteral("VisionClick - 桌面自动化编排 (C++/Qt 版)"));
    resize(1100, 720);

    // 初始化 OCR
    m_ocr = createNcnnPaddleOcrEngine();
    m_ocr->init(QApplication::applicationDirPath() + "/models");

    buildUi();
    loadConfig();

    // 默认添加一个空步骤，便于用户看到界面结构
    if (m_steps.isEmpty()) onAddStep();

    // 全局热键
    m_hotkey = new HotkeyManager;
    bool ok = m_hotkey->install(&MainWindow::hotkeyCallback, this);
    if (!ok) {
        appendLog(QStringLiteral("警告: 全局热键 (F1/F2) 注册失败，可能被其它程序占用"));
    } else {
        appendLog(QStringLiteral("已注册全局热键: F1 = 开始/暂停切换, F2 = 停止"));
    }

    appendLog(QStringLiteral("VisionClick C++ 版已就绪。OCR 引擎状态: %1")
                  .arg(m_ocr->isInitialized() ? "OK" : "Stub"));
}

MainWindow::~MainWindow()
{
    if (m_executor && m_executor->isRunning()) {
        m_executor->requestStop();
        m_executor->wait(2000);
    }
    if (m_hotkey) {
        m_hotkey->uninstall();
        delete m_hotkey;
    }
    saveConfig();
}

// ------------------------- 构建 UI -------------------------
void MainWindow::buildUi()
{
    // 顶部工具栏
    QToolBar* tb = addToolBar("main");
    tb->setMovable(false);
    tb->addAction(QStringLiteral("新建流程"), this, &MainWindow::onNewFlow);
    tb->addAction(QStringLiteral("打开..."), this, &MainWindow::onOpenFlow);
    tb->addAction(QStringLiteral("保存"), this, &MainWindow::onSaveFlow);
    tb->addSeparator();
    m_startBtn = tb->addAction(QStringLiteral("▶ 开始 (F1)"), this, &MainWindow::onStart);
    m_pauseBtn = tb->addAction(QStringLiteral("⏸ 暂停/继续 (F1)"), this, &MainWindow::onPauseResume);
    m_stopBtn  = tb->addAction(QStringLiteral("⏹ 停止 (F2)"), this, &MainWindow::onStop);
    tb->addSeparator();
    tb->addAction(QStringLiteral("选区域"), this, &MainWindow::onPickRegion);
    tb->addAction(QStringLiteral("选点"), this, &MainWindow::onPickPoint);

    // 中央：左右分栏
    QWidget* center = new QWidget(this);
    setCentralWidget(center);
    QVBoxLayout* mainLayout = new QVBoxLayout(center);
    mainLayout->setContentsMargins(6, 6, 6, 6);

    QSplitter* splitter = new QSplitter(Qt::Horizontal, this);
    mainLayout->addWidget(splitter, 1);

    // -------- 左：步骤列表 + 参数 --------
    QWidget* left = new QWidget;
    QVBoxLayout* leftLayout = new QVBoxLayout(left);
    leftLayout->setContentsMargins(0, 0, 0, 0);

    QGroupBox* stepListBox = new QGroupBox(QStringLiteral("步骤列表"));
    QVBoxLayout* stepBoxLayout = new QVBoxLayout(stepListBox);
    m_stepList = new QListWidget;
    stepBoxLayout->addWidget(m_stepList, 1);
    QHBoxLayout* stepBtns = new QHBoxLayout;
    QPushButton* addStepBtn = new QPushButton(QStringLiteral("+ 新增步骤"));
    QPushButton* delStepBtn = new QPushButton(QStringLiteral("- 删除步骤"));
    connect(addStepBtn, &QPushButton::clicked, this, &MainWindow::onAddStep);
    connect(delStepBtn, &QPushButton::clicked, this, &MainWindow::onDelStep);
    stepBtns->addWidget(addStepBtn);
    stepBtns->addWidget(delStepBtn);
    stepBoxLayout->addLayout(stepBtns);
    leftLayout->addWidget(stepListBox, 1);

    // 步骤参数
    QGroupBox* stepParamBox = new QGroupBox(QStringLiteral("步骤参数"));
    QFormLayout* sp = new QFormLayout(stepParamBox);
    m_stepNameEdit = new QLineEdit;
    m_stepDelaySpin = new QSpinBox; m_stepDelaySpin->setRange(0, 60000); m_stepDelaySpin->setSuffix(" ms");
    QHBoxLayout* roiRow = new QHBoxLayout;
    m_roiXSpin = new QSpinBox; m_roiXSpin->setRange(-32768, 32768); m_roiXSpin->setPrefix("x:");
    m_roiYSpin = new QSpinBox; m_roiYSpin->setRange(-32768, 32768); m_roiYSpin->setPrefix("y:");
    m_roiWSpin = new QSpinBox; m_roiWSpin->setRange(0, 32768);       m_roiWSpin->setPrefix("w:");
    m_roiHSpin = new QSpinBox; m_roiHSpin->setRange(0, 32768);       m_roiHSpin->setPrefix("h:");
    roiRow->addWidget(m_roiXSpin); roiRow->addWidget(m_roiYSpin);
    roiRow->addWidget(m_roiWSpin); roiRow->addWidget(m_roiHSpin);
    m_pickRegionBtn = new QPushButton(QStringLiteral("选区域"));
    roiRow->addWidget(m_pickRegionBtn);
    sp->addRow(QStringLiteral("名称: "), m_stepNameEdit);
    sp->addRow(QStringLiteral("步骤后延迟: "), m_stepDelaySpin);
    sp->addRow(QStringLiteral("ROI: "), roiRow);
    leftLayout->addWidget(stepParamBox, 0);

    // 信号关联（参数变化 -> 同步到数据模型）
    auto sync = [this]() { syncStepParamsFromUi(); };
    connect(m_stepNameEdit, &QLineEdit::editingFinished, this, sync);
    connect(m_stepDelaySpin, QOverload<int>::of(&QSpinBox::valueChanged), this, sync);
    connect(m_roiXSpin, QOverload<int>::of(&QSpinBox::valueChanged), this, sync);
    connect(m_roiYSpin, QOverload<int>::of(&QSpinBox::valueChanged), this, sync);
    connect(m_roiWSpin, QOverload<int>::of(&QSpinBox::valueChanged), this, sync);
    connect(m_roiHSpin, QOverload<int>::of(&QSpinBox::valueChanged), this, sync);
    connect(m_pickRegionBtn, &QPushButton::clicked, this, &MainWindow::onPickRegion);

    connect(m_stepList, &QListWidget::currentRowChanged, this, &MainWindow::onStepChanged);

    // -------- 右：操作列表 + 参数 + 日志 --------
    QWidget* right = new QWidget;
    QVBoxLayout* rightLayout = new QVBoxLayout(right);
    rightLayout->setContentsMargins(0, 0, 0, 0);

    QGroupBox* actBox = new QGroupBox(QStringLiteral("操作列表 (当前步骤的操作)"));
    QVBoxLayout* actBoxLayout = new QVBoxLayout(actBox);
    m_actionList = new QListWidget;
    actBoxLayout->addWidget(m_actionList, 1);
    QHBoxLayout* actBtns = new QHBoxLayout;
    QPushButton* addActBtn = new QPushButton(QStringLiteral("+ 新增操作"));
    QPushButton* delActBtn = new QPushButton(QStringLiteral("- 删除操作"));
    connect(addActBtn, &QPushButton::clicked, this, &MainWindow::onAddAction);
    connect(delActBtn, &QPushButton::clicked, this, &MainWindow::onDelAction);
    actBtns->addWidget(addActBtn);
    actBtns->addWidget(delActBtn);
    actBoxLayout->addLayout(actBtns);
    rightLayout->addWidget(actBox, 1);

    // 操作参数编辑区
    QGroupBox* actParamBox = new QGroupBox(QStringLiteral("操作参数"));
    QFormLayout* ap = new QFormLayout(actParamBox);
    m_actionTypeCombo = new QComboBox;
    m_actionTypeCombo->addItem("ocr", int(ActionType::OCR));
    m_actionTypeCombo->addItem("click", int(ActionType::CLICK));
    m_actionTypeCombo->addItem("input", int(ActionType::INPUT));
    m_actionTypeCombo->addItem("copy", int(ActionType::COPY));
    m_actionTypeCombo->addItem("paste", int(ActionType::PASTE));
    m_actionTypeCombo->addItem("copy_ocr_result", int(ActionType::COPY_OCR_RESULT));
    m_actionTypeCombo->addItem("wait", int(ActionType::WAIT));
    m_actionDelaySpin = new QSpinBox; m_actionDelaySpin->setRange(0, 60000); m_actionDelaySpin->setSuffix(" ms");
    ap->addRow(QStringLiteral("类型: "), m_actionTypeCombo);
    ap->addRow(QStringLiteral("操作后延迟: "), m_actionDelaySpin);

    // 动态参数区容器
    QWidget* dyn = new QWidget;
    m_actionParamsLayout = new QFormLayout(dyn);
    m_actionParamsLayout->setContentsMargins(0, 0, 0, 0);
    actBoxLayout->addWidget(dyn, 0);

    auto syncAct = [this]() { syncActionParamsFromUi(); };
    connect(m_actionTypeCombo, QOverload<int>::of(&QComboBox::currentIndexChanged), this, [this, syncAct]() {
        refreshActionParamsUi(m_actionList->currentRow()); syncAct();
    });
    connect(m_actionDelaySpin, QOverload<int>::of(&QSpinBox::valueChanged), this, syncAct);
    connect(m_actionList, &QListWidget::currentRowChanged, this, &MainWindow::onActionChanged);

    rightLayout->addWidget(actParamBox, 0);

    // 日志
    QGroupBox* logBox = new QGroupBox(QStringLiteral("执行日志"));
    QVBoxLayout* logLayout = new QVBoxLayout(logBox);
    m_logView = new QPlainTextEdit;
    m_logView->setReadOnly(true);
    m_logView->setMaximumBlockCount(5000);
    logLayout->addWidget(m_logView);
    rightLayout->addWidget(logBox, 1);

    splitter->addWidget(left);
    splitter->addWidget(right);
    splitter->setStretchFactor(0, 2);
    splitter->setStretchFactor(1, 3);

    // 状态栏
    m_statusLabel = new QLabel(QStringLiteral("就绪"));
    statusBar()->addWidget(m_statusLabel);

    // 执行引擎
    m_executor = new ExecutorThread(this);
    m_executor->setOcrEngine(m_ocr.get());
    connect(m_executor, &ExecutorThread::logMessage, this, &MainWindow::appendLog);
    connect(m_executor, &ExecutorThread::stepStarted, this, [this](const QString& name){
        m_statusLabel->setText(QStringLiteral("执行中: %1").arg(name));
    });
    connect(m_executor, &ExecutorThread::executionFinished, this, &MainWindow::onExecutionFinished);
}

// ------------------------- 流程 JSON 读写 -------------------------
bool MainWindow::loadFlow(const QString& path)
{
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return false;
    QJsonDocument doc = QJsonDocument::fromJson(f.readAll());
    if (!doc.isArray()) return false;
    m_steps = stepsFromJson(doc.array());
    refreshStepList();
    if (!m_steps.isEmpty()) { m_stepList->setCurrentRow(0); }
    appendLog(QStringLiteral("已加载流程, 共 %1 个步骤").arg(m_steps.size()));
    return true;
}

bool MainWindow::saveFlow(const QString& path)
{
    QFile f(path);
    if (!f.open(QIODevice::WriteOnly)) return false;
    QJsonDocument doc(stepsToJson(m_steps));
    f.write(doc.toJson());
    appendLog(QStringLiteral("流程已保存到: %1").arg(path));
    return true;
}

// ------------------------- 步骤 / 操作 UI 刷新 -------------------------
void MainWindow::refreshStepList()
{
    m_stepList->blockSignals(true);
    m_stepList->clear();
    for (int i = 0; i < m_steps.size(); ++i) {
        m_stepList->addItem(QStringLiteral("步骤 %1: %2").arg(i + 1).arg(m_steps[i].name));
    }
    m_stepList->blockSignals(false);
    if (m_steps.isEmpty()) {
        refreshActionList();
        refreshStepParamsUi(-1);
        refreshActionParamsUi(-1);
    }
}

void MainWindow::refreshActionList()
{
    m_actionList->blockSignals(true);
    m_actionList->clear();
    if (m_currentStepIndex >= 0 && m_currentStepIndex < m_steps.size()) {
        const Step& s = m_steps[m_currentStepIndex];
        for (int i = 0; i < s.actions.size(); ++i) {
            m_actionList->addItem(QStringLiteral("操作 %1: %2")
                                      .arg(i + 1).arg(actionTypeToString(s.actions[i].type)));
        }
    }
    m_actionList->blockSignals(false);
}

void MainWindow::refreshStepParamsUi(int stepIndex)
{
    bool block = m_stepNameEdit->blockSignals(true);
    (void)block;
    m_stepNameEdit->blockSignals(true);
    m_stepDelaySpin->blockSignals(true);
    m_roiXSpin->blockSignals(true);
    m_roiYSpin->blockSignals(true);
    m_roiWSpin->blockSignals(true);
    m_roiHSpin->blockSignals(true);

    if (stepIndex < 0 || stepIndex >= m_steps.size()) {
        m_stepNameEdit->clear();
        m_stepDelaySpin->setValue(0);
        m_roiXSpin->setValue(0); m_roiYSpin->setValue(0);
        m_roiWSpin->setValue(0); m_roiHSpin->setValue(0);
    } else {
        const Step& s = m_steps[stepIndex];
        m_stepNameEdit->setText(s.name);
        m_stepDelaySpin->setValue(s.delayAfterStepMs);
        m_roiXSpin->setValue(s.roiX); m_roiYSpin->setValue(s.roiY);
        m_roiWSpin->setValue(s.roiW); m_roiHSpin->setValue(s.roiH);
    }

    m_stepNameEdit->blockSignals(false);
    m_stepDelaySpin->blockSignals(false);
    m_roiXSpin->blockSignals(false);
    m_roiYSpin->blockSignals(false);
    m_roiWSpin->blockSignals(false);
    m_roiHSpin->blockSignals(false);
}

// 清空动态参数区
static void clearLayout(QLayout* layout)
{
    QLayoutItem* item;
    while ((item = layout->takeAt(0)) != nullptr) {
        if (QWidget* w = item->widget()) delete w;
        if (QLayout* l = item->layout()) clearLayout(l);
        delete item;
    }
}

void MainWindow::refreshActionParamsUi(int actionIndex)
{
    // 先清理旧的动态控件
    clearLayout(m_actionParamsLayout);

    if (m_currentStepIndex < 0 || m_currentStepIndex >= m_steps.size()) return;
    Step& step = m_steps[m_currentStepIndex];

    if (actionIndex < 0 || actionIndex >= step.actions.size()) return;
    Action& action = step.actions[actionIndex];

    // 同步 m_actionTypeCombo（不改信号）
    m_actionTypeCombo->blockSignals(true);
    m_actionTypeCombo->setCurrentIndex(int(action.type));
    m_actionTypeCombo->blockSignals(false);

    m_actionDelaySpin->blockSignals(true);
    m_actionDelaySpin->setValue(action.delayAfterMs);
    m_actionDelaySpin->blockSignals(false);

    // 根据类型动态生成参数控件
    auto addEdit = [this, &action](const QString& label, const QString& key) {
        QLineEdit* edit = new QLineEdit(action.params.value(key).toString());
        m_actionParamsLayout->addRow(label, edit);
        connect(edit, &QLineEdit::editingFinished, this, [this, key, edit]() {
            if (m_currentStepIndex < 0 || m_currentActionIndex < 0) return;
            m_steps[m_currentStepIndex].actions[m_currentActionIndex].params[key] = edit->text();
        });
        return edit;
    };
    auto addSpin = [this, &action](const QString& label, const QString& key, int min, int max) {
        QSpinBox* sp = new QSpinBox;
        sp->setRange(min, max);
        sp->setValue(action.params.value(key, 0).toInt());
        m_actionParamsLayout->addRow(label, sp);
        connect(sp, QOverload<int>::of(&QSpinBox::valueChanged), this, [this, key, sp](int v) {
            if (m_currentStepIndex < 0 || m_currentActionIndex < 0) return;
            m_steps[m_currentStepIndex].actions[m_currentActionIndex].params[key] = v;
        });
        return sp;
    };
    auto addCombo = [this, &action](const QString& label, const QString& key,
                                     const QStringList& items) {
        QComboBox* c = new QComboBox;
        for (const QString& s : items) c->addItem(s);
        c->setCurrentText(action.params.value(key, items.first()).toString());
        m_actionParamsLayout->addRow(label, c);
        connect(c, &QComboBox::currentTextChanged, this, [this, key, c](const QString& t) {
            if (m_currentStepIndex < 0 || m_currentActionIndex < 0) return;
            m_steps[m_currentStepIndex].actions[m_currentActionIndex].params[key] = t;
        });
        return c;
    };

    switch (action.type) {
        case ActionType::OCR:
            addCombo(QStringLiteral("识别范围"), "scope", {"region", "fullscreen"});
            break;
        case ActionType::CLICK:
            addCombo(QStringLiteral("目标来源"), "target_source", {"region_center", "absolute", "ocr_result"});
            addCombo(QStringLiteral("点击类型"), "click_type", {"single", "double", "long", "slide"});
            addSpin(QStringLiteral("长按毫秒"), "long_press_ms", 0, 60000);
            addSpin(QStringLiteral("x"), "x", -32768, 32768);
            addSpin(QStringLiteral("y"), "y", -32768, 32768);
            addEdit(QStringLiteral("匹配文本 (ocr_result)"), "text_match");
            addSpin(QStringLiteral("滑动终点x"), "end_x", -32768, 32768);
            addSpin(QStringLiteral("滑动终点y"), "end_y", -32768, 32768);
            addSpin(QStringLiteral("滑动持续 ms"), "duration_ms", 0, 60000);
            break;
        case ActionType::INPUT:
            addCombo(QStringLiteral("输入位置"), "input_position", {"region_center", "absolute", "ocr_result"});
            addCombo(QStringLiteral("文本来源"), "text_source", {"custom", "clipboard", "ocr_result"});
            addEdit(QStringLiteral("文本内容 (custom)"), "text");
            addSpin(QStringLiteral("x"), "x", -32768, 32768);
            addSpin(QStringLiteral("y"), "y", -32768, 32768);
            break;
        case ActionType::WAIT:
            addSpin(QStringLiteral("等待毫秒"), "ms", 0, 600000);
            break;
        default: break; // COPY/PASTE/COPY_OCR_RESULT 无需参数
    }
}

// ------------------------- 同步参数从 UI -> 模型 -------------------------
void MainWindow::syncStepParamsFromUi()
{
    if (m_currentStepIndex < 0 || m_currentStepIndex >= m_steps.size()) return;
    Step& s = m_steps[m_currentStepIndex];
    s.name = m_stepNameEdit->text();
    s.delayAfterStepMs = m_stepDelaySpin->value();
    s.roiX = m_roiXSpin->value(); s.roiY = m_roiYSpin->value();
    s.roiW = m_roiWSpin->value(); s.roiH = m_roiHSpin->value();
    // 刷新 list 标题
    if (m_stepList->currentRow() == m_currentStepIndex) {
        m_stepList->blockSignals(true);
        m_stepList->item(m_currentStepIndex)->setText(
            QStringLiteral("步骤 %1: %2").arg(m_currentStepIndex + 1).arg(s.name));
        m_stepList->blockSignals(false);
    }
}

void MainWindow::syncActionParamsFromUi()
{
    if (m_currentStepIndex < 0 || m_currentActionIndex < 0) return;
    Step& s = m_steps[m_currentStepIndex];
    if (m_currentActionIndex >= s.actions.size()) return;
    Action& a = s.actions[m_currentActionIndex];
    a.type = ActionType(m_actionTypeCombo->currentData().toInt());
    a.delayAfterMs = m_actionDelaySpin->value();
    // 动态参数已经通过控件内部的 lambda 直接写到 action.params
    refreshActionList();
}

// ------------------------- 按钮槽 -------------------------
void MainWindow::onNewFlow()
{
    if (!m_steps.isEmpty()) {
        if (QMessageBox::question(this, QStringLiteral("新建流程"),
                                  QStringLiteral("当前流程未保存，确认新建？")) != QMessageBox::Yes) {
            return;
        }
    }
    m_steps.clear();
    onAddStep();
    appendLog("已新建流程");
}

void MainWindow::onOpenFlow()
{
    QString path = QFileDialog::getOpenFileName(this, QStringLiteral("打开流程"),
                                                QString(), "JSON Files (*.json)");
    if (path.isEmpty()) return;
    loadFlow(path);
}

void MainWindow::onSaveFlow()
{
    QString path = QFileDialog::getSaveFileName(this, QStringLiteral("保存流程"),
                                                "flow.json", "JSON Files (*.json)");
    if (path.isEmpty()) return;
    saveFlow(path);
}

void MainWindow::onAddStep()
{
    Step s;
    s.name = QStringLiteral("步骤 %1").arg(m_steps.size() + 1);
    // 默认附加一个 OCR 操作让 UI 不空
    Action a;
    a.type = ActionType::OCR;
    a.params["scope"] = "region";
    s.actions.append(a);
    m_steps.append(s);
    refreshStepList();
    m_stepList->setCurrentRow(m_steps.size() - 1);
}

void MainWindow::onDelStep()
{
    int row = m_stepList->currentRow();
    if (row < 0 || row >= m_steps.size()) return;
    if (QMessageBox::question(this, QStringLiteral("删除步骤"),
                              QStringLiteral("确认删除步骤 '%1'?").arg(m_steps[row].name))
        != QMessageBox::Yes) return;
    m_steps.removeAt(row);
    refreshStepList();
    if (!m_steps.isEmpty()) {
        m_stepList->setCurrentRow(qMin(row, m_steps.size() - 1));
    } else {
        onAddStep();
    }
}

void MainWindow::onStepChanged(int row)
{
    if (row < 0 || row >= m_steps.size()) {
        m_currentStepIndex = -1;
        refreshStepParamsUi(-1);
        refreshActionList();
        refreshActionParamsUi(-1);
        return;
    }
    m_currentStepIndex = row;
    refreshStepParamsUi(row);
    refreshActionList();
    if (!m_steps[row].actions.isEmpty()) {
        m_actionList->setCurrentRow(0);
    } else {
        refreshActionParamsUi(-1);
    }
}

void MainWindow::onAddAction()
{
    if (m_currentStepIndex < 0) { onAddStep(); return; }
    Action a;
    a.type = ActionType::CLICK;
    a.params["target_source"] = "region_center";
    a.params["click_type"] = "single";
    m_steps[m_currentStepIndex].actions.append(a);
    refreshActionList();
    m_actionList->setCurrentRow(m_steps[m_currentStepIndex].actions.size() - 1);
}

void MainWindow::onDelAction()
{
    if (m_currentStepIndex < 0) return;
    int row = m_actionList->currentRow();
    if (row < 0 || row >= m_steps[m_currentStepIndex].actions.size()) return;
    m_steps[m_currentStepIndex].actions.removeAt(row);
    refreshActionList();
    if (!m_steps[m_currentStepIndex].actions.isEmpty()) {
        m_actionList->setCurrentRow(qMin(row, m_steps[m_currentStepIndex].actions.size() - 1));
    }
}

void MainWindow::onActionChanged(int row)
{
    m_currentActionIndex = row;
    refreshActionParamsUi(row);
}

void MainWindow::onPickRegion()
{
    showMinimized();
    QTimer::singleShot(300, this, [this]() {
        RegionPickDialog dlg(RegionPickDialog::REGION, this);
        if (dlg.exec() == QDialog::Accepted && !dlg.selectedRegion().isEmpty()) {
            QRect r = dlg.selectedRegion();
            if (m_currentStepIndex < 0) { onAddStep(); }
            m_steps[m_currentStepIndex].roiX = r.x();
            m_steps[m_currentStepIndex].roiY = r.y();
            m_steps[m_currentStepIndex].roiW = r.width();
            m_steps[m_currentStepIndex].roiH = r.height();
            refreshStepParamsUi(m_currentStepIndex);
            appendLog(QStringLiteral("已设定区域: (%1,%2) %3x%4")
                          .arg(r.x()).arg(r.y()).arg(r.width()).arg(r.height()));
        }
        showNormal();
        activateWindow();
    });
}

void MainWindow::onPickPoint()
{
    showMinimized();
    QTimer::singleShot(300, this, [this]() {
        RegionPickDialog dlg(RegionPickDialog::POINT, this);
        if (dlg.exec() == QDialog::Accepted) {
            QPoint pt = dlg.selectedPoint();
            // 写到当前操作的 x/y
            if (m_currentStepIndex >= 0 && m_currentActionIndex >= 0
                && m_currentActionIndex < m_steps[m_currentStepIndex].actions.size()) {
                Action& a = m_steps[m_currentStepIndex].actions[m_currentActionIndex];
                a.params["x"] = pt.x();
                a.params["y"] = pt.y();
                refreshActionParamsUi(m_currentActionIndex);
                appendLog(QStringLiteral("已选择坐标点: (%1, %2)").arg(pt.x()).arg(pt.y()));
            }
        }
        showNormal();
        activateWindow();
    });
}

// ------------------------- 执行控制 -------------------------
void MainWindow::onStart()
{
    if (m_executor->isRunning()) {
        appendLog("流程已在运行, 请先停止");
        return;
    }
    if (m_steps.isEmpty()) {
        appendLog("没有可执行的步骤");
        return;
    }
    m_isPaused = false;
    m_executor->setSteps(m_steps, m_globalDelayMs);
    m_executor->start();
    m_statusLabel->setText("运行中...");
    appendLog(QStringLiteral("▶ 开始执行流程, 共 %1 个步骤").arg(m_steps.size()));
}

void MainWindow::onPauseResume()
{
    if (!m_executor->isRunning()) {
        onStart();
        return;
    }
    if (m_isPaused) {
        m_executor->requestResume();
        m_isPaused = false;
        appendLog("⏵ 继续");
    } else {
        m_executor->requestPause();
        m_isPaused = true;
        appendLog("⏸ 暂停");
    }
}

void MainWindow::onStop()
{
    if (!m_executor->isRunning()) return;
    m_executor->requestStop();
    m_isPaused = false;
    appendLog("⏹ 停止请求已发送, 等待当前操作结束...");
}

void MainWindow::onExecutionFinished(bool completed)
{
    m_statusLabel->setText(completed ? "流程完成" : "流程被中断");
    appendLog(completed ? "✔ 流程执行完成" : "✖ 流程执行被中断");
}

// ------------------------- 日志 -------------------------
void MainWindow::appendLog(const QString& msg)
{
    QString time = QDateTime::currentDateTime().toString("hh:mm:ss.zzz");
    m_logView->appendPlainText(QString("[%1] %2").arg(time, msg));
}

// ------------------------- 全局热键 -------------------------
void MainWindow::hotkeyCallback(void* userData, int hotkeyId)
{
    MainWindow* self = static_cast<MainWindow*>(userData);
    if (self) self->handleHotkey(hotkeyId);
}

void MainWindow::handleHotkey(int hotkeyId)
{
    // 切换 UI 线程执行
    if (hotkeyId == 0) {
        // F1：如果未运行则开始，否则切换暂停/继续
        if (!m_executor->isRunning()) onStart();
        else onPauseResume();
    } else if (hotkeyId == 1) {
        onStop();
    }
}

// ------------------------- 配置读写 -------------------------
void MainWindow::loadConfig()
{
    QString path = QApplication::applicationDirPath() + "/config.json";
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) return;
    QJsonDocument doc = QJsonDocument::fromJson(f.readAll());
    if (!doc.isObject()) return;
    QJsonObject o = doc.object();
    m_globalDelayMs = o.value("global_delay_ms").toInt(100);
}

void MainWindow::saveConfig()
{
    QString path = QApplication::applicationDirPath() + "/config.json";
    QFile f(path);
    if (!f.open(QIODevice::WriteOnly)) return;
    QJsonObject o;
    o["global_delay_ms"] = m_globalDelayMs;
    f.write(QJsonDocument(o).toJson());
}

} // namespace VisionClick
