from enum import Enum
from models.element import Element
from models.effect import Effect, EffectTarget
from typing import List, Union, Tuple

class SkillType(Enum):
    NORMAL = "普通攻击"
    SKILL = "战技"
    ULTIMATE = "终结技"
    SPECIAL = "特殊技"

class SkillTarget(Enum):
    SELF = "self"
    SINGLE_ENEMY = "single_enemy"
    ALL_ENEMIES = "all_enemies"
    SINGLE_ALLY = "single_ally"
    ALL_ALLIES = "all_allies"

class Skill:
    def __init__(self, name, skill_type, element, multiplier, toughness_damage, energy_gain,
                 cost_skill_point=0, cost_energy=0, skill_point_gain=0,
                 effects: List[Union[Effect, Tuple[Effect, EffectTarget]]] = None,
                 target_type: SkillTarget = SkillTarget.SINGLE_ENEMY):
        self.name = name
        self.type = skill_type
        self.element = element
        self.multiplier = multiplier
        self.toughness_damage = toughness_damage
        self.energy_gain = energy_gain
        self.cost_skill_point = cost_skill_point
        self.cost_energy = cost_energy
        self.target_type = target_type
        self.effects = []
        self.skill_point_gain = skill_point_gain
        if effects:
            for item in effects:
                if isinstance(item, tuple) and len(item) == 2:
                    effect, target = item
                    effect.target = target
                    self.effects.append((effect, target))
                else:
                    effect = item
                    effect.target = EffectTarget.TARGET
                    self.effects.append((effect, EffectTarget.TARGET))

    def use(self, user, target):
        damage = int(user.atk * self.multiplier)
        actual = target.take_damage(damage)
        broken = target.reduce_toughness(self.toughness_damage, user.element)
        user.energy = min(user.max_energy, user.energy + self.energy_gain)

        applied_effects = []
        for effect, target_flag in self.effects:
            if target_flag == EffectTarget.SELF:
                user.apply_effect(effect)
                applied_effects.append((effect, user))
            elif target_flag == EffectTarget.TARGET:
                target.apply_effect(effect)
                applied_effects.append((effect, target))

        return {
            "damage": actual,
            "broken": broken,
            "skill_name": self.name,
            "effects": applied_effects
        }