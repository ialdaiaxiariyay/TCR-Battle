from typing import List, Dict, Optional, TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from models.character import PlayerCharacter

class RelicSet(Enum):
    NONE = "无"
    MUSKETEER = "野穗伴行的快枪手"
    GENIUS = "繁星璀璨的天才"
    THIEF = "盗匪荒漠的废土客"
    PASSERBY = "云无留迹的过客"

class RelicType(Enum):
    HEAD = "头部"
    HAND = "手部"
    BODY = "躯干"
    FEET = "脚部"
    PLANAR_SPHERE = "位面球"
    LINK_ROPE = "连接绳"

class StatModifier:
    def __init__(self, hp=0, atk=0, defense=0, speed=0, crit_rate=0, crit_dmg=0,
                 energy_regen=0, effect_hit=0, effect_res=0):
        self.hp = hp
        self.atk = atk
        self.defense = defense
        self.speed = speed
        self.crit_rate = crit_rate
        self.crit_dmg = crit_dmg
        self.energy_regen = energy_regen
        self.effect_hit = effect_hit
        self.effect_res = effect_res

    def __add__(self, other):
        return StatModifier(
            hp=self.hp + other.hp,
            atk=self.atk + other.atk,
            defense=self.defense + other.defense,
            speed=self.speed + other.speed,
            crit_rate=self.crit_rate + other.crit_rate,
            crit_dmg=self.crit_dmg + other.crit_dmg,
            energy_regen=self.energy_regen + other.energy_regen,
            effect_hit=self.effect_hit + other.effect_hit,
            effect_res=self.effect_res + other.effect_res
        )

# ---------- 套装效果配置（可扩展） ----------
SET_BONUSES = {
    RelicSet.MUSKETEER: {
        2: StatModifier(atk=0.10),          # 攻击力提高10%（实际需基于基础攻击计算）
        4: StatModifier(speed=6)             # 速度+6
    },
    RelicSet.GENIUS: {
        2: StatModifier(atk=0.10),           # 简化：量子伤害提高10% → 攻击力+10%
        4: StatModifier()                     # 4件套：无视防御10%，战斗逻辑实现
    },
    RelicSet.THIEF: {
        2: StatModifier(atk=0.16),            # 击破特攻16% → 攻击力+16%
        4: StatModifier()                      # 4件套：击破后回能，战斗逻辑实现
    },
    RelicSet.PASSERBY: {
        2: StatModifier(),                     # 治疗量提高10%，战斗逻辑实现
        4: StatModifier()                      # 4件套：战技点回复，战斗逻辑实现
    }
}

class LightCone:
    def __init__(self, name, base_hp=0, base_atk=0, base_def=0,
                 hp_bonus=0.0, atk_bonus=0.0, def_bonus=0.0,
                 skill_description=""):
        self.name = name
        self.base_hp = base_hp
        self.base_atk = base_atk
        self.base_def = base_def
        self.hp_bonus = hp_bonus
        self.atk_bonus = atk_bonus
        self.def_bonus = def_bonus
        self.skill_description = skill_description

    @classmethod
    def from_dict(cls, data: dict):
        """从JSON字典创建光锥实例"""
        return cls(
            name=data["name"],
            base_hp=data.get("base_hp", 0),
            base_atk=data.get("base_atk", 0),
            base_def=data.get("base_def", 0),
            hp_bonus=data.get("hp_bonus", 0.0),
            atk_bonus=data.get("atk_bonus", 0.0),
            def_bonus=data.get("def_bonus", 0.0),
            skill_description=data.get("skill_description", "")
        )

    def get_stat_modifier(self, base_stats):
        hp_add = self.base_hp + int(base_stats.get('base_hp', 0) * self.hp_bonus)
        atk_add = self.base_atk + int(base_stats.get('base_atk', 0) * self.atk_bonus)
        def_add = self.base_def + int(base_stats.get('base_def', 0) * self.def_bonus)
        return StatModifier(hp=hp_add, atk=atk_add, defense=def_add)


class Relic:
    def __init__(self, name, relic_type: RelicType, set_name: RelicSet = RelicSet.NONE,
                 main_stat=None, sub_stats=None, level=0):
        self.name = name
        self.type = relic_type
        self.set_name = set_name
        self.main_stat = main_stat or StatModifier()
        self.sub_stats = sub_stats or []
        self.level = level

    @classmethod
    def from_dict(cls, data: dict):
        """从JSON字典创建遗器实例，自动转换枚举"""
        type_map = {
            "HEAD": RelicType.HEAD,
            "HAND": RelicType.HAND,
            "BODY": RelicType.BODY,
            "FEET": RelicType.FEET,
            "PLANAR_SPHERE": RelicType.PLANAR_SPHERE,
            "LINK_ROPE": RelicType.LINK_ROPE
        }
        set_map = {
            "NONE": RelicSet.NONE,
            "MUSKETEER": RelicSet.MUSKETEER,
            "GENIUS": RelicSet.GENIUS,
            "THIEF": RelicSet.THIEF,
            "PASSERBY": RelicSet.PASSERBY
        }
        main_stat = StatModifier(**data.get("main_stat", {}))
        sub_stats = [StatModifier(**sub) for sub in data.get("sub_stats", [])]
        return cls(
            name=data["name"],
            relic_type=type_map[data["type"]],
            set_name=set_map[data["set_name"]],
            main_stat=main_stat,
            sub_stats=sub_stats,
            level=data.get("level", 0)
        )

    def total_modifier(self):
        total = StatModifier()
        total += self.main_stat
        for sub in self.sub_stats:
            total += sub
        return total


class EquipmentManager:
    def __init__(self, character: "PlayerCharacter"):
        self.character = character
        self.light_cone = None
        self.relics = [None] * 6   # 按顺序对应六个部位
        self.set_counts = {}        # 套装名 -> 件数

    def equip_light_cone(self, light_cone: Optional[LightCone]):
        self.light_cone = light_cone
        self.character.recalc_stats()

    def equip_relic(self, relic: Optional[Relic], slot: int):
        """slot: 0~5 对应六个部位（HEAD, HAND, BODY, FEET, PLANAR_SPHERE, LINK_ROPE）"""
        if slot < 0 or slot >= 6:
            return
        self.relics[slot] = relic
        self._update_set_counts()
        self.character.recalc_stats()

    def _update_set_counts(self):
        counts = {}
        for relic in self.relics:
            if relic and relic.set_name != RelicSet.NONE:
                counts[relic.set_name] = counts.get(relic.set_name, 0) + 1
        self.set_counts = counts

    def get_total_stat_modifier(self) -> StatModifier:
        """计算所有装备（光锥+遗器+套装）的总属性加成"""
        total = StatModifier()
        if self.light_cone:
            base_stats = {
                'base_hp': self.character.base_hp,
                'base_atk': self.character.base_atk,
                'base_def': self.character.base_def
            }
            total += self.light_cone.get_stat_modifier(base_stats)
        for relic in self.relics:
            if relic:
                total += relic.total_modifier()
        total += self._get_set_bonus_modifier()
        return total

    def _get_set_bonus_modifier(self) -> StatModifier:
        """根据套装件数计算套装效果提供的属性加成（已转换为绝对值）"""
        total = StatModifier()
        for set_name, count in self.set_counts.items():
            if count >= 2:
                bonus_2 = SET_BONUSES.get(set_name, {}).get(2)
                if bonus_2:
                    total += self._convert_set_bonus(bonus_2)
            if count >= 4:
                bonus_4 = SET_BONUSES.get(set_name, {}).get(4)
                if bonus_4:
                    total += self._convert_set_bonus(bonus_4)
        return total
    
    def _convert_set_bonus(self, bonus: StatModifier) -> StatModifier:
        """
        将套装效果中的百分比加成转换为绝对值。
        规则：
          - 如果字段为浮点数且 ≤ 1，视为百分比，基于角色基础属性计算绝对值；
          - 否则（整数或 >1 的浮点数）视为固定值，直接使用。
        """
        base = self.character

        def to_abs(value, base_value):
            if isinstance(value, float) and value <= 1:
                return int(base_value * value)
            return value

        return StatModifier(
            hp=to_abs(bonus.hp, base.base_hp),
            atk=to_abs(bonus.atk, base.base_atk),
            defense=to_abs(bonus.defense, base.base_def),
            speed=bonus.speed,          # 速度加成一般为固定值，无需转换
            crit_rate=to_abs(bonus.crit_rate, 1),    # 暴击率按百分比处理，但无基础值，暂保留原值（需注意）
            crit_dmg=to_abs(bonus.crit_dmg, 1),
            energy_regen=to_abs(bonus.energy_regen, 1),
            effect_hit=to_abs(bonus.effect_hit, 1),
            effect_res=to_abs(bonus.effect_res, 1)
        )