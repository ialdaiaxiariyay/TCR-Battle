import pygame
import sys
import json
import os
from scenes.menu_scene import MenuScene
from scenes.battle_scene import BattleScene
from scenes.character_select_scene import CharacterSelectScene
from scenes.level_select_scene import LevelSelectScene
from scenes.equipment_scene import EquipmentScene
from utils.resource_manager import ResourceManager
from utils.input_handler import InputHandler
from utils.background_manager import BackgroundManager
from models.bag import Bag
from models.equipment import LightCone, Relic, load_set_bonuses
from scenes.bag_scene import BagScene
from scenes.forge_scene import ForgeScene
from scenes.synthesize_scene import SynthesizeScene


class Game:
    def __init__(self):
        pygame.init()
        self.input_handler = InputHandler()
        self.screen = pygame.display.set_mode((1280, 720))
        pygame.display.set_caption("星穹铁道 · 回合制战斗")
        self.clock = pygame.time.Clock()
        self.running = True
        self.resource_mgr = ResourceManager()
        self.current_scene = None
        self.completed_levels = []  # 已完成的关卡ID列表
        self.bg_mgr = BackgroundManager()
        self._all_light_cones = None
        self._all_relics = None
        self.bag = Bag()  # 新增背包
        self.load_bag()  # 加载背包存档
        load_set_bonuses("assets/config/set_bonuses.json")
        try:
            icon = pygame.image.load("assets/icon.ico")  # 根据你的实际路径修改
            pygame.display.set_icon(icon)
        except FileNotFoundError:
            print("null icon")
        self.load_progress()  # 加载关卡进度
        self.goto_menu()

    def load_bag(self):
        self.bag = Bag.load()

    def save_bag(self):
        self.bag.save()

    def goto_bag(self):
        self.current_scene = BagScene(self)

    def goto_forge(self, item):
        self.current_scene = ForgeScene(self, item)

    def goto_synthesize(self):
        self.current_scene = SynthesizeScene(self)

    def goto_menu(self):
        self.current_scene = MenuScene(self)

    def goto_character_select(self):
        self.current_scene = CharacterSelectScene(self)

    def goto_equipment(self, team):
        self.current_scene = EquipmentScene(self, team)

    def goto_level_select(self, team):
        self.current_scene = LevelSelectScene(self, team)

    def goto_battle(self, level_id, player_team):
        self.current_scene = BattleScene(self, level_id, player_team)

    def goto_battle_result(self, result, team, stats):
        from scenes.battle_result_scene import BattleResultScene

        self.current_scene = BattleResultScene(self, result, team, stats)

    # ---------- 存档相关 ----------
    SAVE_FILE = "save/save.json"

    def add_drops_to_bag(self, drops):
        for item in drops:
            if isinstance(item, LightCone):
                self.bag.add_light_cone(item)
            elif isinstance(item, Relic):
                self.bag.add_relic(item)
        self.save_bag()

    def _ensure_save_dir(self):
        """确保存档目录存在"""
        save_dir = os.path.dirname(self.SAVE_FILE)
        if save_dir and not os.path.exists(save_dir):
            os.makedirs(save_dir)

    def load_progress(self):
        """从存档加载关卡进度"""
        if os.path.exists(self.SAVE_FILE):
            try:
                with open(self.SAVE_FILE, "r", encoding="utf-8") as f:
                    save_data = json.load(f)
                if isinstance(save_data, dict) and "completed_levels" in save_data:
                    self.completed_levels = save_data["completed_levels"]
            except Exception as e:
                print(f"加载进度失败：{e}")

    def save_progress(self):
        """保存关卡进度（与队伍数据合并）"""
        self._ensure_save_dir()
        # 读取现有存档
        save_data = {}
        if os.path.exists(self.SAVE_FILE):
            try:
                with open(self.SAVE_FILE, "r", encoding="utf-8") as f:
                    save_data = json.load(f)
            except:
                pass
        # 转换为字典格式（兼容旧版列表）
        if isinstance(save_data, list):
            save_data = {"team": save_data, "completed_levels": self.completed_levels}
        else:
            save_data["completed_levels"] = self.completed_levels
        try:
            with open(self.SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存进度失败：{e}")

    def complete_level(self, level_id):
        """完成关卡，记录并保存"""
        if level_id not in self.completed_levels:
            self.completed_levels.append(level_id)
            self.save_progress()

    def save_team(self, team):
        """保存队伍状态"""
        self._ensure_save_dir()
        team_data = [char.to_dict() for char in team]
        save_data = {}
        if os.path.exists(self.SAVE_FILE):
            try:
                with open(self.SAVE_FILE, "r", encoding="utf-8") as f:
                    save_data = json.load(f)
            except:
                pass
        if isinstance(save_data, list):
            save_data = {"team": team_data, "completed_levels": self.completed_levels}
        else:
            save_data["team"] = team_data
            save_data["completed_levels"] = self.completed_levels
        try:
            with open(self.SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
            print("队伍状态已保存")
        except Exception as e:
            print(f"保存失败：{e}")

    def load_team_equipment(self, team) -> bool:
        """从存档加载队伍装备"""
        if not os.path.exists(self.SAVE_FILE):
            return False
        try:
            with open(self.SAVE_FILE, "r", encoding="utf-8") as f:
                save_data = json.load(f)
        except:
            return False

        if isinstance(save_data, list):
            team_data = save_data
        elif isinstance(save_data, dict) and "team" in save_data:
            team_data = save_data["team"]
            self.completed_levels = save_data.get("completed_levels", [])
        else:
            return False

        if len(team_data) != len(team):
            return False
        for char_data, char in zip(team_data, team):
            if char.id != char_data.get("id"):
                return False

        lc_dict = {lc.name: lc for lc in self._get_all_light_cones()}
        relic_dict = {r.name: r for r in self._get_all_relics()}

        for char_data, char in zip(team_data, team):
            try:
                if "level" in char_data:
                    char.level = char_data["level"]
                    char.exp = char_data.get("exp", 0)
                    char.max_exp = char_data.get(
                        "max_exp", char._calc_exp_for_next_level(char.level)
                    )
                    char.base_hp = char_data.get("base_hp", char.base_hp)
                    char.base_atk = char_data.get("base_atk", char.base_atk)
                    char.base_def = char_data.get("base_def", char.base_def)
                    char.base_speed = char_data.get("base_speed", char.base_speed)

                lc_name = char_data.get("light_cone")
                if lc_name and lc_name in lc_dict:
                    char.equip_light_cone(lc_dict[lc_name])
                else:
                    char.equip_light_cone(None)

                relics = char_data.get("relics", [])
                for slot, relic_name in enumerate(relics):
                    if relic_name and relic_name in relic_dict:
                        char.equip_relic(relic_dict[relic_name], slot)
                    else:
                        char.equip_relic(None, slot)

                char.recalc_stats()
            except Exception as e:
                print(f"加载角色 {char.name} 的存档时出错：{e}")
        print("存档加载成功")
        return True

    def _get_all_light_cones(self):
        if self._all_light_cones is None:
            from utils.config_loader import load_all_light_cones
            from models.equipment import LightCone

            data = load_all_light_cones()
            self._all_light_cones = [
                LightCone.from_dict(info) for info in data.values()
            ]
        return self._all_light_cones

    def _get_all_relics(self):
        if self._all_relics is None:
            from utils.config_loader import load_all_relics
            from models.equipment import Relic

            data = load_all_relics()
            self._all_relics = [Relic.from_dict(info) for info in data.values()]
        return self._all_relics

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    self.running = False
                if self.current_scene:
                    self.current_scene.handle_events(events)
            if self.current_scene:
                self.current_scene.update(dt)
                self.current_scene.draw(self.screen)
            pygame.display.flip()
        pygame.quit()
        self.save_bag()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()
