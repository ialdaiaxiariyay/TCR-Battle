import pygame
from typing import TYPE_CHECKING, List, Dict
from models.character import PlayerCharacter

if TYPE_CHECKING:
    from main import Game

class BattleResultScene:
    def __init__(self, game: "Game", result: str, team: List[PlayerCharacter],
                 stats: Dict):
        """
        result: "victory" 或 "defeat"
        team: 参战队伍（存活角色）
        stats: 战斗统计数据，如 {"rounds": 3, "total_damage": 15000, "exp_gained": 200, "items": [...]}
        """
        self.game = game
        self.result = result
        self.team = team
        self.stats = stats
        self.font = game.resource_mgr.get_font("lolita")
        self.small_font = game.resource_mgr.get_font("lolita", 18)

        # 动画计时
        self.timer = 0
        self.confirmed = False

    def handle_events(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_z or event.key == pygame.K_ESCAPE:
                    self.game.goto_menu()
            # 同时保留原有的 action 处理（如果有需要）
            action = self.game.input_handler.handle_event(event)
            if action in ('CONFIRM', 'CANCEL', 'MENU'):
                self.game.goto_menu()

    def update(self, dt):
        self.timer += dt
        # 2秒后自动允许确认（但实际按键随时可确认）

    def draw(self, screen):
        screen.fill((20, 20, 30))

        # 标题
        if self.result == "victory":
            title = self.font.render("战斗胜利", True, (255, 215, 0))
        else:
            title = self.font.render("战斗失败", True, (200, 50, 50))
        screen.blit(title, (550, 100))

        # 统计信息
        y = 200
        stats_text = [
            f"回合数: {self.stats.get('rounds', 0)}",
            f"总伤害: {self.stats.get('total_damage', 0)}",
            f"获得经验: {self.stats.get('exp_gained', 0)}",
        ]
        if "items" in self.stats and self.stats["items"]:
            stats_text.append("掉落物品: " + ", ".join(self.stats["items"]))
        for line in stats_text:
            surf = self.small_font.render(line, True, (200, 200, 200))
            screen.blit(surf, (500, y))
            y += 40

        # 角色经验变化（如果胜利）
        if self.result == "victory":
            y += 20
            for char in self.team:
                if char.is_alive():
                    exp_text = f"{char.name} 等级 {char.level} 经验 {char.exp}/{char.max_exp}"
                    surf = self.small_font.render(exp_text, True, (150, 255, 150))
                    screen.blit(surf, (500, y))
                    y += 30

        # 提示
        tip = self.small_font.render("按任意键返回主菜单", True, (180, 180, 180))
        screen.blit(tip, (500, 600))