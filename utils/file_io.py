import json
import os
from typing import List
from core.step_data import Step


def save_steps(steps: List[Step], filepath: str) -> bool:
    try:
        # 先转换为字典列表并确保可序列化
        data = []
        for step in steps:
            step_dict = step.to_dict()
            # 确保所有字段都能正确序列化为JSON（清理可能的问题）
            data.append(step_dict)

        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print("保存失败:", e)
        return False


def load_steps(filepath: str) -> List[Step]:
    try:
        if not os.path.exists(filepath):
            return []
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return [Step.from_dict(item) for item in data]
    except Exception as e:
        print("加载失败:", e)
        return []


def load_config(filepath: str = "config.json") -> dict:
    default_config = {
        "global_delay_ms": 100,
        "hotkey_enabled": True,
        "highlight_radius": 20,
        "highlight_border_width": 3,
        "highlight_duration_ms": 300
    }
    try:
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                config = json.load(f)
                default_config.update(config)
        return default_config
    except Exception as e:
        print("加载配置失败:", e)
        return default_config


def save_config(config: dict, filepath: str = "config.json") -> bool:
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print("保存配置失败:", e)
        return False
