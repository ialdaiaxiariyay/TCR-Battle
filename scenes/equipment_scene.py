import pygame
from typing import TYPE_CHECKING, List, Optional
from models.character import PlayerCharacter
from models.equipment import LightCone, Relic, RelicType, RelicSet, SET_BONUSES

try:
    from pypinyin import lazy_pinyin
except ImportError:
    def lazy_pinyin(s):
        return [s]

if TYPE_CHECKING:
    from main import Game

class EquipmentScene:
    def __init__(self, game: "Game", team: List[PlayerCharacter]):
        self.game = game
        self.team = team
        self.font = self.game.resource_mgr.get_font("lolita")
        self.small_font = self.game.resource_mgr.get_font("lolita", 18)

        self.selected_char_index = 0
        self.selected_slot = 0
        self.state = "main"
        self.selecting_list = []
        self.filtered_items = []
        self.selecting_title = ""
        self.selecting_index = 0
        self.scroll_offset = 0
        self.items_per_page = 8
        self.filter_text = ""
        self.filter_set = None
        self.filter_type = None

        self.message = ""
        self.message_timer = 0

    def refresh_filter(self):
        if not self.selecting_list:
            self.filtered_items = []
            return
        filtered = []
        for item in self.selecting_list:
            if item is None:
                filtered.append(item)
            else:
                name = item.name.lower()
                filter_lower = self.filter_text.lower()
                if filter_lower in name:
                    filtered.append(item)
                else:
                    name_pinyin = ''.join(lazy_pinyin(item.name)).lower()
                    if filter_lower in name_pinyin:
                        filtered.append(item)
        self.filtered_items = filtered
        if self.selecting_index >= len(self.filtered_items):
            self.selecting_index = max(0, len(self.filtered_items)-1)
        self.scroll_offset = max(0, min(self.scroll_offset, len(self.filtered_items)-self.items_per_page))

    def handle_events(self, events):
        for event in events:
            action = self.game.input_handler.handle_event(event)
            if action:
                # 动作处理
                if self.state == "main":
                    self._handle_main_state(action)
                elif self.state == "selecting":
                    self._handle_selecting_state(action)
                continue  # 动作后跳过文本

            # 文本输入
            text_result = self.game.input_handler.get_text_char(event)
            if self.state == "selecting":
                if text_result == "__BACKSPACE__":
                    self.filter_text = self.filter_text[:-1]
                    self.refresh_filter()
                elif text_result is not None:
                    self.filter_text += text_result
                    self.refresh_filter()

    def _handle_main_state(self, action):
        if action == 'LEFT':
            self.selected_char_index = (self.selected_char_index - 1) % len(self.team)
        elif action == 'RIGHT':
            self.selected_char_index = (self.selected_char_index + 1) % len(self.team)
        elif action == 'UP':
            self.selected_slot = (self.selected_slot - 1) % 7
        elif action == 'DOWN':
            self.selected_slot = (self.selected_slot + 1) % 7
        elif action == 'CONFIRM':
            self._enter_slot_selection()
        elif action == 'TOGGLE':
            self.game.save_team(self.team)
            self.game.goto_level_select(self.team)
        elif action in ('CANCEL', 'MENU'):
            self.game.goto_character_select()
        elif action == 'Bag':
            self.game.goto_bag()

    def _enter_slot_selection(self):
        char = self.team[self.selected_char_index]
        if self.selected_slot == 0:
            all_available = self.game.bag.light_cones[:]
            self.selecting_list = [None] + all_available
            self.selecting_title = "选择光锥"
        else:
            slot_index = self.selected_slot - 1
            relic_types = [
                RelicType.HEAD, RelicType.HAND, RelicType.BODY,
                RelicType.FEET, RelicType.PLANAR_SPHERE, RelicType.LINK_ROPE
            ]
            target_type = relic_types[slot_index]
            all_available = [r for r in self.game.bag.relics if r.type == target_type]
            self.selecting_list = [None] + all_available
            self.selecting_title = f"选择 {target_type.value}"

        self.filter_text = ""
        self.refresh_filter()
        self.selecting_index = 0
        self.scroll_offset = 0
        self.state = "selecting"

    def _handle_selecting_state(self, action):
        visible_count = self.items_per_page
        if action == 'UP':
            self.selecting_index = (self.selecting_index - 1) % len(self.filtered_items)
            if self.selecting_index < self.scroll_offset:
                self.scroll_offset = self.selecting_index
        elif action == 'DOWN':
            self.selecting_index = (self.selecting_index + 1) % len(self.filtered_items)
            if self.selecting_index >= self.scroll_offset + visible_count:
                self.scroll_offset = self.selecting_index - visible_count + 1
        elif action == 'LEFT':
            self.selecting_index = (self.selecting_index - visible_count) % len(self.filtered_items)
            self.scroll_offset = max(0, min(self.selecting_index, len(self.filtered_items)-visible_count))
        elif action == 'RIGHT':
            self.selecting_index = (self.selecting_index + visible_count) % len(self.filtered_items)
            self.scroll_offset = max(0, min(self.selecting_index, len(self.filtered_items)-visible_count))
        elif action == 'CONFIRM':
            self._apply_selected_equipment()
            self.state = "main"
        elif action in ('CANCEL', 'MENU'):
            self.state = "main"

    def _apply_selected_equipment(self):
        char = self.team[self.selected_char_index]
        selected_item = self.filtered_items[self.selecting_index]

        if self.selected_slot == 0:
            old_item = char.equipment_mgr.light_cone
        else:
            slot_idx = self.selected_slot - 1
            old_item = char.equipment_mgr.relics[slot_idx]

        if selected_item == old_item:
            return

        if old_item is not None:
            if isinstance(old_item, LightCone):
                self.game.bag.add_light_cone(old_item)
            else:
                self.game.bag.add_relic(old_item)

        if selected_item is not None:
            if isinstance(selected_item, LightCone):
                self.game.bag.remove_light_cone(selected_item)
            else:
                self.game.bag.remove_relic(selected_item)

        if self.selected_slot == 0:
            char.equip_light_cone(selected_item)
            self.message = f"{char.name} 装备光锥: {selected_item.name if selected_item else '无'}"
        else:
            slot_idx = self.selected_slot - 1
            char.equip_relic(selected_item, slot_idx)
            self.message = f"{char.name} 装备 {selected_item.name if selected_item else '无'}"

        self.game.save_bag()
        self.message_timer = 2.0

    def update(self, dt):
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = ""

    def draw(self, screen):
        screen.fill((30, 30, 40))
        title = self.font.render("装备配置", True, (255, 215, 0))
        screen.blit(title, (500, 30))

        # 显示当前队伍角色
        y_char = 100
        for i, char in enumerate(self.team):
            color = (255, 255, 0) if i == self.selected_char_index else (200, 200, 200)
            text = self.font.render(char.name, True, color)
            screen.blit(text, (100, y_char + i * 40))

        # 显示当前选中角色的详细装备
        if self.team:
            char = self.team[self.selected_char_index]
            stats = char.equipment_mgr.get_total_stat_modifier()
            base_text = self.small_font.render(
                f"基础属性 | HP:{char.base_hp} ATK:{char.base_atk} DEF:{char.base_def} SPD:{char.base_speed}",
                True, (180, 180, 180))
            screen.blit(base_text, (400, 100))
            bonus_text = self.small_font.render(
                f"装备加成 | HP:+{stats.hp} ATK:+{stats.atk} DEF:+{stats.defense} SPD:+{stats.speed}",
                True, (100, 255, 100))
            screen.blit(bonus_text, (400, 130))

            slots = ["光锥"] + [t.value for t in [RelicType.HEAD, RelicType.HAND, RelicType.BODY,
                                                RelicType.FEET, RelicType.PLANAR_SPHERE, RelicType.LINK_ROPE]]
            y_slot = 200
            for idx, slot_name in enumerate(slots):
                color = (255, 255, 0) if idx == self.selected_slot else (255, 255, 255)
                if idx == 0:
                    equip = char.equipment_mgr.light_cone
                else:
                    equip = char.equipment_mgr.relics[idx - 1]
                equip_name = equip.name if equip else "无"
                text = self.font.render(f"{slot_name}: {equip_name}", True, color)
                screen.blit(text, (400, y_slot))
                y_slot += 35

            set_info = []
            for set_name, count in char.equipment_mgr.set_counts.items():
                if count >= 2:
                    set_info.append(f"{set_name.value} {count}件")
            if set_info:
                set_text = self.small_font.render("套装: " + " | ".join(set_info), True, (200, 200, 0))
                screen.blit(set_text, (400, y_slot + 10))

        tip = self.small_font.render(
            "←/→ 切换角色  ↑/↓ 选择槽位  Z 更换  X 返回选人  B 进入背包  空格 保存并进入关卡",
            True, (180, 180, 180))
        screen.blit(tip, (250, 650))

        if self.message and self.message_timer > 0:
            msg_surf = self.font.render(self.message, True, (255, 255, 100))
            screen.blit(msg_surf, (500, 550))

        # ========== 选择列表界面 ==========
        if self.state == "selecting":
            overlay = pygame.Surface((1280, 720), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (0, 0))

            list_x, list_y = 400, 150
            list_width, list_height = 550, 350
            pygame.draw.rect(screen, (50, 50, 70), (list_x, list_y, list_width, list_height))
            pygame.draw.rect(screen, (200, 200, 200), (list_x, list_y, list_width, list_height), 2)

            title_surf = self.font.render(self.selecting_title, True, (255, 255, 0))
            screen.blit(title_surf, (list_x + 10, list_y + 10))

            filter_surf = self.small_font.render(f"过滤: {self.filter_text}", True, (200, 200, 200))
            screen.blit(filter_surf, (list_x + 10, list_y + 30))

            visible_count = self.items_per_page
            total = len(self.filtered_items)
            start_idx = max(0, min(self.scroll_offset, total - visible_count))
            end_idx = min(total, start_idx + visible_count)

            for i in range(start_idx, end_idx):
                item = self.filtered_items[i]
                y_pos = list_y + 70 + (i - start_idx) * 30
                if i == self.selecting_index:
                    pygame.draw.rect(screen, (80, 80, 120), (list_x + 5, y_pos - 2, list_width - 10, 28))

                if item is None:
                    name = "【卸下】"
                else:
                    name = item.name
                color = (255, 255, 255) if i == self.selecting_index else (200, 200, 200)
                item_surf = self.small_font.render(name, True, color)
                screen.blit(item_surf, (list_x + 15, y_pos))

            if self.filtered_items and 0 <= self.selecting_index < len(self.filtered_items):
                selected_item = self.filtered_items[self.selecting_index]
                if selected_item is not None:
                    detail_x = list_x + 10
                    detail_y = list_y + list_height + 20
                    if isinstance(selected_item, LightCone):
                        lines = [
                            f"基础: HP+{selected_item.base_hp}  ATK+{selected_item.base_atk}  DEF+{selected_item.base_def}",
                            f"加成: HP{selected_item.hp_bonus*100:.0f}%  ATK{selected_item.atk_bonus*100:.0f}%  DEF{selected_item.def_bonus*100:.0f}%",
                            f"技能: {selected_item.skill_description}"
                        ]
                    else:
                        main_parts = []
                        if selected_item.main_stat.hp:
                            main_parts.append(f"HP+{selected_item.main_stat.hp}")
                        if selected_item.main_stat.atk:
                            main_parts.append(f"ATK+{selected_item.main_stat.atk}")
                        if selected_item.main_stat.defense:
                            main_parts.append(f"DEF+{selected_item.main_stat.defense}")
                        if selected_item.main_stat.speed:
                            main_parts.append(f"SPD+{selected_item.main_stat.speed}")

                        sub_parts = []
                        for sub in selected_item.sub_stats:
                            if sub.hp:
                                sub_parts.append(f"HP+{sub.hp}")
                            if sub.atk:
                                sub_parts.append(f"ATK+{sub.atk}")
                            if sub.defense:
                                sub_parts.append(f"DEF+{sub.defense}")
                            if sub.speed:
                                sub_parts.append(f"SPD+{sub.speed}")

                        lines = [
                            f"主词条: {' '.join(main_parts)}",
                            f"副词条: {' '.join(sub_parts)}" if sub_parts else "副词条: 无",
                            f"套装: {selected_item.set_name.value}  等级: {selected_item.level}"
                        ]

                        if selected_item.set_name != RelicSet.NONE:
                            bonuses = SET_BONUSES.get(selected_item.set_name, [])
                            effect_lines = []
                            grouped = {}
                            for bonus in bonuses:
                                grouped.setdefault(bonus.required_pieces, []).append(bonus)
                            for pieces in sorted(grouped.keys()):
                                desc_parts = []
                                for bonus in grouped[pieces]:
                                    if bonus.effect_type == "atk_percent":
                                        desc_parts.append(f"攻击+{bonus.value*100:.0f}%")
                                    elif bonus.effect_type == "speed_up":
                                        desc_parts.append(f"速度+{bonus.value}")
                                    elif bonus.effect_type == "hp_percent":
                                        desc_parts.append(f"生命+{bonus.value*100:.0f}%")
                                    elif bonus.effect_type == "def_percent":
                                        desc_parts.append(f"防御+{bonus.value*100:.0f}%")
                                if desc_parts:
                                    effect_lines.append(f"{pieces}件: " + " ".join(desc_parts))
                            if effect_lines:
                                lines.append("套装效果: " + " | ".join(effect_lines))
                            else:
                                lines.append("套装效果: 无")
                        else:
                            lines.append("套装效果: 无")

                    for i, line in enumerate(lines):
                        detail_surf = self.small_font.render(line, True, (200, 200, 200))
                        screen.blit(detail_surf, (detail_x, detail_y + i * 20))

            tip2 = self.small_font.render("↑/↓ 选择  ←/→ 翻页  输入文字过滤  Z 确认  X 取消", True, (180, 180, 180))
            screen.blit(tip2, (list_x + 100, list_y + list_height - 30))