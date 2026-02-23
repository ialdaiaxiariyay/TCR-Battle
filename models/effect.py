from enum import Enum
from typing import Optional, Callable

class EffectTarget(Enum):
    SELF = "self"
    TARGET = "target"

class EffectType(Enum):
    BUFF = "buff"
    DEBUFF = "debuff"
    DOT = "dot"
    HEAL_OVER_TIME = "hot"
    SHIELD = "shield"

class Effect:
    def __init__(self, name, effect_type, duration, value=0.0,
                 on_apply=None, on_tick=None, on_remove=None,
                 on_skill_use=None, icon=None,max_stack=1, refresh_duration=True):
        self.name = name
        self.type = effect_type
        self.duration = duration
        self.value = value
        self.on_apply = on_apply
        self.on_tick = on_tick
        self.on_remove = on_remove
        self.on_skill_use = on_skill_use
        self.icon = icon
        self.owner = None  # 将在 apply 时设置
        self.max_stack = max_stack
        self.refresh_duration = refresh_duration
        self.stack = 1        # 当前层数

    def apply(self, character):
        """将效果应用到角色（调用 on_apply）"""
        self.owner = character
        if self.on_apply:
            self.on_apply(character, self)

    def tick(self):
        """每回合触发，返回 (消息, 是否仍然有效)"""
        msg = None
        if self.duration > 0:
            self.duration -= 1
        # duration == -1 表示永久效果，不减
        if self.on_tick:
            msg = self.on_tick(self.owner, self)
        still_active = (self.duration != 0)  # 0 表示过期，-1 永久视为有效
        return msg, still_active

    def remove(self):
        """效果移除时调用 on_remove"""
        if self.on_remove:
            self.on_remove(self.owner, self)