#ifndef AUTOMATION_H
#define AUTOMATION_H

#include <QImage>
#include <QString>
#include <QPoint>
#include <QRect>
#include <QString>

namespace VisionClick {

// -------- Win32 自动化层（替代 pyautogui/pynput） --------
// 所有坐标均使用 物理屏幕坐标（Qt 逻辑坐标在 UI 层做转换）
// 所有函数线程安全（除初始化外，可在后台线程调用）

class Automation
{
public:
    // 全局初始化：调用一次即可，读取 DPI 缩放等信息
    static void initialize();

    // 当前屏幕 DPI 缩放比例 (例如 1.0 / 1.25 / 1.5)
    static double screenScale();

    // 将 Qt 逻辑坐标（QWidget 坐标系）转换为 物理屏幕坐标
    static QPoint logicalToPhysical(const QPoint& p);

    // 点击：single / double / long（长按毫秒）
    static void click(int x, int y, const QString& clickType = "single", int longPressMs = 1000);

    // 鼠标滑动：从 (startX,startY) 到 (endX,endY)
    static void slide(int startX, int startY, int endX, int endY, int durationMs = 500);

    // 移动鼠标到指定位置
    static void moveTo(int x, int y);

    // 通过剪贴板方式粘贴文字（支持中文）
    static void writeText(const QString& text, int intervalMs = 50);

    // 模拟按下一个键（字符串形式，如 "a", "enter", "ctrl"）
    static void pressKey(const QString& key);

    // 模拟组合热键，如 ["ctrl", "v"]
    static void hotkey(const QStringList& keys);

    // 复制到剪贴板 / 从剪贴板读取
    static void clipboardSetText(const QString& text);
    static QString clipboardGetText();

    // 模拟 Ctrl+C / Ctrl+V
    static void copySelection();
    static void pasteClipboard();

    // 截图：region 为空时全屏截图
    static QImage screenshot(const QRect& region = QRect());

    // 毫秒级休眠（可被 QEventLoop 打断）
    static void sleep(int ms);

    // 获取 ROI 中心点
    static QPoint regionCenter(const QRect& roi);

    // 屏幕尺寸（物理像素）
    static QRect screenGeometry();
};

// -------- 全局热键（Win32 RegisterHotKey） --------
// 提供两个全局热键：F1（开始/暂停切换）、F2（停止）
// 用法：创建 HotkeyManager，调用 install() 后即可收到信号
// 需要一个继承 QObject 的对象接收 WM_HOTKEY。
// 为避免在头文件里依赖 Qt 对象层次，这里提供一个简单回调接口：

class QObject;
class HotkeyManagerPrivate;

class HotkeyManager
{
public:
    using Callback = void (*)(void* userData, int hotkeyId);
    // hotkeyId: 0=F1(start/pause), 1=F2(stop)

    HotkeyManager();
    ~HotkeyManager();

    // 安装热键。成功返回 true；被安全软件拦截或与其它程序冲突时返回 false
    // callback 在 UI 线程调用
    bool install(Callback cb, void* userData);

    // 卸载热键
    void uninstall();

    bool isInstalled() const;

private:
    HotkeyManagerPrivate* d;
};

} // namespace VisionClick

#endif // AUTOMATION_H
