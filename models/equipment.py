from __future__ import annotations  # 允许在类型注解中使用类名而不需要提前导入

import json
import random
from typing import List, Dict, Optional, Any, Union, TYPE_CHECKING
from enum import Enum

if TYPE_CHECKING:
    from models.character import PlayerCharacter, Character
    from models.equipment import (
        RelicSet,
        RelicType,
        StatModifier,
        SetBonus,
        LightConeSkill,
        LightCone,
        Relic,
    )


# ---------- 类型定义 ----------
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
    """属性修饰器，可累加"""

    def __init__(
        self,
        hp=0,
        atk=0,
        defense=0,
        speed=0,
        crit_rate=0,
        crit_dmg=0,
        energy_regen=0,
        effect_hit=0,
        effect_res=0,
    ):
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
            effect_res=self.effect_res + other.effect_res,
        )


# ---------- 套装效果（动态触发）----------
class SetBonus:
    def __init__(
        self,
        required_pieces: int,
        trigger: str,
        effect_type: str,
        value: float,
        target: str = "self",
        duration: int = 0,
        chance: float = 1.0,
    ):
        self.required_pieces = required_pieces
        self.trigger = trigger
        self.effect_type = effect_type
        self.value = value
        self.target = target
        self.duration = duration
        self.chance = chance

    def to_dict(self) -> dict:
        return {
            "required_pieces": self.required_pieces,
            "trigger": self.trigger,
            "effect_type": self.effect_type,
            "value": self.value,
            "target": self.target,
            "duration": self.duration,
            "chance": self.chance,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SetBonus":
        return cls(**data)


# ---------- 光锥技能（被动）----------
class LightConeSkill:
    def __init__(
        self,
        trigger: str,
        effect_type: str,
        value: float,
        target: str = "self",
        duration: int = 0,
        chance: float = 1.0,
    ):
        self.trigger = trigger
        self.effect_type = effect_type
        self.value = value
        self.target = target
        self.duration = duration
        self.chance = chance
        self.owner_cone: Optional["LightCone"] = None  # 所属光锥，用于获取精炼加成

    def get_scaled_value(self) -> float:
        """根据精炼等级缩放数值，每级额外 15%。"""
        if self.owner_cone:
            return self.value * (1 + (self.owner_cone.refine_level - 1) * 0.15)
        return self.value

    def to_dict(self) -> dict:
        return {
            "trigger": self.trigger,
            "effect_type": self.effect_type,
            "value": self.value,
            "target": self.target,
            "duration": self.duration,
            "chance": self.chance,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LightConeSkill":
        return cls(**data)


# ---------- 光锥 ----------
class LightCone:
    def __init__(
        self,
        name: str,
        base_hp: int = 0,
        base_atk: int = 0,
        base_def: int = 0,
        hp_bonus: float = 0.0,
        atk_bonus: float = 0.0,
        def_bonus: float = 0.0,
        skill_description: str = "",
        skills: List[LightConeSkill] = None,
        active_skill: Optional[dict] = None,
        refine_level: int = 1,
    ):
        self.name = name
        self.base_hp = base_hp
        self.base_atk = base_atk
        self.base_def = base_def
        self.hp_bonus = hp_bonus
        self.atk_bonus = atk_bonus
        self.def_bonus = def_bonus
        self.skill_description = skill_description
        self.skills = skills if skills is not None else []
        for skill in self.skills:
            skill.owner_cone = self
        self.active_skill = active_skill
        self.refine_level = refine_level

    def refine(self) -> bool:
        """将光锥精炼一级。
        每次精炼使基础属性、加成属性和技能数值乘以 1.15；
        最大精炼等级 6。返回是否成功。
        """
        if self.refine_level >= 6:
            return False
        self.refine_level += 1
        # 按 15% 提升各类数值
        self.base_hp = int(self.base_hp * 1.15)
        self.base_atk = int(self.base_atk * 1.15)
        self.base_def = int(self.base_def * 1.15)
        self.hp_bonus *= 1.15
        self.atk_bonus *= 1.15
        self.def_bonus *= 1.15
        for skill in self.skills:
            skill.value *= 1.15
        if self.active_skill and isinstance(
            self.active_skill.get("value"), (int, float)
        ):
            self.active_skill["value"] *= 1.15
        return True

    def get_stat_modifier(self, base_stats: dict, element=None) -> StatModifier:
        """计算光锥提供的属性加成，精炼会提升基础与加成属性。
        每次精炼使基础与百分比加成整体乘以 1.15，最高六级。
        """
        factor = 1 + (self.refine_level - 1) * 0.15
        hp_add = int(
            (self.base_hp + int(base_stats.get("base_hp", 0) * self.hp_bonus)) * factor
        )
        atk_add = int(
            (self.base_atk + int(base_stats.get("base_atk", 0) * self.atk_bonus))
            * factor
        )
        def_add = int(
            (self.base_def + int(base_stats.get("base_def", 0) * self.def_bonus))
            * factor
        )
        # 可加入元素联动（例如火角色额外加攻）
        if element and element.value == "火":
            atk_add += int(base_stats.get("base_atk", 0) * 0.15)
        return StatModifier(hp=hp_add, atk=atk_add, defense=def_add)

    def get_skill_value(self, base_value: float) -> float:
        """根据精炼等级缩放技能数值，每级额外 15%。"""
        return base_value * (1 + (self.refine_level - 1) * 0.15)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "base_hp": self.base_hp,
            "base_atk": self.base_atk,
            "base_def": self.base_def,
            "hp_bonus": self.hp_bonus,
            "atk_bonus": self.atk_bonus,
            "def_bonus": self.def_bonus,
            "skill_description": self.skill_description,
            "skills": [s.to_dict() for s in self.skills],
            "active_skill": self.active_skill,
            "refine_level": self.refine_level,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "LightCone":
        skills = [LightConeSkill.from_dict(s) for s in data.get("skills", [])]
        return cls(
            name=data["name"],
            base_hp=data.get("base_hp", 0),
            base_atk=data.get("base_atk", 0),
            base_def=data.get("base_def", 0),
            hp_bonus=data.get("hp_bonus", 0.0),
            atk_bonus=data.get("atk_bonus", 0.0),
            def_bonus=data.get("def_bonus", 0.0),
            skill_description=data.get("skill_description", ""),
            skills=skills,
            active_skill=data.get("active_skill"),
            refine_level=data.get("refine_level", 1),
        )


# ---------- 遗器特效（类似奇物）----------
class RelicSpecialEffect:
    def __init__(
        self,
        trigger: str,
        effect_type: str,
        value: float,
        target: str = "self",
        duration: int = 0,
        chance: float = 1.0,
    ):
        self.trigger = trigger
        self.effect_type = effect_type
        self.value = value
        self.target = target
        self.duration = duration
        self.chance = chance

    def to_dict(self) -> dict:
        return {
            "trigger": self.trigger,
            "effect_type": self.effect_type,
            "value": self.value,
            "target": self.target,
            "duration": self.duration,
            "chance": self.chance,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "RelicSpecialEffect":
        return cls(**data)


# ---------- 遗器 ----------
class Relic:
    # 主词条成长表（示例，可根据需要完善）
    MAIN_STAT_GROWTH = {
        "hp": lambda base, lv: base + lv * 10,
        "atk": lambda base, lv: base + lv * 5,
        "defense": lambda base, lv: base + lv * 5,
        "speed": lambda base, lv: base + (lv // 3) * 1,  # 每3级+1速
        "crit_rate": lambda base, lv: base + lv * 0.01,
        "crit_dmg": lambda base, lv: base + lv * 0.02,
        "energy_regen": lambda base, lv: base + lv * 0.01,
        "effect_hit": lambda base, lv: base + lv * 0.01,
        "effect_res": lambda base, lv: base + lv * 0.01,
    }
    # 副词条成长表（每级提升幅度较小）
    SUB_STAT_GROWTH = {
        "hp": lambda base, lv: base + lv * 4,
        "atk": lambda base, lv: base + lv * 2,
        "defense": lambda base, lv: base + lv * 2,
        "speed": lambda base, lv: base + (lv // 4) * 1,
        "crit_rate": lambda base, lv: base + lv * 0.005,
        "crit_dmg": lambda base, lv: base + lv * 0.01,
        "energy_regen": lambda base, lv: base + lv * 0.005,
        "effect_hit": lambda base, lv: base + lv * 0.005,
        "effect_res": lambda base, lv: base + lv * 0.005,
    }

    def __init__(
        self,
        name: str,
        relic_type: RelicType,
        set_name: RelicSet = RelicSet.NONE,
        main_stat: Optional[StatModifier] = None,
        sub_stats: Optional[List[StatModifier]] = None,
        level: int = 0,
        special_effect: Optional[RelicSpecialEffect] = None,
    ):
        self.name = name
        self.type = relic_type
        self.set_name = set_name
        self.main_stat = main_stat or StatModifier()
        self.sub_stats = sub_stats or []
        self.level = level
        self.special_effect = special_effect

    def total_modifier(self) -> StatModifier:
        """主词条+副词条总加成"""
        total = StatModifier()
        total += self.main_stat
        for sub in self.sub_stats:
            total += sub
        return total

    def enhance(self) -> None:
        """强化一级"""
        self.level += 1
        # 主词条成长
        self._grow_main_stat()
        # 副词条处理
        self._process_sub_stats()

    def _grow_main_stat(self):
        """根据主词条类型和等级提升数值"""
        # 找出 main_stat 中哪个属性不为0（假设只有一个主属性）
        attrs = [
            "hp",
            "atk",
            "defense",
            "speed",
            "crit_rate",
            "crit_dmg",
            "energy_regen",
            "effect_hit",
            "effect_res",
        ]
        for attr in attrs:
            val = getattr(self.main_stat, attr)
            if val != 0:
                growth_func = self.MAIN_STAT_GROWTH.get(attr)
                if growth_func:
                    new_val = growth_func(val, 1)  # 每级增长1级的量
                    setattr(self.main_stat, attr, new_val)
                break

    def _process_sub_stats(self):
        """处理副词条：新增或强化"""
        # 当前副词条数量
        num_subs = len(self.sub_stats)
        # 最多4条
        if num_subs < 4 and random.random() < 0.5:  # 50%概率新增
            new_sub = self._generate_random_sub_stat()
            self.sub_stats.append(new_sub)
        elif num_subs > 0:
            # 随机强化一条
            idx = random.randint(0, num_subs - 1)
            self._grow_sub_stat(self.sub_stats[idx])

    def _grow_sub_stat(self, stat: StatModifier):
        """强化单个副词条"""
        attrs = [
            "hp",
            "atk",
            "defense",
            "speed",
            "crit_rate",
            "crit_dmg",
            "energy_regen",
            "effect_hit",
            "effect_res",
        ]
        for attr in attrs:
            val = getattr(stat, attr)
            if val != 0:
                growth_func = self.SUB_STAT_GROWTH.get(attr)
                if growth_func:
                    new_val = growth_func(val, 1)
                    setattr(stat, attr, new_val)
                break

    def _generate_random_sub_stat(self) -> StatModifier:
        """随机生成一个副词条（简单示例）"""
        # 可排除已存在的属性，此处简化
        options = [
            ("hp", random.randint(10, 50)),
            ("atk", random.randint(5, 25)),
            ("defense", random.randint(5, 25)),
            ("speed", random.randint(1, 3)),
            ("crit_rate", random.uniform(0.02, 0.05)),
            ("crit_dmg", random.uniform(0.04, 0.08)),
        ]
        attr, val = random.choice(options)
        kwargs = {attr: val}
        return StatModifier(**kwargs)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type.name,
            "set_name": self.set_name.name,
            "main_stat": {
                "hp": self.main_stat.hp,
                "atk": self.main_stat.atk,
                "defense": self.main_stat.defense,
                "speed": self.main_stat.speed,
                "crit_rate": self.main_stat.crit_rate,
                "crit_dmg": self.main_stat.crit_dmg,
                "energy_regen": self.main_stat.energy_regen,
                "effect_hit": self.main_stat.effect_hit,
                "effect_res": self.main_stat.effect_res,
            },
            "sub_stats": [
                {
                    "hp": s.hp,
                    "atk": s.atk,
                    "defense": s.defense,
                    "speed": s.speed,
                    "crit_rate": s.crit_rate,
                    "crit_dmg": s.crit_dmg,
                    "energy_regen": s.energy_regen,
                    "effect_hit": s.effect_hit,
                    "effect_res": s.effect_res,
                }
                for s in self.sub_stats
            ],
            "level": self.level,
            "special_effect": (
                self.special_effect.to_dict() if self.special_effect else None
            ),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Relic":
        type_map = {e.name: e for e in RelicType}
        set_map = {e.name: e for e in RelicSet}
        main_stat = StatModifier(**data.get("main_stat", {}))
        sub_stats = [StatModifier(**sub) for sub in data.get("sub_stats", [])]
        special_effect = None
        if data.get("special_effect"):
            special_effect = RelicSpecialEffect.from_dict(data["special_effect"])
        return cls(
            name=data["name"],
            relic_type=type_map[data["type"]],
            set_name=set_map[data["set_name"]],
            main_stat=main_stat,
            sub_stats=sub_stats,
            level=data.get("level", 0),
            special_effect=special_effect,
        )


# ---------- 装备管理器 ----------
class EquipmentManager:
    def __init__(self, character: "PlayerCharacter"):
        self.character = character
        self.light_cone: Optional[LightCone] = None
        self.relics: List[Optional[Relic]] = [None] * 6
        self.set_counts: Dict[RelicSet, int] = {}
        self.effect_hooks: Dict[str, List[Any]] = {
            "always": [],
            "on_turn_start": [],
            "on_turn_end": [],
            "on_skill_use": [],
            "on_damage_dealt": [],
            "on_damage_taken": [],
            "on_weakness_break": [],
            "on_action_value_change": [],
        }
        self._active_skill_index: Optional[int] = (
            None  # 光锥主动技能在角色技能列表中的索引
        )

    def equip_light_cone(self, light_cone: Optional[LightCone]):
        """装备光锥，同时处理主动技能"""
        # 卸下当前光锥的主动技能
        if (
            self.light_cone
            and self.light_cone.active_skill
            and self._active_skill_index is not None
        ):
            if 0 <= self._active_skill_index < len(self.character.skills):
                del self.character.skills[self._active_skill_index]
            self._active_skill_index = None

        self.light_cone = light_cone

        # 装备新光锥的主动技能
        if light_cone and light_cone.active_skill:
            skill = self._create_skill_from_data(light_cone.active_skill)
            self.character.skills.append(skill)
            self._active_skill_index = len(self.character.skills) - 1

        self._refresh_hooks()
        self.character.recalc_stats()

    def _create_skill_from_data(self, data: dict):
        """将光锥主动技能数据转换为 Skill 对象（需要导入 Skill 类）"""
        from models.skill import Skill, SkillType, SkillTarget
        from models.element import Element
        from models.effect import EffectTarget

        skill_type_map = {
            "NORMAL": SkillType.NORMAL,
            "SKILL": SkillType.SKILL,
            "ULTIMATE": SkillType.ULTIMATE,
            "SPECIAL": SkillType.SPECIAL,
        }
        target_type_map = {
            "SELF": SkillTarget.SELF,
            "SINGLE_ENEMY": SkillTarget.SINGLE_ENEMY,
            "ALL_ENEMIES": SkillTarget.ALL_ENEMIES,
            "SINGLE_ALLY": SkillTarget.SINGLE_ALLY,
            "ALL_ALLIES": SkillTarget.ALL_ALLIES,
        }
        # 效果处理略，可留空
        return Skill(
            name=data["name"],
            skill_type=skill_type_map[data["type"]],
            element=Element[data["element"]],
            multiplier=data["multiplier"],
            toughness_damage=data["toughness_damage"],
            energy_gain=data["energy_gain"],
            cost_skill_point=data.get("cost_skill_point", 0),
            cost_energy=data.get("cost_energy", 0),
            skill_point_gain=data.get("skill_point_gain", 0),
            effects=[],
            target_type=target_type_map[data["target_type"]],
        )

    def equip_relic(self, relic: Optional[Relic], slot: int):
        if 0 <= slot < 6:
            self.relics[slot] = relic
            self._update_set_counts()
            self._refresh_hooks()
            self.character.recalc_stats()

    def _update_set_counts(self):
        counts = {}
        for relic in self.relics:
            if relic and relic.set_name != RelicSet.NONE:
                counts[relic.set_name] = counts.get(relic.set_name, 0) + 1
        self.set_counts = counts

    def _refresh_hooks(self):
        """重新收集所有装备效果"""
        for key in self.effect_hooks:
            self.effect_hooks[key] = []

        # 光锥被动技能
        if self.light_cone:
            for skill in self.light_cone.skills:
                skill.owner_cone = self.light_cone
                self.effect_hooks.setdefault(skill.trigger, []).append(skill)

        # 套装效果（使用全局 SET_BONUSES）
        for set_name, count in self.set_counts.items():
            bonuses = SET_BONUSES.get(set_name, [])
            for bonus in bonuses:
                if count >= bonus.required_pieces:
                    self.effect_hooks.setdefault(bonus.trigger, []).append(bonus)

        # 遗器特殊效果
        for relic in self.relics:
            if relic and relic.special_effect:
                self.effect_hooks.setdefault(relic.special_effect.trigger, []).append(
                    relic.special_effect
                )

    def get_total_stat_modifier(self) -> StatModifier:
        """计算所有常驻属性加成"""
        total = StatModifier()
        # 光锥
        if self.light_cone:
            base_stats = {
                "base_hp": self.character.base_hp,
                "base_atk": self.character.base_atk,
                "base_def": self.character.base_def,
            }
            total += self.light_cone.get_stat_modifier(
                base_stats, self.character.element
            )

        # 遗器主副词条
        for relic in self.relics:
            if relic:
                total += relic.total_modifier()

        # 常驻套装效果（always）
        always_hooks = self.effect_hooks.get("always", [])
        for hook in always_hooks:
            if hook.effect_type == "atk_percent":
                total.atk += int(self.character.base_atk * hook.value)
            elif hook.effect_type == "heal_boost":
                # 治疗量提升不直接显示在面板，需在治疗时处理
                pass
            # 其他常驻效果类似...

        return total

    def trigger_hook(self, event: str, *args, **kwargs) -> List[str]:
        """触发事件钩子，返回消息列表"""
        messages = []
        hooks = self.effect_hooks.get(event, [])
        for hook in hooks:
            # 概率判定
            if hasattr(hook, "chance") and hook.chance < 1.0:
                if random.random() > hook.chance:
                    continue
            # 执行效果
            msg = self._apply_effect(hook, event, *args, **kwargs)
            if msg:
                messages.append(msg)
        return messages

    def _apply_effect(self, hook, event: str, *args, **kwargs) -> Optional[str]:
        """根据效果类型执行具体操作，返回消息字符串"""
        # 获取缩放后的值（如果是光锥技能）
        value = (
            hook.get_scaled_value() if hasattr(hook, "get_scaled_value") else hook.value
        )

        # 根据效果类型分发
        if hook.effect_type == "speed_up":
            # 提升速度（施加效果）
            user = args[0] if args else self.character
            if user:
                from models.effect import Effect, EffectType

                effect = Effect(
                    f"装备:{hook.effect_type}",
                    EffectType.BUFF,
                    hook.duration,
                    value,
                    on_apply=lambda c, e: setattr(c, "speed", c.speed + e.value),
                    on_remove=lambda c, e: setattr(c, "speed", c.speed - e.value),
                )
                user.apply_effect(effect)
                return f"{user.name} 速度提升 {value}"
        elif hook.effect_type == "dmg_boost":
            # 伤害提升：可记录在角色身上，供伤害计算使用
            user = args[0] if args else self.character
            if user:
                # 可给角色添加一个临时标记
                setattr(user, "dmg_boost", value)
                # 这里简化，直接返回消息
                return f"{user.name} 伤害提高 {value*100}%"
        elif hook.effect_type == "def_ignore":
            # 目标防御降低
            target = args[1] if len(args) > 1 else None
            if target:
                from models.effect import Effect, EffectType

                effect = Effect(
                    "减防",
                    EffectType.DEBUFF,
                    hook.duration,
                    value,
                    on_apply=lambda c, e: setattr(c, "def_ignore", e.value),
                    on_remove=lambda c, e: setattr(c, "def_ignore", 0),
                )
                target.apply_effect(effect)
                return f"{target.name} 防御降低 {value*100}%"
        elif hook.effect_type == "energy_regen":
            # 回能
            user = args[0] if args else self.character
            if user:
                user.energy = min(user.max_energy, user.energy + int(value))
                return f"{user.name} 恢复 {int(value)} 能量"
        elif hook.effect_type == "skill_point_gain":
            # 回战技点（需要场景引用，此处无法直接访问）
            # 可通过 kwargs 传递场景
            scene = kwargs.get("scene")
            if scene:
                scene.skill_points = min(
                    scene.max_skill_points, scene.skill_points + int(value)
                )
                return f"恢复 {int(value)} 战技点"
        elif hook.effect_type == "heal_boost":
            # 治疗量提高（在治疗时使用）
            # 可记录在角色身上，由治疗逻辑读取
            user = args[0] if args else self.character
            setattr(user, "heal_boost", value)
        # 可继续添加更多效果类型

        return None


SET_BONUSES: Dict[RelicSet, List[SetBonus]] = {}


def load_set_bonuses(filepath="assets/config/set_bonuses.json"):
    """从 JSON 加载套装效果"""
    global SET_BONUSES
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        for set_name_str, bonuses_data in data.items():
            set_name = RelicSet[set_name_str]
            SET_BONUSES[set_name] = [SetBonus.from_dict(b) for b in bonuses_data]
    except Exception as e:
        print(f"加载套装效果失败：{e}")
        SET_BONUSES = {}
