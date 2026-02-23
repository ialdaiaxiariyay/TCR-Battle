import pygame
import json
import os
from typing import Dict, Optional

class BackgroundManager:
    """
    管理所有背景图，从 assets/Background.json 加载配置。
    配置格式示例：
    {
        "menu": "menu_bg.png",
        "character_select": "char_select_bg.png",
        "equipment": "equipment_bg.png",
        "battle_result": "result_bg.png",
        "battle": {
            "level_0": "battle_city.png",
            "level_1": "battle_forest.png"
        }
    }
    所有图片路径相对于 assets/backgrounds/。
    """
    def __init__(self, base_path: str = "assets"):
        self.base_path = base_path
        self.config_path = os.path.join(base_path, "Background.json")
        self.bg_cache: Dict[str, pygame.Surface] = {}
        self.config: Dict = {}
        self.load_config()

    def load_config(self):
        """加载背景配置文件"""
        if not os.path.exists(self.config_path):
            print(f"警告：背景配置文件 {self.config_path} 不存在")
            self.config = {}
            return
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
        except Exception as e:
            print(f"加载背景配置失败：{e}")
            self.config = {}

    def get_background(self, key: str) -> Optional[pygame.Surface]:
        """
        根据键名获取背景图 surface。键名可以是普通场景名（如 "menu"），
        也可以是战斗关卡专用的键，如 "battle/level_0"。
        """
        # 解析键名，支持嵌套结构，例如 "battle/level_0" 表示 config["battle"]["level_0"]
        parts = key.split('/')
        value = self.config
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                print(f"背景配置中未找到键：{key}")
                return None

        if not isinstance(value, str):
            print(f"背景配置值不是字符串：{key} -> {value}")
            return None

        # 如果已经缓存，直接返回
        if key in self.bg_cache:
            return self.bg_cache[key]

        # 构建完整路径
        bg_path = os.path.join(self.base_path, "backgrounds", value)
        if not os.path.exists(bg_path):
            print(f"背景图片不存在：{bg_path}")
            return None

        try:
            bg_surf = pygame.image.load(bg_path).convert()
            self.bg_cache[key] = bg_surf
            return bg_surf
        except Exception as e:
            print(f"加载背景图片失败：{bg_path}，错误：{e}")
            return None

    def draw(self, screen: pygame.Surface, key: str):
        """在屏幕上绘制背景（如果存在），否则填充黑色"""
        bg = self.get_background(key)
        if bg:
            # 缩放至屏幕大小（可优化为适应不同分辨率）
            bg = pygame.transform.scale(bg, screen.get_size())
            screen.blit(bg, (0, 0))
        else:
            screen.fill((20, 20, 30))  # 默认暗色背景