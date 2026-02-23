import pygame
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from main import Game

class MenuScene:
    def __init__(self, game: "Game"):
        self.game = game
        self.font = game.resource_mgr.get_font("lolita")
        self.small_font = game.resource_mgr.get_font("lolita", 18)
        self.state = "main"
        self.selected_option = 0
        self.menu_options = ["开始游戏", "关于信息", "退出"]
        self.game.resource_mgr.play_music("menu_music")

    def handle_events(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                if self.state == "main":
                    if event.key == pygame.K_UP:
                        self.selected_option = (self.selected_option - 1) % len(self.menu_options)
                    elif event.key == pygame.K_DOWN:
                        self.selected_option = (self.selected_option + 1) % len(self.menu_options)
                    elif event.key in (pygame.K_z, pygame.K_RETURN, pygame.K_SPACE):
                        self.select_option()
                elif self.state == "about":
                    if event.key == pygame.K_x or event.key == pygame.K_ESCAPE:
                        self.state = "main"

    def select_option(self):
        option = self.menu_options[self.selected_option]
        if option == "开始游戏":
            self.game.goto_character_select()
        elif option == "关于信息":
            self.state = "about"
        elif option == "退出":
            self.game.running = False

    def update(self, dt):
        pass

    def draw(self, screen):
        self.game.bg_mgr.draw(screen, "menu")  # 绘制菜单背景
        if self.state == "main":
            # 标题居中
            title = self.font.render("星穹铁道 · 回合制战斗", True, (255, 215, 0))
            title_x = (1280 - title.get_width()) // 2
            screen.blit(title, (title_x, 100))

            y = 300
            for i, opt in enumerate(self.menu_options):
                color = (255, 255, 0) if i == self.selected_option else (255, 255, 255)
                text = self.font.render(opt, True, color)
                text_x = (1280 - text.get_width()) // 2
                screen.blit(text, (text_x, y))
                y += 50

            # 提示居中
            tip = self.small_font.render("↑/↓ 选择, Z 确认, X/ESC 退出", True, (255, 255, 255))
            tip_x = (1280 - tip.get_width()) // 2
            screen.blit(tip, (tip_x, 500))

        elif self.state == "about":
            y = 200
            about_lines = [
                "关于本游戏",
                "",
                "这是一个《崩坏：星穹铁道》风格的回合制战斗演示。",
                "你可以选择 1~4 名角色组成队伍，",
                "然后选择关卡与敌人展开回合制战斗。",
                "",
                "战斗系统包含行动条、战技点、能量、",
                "元素弱点、效果（DOT/增益/减益）等机制。",
                "",
                "作者：ialdaiaxiariyay",
                "版本：0.1.0",
                "",
                "按 X 或 ESC 返回主菜单"
            ]
            for line in about_lines:
                color = (255, 255, 255) if not line.startswith("关于") else (255, 215, 0)
                surf = self.small_font.render(line, True, color)
                surf_x = (1280 - surf.get_width()) // 2
                screen.blit(surf, (surf_x, y))
                y += 60