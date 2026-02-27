import pygame
from models.character import PlayerCharacter
from models.element import Element
from models.skill import Skill, SkillType, SkillTarget
from models.effect import EffectTarget
from models.effect_registry import effect_factories
from utils.config_loader import load_all_characters

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import Game


class CharacterSelectScene:
    def __init__(self, game: "Game"):
        self.game = game
        self.font = self.game.resource_mgr.get_font("lolita")
        self.small_font = self.game.resource_mgr.get_font("lolita", 18)
        self.selected_index = 0
        self.characters = self.create_characters()

        # 水平布局参数
        self.card_width = 240
        self.card_height = 120
        self.card_spacing = 20
        self.start_x = 150          # 第一个卡片的左上角全局 x 坐标
        self.start_y = 250          # 卡片左上角 y 坐标
        self.visible_width = 1000   # 可视区域宽度（用于计算滚动）
        self.scroll_x = 0            # 全局偏移量，使全局坐标 - scroll_x = 屏幕坐标

        self.selected_team = []

        # 初始确保选中角色可见
        self._ensure_selected_visible()
        
    def get_team(self):
        return self.selected_team

    def _ensure_selected_visible(self):
        """调整 scroll_x 使得当前选中的角色完全显示在可视区域内"""
        if not self.characters:
            return

        # 计算选中角色的全局 x 范围
        card_x = self.start_x + self.selected_index * (self.card_width + self.card_spacing)
        card_right = card_x + self.card_width

        # 如果卡片在可视区域左侧，左移 scroll_x
        if card_x < self.scroll_x:
            self.scroll_x = card_x
        # 如果卡片在可视区域右侧，右移 scroll_x
        if card_right > self.scroll_x + self.visible_width:
            self.scroll_x = card_right - self.visible_width

        # 边界保护：scroll_x 不能小于 0，也不能超过最大可滚动距离
        total_width = self.start_x + len(self.characters) * (self.card_width + self.card_spacing) - self.card_spacing
        max_scroll = max(0, total_width - self.visible_width)
        self.scroll_x = max(0, min(self.scroll_x, max_scroll))

    def create_characters(self):
        data = load_all_characters("assets/characters")
        chars = []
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

        for char_id, char_info in data.items():
            player = PlayerCharacter(
                char_id=char_id,
                name=char_info["name"],
                hp=char_info["hp"],
                atk=char_info["atk"],
                defense=char_info["defense"],
                speed=char_info["speed"],
                element=Element(char_info["element"]),
                max_energy=char_info["max_energy"]
            )
            for skill_info in char_info.get("skills", []):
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
                player.add_skill(skill)
            chars.append(player)
        return chars

    def handle_events(self, events):
        for event in events:
            action = self.game.input_handler.handle_event(event)
            if not action:
                continue

            if action == 'LEFT':
                self.selected_index = (self.selected_index - 1) % len(self.characters)
                self._ensure_selected_visible()
            elif action == 'RIGHT':
                self.selected_index = (self.selected_index + 1) % len(self.characters)
                self._ensure_selected_visible()
            elif action == 'TOGGLE':  # 空格键
                char = self.characters[self.selected_index]
                if char in self.selected_team:
                    self.selected_team.remove(char)
                else:
                    if len(self.selected_team) < 4:
                        self.selected_team.append(char)
            elif action == 'CONFIRM':  # Z 键
                if self.selected_team:
                    # 尝试加载存档装备（即使失败也不影响进入装备界面）
                    self.game.load_team_equipment(self.selected_team)
                    self.game.goto_equipment(self.selected_team)
            elif action in ('CANCEL', 'MENU'):  # X 键或 ESC
                self.game.goto_menu()

    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill((20, 20, 30))
        title = self.font.render("选择你的角色（可任选 1～4 人）", True, (255, 255, 255))
        screen.blit(title, (400, 50))

        # 绘制所有角色卡片（仅绘制在可视区域内的）
        for i, char in enumerate(self.characters):
            card_x = self.start_x + i * (self.card_width + self.card_spacing)
            screen_x = card_x - self.scroll_x
            # 如果卡片完全在屏幕左侧或右侧，跳过绘制
            if screen_x + self.card_width < 0 or screen_x > 1280:
                continue

            # 卡片背景
            bg_rect = pygame.Rect(screen_x, self.start_y, self.card_width, self.card_height)
            if char in self.selected_team:
                pygame.draw.rect(screen, (0, 80, 0), bg_rect)
            else:
                pygame.draw.rect(screen, (40, 40, 50), bg_rect)

            # 选中边框
            if i == self.selected_index:
                pygame.draw.rect(screen, (255, 255, 0), bg_rect, 3)

            # 角色名称
            name_color = (0, 255, 0) if char in self.selected_team else (200, 200, 200)
            if i == self.selected_index and char not in self.selected_team:
                name_color = (255, 255, 0)
            name_text = self.font.render(char.name, True, name_color)
            screen.blit(name_text, (screen_x + 10, self.start_y + 10))

            # 已选标记
            if char in self.selected_team:
                mark = self.font.render("✓", True, (0, 255, 0))
                screen.blit(mark, (screen_x + self.card_width - 30, self.start_y + 10))

            # 基础属性
            hp_text = self.small_font.render(f"HP: {char.hp}", True, (150, 255, 150))
            screen.blit(hp_text, (screen_x + 10, self.start_y + 50))
            atk_text = self.small_font.render(f"ATK: {char.atk}", True, (255, 150, 150))
            screen.blit(atk_text, (screen_x + 10, self.start_y + 75))

        # 滚动条（可选）
        total_width = self.start_x + len(self.characters) * (self.card_width + self.card_spacing) - self.card_spacing
        if total_width > self.visible_width:
            bar_ratio = self.visible_width / total_width
            bar_width = max(20, bar_ratio * 200)
            bar_x = 540 + (self.scroll_x / (total_width - self.visible_width)) * (200 - bar_width)
            pygame.draw.rect(screen, (100, 100, 100), (540, 600, 200, 10))
            pygame.draw.rect(screen, (200, 200, 200), (int(bar_x), 600, int(bar_width), 10))

        # 已选队伍
        team_str = "已选: " + ", ".join([c.name for c in self.selected_team]) if self.selected_team else "已选: (空)"
        team_text = self.font.render(team_str, True, (255, 255, 0))
        screen.blit(team_text, (400, 500))

        # 操作提示
        tip1 = self.small_font.render(
            "←/→ 选择角色  空格 添加/移除  Z 确认队伍  X 返回菜单",
            True, (180, 180, 180)
        )
        screen.blit(tip1, (350, 550))