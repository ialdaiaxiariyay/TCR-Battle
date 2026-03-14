import random
from models.character import Enemy
from models.skill import Skill, SkillType, SkillTarget
from models.element import Element
from models.effect import Effect
from models.effect_registry import effect_factories
from models.effect import EffectTarget
from utils.config_loader import load_all_enemies, load_all_levels


def load_enemies_for_level(scene, level_id):
    all_enemies = load_all_enemies("assets/enemies")
    all_levels = load_all_levels("assets/levels")
    if level_id not in all_levels:
        print(f"警告：关卡 {level_id} 不存在")
        return []
    level_data = all_levels[level_id]
    enemy_ids = level_data.get("enemies", [])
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
    effect_target_map = {
        "SELF": EffectTarget.SELF,
        "TARGET": EffectTarget.TARGET,
    }
    enemies = []
    for item in enemy_ids:
        if isinstance(item, str):
            enemy_id = item
            override = {}
        elif isinstance(item, dict):
            enemy_id = item["id"]
            override = {k: v for k, v in item.items() if k != "id"}
        else:
            continue
        data = all_enemies.get(enemy_id)
        if not data:
            continue
        merged_data = data.copy()
        merged_data.update(override)
        enemy = Enemy(
            name=merged_data["name"],
            hp=merged_data["hp"],
            atk=merged_data["atk"],
            defense=merged_data["defense"],
            speed=merged_data["speed"],
            element=Element(merged_data["element"]),
            max_energy=merged_data.get("max_energy", 120),
            toughness=merged_data.get("toughness", 10),
            weaknesses=[Element(w) for w in merged_data.get("weaknesses", [])],
            ai_type=merged_data.get("ai_type", "random"),
        )
        for skill_info in merged_data.get("skills", []):
            effects = []
            for eff_info in skill_info.get("effects", []):
                eff_type = eff_info["effect_type"]
                if eff_type in effect_factories:
                    effect = effect_factories[eff_type](
                        name=eff_info["name"],
                        duration=eff_info["duration"],
                        value=eff_info["value"],
                    )
                    target = effect_target_map.get(
                        eff_info["target"], EffectTarget.TARGET
                    )
                    effects.append((effect, target))
                else:
                    print(f"警告：未知效果类型 {eff_type}")
            skill = Skill(
                name=skill_info["name"],
                skill_type=skill_type_map[skill_info["type"]],
                element=Element(skill_info["element"]),
                multiplier=skill_info["multiplier"],
                toughness_damage=skill_info["toughness_damage"],
                energy_gain=skill_info["energy_gain"],
                cost_skill_point=skill_info.get("cost_skill_point", 0),
                cost_energy=skill_info.get("cost_energy", 0),
                skill_point_gain=skill_info.get("skill_point_gain", 0),
                effects=effects,
                target_type=target_type_map[skill_info["target_type"]],
            )
            enemy.add_skill(skill)
        enemies.append(enemy)
    return enemies
