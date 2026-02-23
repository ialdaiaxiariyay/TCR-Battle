import pygame
import json
import os
from typing import TYPE_CHECKING, List, Optional
from models.equipment import SET_BONUSES, RelicSet
from models.character import PlayerCharacter
from models.equipment import LightCone, Relic, RelicType, RelicSet
from utils.config_loader import load_all_light_cones, load_all_relics

if TYPE_CHECKING:
    from main import Game

class EquipmentScene:
    def __init__(self, game: "Game", team: List[PlayerCharacter]):
        self.game = game
        self.team = team
        self.font = self.game.resource_mgr.get_font("lolita")
        self.small_font = self.game.resource_mgr.get_font("lolita", 18)

        # 加载所有可用装备（从JSON）
        self.all_light_cones = self._load_light_cones()
        self.all_relics = self._load_relics()

        # 当前选中的角色索引
        self.selected_char_index = 0
        # 当前选中的槽位（0=光锥，1~6=六个遗器部位）
        self.selected_slot = 0
        # 状态：'main' 或 'selecting'
        self.state = "main"
        # 当 state='selecting' 时，保存当前可选的装备列表和标题
        self.selecting_list = []
        self.selecting_title = ""
        self.selecting_index = 0

        # 提示消息
        self.message = ""
        self.message_timer = 0

    def _load_light_cones(self) -> List[LightCone]:
        data = load_all_light_cones()
        cones = []
        for cone_id, info in data.items():
            cone = LightCone.from_dict(info)
            cones.append(cone)
        return cones

    def _load_relics(self) -> List[Relic]:
        data = load_all_relics()
        relics = []
        for relic_id, info in data.items():
            relic = Relic.from_dict(info)
            relics.append(relic)
        return relics

    def handle_events(self, events):
        for event in events:
            action = self.game.input_handler.handle_event(event)
            if not action:
                continue

            if self.state == "main":
                self._handle_main_state(action)
            elif self.state == "selecting":
                self._handle_selecting_state(action)

    def _handle_main_state(self, action):
        if action == 'LEFT':
            self.selected_char_index = (self.selected_char_index - 1) % len(self.team)
        elif action == 'RIGHT':
            self.selected_char_index = (self.selected_char_index + 1) % len(self.team)
        elif action == 'UP':
            self.selected_slot = (self.selected_slot - 1) % 7
        elif action == 'DOWN':
            self.selected_slot = (self.selected_slot + 1) % 7
        elif action == 'CONFIRM':   # Z 进入选择列表
            self._enter_slot_selection()
        elif action == 'TOGGLE':     # 空格保存并进入关卡
            self.game.save_team(self.team)
            self.game.goto_level_select(self.team)
        elif action in ('CANCEL', 'MENU'):  # X 返回角色选择
            self.game.goto_character_select()

    def _enter_slot_selection(self):
        char = self.team[self.selected_char_index]
        if self.selected_slot == 0:   # 光锥
            self.selecting_list = [None] + self.all_light_cones
            self.selecting_title = "选择光锥"
        else:
            slot_index = self.selected_slot - 1   # 0~5
            relic_types = [
                RelicType.HEAD, RelicType.HAND, RelicType.BODY,
                RelicType.FEET, RelicType.PLANAR_SPHERE, RelicType.LINK_ROPE
            ]
            target_type = relic_types[slot_index]
            self.selecting_list = [None] + [r for r in self.all_relics if r.type == target_type]
            self.selecting_title = f"选择 {target_type.value}"
        self.selecting_index = 0
        self.state = "selecting"

    def _handle_selecting_state(self, action):
        visible_count = 8
        if action == 'UP':
            self.selecting_index = (self.selecting_index - 1) % len(self.selecting_list)
        elif action == 'DOWN':
            self.selecting_index = (self.selecting_index + 1) % len(self.selecting_list)
        elif action == 'LEFT':
            self.selecting_index = (self.selecting_index - visible_count) % len(self.selecting_list)
        elif action == 'RIGHT':
            self.selecting_index = (self.selecting_index + visible_count) % len(self.selecting_list)
        elif action == 'CONFIRM':
            self._apply_selected_equipment()
            self.state = "main"
        elif action in ('CANCEL', 'MENU'):
            self.state = "main"

    def _apply_selected_equipment(self):
        char = self.team[self.selected_char_index]
        selected_item = self.selecting_list[self.selecting_index]
        if self.selected_slot == 0:
            char.equip_light_cone(selected_item)
            self.message = f"{char.name} 装备光锥: {selected_item.name if selected_item else '无'}"
        else:
            slot_idx = self.selected_slot - 1
            char.equip_relic(selected_item, slot_idx)
            self.message = f"{char.name} 装备 {selected_item.name if selected_item else '无'}"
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

            # 装备列表（七个槽位：光锥 + 六个遗器）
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

            # 套装信息
            set_info = []
            for set_name, count in char.equipment_mgr.set_counts.items():
                if count >= 2:
                    set_info.append(f"{set_name.value} {count}件")
            if set_info:
                set_text = self.small_font.render("套装: " + " | ".join(set_info), True, (200, 200, 0))
                screen.blit(set_text, (400, y_slot + 10))

        # 底部提示
        tip = self.small_font.render(
            "←/→ 切换角色  ↑/↓ 选择槽位  Z 更换  X 返回选人  空格 保存并进入关卡",
            True, (180, 180, 180))
        screen.blit(tip, (250, 650))

        # 临时消息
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

            visible_count = 8
            total = len(self.selecting_list)
            start_idx = max(0, min(self.selecting_index - visible_count // 2, total - visible_count))
            start_idx = max(0, start_idx)
            end_idx = min(total, start_idx + visible_count)

            for i in range(start_idx, end_idx):
                item = self.selecting_list[i]
                y_pos = list_y + 50 + (i - start_idx) * 30
                if i == self.selecting_index:
                    pygame.draw.rect(screen, (80, 80, 120), (list_x + 5, y_pos - 2, list_width - 10, 28))

                if item is None:
                    name = "【卸下】"
                else:
                    name = item.name
                color = (255, 255, 255) if i == self.selecting_index else (200, 200, 200)
                item_surf = self.small_font.render(name, True, color)
                screen.blit(item_surf, (list_x + 15, y_pos))

            # 显示选中装备详情
            selected_item = self.selecting_list[self.selecting_index]
            if selected_item is not None:
                detail_x = list_x + 10
                detail_y = list_y + list_height + 20
                if isinstance(selected_item, LightCone):
                    # 光锥详情
                    lines = [
                        f"基础: HP+{selected_item.base_hp}  ATK+{selected_item.base_atk}  DEF+{selected_item.base_def}",
                        f"加成: HP{selected_item.hp_bonus*100:.0f}%  ATK{selected_item.atk_bonus*100:.0f}%  DEF{selected_item.def_bonus*100:.0f}%",
                        f"技能: {selected_item.skill_description}"
                    ]
                else:
                    # 遗器详情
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

                    # 添加套装效果显示
                    from models.equipment import SET_BONUSES, RelicSet
                    if selected_item.set_name != RelicSet.NONE:
                        bonuses = SET_BONUSES.get(selected_item.set_name, {})
                        effect_lines = []
                        if 2 in bonuses:
                            bonus = bonuses[2]
                            parts = []
                            if bonus.atk:
                                if isinstance(bonus.atk, float):
                                    parts.append(f"攻击+{bonus.atk*100:.0f}%")
                                else:
                                    parts.append(f"攻击+{bonus.atk}")
                            if bonus.speed:
                                parts.append(f"速度+{bonus.speed}")
                            if bonus.hp:
                                parts.append(f"生命+{bonus.hp}")
                            if bonus.defense:
                                parts.append(f"防御+{bonus.defense}")
                            if parts:
                                effect_lines.append("2件: " + " ".join(parts))
                        if 4 in bonuses:
                            bonus = bonuses[4]
                            parts = []
                            if bonus.atk:
                                if isinstance(bonus.atk, float):
                                    parts.append(f"攻击+{bonus.atk*100:.0f}%")
                                else:
                                    parts.append(f"攻击+{bonus.atk}")
                            if bonus.speed:
                                parts.append(f"速度+{bonus.speed}")
                            if bonus.hp:
                                parts.append(f"生命+{bonus.hp}")
                            if bonus.defense:
                                parts.append(f"防御+{bonus.defense}")
                            if parts:
                                effect_lines.append("4件: " + " ".join(parts))
                        if effect_lines:
                            lines.append("套装效果: " + " | ".join(effect_lines))
                        else:
                            lines.append("套装效果: 无")
                    else:
                        lines.append("套装效果: 无")

                # 绘制所有详情行
                for i, line in enumerate(lines):
                    detail_surf = self.small_font.render(line, True, (200, 200, 200))
                    screen.blit(detail_surf, (detail_x, detail_y + i * 20))

            tip2 = self.small_font.render("↑/↓ 选择  ←/→ 翻页  Z 确认  X 取消", True, (180, 180, 180))
            screen.blit(tip2, (list_x + 150, list_y + list_height - 30))