from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import List

CONFIG_PATH = os.path.expanduser("~/.focus_monster.json")

DEFAULT_MESSAGES = [
    "Hey!! Eyes on the screen! 👀",
    "I see you sneaking a peek at your phone...",
    "Your phone will still be there later. FOCUS!",
    "Put. The. Phone. DOWN. 👾",
    "I WILL haunt you until you focus, human!",
    "Back to work! The internet isn't going anywhere!",
]


@dataclass
class DetectionConfig:
    threshold_degrees: float = 20.0
    warning_duration: int = 5
    alert_duration: int = 30
    cooldown_duration: int = 60
    camera_index: int = 0
    detection_fps: int = 15


@dataclass
class MonsterConfig:
    messages: List[str] = field(default_factory=lambda: list(DEFAULT_MESSAGES))
    sound_enabled: bool = True
    sound_volume: float = 0.8


@dataclass
class AppConfig:
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    monster: MonsterConfig = field(default_factory=MonsterConfig)
    start_monitoring_on_launch: bool = True

    @classmethod
    def load(cls) -> "AppConfig":
        if not os.path.exists(CONFIG_PATH):
            return cls()
        try:
            with open(CONFIG_PATH, "r") as f:
                data = json.load(f)
            cfg = cls()
            det = data.get("detection", {})
            mon = data.get("monster", {})
            for k, v in det.items():
                if hasattr(cfg.detection, k):
                    setattr(cfg.detection, k, v)
            for k, v in mon.items():
                if hasattr(cfg.monster, k):
                    setattr(cfg.monster, k, v)
            cfg.start_monitoring_on_launch = data.get(
                "start_monitoring_on_launch", cfg.start_monitoring_on_launch
            )
            return cfg
        except Exception:
            return cls()

    def save(self) -> None:
        data = {
            "detection": asdict(self.detection),
            "monster": asdict(self.monster),
            "start_monitoring_on_launch": self.start_monitoring_on_launch,
        }
        with open(CONFIG_PATH, "w") as f:
            json.dump(data, f, indent=2)
