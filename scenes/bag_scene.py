import pygame
from models.bag import Bag
from models.equipment import LightCone, Relic, RelicSet, RelicType
from scenes.character_select_scene import CharacterSelectScene
from typing import TYPE_CHECKING, List
import re

try:
    from pypinyin import lazy_pinyin
except ImportError:
    # 如果没有 pypinyin，回退到简单小写匹配
    def lazy_pinyin(s):
        return [s]


if TYPE_CHECKING:
    from main import Game


class BagScene:
    def __init__(self, game: "Game"):
        self.game = game
        self.font = game.resource_mgr.get_font("lolita")
        self.small_font = game.resource_mgr.get_font("lolita", 18)
        self.tab = "light_cones"  # 或 "relics"
        self.filter_text = ""
        self.filter_set = None  # 套装过滤
        self.filter_type = None  # 部位过滤（遗器）
        self.filter_min_level = 0
        self.filtered_items = []
        self.selected_index = 0
        self.scroll_offset = 0
        self.items_per_page = 10

        # 销毁确认状态
        self.confirm_destroy = False
        self.destroy_index = -1

        self.refresh_filter()

    def refresh_filter(self):
        """根据当前标签和过滤条件更新显示列表"""
        bag = self.game.bag
        if self.tab == "light_cones":
            all_items = bag.light_cones
        else:
            all_items = bag.relics

        filtered = []
        for item in all_items:
            # 文本过滤（支持拼音）
            if self.filter_text:
                name = item.name
                # 拼音匹配
                name_pinyin = "".join(lazy_pinyin(name))
                if (
                    self.filter_text.lower() not in name.lower()
                    and self.filter_text.lower() not in name_pinyin
                ):
                    continue
            # 套装过滤
            if (
                self.filter_set
                and hasattr(item, "set_name")
                and item.set_name != self.filter_set
            ):
                continue
            # 部位过滤（遗器）
            if (
                self.filter_type
                and hasattr(item, "type")
                and item.type != self.filter_type
            ):
                continue
            # 等级过滤
            if hasattr(item, "level") and item.level < self.filter_min_level:
                continue
            filtered.append(item)

        self.filtered_items = filtered
        # 限制选中索引不越界
        if self.selected_index >= len(self.filtered_items):
            self.selected_index = max(0, len(self.filtered_items) - 1)

    def handle_events(self, events):
        for event in events:
            # 先处理动作
            action = self.game.input_handler.handle_event(event)
            if action:
                # 动作处理
                if self.confirm_destroy:
                    if action == "CONFIRM":
                        item = self.filtered_items[self.destroy_index]
                        if self.tab == "light_cones":
                            self.game.bag.remove_light_cone(item)
                        else:
                            self.game.bag.remove_relic(item)
                        self.game.save_bag()
                        self.confirm_destroy = False
                        self.destroy_index = -1
                        self.refresh_filter()
                        if self.selected_index >= len(self.filtered_items):
                            self.selected_index = max(0, len(self.filtered_items) - 1)
                    elif action in ("CANCEL", "MENU"):
                        self.confirm_destroy = False
                        self.destroy_index = -1
                    continue

                if action == "LEFT":
                    self.tab = "relics" if self.tab == "light_cones" else "light_cones"
                    self.refresh_filter()
                    self.selected_index = 0
                    self.scroll_offset = 0
                elif action == "RIGHT":
                    self.tab = "light_cones" if self.tab == "relics" else "relics"
                    self.refresh_filter()
                    self.selected_index = 0
                    self.scroll_offset = 0
                elif action == "UP":
                    self.selected_index = max(0, self.selected_index - 1)
                    if self.selected_index < self.scroll_offset:
                        self.scroll_offset = self.selected_index
                elif action == "DOWN":
                    self.selected_index = min(
                        len(self.filtered_items) - 1, self.selected_index + 1
                    )
                    if self.selected_index >= self.scroll_offset + self.items_per_page:
                        self.scroll_offset = (
                            self.selected_index - self.items_per_page + 1
                        )
                elif action == "CONFIRM":
                    if self.filtered_items:
                        item = self.filtered_items[self.selected_index]
                        if isinstance(item, LightCone):
                            # 光锥强化（精炼）
                            # 每次升级基础/加成/技能 15%，最多 6 级
                            if item.refine():
                                self.game.save_bag()
                            # 若已到最大级，什么也不做
                        else:
                            self.game.goto_forge(item)
                elif action == "DESTROY":
                    if self.filtered_items:
                        self.confirm_destroy = True
                        self.destroy_index = self.selected_index
                elif action == "SYNTHESIZE":
                    self.game.goto_synthesize()
                elif action in ("CANCEL", "MENU"):
                    self.game.goto_character_select()
                continue  # 动作处理后跳过文本输入

            # 没有动作，尝试处理文本输入
            text_result = self.game.input_handler.get_text_char(event)
            if text_result == "__BACKSPACE__":
                self.filter_text = self.filter_text[:-1]
                self.refresh_filter()
                self.selected_index = 0
                self.scroll_offset = 0
            elif text_result is not None:
                self.filter_text += text_result
                self.refresh_filter()
                self.selected_index = 0
                self.scroll_offset = 0

    def update(self, dt):
        pass

    def draw(self, screen):
        screen.fill((20, 20, 30))
        title = self.font.render("背包", True, (255, 215, 0))
        screen.blit(title, (600, 30))

        # 标签
        tab_text = self.small_font.render(
            "光锥" if self.tab == "light_cones" else "遗器", True, (255, 255, 0)
        )
        screen.blit(tab_text, (100, 80))

        # 过滤输入框
        filter_surf = self.small_font.render(
            f"过滤: {self.filter_text}", True, (200, 200, 200)
        )
        screen.blit(filter_surf, (100, 120))

        # 列表区域
        start_y = 160
        for i in range(
            self.scroll_offset,
            min(self.scroll_offset + self.items_per_page, len(self.filtered_items)),
        ):
            item = self.filtered_items[i]
            y = start_y + (i - self.scroll_offset) * 40
            color = (255, 255, 0) if i == self.selected_index else (255, 255, 255)
            name = item.name
            if hasattr(item, "level"):
                name += f" Lv.{item.level}"
            if hasattr(item, "refine_level"):
                name += f" 精炼{item.refine_level}"
            text = self.small_font.render(name, True, color)
            screen.blit(text, (120, y))

        # 右侧详情
        if self.filtered_items and 0 <= self.selected_index < len(self.filtered_items):
            item = self.filtered_items[self.selected_index]
            detail_y = 160
            lines = []
            if isinstance(item, LightCone):
                lines = [
                    f"名称: {item.name}",
                    f"精炼: {item.refine_level}",
                    f"基础: HP{item.base_hp} ATK{item.base_atk} DEF{item.base_def}",
                    f"加成: HP{int(item.hp_bonus * 100)}% ATK{int(item.atk_bonus * 100)}% DEF{int(item.def_bonus * 100)}%",
                    f"技能: {item.skill_description[:30]}...",
                ]
                if item.active_skill:
                    lines.append(f"主动: {item.active_skill['name']}")
            else:
                main_str = ""
                if item.main_stat.hp:
                    main_str = f"HP+{item.main_stat.hp}"
                elif item.main_stat.atk:
                    main_str = f"ATK+{item.main_stat.atk}"
                elif item.main_stat.defense:
                    main_str = f"DEF+{item.main_stat.defense}"
                elif item.main_stat.speed:
                    main_str = f"SPD+{item.main_stat.speed}"
                # 副词条
                sub_strs = []
                for s in item.sub_stats:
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
                    f"名称: {item.name}",
                    f"类型: {item.type.value}  套装: {item.set_name.value}",
                    f"等级: {item.level}",
                    f"主词条: {main_str}",
                    f"副词条: {sub_info}",
                ]
                if item.special_effect:
                    lines.append(f"特效: {item.special_effect.effect_type}")
            for i, line in enumerate(lines):
                surf = self.small_font.render(line, True, (200, 200, 200))
                screen.blit(surf, (500, detail_y + i * 25))

        # 底部提示
        tip = self.small_font.render(
            "←/→ 切换类别  ↑/↓ 选择  Z 详情/强化  X 返回  Del 销毁  F 合成",
            True,
            (180, 180, 180),
        )
        screen.blit(tip, (350, 650))

        # 销毁确认弹窗
        if self.confirm_destroy:
            overlay = pygame.Surface((1280, 720), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 200))
            screen.blit(overlay, (0, 0))
            msg = self.font.render("确定销毁该装备？", True, (255, 255, 255))
            msg_rect = msg.get_rect(center=(640, 360))
            screen.blit(msg, msg_rect)
            tip2 = self.small_font.render("Z 确认  X 取消", True, (255, 255, 0))
            tip_rect = tip2.get_rect(center=(640, 420))
            screen.blit(tip2, tip_rect)
