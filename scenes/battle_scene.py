import pygame
import random
import time
from models.character import Enemy
from models.skill import Skill, SkillType, SkillTarget
from models.element import Element
from models.effect import EffectTarget
from models.effect_registry import effect_factories
from utils.config_loader import load_all_enemies, load_all_levels

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from main import Game
    from models.character import PlayerCharacter, Character

class BattleScene:
    def __init__(self, game: "Game", level_id, player_team: list["PlayerCharacter"]):
        self.game = game
        self.level_id = level_id
        self.players = player_team
        self.enemies = self.load_enemies_for_level(level_id)
        self.all_characters = self.players + self.enemies

        self.bg_key = f"battle/{level_id}"  # 背景配置键
        self.animation_targets = []  # 动画目标列表

        self.paused = False
        self.pause_options = ["继续游戏", "设置", "返回主菜单"]
        self.pause_selected = 0

        # 新增：累计伤害
        self.total_damage_dealt = 0

        # 从关卡配置获取经验奖励
        all_levels = load_all_levels("assets/levels")
        level_data = all_levels.get(level_id, {})
        self.level_data = level_data
        self.exp_reward = level_data.get("exp_reward", 100)  # 默认100

        # ----- 行动条机制（周期/频率模型） -----
        self.ACTION_CYCLE = 10000.0                # 基准周期常数
        self.TIME_SCALE = 1                      # 时间缩放因子（控制游戏节奏）
        self.current_char = None                     # 当前行动的角色
        self.pending_queue = []                      # 待行动队列（按到达顺序）

        # 初始化所有角色的行动值 = 周期（10000 / 速度）
        for char in self.all_characters:
            if char.speed > 0:
                char.action_value = self.ACTION_CYCLE / char.speed
            else:
                char.action_value = float('inf')     # 速度为0则永不行动
        self.select_next_character()                  # 初始选取第一个行动者

        # ----- 战斗计时与轮次（忘却之庭规则） -----
        self.elapsed_time = 0.0                       # 战斗已耗时（秒）
        self.current_round = 1                         # 当前轮次（从1开始）
        self.ROUND_TIMES = [150, 100]                  # 首轮150秒，后续每轮100秒

        # ----- 战技点系统 -----
        self.base_max_skill_points = 5
        self.bonus_max_skill_points = sum(p.base_max_skill_points for p in self.players if p.is_alive())
        self.max_skill_points = self.base_max_skill_points + self.bonus_max_skill_points
        self.skill_points = self.max_skill_points

        # ----- 状态管理 -----
        self.state = "action"  # action, selecting_target, animating
        self.current_action = {}
        self.selected_skill_index = 0
        self.selected_target_index = 0
        self.target_list = []

        # ----- 消息系统 -----
        self.messages = []
        self.max_messages = 10
        self.message_timer = 10.0
        self.font = self.game.resource_mgr.get_font("lolita")
        self.font_16 = self.game.resource_mgr.get_font("lolita", 16)
        self.small_font = self.game.resource_mgr.get_font("lolita", 12)

        self.game.resource_mgr.play_music("KeterBattle")

    KILL_ENERGY_GAIN = 20

    # ---------- 行动条核心方法 ----------
    def select_next_character(self):
        """从待行动队列中取出第一个作为当前行动者，若无则从所有角色中选出行动值最小的（≤0）"""
        if self.pending_queue:
            self.current_char = self.pending_queue.pop(0)
            # 注意：此时 action_value 应为0（已满条），但为了安全，设为0
            self.current_char.action_value = 0
        else:
            # 检查是否有角色行动值 ≤0（未在队列中，但可能由于速度变化导致）
            candidates = [c for c in self.all_characters if c.is_alive() and c.action_value <= 0]
            if not candidates:
                self.current_char = None
                return
            # 选择行动值最小的（即最接近0的），若有多个0，按速度？这里简单取第一个
            self.current_char = min(candidates, key=lambda c: c.action_value)
            # 将其从候选移除
        # 触发回合开始效果
        turn_msgs = self.current_char.on_turn_start()
        for m in turn_msgs:
            self.add_message(m)
                # 额外触发装备钩子
        if hasattr(self.current_char, 'equipment_mgr') and self.current_char.equipment_mgr:
            eq_msgs = self.current_char.equipment_mgr.trigger_hook("on_turn_start", self.current_char)
            for msg in eq_msgs:
                self.add_message(msg)
        # 如果角色在回合开始时死亡，清理并重新选择
        if not self.current_char.is_alive():
            self.remove_dead_characters()
            self.select_next_character()

    def finish_turn(self):
        """角色行动完毕后调用，重置行动值并准备下一个角色"""
        # 重置当前角色的行动值为新周期（基于当前速度）
        if self.current_char and hasattr(self.current_char, 'equipment_mgr') and self.current_char.equipment_mgr:
            eq_msgs = self.current_char.equipment_mgr.trigger_hook("on_turn_end", self.current_char)
            for msg in eq_msgs:
                self.add_message(msg)
        if self.current_char and self.current_char.is_alive():
            self.current_char.action_value = self.ACTION_CYCLE / self.current_char.speed
        self.state = "action"
        self.current_char = None
        # 立即尝试选取下一个角色
        self.select_next_character()

    def modify_action_value(self, char, percent):
        """
        修改角色的剩余行动时间（行动提前/延后）。
        percent: 百分比（例如0.2表示20%拉条，-0.1表示10%推条）。
        拉条：新行动值 = 行动值 - 周期 * percent
        推条：新行动值 = 行动值 + 周期 * |percent|
        若结果 ≤ 0，则将角色加入待行动队列。
        """
        if char.speed <= 0:
            return
        cycle = self.ACTION_CYCLE / char.speed
        delta = cycle * percent
        char.action_value -= delta
        char.action_value = max(0, char.action_value)  # 不能小于0

        # 如果行动值 ≤ 0，表示已满条，加入待行动队列
        if char.action_value <= 0 and char.is_alive():
            char.action_value = 0  # 归零
            if char not in self.pending_queue:
                self._insert_into_pending_queue(char)
            # 如果当前没有行动者，立即选择下一个
            if self.current_char is None:
                self.select_next_character()

    def _insert_into_pending_queue(self, char):
        """将角色按速度降序插入待行动队列（速度快的优先）"""
        if char in self.pending_queue:
            return
        # 插入排序：找到第一个速度小于等于当前角色的位置
        for i, c in enumerate(self.pending_queue):
            if c.speed <= char.speed:
                self.pending_queue.insert(i, char)
                return
        self.pending_queue.append(char)

    def adjust_speed(self, char, new_speed):
        if char.speed == new_speed:
            return
        old_speed = char.speed
        char.speed = new_speed
        if new_speed <= 0:
            char.action_value = float('inf')
            return
        if char in self.pending_queue:
            return
        char.action_value = char.action_value * (old_speed / new_speed)
        if char.action_value <= 0 and char.is_alive():
            char.action_value = 0
            if char not in self.pending_queue:
                self._insert_into_pending_queue(char)

    # ---------- 辅助方法 ----------
    def remove_dead_characters(self):
        """移除死亡角色，更新列表和待行动队列"""
        self.all_characters = [c for c in self.all_characters if c.is_alive()]
        self.players = [p for p in self.players if p.is_alive()]
        self.enemies = [e for e in self.enemies if e.is_alive()]
        self.pending_queue = [c for c in self.pending_queue if c.is_alive()]

    def get_current_character(self):
        return self.current_char

    def get_action_order(self, max_count=6):
        """
        返回按剩余行动时间升序排列的存活角色列表（越靠前越先行动）。
        剩余时间 = action_value（已满条的角色为0，会被排在最前）。
        """
        alive = [c for c in self.all_characters if c.is_alive()]
        # 先按是否在待行动队列排序（队列中的优先），再按 action_value 升序
        alive.sort(key=lambda c: (0 if c in self.pending_queue else 1, c.action_value))
        return alive[:max_count]

    def get_round_remaining_time(self):
        """返回当前轮次剩余时间（秒）"""
        if self.current_round == 1:
            end_time = 150
        else:
            end_time = 150 + (self.current_round - 1) * 100
        return max(0, end_time - self.elapsed_time)

    def use_skill(self, user: "PlayerCharacter", target:"Character", skill):
        result = skill.use(user, target)
        self.add_message(f"{user.name} 使用 {skill.name} 造成 {result['damage']} 伤害")
        self.total_damage_dealt += result['damage']

        # 触发装备的 on_skill_use 钩子
        if hasattr(user, 'equipment_mgr') and user.equipment_mgr:
            msgs = user.equipment_mgr.trigger_hook("on_skill_use", user, target, skill)
            for msg in msgs:
                self.add_message(msg)

        # 添加受击动画（仅当目标存活且造成了伤害）
        if result['damage'] > 0 and target.is_alive():
            self.add_animation_target(target)

        if result.get("broken"):
            # 创建眩晕效果（持续1回合，无法行动）
            from models.effect import Effect, EffectType
            stun = Effect("眩晕", EffectType.DEBUFF, 1, 0,
                        on_apply=lambda c, e: setattr(c, 'stunned', True),
                        on_remove=lambda c, e: setattr(c, 'stunned', False))
            target.apply_effect(stun)
            self.add_message(f"{target.name} 陷入眩晕！")

        for effect, target_char in result.get("effects", []):
            self.add_message(f"{target_char.name} 获得 {effect.name} 效果")
            if effect.on_skill_use:
                effect.on_skill_use(self, target_char, effect)
        if not target.is_alive() and not user.is_enemy:
            user.energy = min(user.max_energy, user.energy + self.KILL_ENERGY_GAIN)
            self.add_message(f"{user.name} 击败敌人，恢复 {self.KILL_ENERGY_GAIN} 能量")
        user.energy = min(user.max_energy, user.energy)
        if not user.is_enemy and skill.skill_point_gain != 0:
            self.skill_points = min(self.max_skill_points, self.skill_points + skill.skill_point_gain)
            if skill.skill_point_gain > 0:
                self.add_message(f"恢复 {skill.skill_point_gain} 战技点")
        self.remove_dead_characters()
        return result

    def _calculate_total_damage(self):
        return self.total_damage_dealt

    def _calculate_exp_gain(self, result):
        if result == "victory":
            return self.exp_reward
        return 0
    
    def add_message(self, msg):
        if msg is not None:
            self.messages.append((str(msg), self.message_timer))  # message_lifetime 需定义
            if len(self.messages) > self.max_messages:
                self.messages.pop(0)

    def load_enemies_for_level(self, level_id):
        # level_id 是字符串，例如 "level_0"
        all_enemies = load_all_enemies("assets/enemies")
        all_levels = load_all_levels("assets/levels")

        if level_id not in all_levels:
            print(f"警告：关卡 {level_id} 不存在")
            return []

        level_data = all_levels[level_id]
        enemy_ids = level_data.get("enemies", [])

        # 枚举映射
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
        for item in enemy_ids:   # item 可能是字符串或字典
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

            # 将覆盖值合并到 data 中（覆盖优先）
            merged_data = data.copy()
            merged_data.update(override)

            # 用合并后的数据创建敌人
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
                ai_type=merged_data.get("ai_type", "random")
            )

            for skill_info in merged_data.get("skills", []):
                effects = []
                for eff_info in skill_info.get("effects", []):
                    eff_type = eff_info["effect_type"]
                    if eff_type in effect_factories:
                        effect = effect_factories[eff_type](
                            name=eff_info["name"],
                            duration=eff_info["duration"],
                            value=eff_info["value"]
                        )
                        target = effect_target_map.get(eff_info["target"], EffectTarget.TARGET)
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
                    target_type=target_type_map[skill_info["target_type"]]
                )
                enemy.add_skill(skill)

            enemies.append(enemy)

        return enemies

    def check_battle_end(self):
        self.remove_dead_characters()
        alive_players = [p for p in self.players if p.is_alive()]
        alive_enemies = [e for e in self.enemies if e.is_alive()]
        if not alive_players:
            return "defeat"
        if not alive_enemies:
            return "victory"
        return None

    def handle_events(self, events):
        current = self.get_current_character()
        if not current:
            return

        for event in events:
            action = self.game.input_handler.handle_event(event)
            if not action:
                continue

            if self.paused:
                # 暂停菜单输入处理
                if action == 'UP':
                    self.pause_selected = (self.pause_selected - 1) % len(self.pause_options)
                elif action == 'DOWN':
                    self.pause_selected = (self.pause_selected + 1) % len(self.pause_options)
                elif action == 'CONFIRM':
                    selected = self.pause_options[self.pause_selected]
                    if selected == "继续游戏":
                        self.paused = False
                    elif selected == "设置":
                        self.add_message("设置功能开发中...")
                    elif selected == "返回主菜单":
                        self.game.goto_menu()
                elif action in ('CANCEL', 'MENU'):
                    self.paused = False
                # 重要：无论处理了什么动作，立即跳过正常战斗逻辑
                continue

            # 以下是正常战斗输入处理（保持不变）
            current = self.get_current_character()
            if not current:
                return

            if action == 'MENU':
                self.paused = True
                return

            # 行动阶段：玩家选择技能
            if self.state == "action" and not current.is_enemy:
                if action == 'UP':
                    self.selected_skill_index = (
                        self.selected_skill_index - 1
                    ) % len(current.skills)
                elif action == 'DOWN':
                    self.selected_skill_index = (
                        self.selected_skill_index + 1
                    ) % len(current.skills)
                elif action == 'CONFIRM':
                    skill = current.skills[self.selected_skill_index]
                    # 检查能量/战技点
                    if skill.type == SkillType.ULTIMATE and current.energy < skill.cost_energy:
                        self.add_message("能量不足！")
                        self.message_timer = 1.0
                        continue
                    if skill.type == SkillType.SKILL and self.skill_points < skill.cost_skill_point:
                        self.add_message("战技点不足！")
                        self.message_timer = 1.0
                        continue

                    if skill.target_type == SkillTarget.SELF:
                        # 自指技能：立即释放
                        if skill.cost_skill_point > 0 and not current.is_enemy:
                            self.skill_points -= skill.cost_skill_point
                        if skill.cost_energy > 0:
                            current.energy -= skill.cost_energy
                        self.use_skill(current, current, skill)
                        if skill.type == SkillType.NORMAL and not current.is_enemy:
                            self.skill_points = min(self.max_skill_points, self.skill_points + 1)
                        self.finish_turn()
                    else:
                        # 其他技能：生成目标列表
                        if skill.target_type in (SkillTarget.SINGLE_ENEMY, SkillTarget.ALL_ENEMIES):
                            targets = [e for e in self.enemies if e.is_alive()]
                        else:  # SINGLE_ALLY, ALL_ALLIES
                            targets = [p for p in self.players if p.is_alive()]
                        if not targets:
                            self.add_message("没有合适的目标")
                            continue

                        self.target_list = targets
                        self.selected_target_index = 0
                        self.current_action = {
                            "skill": skill,
                            "user": current,
                            "is_aoe": skill.target_type in (SkillTarget.ALL_ENEMIES, SkillTarget.ALL_ALLIES)
                        }
                        self.state = "selecting_target"

            # 目标选择阶段
            elif self.state == "selecting_target":
                if action == 'UP':
                    self.selected_target_index = (
                        self.selected_target_index - 1
                    ) % len(self.target_list)
                elif action == 'DOWN':
                    self.selected_target_index = (
                        self.selected_target_index + 1
                    ) % len(self.target_list)
                elif action == 'CONFIRM':
                    skill = self.current_action["skill"]
                    user = self.current_action["user"]
                    is_aoe = self.current_action.get("is_aoe", False)

                    if skill.cost_skill_point > 0 and not user.is_enemy:
                        self.skill_points -= skill.cost_skill_point
                    if skill.cost_energy > 0:
                        user.energy -= skill.cost_energy

                    if is_aoe:
                        for target in self.target_list:
                            self.use_skill(user, target, skill)
                    else:
                        target = self.target_list[self.selected_target_index]
                        self.use_skill(user, target, skill)

                    if skill.type == SkillType.NORMAL and not user.is_enemy:
                        self.skill_points = min(self.max_skill_points, self.skill_points + 1)

                    self.state = "action"
                    self.finish_turn()

                elif action in ('CANCEL', 'MENU'):
                    self.state = "action"
                    self.current_action = {}

    def enemy_turn(self):
        enemy = self.current_char
        alive_players = [p for p in self.players if p.is_alive()]
        if not alive_players:
            return

        action = enemy.choose_action(alive_players)
        if action is None:  # 没有技能，执行普通攻击
            target = random.choice(alive_players)
            dmg = enemy.atk
            target.take_damage(dmg)
            self.add_message(f"{enemy.name} 攻击 造成 {dmg} 伤害")
            self.remove_dead_characters()
        else:
            skill, targets = action
            # 根据技能目标类型调用 use_skill
            if skill.target_type == SkillTarget.SELF:
                self.use_skill(enemy, enemy, skill)
            elif skill.target_type == SkillTarget.SINGLE_ENEMY:
                if targets:
                    self.use_skill(enemy, targets[0], skill)
            elif skill.target_type == SkillTarget.ALL_ENEMIES:
                for target in targets:
                    self.use_skill(enemy, target, skill)
            elif skill.target_type == SkillTarget.SINGLE_ALLY:
                target = targets[0] if targets else enemy
                self.use_skill(enemy, target, skill)
            elif skill.target_type == SkillTarget.ALL_ALLIES:
                for target in targets:
                    self.use_skill(enemy, target, skill)

        self.remove_dead_characters()
        self.finish_turn()


    def add_animation_target(self, char):
        """为角色添加攻击受击动画"""
        self.animation_targets.append({
            "char": char,
            "timer": 0.3,          # 动画持续时间（秒）
            "offset": 0,           # 垂直偏移量（像素）
            "alpha": 255           # 透明度（0-255）
        })

    # 在 update 中更新动画
    def update_animations(self, dt):
        to_remove = []
        for anim in self.animation_targets:
            anim["timer"] -= dt
            if anim["timer"] <= 0:
                to_remove.append(anim)
                continue
            # 计算偏移：使用正弦函数在 -10 到 10 之间浮动
            t = 1.0 - anim["timer"] / 0.3  # 0 → 1
            # 浮动：先向上再向下，使用 sin 曲线
            anim["offset"] = -10 * (t * (1 - t)) * 4  # 抛物线，最高点 -10 像素
            # 透明度：先变淡再恢复，使用 sin 曲线
            anim["alpha"] = int(255 * (1 - (t * (1 - t)) * 2))  # 透明度最低时约 128
        for anim in to_remove:
            self.animation_targets.remove(anim)

    # 在绘制角色时，检查是否在动画中
    def draw_character_name(self, screen, char, x, y, name_color):
        """绘制角色名称，考虑动画效果"""
        for anim in self.animation_targets:
            if anim["char"] is char:
                # 如果有动画，应用偏移和透明度
                # 创建一个临时 surface 绘制文字，然后调整透明度
                text_surf = self.font.render(char.name, True, name_color)
                text_surf.set_alpha(anim["alpha"])
                screen.blit(text_surf, (x, y + anim["offset"]))
                return
        # 正常绘制
        text_surf = self.font.render(char.name, True, name_color)
        screen.blit(text_surf, (x, y))

    def _generate_drops(self) -> list:
        """根据关卡配置生成掉落物品列表"""
        drops = []
        drop_config = self.level_data.get("drops", {})
        if not drop_config:
            return drops

        # 光锥掉落
        for lc_conf in drop_config.get("light_cones", []):
            if random.random() < lc_conf.get("chance", 0):
                from utils.config_loader import load_all_light_cones
                from models.equipment import LightCone
                all_cones = load_all_light_cones()
                cone_data = all_cones.get(lc_conf["id"])
                if cone_data:
                    cone = LightCone.from_dict(cone_data)
                    refine = random.randint(lc_conf.get("min_refine", 1), lc_conf.get("max_refine", 1))
                    cone.refine_level = refine
                    drops.append(cone)

        # 遗器掉落
        for relic_conf in drop_config.get("relics", []):
            if random.random() < relic_conf.get("chance", 0):
                from utils.config_loader import load_all_relics
                from models.equipment import Relic
                all_relics = load_all_relics()
                # 如果指定了套装，筛选该套装的遗器
                if "set" in relic_conf:
                    candidates = [r for r in all_relics.values() if r.get("set_name") == relic_conf["set"]]
                else:
                    candidates = list(all_relics.values())
                if candidates:
                    relic_data = random.choice(candidates)
                    relic = Relic.from_dict(relic_data)
                    level = random.randint(relic_conf.get("min_level", 0), relic_conf.get("max_level", 0))
                    for _ in range(level):
                        relic.enhance()   # 强化至随机等级
                    drops.append(relic)

        return drops

    def update(self, dt):

        if self.paused:
            self.update_animations(dt)
            return
        # 1. 更新战斗计时
        self.elapsed_time += dt
        # 轮次更新
        if self.current_round == 1 and self.elapsed_time > 150:
            self.current_round = 2
        elif self.current_round > 1 and self.elapsed_time > 150 + (self.current_round - 1) * 100:
            self.current_round += 1

        # 2. 更新所有存活且不在待行动队列、且不是当前角色的行动值（减少）
        for char in self.all_characters:
            if char.is_alive() and char != self.current_char and char not in self.pending_queue:
                # 行动值减少 = 时间流逝 * 速度 * 缩放因子
                char.action_value -= dt * char.speed * self.TIME_SCALE
                # 如果减少后 ≤ 0，则加入待行动队列
                if char.action_value <= 0:
                    char.action_value = 0
                    if char not in self.pending_queue:
                        self._insert_into_pending_queue(char)

        # 3. 如果当前没有行动者，尝试从待行动队列选取下一个
        if self.current_char is None:
            self.select_next_character()

        # 4. 消息计时
        new_messages = []
        for msg, t in self.messages:
            t -= dt
            if t > 0:
                new_messages.append((msg, t))
        self.messages = new_messages

        # 在 update 中更新动画
        self.update_animations(dt)

        # 5. 战斗结束检测
        result = self.check_battle_end()
        if result:
            stats = {
                "rounds": self.current_round,
                "total_damage": self._calculate_total_damage(),
                "exp_gained": self._calculate_exp_gain(result),
                "drops": []  # 留空
            }
            if result == "victory":
                # 完成关卡
                self.game.complete_level(self.level_id)
                # 给存活角色加经验
                alive_count = len([p for p in self.players if p.is_alive()])
                if alive_count > 0:
                    exp_per_char = stats["exp_gained"] // alive_count
                    for char in self.players:
                        if char.is_alive():
                            char.gain_exp(exp_per_char)
                self.game.save_team(self.players)
                drops = self._generate_drops()          # 调用新方法
                if drops:
                    self.game.add_drops_to_bag(drops)
                    stats["drops"] = [item.name for item in drops]   # 记录名称用于显示
            self.game.goto_battle_result(result, self.players, stats)
            return

        # 6. 敌人自动行动
        if self.current_char and self.current_char.is_enemy and self.state == "action":
            self.enemy_turn()

    def draw(self, screen):
        # 1. 绘制背景
        self.game.bg_mgr.draw(screen, self.bg_key)

        if self.paused:
            # 半透明遮罩
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (0, 0))

            # 菜单面板
            menu_width, menu_height = 400, 300
            menu_x = (1280 - menu_width) // 2
            menu_y = (720 - menu_height) // 2
            pygame.draw.rect(screen, (50, 50, 70), (menu_x, menu_y, menu_width, menu_height))
            pygame.draw.rect(screen, (200, 200, 200), (menu_x, menu_y, menu_width, menu_height), 3)

            # 标题
            title = self.font.render("暂停", True, (255, 255, 0))
            screen.blit(title, (menu_x + menu_width//2 - title.get_width()//2, menu_y + 30))

            # 选项
            for i, opt in enumerate(self.pause_options):
                color = (255, 255, 0) if i == self.pause_selected else (255, 255, 255)
                text = self.font.render(opt, True, color)
                screen.blit(text, (menu_x + 50, menu_y + 100 + i * 50))

            # 提示
            tip = self.small_font.render("↑/↓ 选择, Z 确认, X 返回", True, (200, 200, 200))
            screen.blit(tip, (menu_x + 50, menu_y + menu_height - 50))

        # ========== 敌人绘制 ==========
        y = 50
        for i, enemy in enumerate(self.enemies):
            if not enemy.is_alive():
                color = (100, 100, 100)
                self.draw_character_name(screen, enemy, 100, y, color)
                y += 60
                continue

            # 名称（动画绘制）
            self.draw_character_name(screen, enemy, 100, y, (255, 100, 100))

            # 血条
            hp_percent = enemy.hp / enemy.max_hp
            bar_width = 200
            hp_bar_width = int(bar_width * hp_percent)
            pygame.draw.rect(screen, (150, 0, 0), (100, y + 20, bar_width, 10))
            pygame.draw.rect(screen, (255, 0, 0), (100, y + 20, hp_bar_width, 10))

            # 【新增】血量数字显示
            hp_text = self.small_font.render(f"{enemy.hp}/{enemy.max_hp}", True, (255, 255, 255))
            screen.blit(hp_text, (320, y + 18))

            # 韧性条
            tough_percent = enemy.toughness / enemy.max_toughness
            tough_bar_width = int(bar_width * tough_percent)
            pygame.draw.rect(screen, (100, 100, 100), (100, y + 32, bar_width, 6))
            pygame.draw.rect(screen, (255, 255, 0), (100, y + 32, tough_bar_width, 6))

            # 效果显示
            effect_x = 350
            effect_spacing = 70
            max_effects = 3
            for idx, eff in enumerate(enemy.effects):
                if idx >= max_effects:
                    more_text = self.small_font.render("...", True, (200, 200, 200))
                    screen.blit(more_text, (effect_x, y))
                    break
                eff_short = f"{eff.name[:2]}{eff.duration}" + (f"x{eff.stack}" if eff.stack > 1 else "")
                eff_surf = self.small_font.render(eff_short, True, (200, 200, 255))
                screen.blit(eff_surf, (effect_x, y))
                effect_x += effect_spacing
            y += 80

        # ========== 玩家绘制 ==========
        y = 400
        for player in self.players:
            if not player.is_alive():
                color = (100, 100, 100)
                self.draw_character_name(screen, player, 100, y, color)
            else:
                # 名称（动画绘制）
                self.draw_character_name(screen, player, 100, y, (100, 255, 100))

                # 血条
                hp_percent = player.hp / player.max_hp
                bar_width = 200
                hp_bar_width = int(bar_width * hp_percent)
                pygame.draw.rect(screen, (0, 100, 0), (100, y + 20, bar_width, 10))
                pygame.draw.rect(screen, (0, 255, 0), (100, y + 20, hp_bar_width, 10))

                # 【新增】血量数字显示
                hp_text = self.small_font.render(f"{player.hp}/{player.max_hp}", True, (255, 255, 255))
                screen.blit(hp_text, (320, y + 18))

                # 能量条
                energy_percent = player.energy / player.max_energy
                energy_bar_width = int(bar_width * energy_percent)
                pygame.draw.rect(screen, (0, 0, 150), (100, y + 32, bar_width, 6))
                pygame.draw.rect(screen, (0, 100, 255), (100, y + 32, energy_bar_width, 6))

            # 效果显示
            effect_x = 350
            effect_spacing = 70
            max_effects = 3
            for idx, eff in enumerate(player.effects):
                if idx >= max_effects:
                    more_text = self.small_font.render("...", True, (200, 200, 200))
                    screen.blit(more_text, (effect_x, y))
                    break
                eff_short = f"{eff.name[:2]}{eff.duration}" + (f"x{eff.stack}" if eff.stack > 1 else "")
                eff_surf = self.small_font.render(eff_short, True, (200, 255, 200))
                screen.blit(eff_surf, (effect_x, y))
                effect_x += effect_spacing
            y += 60

        # ========== 右侧信息区域（已调整布局）==========
        # 战技点（移至 (800,570) 避免重叠）
        sp_str = "战技点: " + "●" * self.skill_points + "○" * (self.max_skill_points - self.skill_points)
        sp_text = self.font.render(sp_str, True, (255, 255, 255))
        screen.blit(sp_text, (800, 570))

        # 轮次与行动顺序
        round_text = f"第 {self.current_round} 轮  剩余 {self.get_round_remaining_time():.1f}s"
        round_surf = self.font.render(round_text, True, (200, 200, 255))
        screen.blit(round_surf, (800, 50))

        order_list = self.get_action_order(6)
        if order_list:
            lines = ["行动顺序 (剩余时间):"]
            for idx, char in enumerate(order_list):
                prefix = "→ " if char == self.current_char else "  "
                if char in self.pending_queue:
                    time_str = "即将行动"
                else:
                    time_str = f"{char.action_value:.2f}s"
                if char.is_enemy:
                    name_color = (255, 150, 150)
                else:
                    name_color = (150, 255, 150)
                line = f"{prefix}{char.name[:4]} {time_str}"
                lines.append(line)
            for i, line in enumerate(lines):
                color = (200, 200, 200) if i == 0 else name_color if i > 0 else (200,200,200)
                text = self.small_font.render(line, True, color)
                screen.blit(text, (800, 100 + i * 20))
        else:
            text = self.small_font.render("行动顺序: 无", True, (200, 200, 200))
            screen.blit(text, (800, 100))

        # 当前行动角色
        if self.current_char:
            cur_text = self.font.render(f"当前行动: {self.current_char.name}", True, (255, 255, 0))
            screen.blit(cur_text, (800, 250))

        # 历史消息绘制在屏幕中央
        if self.messages:
            msg_start_y = 200
            msg_spacing = 25
            recent_msgs = self.messages[-10:][::-1]  # 最近的消息在前
            for i, (msg, t) in enumerate(recent_msgs):
                # 使用 16 号字体
                text_surf = self.font_16.render(msg, True, (255, 255, 100))
                # 计算居中 x 坐标
                msg_x = (1280 - text_surf.get_width()) // 2
                # 绘制半透明背景
                bg_rect = pygame.Rect(msg_x - 5, msg_start_y + i * msg_spacing - 2,
                                    text_surf.get_width() + 10, text_surf.get_height() + 4)
                bg_surf = pygame.Surface((bg_rect.width, bg_rect.height), pygame.SRCALPHA)
                bg_surf.fill((0, 0, 0, 128))
                screen.blit(bg_surf, (bg_rect.x, bg_rect.y))
                screen.blit(text_surf, (msg_x, msg_start_y + i * msg_spacing))

        # 技能菜单（玩家回合时），从 (800,420) 开始避免遮挡消息
        if self.current_char and not self.current_char.is_enemy and self.state == "action":
            y_menu = 420
            for idx, skill in enumerate(self.current_char.skills):
                color = (255, 255, 0) if idx == self.selected_skill_index else (255, 255, 255)
                text = self.font.render(f"{skill.name} ({skill.type.value})", True, color)
                screen.blit(text, (800, y_menu))
                y_menu += 30

        # 目标选择高亮（保持不变）
        if self.state == "selecting_target" and self.target_list:
            target = self.target_list[self.selected_target_index]
            if target in self.enemies:
                for i, e in enumerate(self.enemies):
                    if e == target:
                        rect = pygame.Rect(90, 50 + i * 80 - 5, 300, 40)
                        pygame.draw.rect(screen, (255, 255, 0), rect, 3)
                        break
            elif target in self.players:
                for i, p in enumerate(self.players):
                    if p == target:
                        rect = pygame.Rect(90, 400 + i * 60 - 5, 400, 30)
                        pygame.draw.rect(screen, (255, 255, 0), rect, 3)
                        break