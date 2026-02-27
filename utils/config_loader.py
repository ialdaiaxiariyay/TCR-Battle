import json
import os

def load_enemies(filepath="config/enemies.json"):
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_levels(filepath="config/levels.json"):
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)
    
def load_all_enemies(directory="assets/enemies"):
    """从目录加载所有敌人 JSON 文件，返回 {文件名(无后缀): 数据} 字典"""
    enemies = {}
    if not os.path.exists(directory):
        print(f"警告：敌人目录 {directory} 不存在")
        return enemies
    for filename in os.listdir(directory):
        if filename.endswith(".json"):
            filepath = os.path.join(directory, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    enemy_id = os.path.splitext(filename)[0]
                    enemies[enemy_id] = data
            except Exception as e:
                print(f"加载敌人文件 {filename} 失败：{e}")
    return enemies

def load_all_levels(directory="assets/levels"):
    """从目录加载所有关卡 JSON 文件，返回 {文件名(无后缀): 数据} 字典"""
    levels = {}
    if not os.path.exists(directory):
        print(f"警告：关卡目录 {directory} 不存在")
        return levels
    for filename in os.listdir(directory):
        if filename.endswith(".json"):
            filepath = os.path.join(directory, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    level_id = os.path.splitext(filename)[0]
                    levels[level_id] = data
            except Exception as e:
                print(f"加载关卡文件 {filename} 失败：{e}")
    return levels

def load_all_characters(directory="assets/characters"):
    """
    从指定目录加载所有 JSON 文件，每个文件代表一个角色。
    返回一个字典，键为文件名（不含扩展名），值为角色数据。
    """
    characters = {}
    if not os.path.exists(directory):
        print(f"警告：角色目录 {directory} 不存在")
        return characters

    for filename in os.listdir(directory):
        if filename.endswith(".json"):
            filepath = os.path.join(directory, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    char_data = json.load(f)
                    char_id = os.path.splitext(filename)[0]
                    characters[char_id] = char_data
            except Exception as e:
                print(f"加载角色文件 {filename} 失败：{e}")
    return characters

def load_all_light_cones(directory="assets/light_cones"):
    """加载所有光锥，返回 {文件名: 数据} 字典（原样返回 JSON 数据）"""
    cones = {}
    if not os.path.exists(directory):
        print(f"警告：光锥目录 {directory} 不存在")
        return cones
    for filename in os.listdir(directory):
        if filename.endswith(".json"):
            filepath = os.path.join(directory, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    cone_id = os.path.splitext(filename)[0]
                    cones[cone_id] = data
            except Exception as e:
                print(f"加载光锥文件 {filename} 失败：{e}")
    return cones

def load_all_relics(directory="assets/relics"):
    """加载所有遗器，返回 {文件名: 数据} 字典"""
    relics = {}
    if not os.path.exists(directory):
        print(f"警告：遗器目录 {directory} 不存在")
        return relics
    for filename in os.listdir(directory):
        if filename.endswith(".json"):
            filepath = os.path.join(directory, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    relic_id = os.path.splitext(filename)[0]
                    relics[relic_id] = data
            except Exception as e:
                print(f"加载遗器文件 {filename} 失败：{e}")
    return relics

def load_set_bonuses(filepath="assets/config/set_bonuses.json"):
    """加载套装效果配置，返回字典"""
    import json
    import os
    if not os.path.exists(filepath):
        return {}
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)