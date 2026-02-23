import pygame
from utils.config_loader import load_all_levels
from typing import TYPE_CHECKING, List
from models.character import PlayerCharacter

if TYPE_CHECKING:
    from main import Game

class LevelSelectScene:
    def __init__(self, game: "Game", team: List[PlayerCharacter]):
        print("LevelSelectScene 初始化")
        self.game = game
        self.team = team
        self.font = self.game.resource_mgr.get_font("lolita")
        self.small_font = self.game.resource_mgr.get_font("lolita", 18)

        self.levels = load_all_levels("assets/levels")
        self.level_keys = list(self.levels.keys())
        # 按数字顺序排序（假设格式为 level_数字）
        self.level_keys.sort(key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

        # 计算每个关卡是否解锁
        self.unlocked_status = {}  # key -> bool
        self._compute_unlocked()

        # 初始选中第一个已解锁的关卡
        unlocked = [k for k in self.level_keys if self.unlocked_status[k]]
        self.selected_level = unlocked[0] if unlocked else None
        self.last_key_time = {}

    def _compute_unlocked(self):
        """根据已完成关卡计算解锁状态（顺序解锁）"""
        completed = self.game.completed_levels
        for i, key in enumerate(self.level_keys):
            if i == 0:
                # 第一关总是解锁
                self.unlocked_status[key] = True
            else:
                prev_key = self.level_keys[i-1]
                self.unlocked_status[key] = prev_key in completed
        # 已完成关卡肯定解锁（即使顺序跳跃，也允许重新进入）
        for key in completed:
            if key in self.unlocked_status:
                self.unlocked_status[key] = True

    def handle_events(self, events):
        for event in events:
            action = self.game.input_handler.handle_event(event)
            if not action:
                continue

            # 获取当前可进入的关卡列表
            available = [k for k in self.level_keys if self.unlocked_status[k]]
            if not available:
                return

            if action == 'UP':
                idx = available.index(self.selected_level) if self.selected_level in available else 0
                idx = (idx - 1) % len(available)
                self.selected_level = available[idx]
            elif action == 'DOWN':
                idx = available.index(self.selected_level) if self.selected_level in available else 0
                idx = (idx + 1) % len(available)
                self.selected_level = available[idx]
            elif action == 'CONFIRM':  # Z 键
                if self.selected_level and self.unlocked_status.get(self.selected_level, False):
                    self.game.goto_battle(self.selected_level, self.team)
            elif action in ('CANCEL', 'MENU'):  # X 键或 ESC
                self.game.goto_character_select()

    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill((30, 30, 30))
        title = self.font.render("选择关卡", True, (255, 215, 0))
        screen.blit(title, (500, 100))

        y = 200
        for key in self.level_keys:
            level = self.levels[key]
            name = level.get("name", f"关卡 {key}")
            unlocked = self.unlocked_status.get(key, False)

            if unlocked:
                color = (255, 255, 0) if key == self.selected_level else (255, 255, 255)
            else:
                color = (100, 100, 100)  # 灰色锁定

            text = self.font.render(name, True, color)
            screen.blit(text, (500, y))
            if not unlocked:
                lock_text = self.small_font.render("🔒", True, (200, 200, 200))
                screen.blit(lock_text, (450, y))
            y += 40

        team_names = ", ".join([c.name for c in self.team])
        team_text = self.small_font.render(f"当前队伍: {team_names}", True, (200, 200, 200))
        screen.blit(team_text, (400, 450))

        tip = self.small_font.render("↑/↓ 选择关卡, Z 确认, X 返回选人", True, (180, 180, 180))
        screen.blit(tip, (400, 500))