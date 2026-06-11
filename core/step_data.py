from enum import Enum
from typing import List, Dict, Optional, Any


class ActionType(Enum):
    OCR = "ocr"
    CLICK = "click"
    INPUT = "input"
    COPY = "copy"
    PASTE = "paste"
    COPY_OCR_RESULT = "copy_ocr_result"
    WAIT = "wait"


class ClickType(Enum):
    SINGLE = "single"
    DOUBLE = "double"
    LONG = "long"
    SLIDE = "slide"  # 滑动


class TextSource(Enum):
    CUSTOM = "custom"
    CLIPBOARD = "clipboard"
    OCR_RESULT = "ocr_result"


class TargetSource(Enum):
    OCR_RESULT = "ocr_result"
    ABSOLUTE = "absolute"
    REGION_CENTER = "region_center"


class Action:
    def __init__(
        self,
        action_type: ActionType,
        delay_after_ms: int = 0,
        params: Optional[Dict[str, Any]] = None
    ):
        self.type = action_type
        self.delay_after_ms = delay_after_ms
        self.params = params if params is not None else {}
        
        # 设置默认参数
        if action_type == ActionType.CLICK and "target_source" not in self.params:
            self.params["target_source"] = "region_center"  # 默认使用区域中心
        elif action_type == ActionType.INPUT and "input_position" not in self.params:
            self.params["input_position"] = "region_center"  # 默认使用区域中心
        elif action_type == ActionType.OCR and "scope" not in self.params:
            self.params["scope"] = "region"  # 默认使用区域识别

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "delay_after_ms": self.delay_after_ms,
            "params": self.params
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Action":
        action_type = ActionType(data["type"])
        delay_after_ms = data.get("delay_after_ms", 0)
        params = data.get("params", {})
        return cls(action_type, delay_after_ms, params)


class Step:
    def __init__(
        self,
        name: str = "步骤",
        actions: Optional[List[Action]] = None,
        delay_after_step_ms: int = 0,
        roi: Optional[Dict[str, int]] = None
    ):
        self.name = name
        self.actions = actions if actions is not None else []
        self.delay_after_step_ms = delay_after_step_ms
        self.roi = roi if roi is not None else {"x": 0, "y": 0, "width": 0, "height": 0}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "actions": [action.to_dict() for action in self.actions],
            "delay_after_step_ms": self.delay_after_step_ms,
            "roi": self.roi
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Step":
        name = data.get("name", "步骤")
        actions = [Action.from_dict(a) for a in data.get("actions", [])]
        delay_after_step_ms = data.get("delay_after_step_ms", 0)
        roi = data.get("roi", {"x": 0, "y": 0, "width": 0, "height": 0})
        return cls(name, actions, delay_after_step_ms, roi)