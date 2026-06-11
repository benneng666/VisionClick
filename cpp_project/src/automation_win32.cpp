// Win32 Automation 实现：替代 pyautogui + pynput
// 使用 SendInput（鼠标/键盘）、GDI BitBlt（截图）、OpenClipboard（剪贴板）、RegisterHotKey（全局热键）

#include "automation.h"

#include <windows.h>
#include <wingdi.h>
#include <shellscalingapi.h>

#include <QApplication>
#include <QGuiApplication>
#include <QScreen>
#include <QImage>
#include <QTimer>
#include <QDebug>
#include <QString>
#include <QThread>
#include <QMutex>
#include <QByteArray>

#pragma comment(lib, "user32.lib")
#pragma comment(lib, "gdi32.lib")
#pragma comment(lib, "shell32.lib")
#pragma comment(lib, "Shcore.lib")  // for GetDpiForMonitor / SetProcessDpiAwareness

namespace VisionClick {

namespace {

double g_screenScale = 1.0;
bool   g_initialized = false;
QMutex g_autoMutex;

// 按一次鼠标事件（移动/按下/释放）
void mouseMoveTo(int x, int y)
{
    INPUT input = {0};
    input.type = INPUT_MOUSE;
    // 把屏幕坐标转换为 0~65535 的绝对坐标
    int cx = GetSystemMetrics(SM_CXSCREEN);
    int cy = GetSystemMetrics(SM_CYSCREEN);
    input.mi.dx = (LONG)((x * 65535.0) / (cx - 1));
    input.mi.dy = (LONG)((y * 65535.0) / (cy - 1));
    input.mi.dwFlags = MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE;
    SendInput(1, &input, sizeof(INPUT));
}

void mouseDown(int button)  // button: 0=left, 1=right, 2=middle
{
    INPUT input = {0};
    input.type = INPUT_MOUSE;
    if (button == 0) input.mi.dwFlags = MOUSEEVENTF_LEFTDOWN;
    else if (button == 1) input.mi.dwFlags = MOUSEEVENTF_RIGHTDOWN;
    else input.mi.dwFlags = MOUSEEVENTF_MIDDLEDOWN;
    SendInput(1, &input, sizeof(INPUT));
}
void mouseUp(int button)
{
    INPUT input = {0};
    input.type = INPUT_MOUSE;
    if (button == 0) input.mi.dwFlags = MOUSEEVENTF_LEFTUP;
    else if (button == 1) input.mi.dwFlags = MOUSEEVENTF_RIGHTUP;
    else input.mi.dwFlags = MOUSEEVENTF_MIDDLEUP;
    SendInput(1, &input, sizeof(INPUT));
}

// 键盘事件：vk 为虚拟键码
void keyPress(WORD vk, bool down)
{
    INPUT input = {0};
    input.type = INPUT_KEYBOARD;
    input.ki.wVk = vk;
    if (!down) input.ki.dwFlags = KEYEVENTF_KEYUP;
    SendInput(1, &input, sizeof(INPUT));
}

// 把一个字符转换为虚拟键码（仅支持 ASCII 字母数字和常见符号，中文走剪贴板路径）
WORD charToVk(QChar c)
{
    if (c.unicode() < 128) {
        char ch = c.toLatin1();
        if (ch >= 'a' && ch <= 'z') return VkKeyScanA(ch) & 0xFF;
        if (ch >= 'A' && ch <= 'Z') return VkKeyScanA(ch) & 0xFF;
        if (ch >= '0' && ch <= '9') return VkKeyScanA(ch) & 0xFF;
        return VkKeyScanA(ch) & 0xFF;
    }
    return 0;
}

// 字符串（如 "enter", "ctrl", "f1", "a"）到虚拟键码
WORD stringToVk(const QString& s)
{
    QString k = s.toLower().trimmed();
    if (k == "ctrl" || k == "control") return VK_CONTROL;
    if (k == "shift") return VK_SHIFT;
    if (k == "alt") return VK_MENU;
    if (k == "win" || k == "super") return VK_LWIN;
    if (k == "enter" || k == "return") return VK_RETURN;
    if (k == "tab") return VK_TAB;
    if (k == "esc" || k == "escape") return VK_ESCAPE;
    if (k == "space") return VK_SPACE;
    if (k == "backspace" || k == "back") return VK_BACK;
    if (k == "delete" || k == "del") return VK_DELETE;
    if (k == "home") return VK_HOME;
    if (k == "end") return VK_END;
    if (k == "left") return VK_LEFT;
    if (k == "right") return VK_RIGHT;
    if (k == "up") return VK_UP;
    if (k == "down") return VK_DOWN;
    if (k.startsWith("f") && k.length() <= 3) {
        int n = k.mid(1).toInt();
        if (n >= 1 && n <= 24) return VK_F1 + (n - 1);
    }
    if (k.length() == 1) return charToVk(k[0]);
    return 0;
}

} // namespace

// ======================================================================
// Automation
// ======================================================================

void Automation::initialize()
{
    QMutexLocker lk(&g_autoMutex);
    if (g_initialized) return;

    // 让进程感知 DPI，这样 GetSystemMetrics 给的就是真实物理像素
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);

    // 读取主屏缩放：Qt 提供 devicePixelRatio 已经是正确的
    QScreen* screen = QGuiApplication::primaryScreen();
    if (screen) g_screenScale = screen->devicePixelRatio();
    else g_screenScale = 1.0;

    g_initialized = true;
}

double Automation::screenScale()
{
    if (!g_initialized) initialize();
    return g_screenScale;
}

QPoint Automation::logicalToPhysical(const QPoint& p)
{
    double s = screenScale();
    return QPoint(int(p.x() * s), int(p.y() * s));
}

void Automation::click(int x, int y, const QString& clickType, int longPressMs)
{
    QMutexLocker lk(&g_autoMutex);
    QString t = clickType.toLower();

    if (t == "single") {
        mouseMoveTo(x, y);
        mouseDown(0);
        mouseUp(0);
    } else if (t == "double") {
        mouseMoveTo(x, y);
        mouseDown(0); mouseUp(0);
        Sleep(50);
        mouseDown(0); mouseUp(0);
    } else if (t == "long") {
        mouseMoveTo(x, y);
        mouseDown(0);
        Sleep(DWORD(longPressMs));
        mouseUp(0);
    }
}

void Automation::slide(int startX, int startY, int endX, int endY, int durationMs)
{
    QMutexLocker lk(&g_autoMutex);
    const int steps = qMax(2, durationMs / 20); // 每 20ms 移动一次
    mouseMoveTo(startX, startY);
    Sleep(20);
    mouseDown(0);
    for (int i = 1; i <= steps; ++i) {
        double r = double(i) / steps;
        int x = int(startX + (endX - startX) * r);
        int y = int(startY + (endY - startY) * r);
        mouseMoveTo(x, y);
        Sleep(20);
    }
    mouseUp(0);
}

void Automation::moveTo(int x, int y)
{
    QMutexLocker lk(&g_autoMutex);
    mouseMoveTo(x, y);
}

void Automation::writeText(const QString& text, int intervalMs)
{
    if (text.isEmpty()) return;

    // 保存原剪贴板内容
    QString original = clipboardGetText();

    // 文本写入剪贴板，然后 Ctrl+V
    clipboardSetText(text);
    Sleep(50);
    hotkey({"ctrl", "v"});
    Sleep(100);

    // 恢复原剪贴板
    if (!original.isEmpty()) clipboardSetText(original);

    Sleep(DWORD(intervalMs));
}

void Automation::pressKey(const QString& key)
{
    QMutexLocker lk(&g_autoMutex);
    WORD vk = stringToVk(key);
    if (!vk) return;
    keyPress(vk, true);
    keyPress(vk, false);
}

void Automation::hotkey(const QStringList& keys)
{
    QMutexLocker lk(&g_autoMutex);
    QList<WORD> vks;
    for (const QString& k : keys) {
        WORD vk = stringToVk(k);
        if (vk) vks.append(vk);
    }
    for (WORD vk : vks) keyPress(vk, true);
    for (auto it = vks.rbegin(); it != vks.rend(); ++it) keyPress(*it, false);
}

void Automation::clipboardSetText(const QString& text)
{
    if (!OpenClipboard(NULL)) return;
    EmptyClipboard();

    int len = (text.length() + 1) * sizeof(wchar_t);
    HGLOBAL hMem = GlobalAlloc(GMEM_MOVEABLE, len);
    if (hMem) {
        wchar_t* p = (wchar_t*)GlobalLock(hMem);
        memcpy(p, text.utf16(), text.length() * sizeof(wchar_t));
        p[text.length()] = 0;
        GlobalUnlock(hMem);
        SetClipboardData(CF_UNICODETEXT, hMem);
    }
    CloseClipboard();
}

QString Automation::clipboardGetText()
{
    QString out;
    if (!OpenClipboard(NULL)) return out;
    HANDLE h = GetClipboardData(CF_UNICODETEXT);
    if (h) {
        wchar_t* p = (wchar_t*)GlobalLock(h);
        if (p) out = QString::fromWCharArray(p);
        GlobalUnlock(h);
    }
    CloseClipboard();
    return out;
}

void Automation::copySelection()  { hotkey({"ctrl", "c"}); }
void Automation::pasteClipboard() { hotkey({"ctrl", "v"}); }

QImage Automation::screenshot(const QRect& region)
{
    QMutexLocker lk(&g_autoMutex);

    HDC hScreenDC = GetDC(NULL);
    HDC hMemDC    = CreateCompatibleDC(hScreenDC);
    int cx = GetSystemMetrics(SM_CXSCREEN);
    int cy = GetSystemMetrics(SM_CYSCREEN);

    QRect r = region.isEmpty() ? QRect(0, 0, cx, cy) : region;
    // 裁剪到屏幕
    r = r.intersected(QRect(0, 0, cx, cy));
    if (r.width() <= 0 || r.height() <= 0) {
        DeleteDC(hMemDC);
        ReleaseDC(NULL, hScreenDC);
        return QImage();
    }

    HBITMAP hBmp = CreateCompatibleBitmap(hScreenDC, r.width(), r.height());
    HGDIOBJ oldBmp = SelectObject(hMemDC, hBmp);

    BitBlt(hMemDC, 0, 0, r.width(), r.height(), hScreenDC, r.x(), r.y(), SRCCOPY | CAPTUREBLT);

    // 转换为 QImage
    BITMAPINFOHEADER bi = {0};
    bi.biSize = sizeof(BITMAPINFOHEADER);
    bi.biWidth = r.width();
    bi.biHeight = -r.height();   // top-down
    bi.biPlanes = 1;
    bi.biBitCount = 32;
    bi.biCompression = BI_RGB;

    QImage img(r.width(), r.height(), QImage::Format_RGBA8888);
    GetDIBits(hMemDC, hBmp, 0, r.height(), img.bits(), (BITMAPINFO*)&bi, DIB_RGB_COLORS);

    SelectObject(hMemDC, oldBmp);
    DeleteObject(hBmp);
    DeleteDC(hMemDC);
    ReleaseDC(NULL, hScreenDC);

    return img;
}

void Automation::sleep(int ms)
{
    if (ms <= 0) return;
    Sleep(DWORD(ms));
}

QPoint Automation::regionCenter(const QRect& roi)
{
    return roi.center();
}

QRect Automation::screenGeometry()
{
    int cx = GetSystemMetrics(SM_CXSCREEN);
    int cy = GetSystemMetrics(SM_CYSCREEN);
    return QRect(0, 0, cx, cy);
}

// ======================================================================
// HotkeyManager （Win32 RegisterHotKey）
// ======================================================================
// 实现思路：创建一个隐藏窗口，专门接收 WM_HOTKEY 消息，然后回调用户函数

class HotkeyReceiver : public QObject
{
public:
    HotkeyManager::Callback cb = nullptr;
    void* userData = nullptr;
    HWND hwnd = NULL;

    bool nativeEvent(const QByteArray& eventType, void* message, qintptr* result) override
    {
        Q_UNUSED(eventType);
        MSG* msg = static_cast<MSG*>(message);
        if (msg->message == WM_HOTKEY) {
            int id = msg->wParam;
            if (cb) cb(userData, id);
            if (result) *result = 0;
            return true;
        }
        return false;
    }
};

class HotkeyManagerPrivate
{
public:
    HotkeyReceiver receiver;
    bool installed = false;
    // 两个热键 ID: 0=F1, 1=F2
    static constexpr int ID_F1 = 0;
    static constexpr int ID_F2 = 1;
};

HotkeyManager::HotkeyManager() : d(new HotkeyManagerPrivate) {}
HotkeyManager::~HotkeyManager() { uninstall(); delete d; }

bool HotkeyManager::install(Callback cb, void* userData)
{
    if (d->installed) return true;
    d->receiver.cb = cb;
    d->receiver.userData = userData;

    // 创建一个仅用于消息接收的隐藏窗口（用 Qt 的 nativeEventFilter 方式，
    // 需要一个 Widget 或 AbstractNativeEventFilter。这里用 QAbstractNativeEventFilter）
    // 简单做法：QAbstractNativeEventFilter 需要先安装到 qApp
    // 但由于 HotkeyReceiver 已经是 QObject 且重写了 nativeEvent，我们用另一种方式：
    // 通过 qApp->installNativeEventFilter
    // 所以我们改成用 QAbstractNativeEventFilter。

    // 重新实现：改用 QAbstractNativeEventFilter
    class Filter : public QAbstractNativeEventFilter {
    public:
        HotkeyManagerPrivate* d;
        bool nativeEventFilter(const QByteArray& eventType, void* message, qintptr* result) override
        {
            Q_UNUSED(eventType);
            MSG* msg = static_cast<MSG*>(message);
            if (msg->message == WM_HOTKEY) {
                int id = int(msg->wParam);
                if (id >= 0 && id <= 1 && d->receiver.cb) d->receiver.cb(d->receiver.userData, id);
                if (result) *result = 0;
                return true;
            }
            return false;
        }
    };

    static Filter* g_filter = nullptr;
    if (!g_filter) {
        g_filter = new Filter;
        g_filter->d = d;
        qApp->installNativeEventFilter(g_filter);
    } else {
        g_filter->d = d;
    }

    // 注册 F1 / F2 为全局热键（不带修饰键，避免与常见 Ctrl+F1 冲突）
    BOOL r1 = RegisterHotKey(NULL, HotkeyManagerPrivate::ID_F1, 0, VK_F1);
    BOOL r2 = RegisterHotKey(NULL, HotkeyManagerPrivate::ID_F2, 0, VK_F2);
    if (!r1 || !r2) {
        if (r1) UnregisterHotKey(NULL, HotkeyManagerPrivate::ID_F1);
        if (r2) UnregisterHotKey(NULL, HotkeyManagerPrivate::ID_F2);
        qWarning() << "RegisterHotKey failed (F1/F2). 可能被其它程序占用或被安全软件拦截。";
        return false;
    }
    d->installed = true;
    return true;
}

void HotkeyManager::uninstall()
{
    if (!d->installed) return;
    UnregisterHotKey(NULL, HotkeyManagerPrivate::ID_F1);
    UnregisterHotKey(NULL, HotkeyManagerPrivate::ID_F2);
    d->installed = false;
}

bool HotkeyManager::isInstalled() const { return d->installed; }

} // namespace VisionClick
