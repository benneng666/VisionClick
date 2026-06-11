#include "stepdata.h"

namespace VisionClick {

// ------- 枚举 <-> 字符串 -------
QString actionTypeToString(ActionType t)
{
    switch (t) {
        case ActionType::OCR: return "ocr";
        case ActionType::CLICK: return "click";
        case ActionType::INPUT: return "input";
        case ActionType::COPY: return "copy";
        case ActionType::PASTE: return "paste";
        case ActionType::COPY_OCR_RESULT: return "copy_ocr_result";
        case ActionType::WAIT: return "wait";
    }
    return "ocr";
}

ActionType actionTypeFromString(const QString& s)
{
    if (s == "click") return ActionType::CLICK;
    if (s == "input") return ActionType::INPUT;
    if (s == "copy") return ActionType::COPY;
    if (s == "paste") return ActionType::PASTE;
    if (s == "copy_ocr_result") return ActionType::COPY_OCR_RESULT;
    if (s == "wait") return ActionType::WAIT;
    return ActionType::OCR;
}

QString clickTypeToString(ClickType t)
{
    switch (t) {
        case ClickType::SINGLE: return "single";
        case ClickType::DOUBLE: return "double";
        case ClickType::LONG: return "long";
        case ClickType::SLIDE: return "slide";
    }
    return "single";
}
ClickType clickTypeFromString(const QString& s)
{
    if (s == "double") return ClickType::DOUBLE;
    if (s == "long") return ClickType::LONG;
    if (s == "slide") return ClickType::SLIDE;
    return ClickType::SINGLE;
}

QString textSourceToString(TextSource t)
{
    switch (t) {
        case TextSource::CUSTOM: return "custom";
        case TextSource::CLIPBOARD: return "clipboard";
        case TextSource::OCR_RESULT: return "ocr_result";
    }
    return "custom";
}
TextSource textSourceFromString(const QString& s)
{
    if (s == "clipboard") return TextSource::CLIPBOARD;
    if (s == "ocr_result") return TextSource::OCR_RESULT;
    return TextSource::CUSTOM;
}

QString targetSourceToString(TargetSource t)
{
    switch (t) {
        case TargetSource::OCR_RESULT: return "ocr_result";
        case TargetSource::ABSOLUTE: return "absolute";
        case TargetSource::REGION_CENTER: return "region_center";
    }
    return "region_center";
}
TargetSource targetSourceFromString(const QString& s)
{
    if (s == "ocr_result") return TargetSource::OCR_RESULT;
    if (s == "absolute") return TargetSource::ABSOLUTE;
    return TargetSource::REGION_CENTER;
}

// ------- Action 序列化 -------
QJsonObject Action::toJson() const
{
    QJsonObject obj;
    obj["type"] = actionTypeToString(type);
    obj["delay_after_ms"] = delayAfterMs;
    QJsonObject p;
    for (auto it = params.begin(); it != params.end(); ++it) {
        p[it.key()] = QJsonValue::fromVariant(it.value());
    }
    obj["params"] = p;
    return obj;
}

Action Action::fromJson(const QJsonObject& obj)
{
    Action a;
    a.type = actionTypeFromString(obj["type"].toString());
    a.delayAfterMs = obj["delay_after_ms"].toInt(0);
    QJsonObject p = obj["params"].toObject();
    for (auto it = p.begin(); it != p.end(); ++it) {
        a.params[it.key()] = it.value().toVariant();
    }
    // 设置默认参数（与 Python 版一致）
    if (a.type == ActionType::CLICK && !a.params.contains("target_source"))
        a.params["target_source"] = "region_center";
    if (a.type == ActionType::INPUT && !a.params.contains("input_position"))
        a.params["input_position"] = "region_center";
    if (a.type == ActionType::OCR && !a.params.contains("scope"))
        a.params["scope"] = "region";
    return a;
}

// ------- Step 序列化 -------
QJsonObject Step::toJson() const
{
    QJsonObject obj;
    obj["name"] = name;
    QJsonArray acts;
    for (const auto& a : actions) acts.append(a.toJson());
    obj["actions"] = acts;
    obj["delay_after_step_ms"] = delayAfterStepMs;
    QJsonObject roi;
    roi["x"] = roiX; roi["y"] = roiY;
    roi["width"] = roiW; roi["height"] = roiH;
    obj["roi"] = roi;
    return obj;
}

Step Step::fromJson(const QJsonObject& obj)
{
    Step s;
    s.name = obj["name"].toString("步骤");
    s.delayAfterStepMs = obj["delay_after_step_ms"].toInt(100);
    QJsonArray acts = obj["actions"].toArray();
    for (const auto& v : acts) s.actions.append(Action::fromJson(v.toObject()));
    QJsonObject roi = obj["roi"].toObject();
    s.roiX = roi["x"].toInt(); s.roiY = roi["y"].toInt();
    s.roiW = roi["width"].toInt(); s.roiH = roi["height"].toInt();
    return s;
}

QJsonArray stepsToJson(const QList<Step>& steps)
{
    QJsonArray arr;
    for (const auto& s : steps) arr.append(s.toJson());
    return arr;
}

QList<Step> stepsFromJson(const QJsonArray& arr)
{
    QList<Step> out;
    for (const auto& v : arr) out.append(Step::fromJson(v.toObject()));
    return out;
}

} // namespace VisionClick
