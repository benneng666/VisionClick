#ifndef STEPDATA_H
#define STEPDATA_H

#include <QString>
#include <QList>
#include <QMap>
#include <QVariant>
#include <QJsonObject>
#include <QJsonArray>
#include <QRect>

namespace VisionClick {

// -------- 枚举定义 --------
enum class ActionType {
    OCR = 0,
    CLICK,
    INPUT,
    COPY,
    PASTE,
    COPY_OCR_RESULT,
    WAIT
};

enum class ClickType { SINGLE = 0, DOUBLE, LONG, SLIDE };

enum class TextSource { CUSTOM = 0, CLIPBOARD, OCR_RESULT };

enum class TargetSource { OCR_RESULT = 0, ABSOLUTE, REGION_CENTER };

// 字符串 <-> 枚举 辅助
QString actionTypeToString(ActionType t);
ActionType actionTypeFromString(const QString& s);
QString clickTypeToString(ClickType t);
ClickType clickTypeFromString(const QString& s);
QString textSourceToString(TextSource t);
TextSource textSourceFromString(const QString& s);
QString targetSourceToString(TargetSource t);
TargetSource targetSourceFromString(const QString& s);

// -------- Action: 一个原子操作 --------
struct Action {
    ActionType type;
    int delayAfterMs = 0;
    QVariantMap params;  // 键值对参数，比如 target_source, x, y, text, scope ...

    QJsonObject toJson() const;
    static Action fromJson(const QJsonObject& obj);
};

// -------- Step: 一个步骤，包含多个 Action 和一个 ROI --------
struct Step {
    QString name;
    QList<Action> actions;
    int delayAfterStepMs = 100;
    // ROI: x, y, width, height；全为 0 表示未设置
    int roiX = 0, roiY = 0, roiW = 0, roiH = 0;

    bool hasRoi() const { return !(roiX == 0 && roiY == 0 && roiW == 0 && roiH == 0); }
    QRect roiRect() const { return QRect(roiX, roiY, roiW, roiH); }

    QJsonObject toJson() const;
    static Step fromJson(const QJsonObject& obj);
};

// 整个流程 = QList<Step>，外加 JSON 数组 <-> QList<Step>
QJsonArray stepsToJson(const QList<Step>& steps);
QList<Step> stepsFromJson(const QJsonArray& arr);

} // namespace VisionClick

#endif // STEPDATA_H
