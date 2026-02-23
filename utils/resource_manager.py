import pygame
import os

class ResourceManager:
    def __init__(self, base_path=None):
        """
        初始化资源管理器
        :param base_path: 资源基础路径，默认为当前工作目录
        """
        # 设置资源基础路径（相对路径的根目录）
        self.base_path = base_path if base_path else os.getcwd()

        self.music_volume = 0.5
        self.sound_volume = 0.7

    def _resolve_path(self, relative_path):
        """将相对路径转换为基于 base_path 的绝对路径"""
        if os.path.isabs(relative_path):
            return relative_path
        return os.path.join(self.base_path, relative_path)

    # -------------------- 字体管理 --------------------
    def load_font(self, path, size):
        full_path = self._resolve_path(path)
        font = pygame.font.Font(full_path, size)
        return font

    def get_font(self, name, default_size=24):
        return self.load_font(f"assets\\fonts\\{name}.ttf", default_size)

    # -------------------- 音乐管理 --------------------
    def load_music(self, path):
        full_path = self._resolve_path(path)
        if os.path.exists(full_path):
            return full_path

    def play_music(self, name, loops=-1):
        """
        播放已注册的音乐
        :param name: 音乐标识名
        :param loops: 循环次数，-1 表示无限循环
        """
        pygame.mixer.music.load(self.load_music(f"assets\\music\\{name}.mp3"))
        pygame.mixer.music.set_volume(self.music_volume)
        pygame.mixer.music.play(loops)
        print(f"正在播放音乐: {name}")

    def stop_music(self):
        """停止当前音乐"""
        pygame.mixer.music.stop()
        print("音乐已停止")

    # 可选：设置音量等方法保持不变
    def set_music_volume(self, volume):
        self.music_volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.music_volume)