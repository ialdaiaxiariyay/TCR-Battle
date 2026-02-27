import pygame
from typing import Optional, Dict

class InputHandler:
    """
    处理按键输入，提供防抖和键位映射功能。
    将原始按键映射为统一动作，并单独处理文本输入（含防抖）。
    """
    ACTIONS = {
        'CONFIRM': 1,
        'CANCEL': 2,
        'UP': 3,
        'DOWN': 4,
        'LEFT': 5,
        'RIGHT': 6,
        'MENU': 7,
        'TOGGLE': 8,   # 用于添加/移除角色
    }

    # 默认键位映射：键码 -> 动作
    DEFAULT_KEYMAP = {
        pygame.K_z: 'CONFIRM',
        pygame.K_x: 'CANCEL',
        pygame.K_UP: 'UP',
        pygame.K_DOWN: 'DOWN',
        pygame.K_LEFT: 'LEFT',
        pygame.K_RIGHT: 'RIGHT',
        pygame.K_ESCAPE: 'MENU',
        pygame.K_SPACE: 'TOGGLE',   # 添加/移除用空格
        pygame.K_b: 'Bag',
        pygame.K_DELETE: 'DESTROY',   # 销毁键
        pygame.K_f: 'SYNTHESIZE',     # 合成键
    }

    def __init__(self, keymap: Optional[Dict[int, str]] = None, debounce_ms=200):
        self.keymap = keymap if keymap is not None else self.DEFAULT_KEYMAP.copy()
        self.last_press_time = {}      # 动作按键防抖字典
        self.last_text_press_time = {} # 文本输入防抖字典
        self.debounce_ms = debounce_ms

    def set_debounce(self, ms):
        self.debounce_ms = ms

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """
        处理单个按键事件，如果事件有效且通过防抖，返回对应的动作字符串，否则返回 None。
        """
        if event.type != pygame.KEYDOWN:
            return None

        key = event.key
        now = pygame.time.get_ticks()

        # 防抖检查
        if key in self.last_press_time and now - self.last_press_time[key] < self.debounce_ms:
            return None

        # 记录此次触发时间
        self.last_press_time[key] = now

        # 映射动作
        action = self.keymap.get(key)
        return action

    def get_text_char(self, event: pygame.event.Event) -> Optional[str]:
        """
        处理文本输入，返回要添加的字符（单字符字符串），
        如果是退格键返回 "__BACKSPACE__"，否则返回 None。
        包含防抖逻辑。
        """
        if event.type != pygame.KEYDOWN:
            return None

        key = event.key
        now = pygame.time.get_ticks()

        # 防抖检查
        if key in self.last_text_press_time and now - self.last_text_press_time[key] < self.debounce_ms:
            return None

        # 退格键
        if key == pygame.K_BACKSPACE:
            self.last_text_press_time[key] = now
            return "__BACKSPACE__"

        # 可打印字符，且长度为1（过滤输入法组合键）
        if event.unicode and len(event.unicode) == 1 and event.unicode.isprintable():
            self.last_text_press_time[key] = now
            return event.unicode

        return None

    def remap_key(self, key: int, action: str):
        """动态修改键位映射"""
        self.keymap[key] = action