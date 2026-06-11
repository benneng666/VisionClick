#include <QApplication>
#include <QDir>
#include <QDebug>

#include "mainwindow.h"
#include "automation.h"

int main(int argc, char* argv[])
{
    // Windows 下启用高 DPI 感知
#if QT_VERSION >= QT_VERSION_CHECK(5, 14, 0)
    QGuiApplication::setHighDpiScaleFactorRoundingPolicy(
        Qt::HighDpiScaleFactorRoundingPolicy::PassThrough);
#endif
    QApplication::setAttribute(Qt::AA_EnableHighDpiScaling, true);

    QApplication app(argc, argv);
    app.setApplicationName("VisionClick");

    // 确保自动化子系统初始化（读取 DPI 等）
    VisionClick::Automation::initialize();

    VisionClick::MainWindow w;
    w.show();

    return app.exec();
}
