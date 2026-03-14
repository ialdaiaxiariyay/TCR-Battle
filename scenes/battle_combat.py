import random
from utils.config_loader import load_all_light_cones, load_all_relics
from models.equipment import LightCone, Relic


def use_skill(scene, user, target, skill):
    result = skill.use(user, target)
    scene.add_message(f"{user.name} 使用 {skill.name} 造成 {result['damage']} 伤害")
    scene.total_damage_dealt += result["damage"]
    if hasattr(user, "equipment_mgr") and user.equipment_mgr:
        msgs = user.equipment_mgr.trigger_hook("on_skill_use", user, target, skill)
        for msg in msgs:
            scene.add_message(msg)
    if result["damage"] > 0 and target.is_alive():
        scene.add_animation_target(target)
    if result.get("broken"):
        from models.effect import Effect, EffectType

        stun = Effect(
            "眩晕",
            EffectType.DEBUFF,
            1,
            0,
            on_apply=lambda c, e: setattr(c, "stunned", True),
            on_remove=lambda c, e: setattr(c, "stunned", False),
        )
        target.apply_effect(stun)
        scene.add_message(f"{target.name} 陷入眩晕！")
    for effect, target_char in result.get("effects", []):
        scene.add_message(f"{target_char.name} 获得 {effect.name} 效果")
        if effect.on_skill_use:
            effect.on_skill_use(scene, target_char, effect)
    if not target.is_alive() and not user.is_enemy:
        user.energy = min(user.max_energy, user.energy + scene.KILL_ENERGY_GAIN)
        scene.add_message(f"{user.name} 击败敌人，恢复 {scene.KILL_ENERGY_GAIN} 能量")
    user.energy = min(user.max_energy, user.energy)
    if not user.is_enemy and skill.skill_point_gain != 0:
        scene.skill_points = min(
            scene.max_skill_points, scene.skill_points + skill.skill_point_gain
        )
        if skill.skill_point_gain > 0:
            scene.add_message(f"恢复 {skill.skill_point_gain} 战技点")
    scene.remove_dead_characters()
    return result


def enemy_turn(scene):
    enemy = scene.current_char
    alive_players = [p for p in scene.players if p.is_alive()]
    if not alive_players:
        return
    action = enemy.choose_action(alive_players)
    if action is None:
        target = random.choice(alive_players)
        dmg = enemy.atk
        target.take_damage(dmg)
        scene.add_message(f"{enemy.name} 攻击 造成 {dmg} 伤害")
        scene.remove_dead_characters()
    else:
        skill, targets = action
        if skill.target_type == skill.target_type.SELF:
            use_skill(scene, enemy, enemy, skill)
        elif skill.target_type == skill.target_type.SINGLE_ENEMY:
            if targets:
                use_skill(scene, enemy, targets[0], skill)
        elif skill.target_type == skill.target_type.ALL_ENEMIES:
            for target in targets:
                use_skill(scene, enemy, target, skill)
        elif skill.target_type == skill.target_type.SINGLE_ALLY:
            target = targets[0] if targets else enemy
            use_skill(scene, enemy, target, skill)
        elif skill.target_type == skill.target_type.ALL_ALLIES:
            for target in targets:
                use_skill(scene, enemy, target, skill)
    scene.remove_dead_characters()
    scene.finish_turn()


def generate_drops(scene):
    drops = []
    drop_config = scene.level_data.get("drops", {})
    if not drop_config:
        return drops
    for lc_conf in drop_config.get("light_cones", []):
        if random.random() < lc_conf.get("chance", 0):
            all_cones = load_all_light_cones()
            cone_data = all_cones.get(lc_conf["id"])
            if cone_data:
                cone = LightCone.from_dict(cone_data)
                refine = random.randint(
                    lc_conf.get("min_refine", 1), lc_conf.get("max_refine", 1)
                )
                cone.refine_level = refine
                drops.append(cone)
    for relic_conf in drop_config.get("relics", []):
        if random.random() < relic_conf.get("chance", 0):
            all_relics = load_all_relics()
            if "set" in relic_conf:
                candidates = [
                    r
                    for r in all_relics.values()
                    if r.get("set_name") == relic_conf["set"]
                ]
            else:
                candidates = list(all_relics.values())
            if candidates:
                relic_data = random.choice(candidates)
                relic = Relic.from_dict(relic_data)
                level = random.randint(
                    relic_conf.get("min_level", 0), relic_conf.get("max_level", 0)
                )
                for _ in range(level):
                    relic.enhance()
                drops.append(relic)
    return drops
