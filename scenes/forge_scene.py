import pygame
from models.equipment import LightCone, Relic
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from main import Game

class ForgeScene:
    def __init__(self, game: "Game", item):
        self.game = game
        self.item = item
        self.font = game.resource_mgr.get_font("lolita")
        self.small_font = game.resource_mgr.get_font("lolita", 18)
        self.message = ""
        self.message_timer = 0

    def handle_events(self, events):
        for event in events:
            action = self.game.input_handler.handle_event(event)
            if not action:
                continue
            if action == 'CONFIRM':
                # 执行强化
                if hasattr(self.item, 'enhance'):
                    old_level = self.item.level if hasattr(self.item, 'level') else self.item.refine_level
                    self.item.enhance()
                    new_level = self.item.level if hasattr(self.item, 'level') else self.item.refine_level
                    self.message = f"强化成功！ {old_level} -> {new_level}"
                    self.message_timer = 2.0
                    self.game.save_bag()
                elif isinstance(self.item, LightCone):
                    # 光锥精炼（需要消耗相同光锥？暂简单处理）
                    self.item.refine_level += 1
                    self.message = f"精炼成功！ 精炼等级 {self.item.refine_level}"
                    self.message_timer = 2.0
                    self.game.save_bag()
            elif action in ('CANCEL', 'MENU'):
                self.game.goto_bag()

    def update(self, dt):
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = ""

    def draw(self, screen):
        screen.fill((30,30,40))
        title = self.font.render("强化", True, (255,215,0))
        screen.blit(title, (600, 50))

        # 显示装备信息
        y = 150
        if isinstance(self.item, LightCone):
            lines = [
                f"光锥: {self.item.name}",
                f"精炼等级: {self.item.refine_level}",
                f"基础: HP{self.item.base_hp} ATK{self.item.base_atk} DEF{self.item.base_def}",
                f"技能: {self.item.skill_description[:40]}"
            ]
        else:
            # 遗器信息
            main_str = ""
            if self.item.main_stat.hp:
                main_str = f"HP+{self.item.main_stat.hp}"
            elif self.item.main_stat.atk:
                main_str = f"ATK+{self.item.main_stat.atk}"
            # ... 其他属性
            sub_strs = [f"{k}+{v}" for k,v in self.item.main_stat.__dict__.items() if v]  # 简化
            lines = [
                f"遗器: {self.item.name}",
                f"等级: {self.item.level}",
                f"主词条: {main_str}",
                f"副词条: {', '.join(sub_strs[:3])}..."
            ]
        for i, line in enumerate(lines):
            surf = self.font.render(line, True, (255,255,255))
            screen.blit(surf, (500, y + i*40))

        # 强化按钮
        btn_text = self.small_font.render("按 Z 强化", True, (0,255,0))
        screen.blit(btn_text, (550, 350))

        # 消息显示
        if self.message and self.message_timer > 0:
            msg_surf = self.font.render(self.message, True, (255,255,100))
            screen.blit(msg_surf, (550, 400))

        tip = self.small_font.render("X 返回", True, (180,180,180))
        screen.blit(tip, (600, 500))