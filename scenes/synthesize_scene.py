import pygame
import random
from typing import TYPE_CHECKING, List
from models.equipment import Relic, RelicSet
from utils.config_loader import load_all_relics

if TYPE_CHECKING:
    from main import Game


class SynthesizeScene:
    def __init__(self, game: "Game"):
        self.game = game
        self.font = game.resource_mgr.get_font("lolita")
        self.small_font = game.resource_mgr.get_font("lolita", 18)

        # 可合成的材料（所有遗器）
        self.material_list = self.game.bag.relics
        self.filtered_materials = self.material_list[:]
        self.selected_materials: List[Relic] = []  # 最多4个

        # 过滤参数
        self.filter_text = ""
        self.filter_set: RelicSet = None
        self.filter_type = None
        self.scroll_offset = 0
        self.items_per_page = 10
        self.selected_index = 0

        self.refresh_filter()

    def refresh_filter(self):
        filtered = []
        for relic in self.material_list:
            if self.filter_text:
                if self.filter_text.lower() not in relic.name.lower():
                    continue
            if self.filter_set and relic.set_name != self.filter_set:
                continue
            if self.filter_type and relic.type != self.filter_type:
                continue
            filtered.append(relic)
        self.filtered_materials = filtered

    def handle_events(self, events):
        for event in events:
            action = self.game.input_handler.handle_event(event)
            if not action:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_BACKSPACE:
                        self.filter_text = self.filter_text[:-1]
                        self.refresh_filter()
                    elif event.unicode and event.unicode.isprintable():
                        self.filter_text += event.unicode
                        self.refresh_filter()
                continue

            if action == "UP":
                self.selected_index = max(0, self.selected_index - 1)
                if self.selected_index < self.scroll_offset:
                    self.scroll_offset = self.selected_index
            elif action == "DOWN":
                self.selected_index = min(
                    len(self.filtered_materials) - 1, self.selected_index + 1
                )
                if self.selected_index >= self.scroll_offset + self.items_per_page:
                    self.scroll_offset = self.selected_index - self.items_per_page + 1
            elif action == "CONFIRM":
                # 选择/取消材料
                if self.filtered_materials:
                    relic = self.filtered_materials[self.selected_index]
                    if relic in self.selected_materials:
                        self.selected_materials.remove(relic)
                    else:
                        if len(self.selected_materials) < 4:
                            self.selected_materials.append(relic)
            elif action == "TOGGLE":
                # 执行合成
                if len(self.selected_materials) == 4:
                    new_relic = self.generate_random_relic()
                    # 消耗材料
                    for mat in self.selected_materials:
                        self.game.bag.remove_relic(mat)
                    self.game.bag.add_relic(new_relic)
                    self.game.save_bag()
                    self.selected_materials.clear()
                    self.material_list = self.game.bag.relics
                    self.refresh_filter()
            elif action in ("CANCEL", "MENU"):
                self.game.goto_bag()

    def generate_random_relic(self) -> Relic:
        """随机生成一个新遗器（可从所有配置中随机，也可根据材料套装概率生成）"""
        data = load_all_relics()
        relic_id = random.choice(list(data.keys()))
        relic_data = data[relic_id]
        # 可选：根据材料套装概率，比如多数材料为同一套装，则新遗器同套装概率高
        # 简单随机
        return Relic.from_dict(relic_data)

    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill((20, 20, 30))
        title = self.font.render("遗器合成", True, (255, 215, 0))
        screen.blit(title, (550, 30))

        # 左侧材料列表
        y = 100
        screen.blit(
            self.small_font.render("材料列表:", True, (200, 200, 0)), (100, y - 20)
        )
        for i in range(
            self.scroll_offset,
            min(self.scroll_offset + self.items_per_page, len(self.filtered_materials)),
        ):
            relic = self.filtered_materials[i]
            y_pos = y + (i - self.scroll_offset) * 30
            color = (
                (255, 255, 0) if relic in self.selected_materials else (255, 255, 255)
            )
            if i == self.selected_index:
                color = (0, 255, 0)
            text = self.small_font.render(relic.name, True, color)
            screen.blit(text, (120, y_pos))

        # 中间区域：当前选中材料的属性详情
        if self.filtered_materials and 0 <= self.selected_index < len(
            self.filtered_materials
        ):
            relic = self.filtered_materials[self.selected_index]
            # 构建属性行，与背包界面类似
            main_str = ""
            if relic.main_stat.hp:
                main_str = f"HP+{relic.main_stat.hp}"
            elif relic.main_stat.atk:
                main_str = f"ATK+{relic.main_stat.atk}"
            elif relic.main_stat.defense:
                main_str = f"DEF+{relic.main_stat.defense}"
            elif relic.main_stat.speed:
                main_str = f"SPD+{relic.main_stat.speed}"
            sub_strs = []
            for s in relic.sub_stats:
                if s.hp:
                    sub_strs.append(f"HP+{s.hp}")
                if s.atk:
                    sub_strs.append(f"ATK+{s.atk}")
                if s.defense:
                    sub_strs.append(f"DEF+{s.defense}")
                if s.speed:
                    sub_strs.append(f"SPD+{s.speed}")
            sub_info = " ".join(sub_strs) if sub_strs else "无"
            lines = [
                f"名称: {relic.name}",
                f"类型: {relic.type.value}  套装: {relic.set_name.value}",
                f"等级: {relic.level}",
                f"主词条: {main_str}",
                f"副词条: {sub_info}",
            ]
            if relic.special_effect:
                lines.append(f"特效: {relic.special_effect.effect_type}")
            detail_x = 300
            detail_y = 100
            for idx, line in enumerate(lines):
                surf = self.small_font.render(line, True, (200, 200, 200))
                screen.blit(surf, (detail_x, detail_y + idx * 25))

        # 右侧已选材料
        y = 100
        screen.blit(
            self.small_font.render("已选材料 (4):", True, (200, 200, 0)), (600, y - 20)
        )
        for i, relic in enumerate(self.selected_materials):
            text = self.small_font.render(relic.name, True, (255, 255, 255))
            screen.blit(text, (600, y + i * 30))

        # 过滤输入框
        filter_surf = self.small_font.render(
            f"过滤: {self.filter_text}", True, (200, 200, 200)
        )
        screen.blit(filter_surf, (100, 400))

        # 合成提示
        tip1 = self.small_font.render("空格键合成（需4个材料）", True, (0, 255, 0))
        screen.blit(tip1, (500, 500))
        tip2 = self.small_font.render(
            "↑/↓ 选择(显示属性)  Z 选中/取消  X 返回", True, (180, 180, 180)
        )
        screen.blit(tip2, (400, 600))
