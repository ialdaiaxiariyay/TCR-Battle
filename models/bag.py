import json
import os
from typing import List
from models.equipment import LightCone, Relic

class Bag:
    """玩家背包，存储所有未装备的光锥和遗器"""
    def __init__(self):
        self.light_cones: List[LightCone] = []
        self.relics: List[Relic] = []
        self.capacity = 10000

    def add_light_cone(self, cone: LightCone) -> bool:
        if len(self.light_cones) < self.capacity:
            self.light_cones.append(cone)
            return True
        return False

    def add_relic(self, relic: Relic) -> bool:
        if len(self.relics) < self.capacity:
            self.relics.append(relic)
            return True
        return False

    def remove_light_cone(self, cone: LightCone):
        if cone in self.light_cones:
            self.light_cones.remove(cone)

    def remove_relic(self, relic: Relic):
        if relic in self.relics:
            self.relics.remove(relic)

    def to_dict(self) -> dict:
        return {
            "light_cones": [lc.to_dict() for lc in self.light_cones],
            "relics": [r.to_dict() for r in self.relics]
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Bag":
        bag = cls()
        for lc_data in data.get("light_cones", []):
            bag.light_cones.append(LightCone.from_dict(lc_data))
        for r_data in data.get("relics", []):
            bag.relics.append(Relic.from_dict(r_data))
        return bag

    def save(self, filepath: str = "save/bag.json"):
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, filepath: str = "save/bag.json") -> "Bag":
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return cls.from_dict(data)
            except Exception as e:
                print(f"加载背包失败：{e}")
        return cls()