from models.element import Element
import random
from models.skill import SkillTarget
from models.equipment import EquipmentManager

class Character:
    def __init__(self, name, hp, atk, defense, speed, element, max_energy=120, is_enemy=False):
        self.name = name
        self.max_hp = hp
        self.hp = hp
        self.atk = atk
        self.defense = defense
        self.speed = speed
        self.element = element
        self.max_energy = max_energy
        self.energy = 0
        self.is_enemy = is_enemy
        self.toughness = 10
        self.max_toughness = 10
        self.is_broken = False
        self.action_value = 0
        self.effects = []
        self.shield = 0
        self.equipment_mgr = None   # 新增，默认为 None

    def _calculate_damage_taken(self, damage):
        return max(1, damage - self.defense // 2)

    def take_damage(self, damage, attacker=None):
        if self.shield > 0:
            absorbed = min(self.shield, damage)
            self.shield -= absorbed
            damage -= absorbed
            if damage <= 0:
                return 0
        if self.is_broken:
            damage = int(damage * 1.25)
        actual = self._calculate_damage_taken(damage)
        self.hp = max(0, self.hp - actual)
        self.energy = min(self.max_energy, self.energy + 10)

        # 触发装备的 on_damage_taken 钩子（仅当有装备管理器时）
        if self.equipment_mgr:
            self.equipment_mgr.trigger_hook("on_damage_taken", self, actual, attacker)

        return actual

    def reduce_toughness(self, value, attacker_element=None):
        if self.is_enemy and not self.is_broken:
            self.toughness = max(0, self.toughness - value)
            if self.toughness == 0:
                self.is_broken = True
                self.energy += 5
                # 触发装备的 on_weakness_break 钩子
                if self.equipment_mgr:
                    self.equipment_mgr.trigger_hook("on_weakness_break", self)
                return True
        return False

    def is_alive(self):
        return self.hp > 0

    def apply_effect(self, effect):
        # 查找同名效果
        for existing in self.effects:
            if existing.name == effect.name:
                if existing.max_stack > 1:
                    existing.stack = min(existing.max_stack, existing.stack + effect.stack)
                    if effect.refresh_duration:
                        existing.duration = max(existing.duration, effect.duration)
                else:
                    if effect.refresh_duration:
                        existing.duration = max(existing.duration, effect.duration)
                return
        effect.apply(self)
        self.effects.append(effect)

    def remove_effect(self, effect):
        if effect in self.effects:
            effect.remove()
            self.effects.remove(effect)

    def remove_effects_by_type(self, effect_type):
        to_remove = [e for e in self.effects if e.type == effect_type]
        for e in to_remove:
            self.remove_effect(e)

    def on_turn_start(self):
        messages = []
        to_remove = []
        for effect in self.effects:
            msg, still_active = effect.tick()
            if msg:
                messages.append(msg)
            if not still_active:
                to_remove.append(effect)
        for effect in to_remove:
            self.remove_effect(effect)
            messages.append(f"{self.name} 的 {effect.name} 效果结束了")
        # 触发装备钩子
        if self.equipment_mgr:
            eq_msgs = self.equipment_mgr.trigger_hook("on_turn_start", self)
            for msg in eq_msgs:
                messages.append(msg)
        return messages


class PlayerCharacter(Character):
    def __init__(self, char_id: str, name, hp, atk, defense, speed, element, max_energy=120):
        super().__init__(name, hp, atk, defense, speed, element, max_energy, is_enemy=False)
        self.id = char_id                     # 角色唯一标识（文件名）
        self.base_hp = hp
        self.base_atk = atk
        self.base_def = defense
        self.base_speed = speed
        self.base_max_skill_points = 0        # 供战技点上限加成使用
        self.equipment_mgr = EquipmentManager(self)
        self.skills = []
        self.level = 1
        self.exp = 0
        self.max_exp = self._calc_exp_for_next_level(1)

    def _calc_exp_for_next_level(self, current_level):
        """计算从当前级升到下一级所需经验，可自定义公式"""
        return 100 + (current_level - 1) * 50   # 示例：100, 150, 200, ...

    def gain_exp(self, amount):
        """获得经验，处理升级"""
        self.exp += amount
        upgraded = False
        while self.exp >= self.max_exp and self.level < 100:  # 设等级上限100
            self.exp -= self.max_exp
            self.level += 1
            self.max_exp = self._calc_exp_for_next_level(self.level)
            upgraded = True
            # 升级带来的属性提升（示例：每级+5%基础属性）
            self.base_hp = int(self.base_hp * 1.05)
            self.base_atk = int(self.base_atk * 1.05)
            self.base_def = int(self.base_def * 1.05)
            self.base_speed = int(self.base_speed * 1.02)
            self.recalc_stats()   # 重新计算装备加成后的最终属性
        return upgraded

    def to_dict(self):
        """将角色数据序列化为字典，用于存档"""
        return {
            "id": self.id,
            "level": self.level,
            "exp": self.exp,
            "max_exp": self.max_exp,
            "base_hp": self.base_hp,
            "base_atk": self.base_atk,
            "base_def": self.base_def,
            "base_speed": self.base_speed,
            "light_cone": self.equipment_mgr.light_cone.name if self.equipment_mgr.light_cone else None,
            "relics": [r.name if r else None for r in self.equipment_mgr.relics]
        }

    @classmethod
    def from_dict(cls, data, base_character_info):
        """
        从字典恢复角色实例。
        base_character_info 是原始角色基础数据（如从 JSON 加载的），用于构建初始对象。
        """
        # 先创建基础角色（使用原始基础属性）
        char = cls(
            char_id=data["id"],
            name=base_character_info["name"],
            hp=base_character_info["hp"],
            atk=base_character_info["atk"],
            defense=base_character_info["defense"],
            speed=base_character_info["speed"],
            element=Element(base_character_info["element"]),
            max_energy=base_character_info["max_energy"]
        )
        # 恢复等级经验（覆盖初始值）
        char.level = data["level"]
        char.exp = data["exp"]
        char.max_exp = data["max_exp"]
        char.base_hp = data["base_hp"]
        char.base_atk = data["base_atk"]
        char.base_def = data["base_def"]
        char.base_speed = data["base_speed"]
        # 恢复装备（需要外部提供装备字典映射）
        return char

    def add_skill(self, skill):
        self.skills.append(skill)

    def recalc_stats(self):
        """重新计算装备加成后的最终属性"""
        total_mod = self.equipment_mgr.get_total_stat_modifier()
        self.max_hp = self.base_hp + total_mod.hp
        if self.hp > self.max_hp:
            self.hp = self.max_hp
        self.atk = self.base_atk + total_mod.atk
        self.defense = self.base_def + total_mod.defense
        self.speed = self.base_speed + total_mod.speed

    # 装备方法简化为直接调用 equipment_mgr
    def equip_light_cone(self, light_cone):
        self.equipment_mgr.equip_light_cone(light_cone)

    def equip_relic(self, relic, slot):
        self.equipment_mgr.equip_relic(relic, slot)


class Enemy(Character):
    def __init__(self, name, hp, atk, defense, speed, element,
                 max_energy=120, toughness=10, weaknesses=None, ai_type="random"):
        super().__init__(name, hp, atk, defense, speed, element,
                         max_energy, is_enemy=True)
        self.toughness = toughness
        self.max_toughness = toughness
        self.skills = []
        self.weaknesses = weaknesses if weaknesses is not None else []
        self.ai_type = ai_type

    def add_skill(self, skill):
        self.skills.append(skill)

    def choose_action(self, players):
        if not self.skills:
            return None
        if self.ai_type == "random":
            skill = random.choice(self.skills)
            targets = self._select_targets_for_skill(skill, players)
            return skill, targets
        elif self.ai_type == "lowest_hp":
            attack_skills = [s for s in self.skills 
                             if s.target_type in (SkillTarget.SINGLE_ENEMY, SkillTarget.ALL_ENEMIES)]
            if attack_skills:
                skill = attack_skills[0]
                if skill.target_type == SkillTarget.SINGLE_ENEMY:
                    target = min(players, key=lambda p: p.hp)
                    targets = [target]
                else:
                    targets = players
                return skill, targets
        skill = random.choice(self.skills)
        targets = self._select_targets_for_skill(skill, players)
        return skill, targets

    def _select_targets_for_skill(self, skill, players):
        if skill.target_type == SkillTarget.SELF:
            return [self]
        elif skill.target_type == SkillTarget.SINGLE_ENEMY:
            return [random.choice(players)] if players else []
        elif skill.target_type == SkillTarget.ALL_ENEMIES:
            return players
        elif skill.target_type == SkillTarget.SINGLE_ALLY:
            return [self]
        else:
            return []