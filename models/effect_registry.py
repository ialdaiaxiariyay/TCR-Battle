from models.effect import Effect, EffectType

# ---------- 效果回调函数 ----------
def burn_tick(character, effect):
    damage = int(effect.value)
    character.take_damage(damage)
    return f"{character.name} 受到 {damage} 点灼烧伤害"

def speed_down_apply(character, effect):
    character.speed -= effect.value

def speed_down_remove(character, effect):
    character.speed += effect.value

def atk_buff_apply(character, effect):
    character.atk += effect.value

def atk_buff_remove(character, effect):
    character.atk -= effect.value

def heal_apply(character, effect):
    character.hp = min(character.max_hp, character.hp + effect.value)

def advance_on_skill_use(scene, target, effect):
    scene.modify_action_value(target, effect.value)

def delay_on_skill_use(scene, target, effect):
    scene.modify_action_value(target, -effect.value)

def shield_apply(character, effect):
    character.shield += effect.value  # 护盾值累加

def shield_remove(character, effect):
    character.shield -= effect.value  # 注意：护盾可能已被消耗，需记录实际剩余

def hot_tick(character, effect):
    heal = int(effect.value * effect.stack)  # 每层治疗量
    character.hp = min(character.max_hp, character.hp + heal)
    return f"{character.name} 恢复了 {heal} 点生命"

# ---------- 效果工厂字典 ----------
effect_factories = {
    "BURN": lambda name, duration, value: Effect(
        name, EffectType.DOT, duration, value,
        on_tick=burn_tick
    ),
    "ATK_BUFF": lambda name, duration, value: Effect(
        name, EffectType.BUFF, duration, value,
        on_apply=atk_buff_apply,
        on_remove=atk_buff_remove
    ),
    "SPEED_DOWN": lambda name, duration, value: Effect(
        name, EffectType.DEBUFF, duration, value,
        on_apply=speed_down_apply,
        on_remove=speed_down_remove
    ),
    "HEAL": lambda name, duration, value: Effect(
        name, EffectType.HEAL_OVER_TIME, duration, value,
        on_apply=heal_apply
    ),
    "ADVANCE": lambda name, duration, value: Effect(
        name, EffectType.BUFF, duration, value,
        on_skill_use=advance_on_skill_use
    ),
    "DELAY": lambda name, duration, value: Effect(
        name, EffectType.DEBUFF, duration, value,
        on_skill_use=delay_on_skill_use
    ),
    "SHIELD": lambda name, duration, value: Effect(
        name, EffectType.SHIELD, duration, value,
        on_apply=shield_apply,
        on_remove=shield_remove,
        max_stack=1,
        refresh_duration=False
    ),
    "HEAL_OVER_TIME": lambda name, duration, value: Effect(
        name, EffectType.HEAL_OVER_TIME, duration, value,
        on_tick=hot_tick,
        max_stack=3
    )
}