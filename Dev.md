## 开发文档：如何添加新内容

### 1. 概述
本游戏采用 JSON 配置驱动，所有角色、敌人、关卡、装备、效果均通过配置文件定义，无需修改 Python 代码即可扩展。主要配置目录结构如下：

```
assets/
├── backgrounds/       # 背景图片
├── characters/        # 角色 JSON
├── enemies/           # 敌人 JSON
├── levels/            # 关卡 JSON
├── light_cones/       # 光锥 JSON
├── relics/            # 遗器 JSON
└── Background.json    # 背景配置映射
```

### 2. 添加角色
在 `assets/characters/` 下新建一个 JSON 文件，文件名作为角色 ID（如 `danheng.json`）。格式示例：

```json
{
    "name": "丹恒",
    "hp": 800,
    "atk": 100,
    "defense": 50,
    "speed": 100,
    "element": "WIND",
    "max_energy": 120,
    "skills": [
        {
            "name": "云骑枪术",
            "type": "NORMAL",
            "element": "WIND",
            "multiplier": 1.0,
            "toughness_damage": 5,
            "energy_gain": 20,
            "cost_skill_point": 0,
            "cost_energy": 0,
            "skill_point_gain": 0,
            "target_type": "SINGLE_ENEMY",
            "effects": []
        },
        {
            "name": "盾击",
            "type": "SKILL",
            "element": "WIND",
            "multiplier": 1.5,
            "toughness_damage": 10,
            "energy_gain": 30,
            "cost_skill_point": 1,
            "cost_energy": 0,
            "skill_point_gain": 0,
            "target_type": "SINGLE_ENEMY",
            "effects": [
                {
                    "effect_type": "SPEED_DOWN",
                    "name": "减速",
                    "duration": 2,
                    "value": 10,
                    "target": "TARGET"
                }
            ]
        }
    ]
}
```

字段说明：
- `name`：角色显示名称。
- `hp`、`atk`、`defense`、`speed`：基础属性。
- `element`：元素类型，取值见 `Element` 枚举（PHYSICAL、FIRE、ICE、LIGHTNING、WIND、QUANTUM、IMAGINARY）。
- `max_energy`：能量上限。
- `skills`：技能列表，每个技能格式见下文“添加技能”。

### 3. 添加敌人
在 `assets/enemies/` 下新建 JSON 文件，格式与角色类似，但增加 `weaknesses` 和 `ai_type` 字段。示例：

```json
{
    "name": "自动机兵",
    "hp": 500,
    "atk": 60,
    "defense": 30,
    "speed": 80,
    "element": "PHYSICAL",
    "max_energy": 120,
    "toughness": 10,
    "weaknesses": ["FIRE", "LIGHTNING"],
    "ai_type": "random",
    "skills": [
        {
            "name": "冲撞",
            "type": "NORMAL",
            "element": "PHYSICAL",
            "multiplier": 1.2,
            "toughness_damage": 6,
            "energy_gain": 15,
            "target_type": "SINGLE_ENEMY",
            "effects": []
        }
    ]
}
```

- `weaknesses`：弱点元素列表，角色使用对应元素攻击可额外削韧。
- `ai_type`：AI 行为模式，目前支持 `random`（随机技能）和 `lowest_hp`（优先攻击血量最低的敌人）。

### 4. 添加关卡
在 `assets/levels/` 下新建 JSON 文件，如 `level_0.json`。示例：

```json
{
    "name": "边缘通路",
    "enemies": ["enemy_1", "enemy_2"],
    "exp_reward": 150
}
```

- `name`：关卡显示名称。
- `enemies`：敌人 ID 列表（即敌人 JSON 的文件名，不含扩展名）。
- `exp_reward`：胜利后获得的总经验，将平均分给存活角色。

### 5. 添加技能
技能配置已嵌入角色/敌人 JSON 的 `skills` 数组中。字段详解：

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | string | 技能名称 |
| `type` | string | `NORMAL`、`SKILL`、`ULTIMATE`、`SPECIAL` |
| `element` | string | 元素类型 |
| `multiplier` | float | 攻击力倍率（伤害 = 攻击力 * multiplier） |
| `toughness_damage` | int | 削韧值 |
| `energy_gain` | int | 使用后获得的能量 |
| `cost_skill_point` | int | 消耗战技点（仅玩家角色） |
| `cost_energy` | int | 消耗能量（仅终结技） |
| `skill_point_gain` | int | 使用后回复的战技点（如普通攻击通常 +1） |
| `target_type` | string | 目标类型：`SELF`、`SINGLE_ENEMY`、`ALL_ENEMIES`、`SINGLE_ALLY`、`ALL_ALLIES` |
| `effects` | array | 附加效果列表，每个元素包含效果配置 |

### 6. 添加效果
效果定义在 `models/effect_registry.py` 中，采用工厂模式。要添加新效果，需完成两步：

#### (1) 在 `effect_registry.py` 中注册工厂函数
在 `effect_factories` 字典中添加一项，键为效果类型字符串，值为一个 lambda 或函数，返回 `Effect` 实例。例如添加一个“中毒”效果：

```python
def poison_tick(character, effect):
    damage = int(effect.value * effect.stack)  # 每层伤害
    character.take_damage(damage)
    return f"{character.name} 受到 {damage} 点中毒伤害"

effect_factories["POISON"] = lambda name, duration, value: Effect(
    name, EffectType.DOT, duration, value,
    on_tick=poison_tick,
    max_stack=5,
    refresh_duration=True
)
```

#### (2) 在技能中引用效果
在技能的 `effects` 数组中添加对象：

```json
{
    "effect_type": "POISON",
    "name": "中毒",
    "duration": 3,
    "value": 15,
    "target": "TARGET"   // 或 "SELF"
}
```

- `target`：效果作用对象，`TARGET` 表示技能目标，`SELF` 表示技能使用者。

效果可用的回调：
- `on_apply(character, effect)`：效果施加时调用。
- `on_tick(character, effect)`：每回合开始时调用（通过角色 `on_turn_start`），需返回消息字符串或 `None`。
- `on_remove(character, effect)`：效果移除时调用。
- `on_skill_use(scene, target, effect)`：当角色使用技能时触发（通过场景回调），用于拉条/推条等。

### 7. 添加装备
装备分为光锥（武器）和遗器（圣遗物）。

#### (1) 光锥
在 `assets/light_cones/` 下新建 JSON 文件，如 `arrows.json`：

```json
{
    "name": "离弦",
    "base_hp": 40,
    "base_atk": 20,
    "base_def": 15,
    "hp_bonus": 0.0,
    "atk_bonus": 0.1,
    "def_bonus": 0.0,
    "skill_description": "攻击力提高10%"
}
```

字段说明：
- `base_hp`、`base_atk`、`base_def`：固定值加成。
- `hp_bonus`、`atk_bonus`、`def_bonus`：百分比加成（浮点数，0.1 表示 10%）。
- `skill_description`：描述文本，仅用于显示。

#### (2) 遗器
在 `assets/relics/` 下新建 JSON 文件，如 `thief_head.json`：

```json
{
    "name": "盗匪的口罩",
    "type": "HEAD",
    "set_name": "THIEF",
    "level": 0,
    "main_stat": {
        "hp": 50
    },
    "sub_stats": [
        {"atk": 10},
        {"defense": 8}
    ]
}
```

- `type`：部位，可选 `HEAD`、`HAND`、`BODY`、`FEET`、`PLANAR_SPHERE`、`LINK_ROPE`。
- `set_name`：套装名称，与 `RelicSet` 枚举对应，可选 `NONE`、`MUSKETEER`、`GENIUS`、`THIEF`、`PASSERBY`。
- `main_stat`：主词条，支持 `hp`、`atk`、`defense`、`speed` 等。
- `sub_stats`：副词条列表，每个对象可包含多个属性。
- `level`：遗器等级，影响属性值（当前未使用，可扩展）。

### 8. 添加套装效果
套装效果定义在 `models/equipment.py` 的 `SET_BONUSES` 字典中。键为 `RelicSet` 枚举值，值为字典，包含 2 件套和 4 件套的加成（`StatModifier` 对象）。例如：

```python
SET_BONUSES = {
    RelicSet.THIEF: {
        2: StatModifier(atk=0.16),          # 攻击力+16%
        4: StatModifier()                     # 4件套效果在战斗逻辑中实现
    },
}
```

若要添加新套装，先在 `RelicSet` 枚举中添加新项，然后在 `SET_BONUSES` 中添加条目。若套装效果涉及战斗逻辑（如回能、无视防御），需在对应技能或效果中处理，或通过新增效果类型实现。

注意：百分比加成会在 `_convert_set_bonus` 中自动转换为绝对值（基于角色基础属性）。若需复杂逻辑（如概率触发），建议通过新增效果或直接在技能中判断。

### 9. 配置加载说明
所有配置目录均通过 `config_loader.py` 中的函数加载，函数名直观。例如 `load_all_characters("assets/characters")` 返回字典，键为文件名（无扩展名），值为 JSON 内容。

在代码中引用新配置时，只需确保 JSON 文件放置在正确目录，系统启动时会自动加载。

### 10. 扩展提示
- **新增元素**：在 `models/element.py` 的 `Element` 枚举中添加新值，并确保所有引用元素的地方（如角色 JSON）使用新值。
- **新增 AI 类型**：在 `Enemy.choose_action` 中添加分支，根据 `ai_type` 选择行为。
- **新增技能目标类型**：在 `SkillTarget` 枚举中添加，并在 `handle_events` 和 `enemy_turn` 中处理新目标逻辑。
- **新增效果回调类型**：可在 `Effect` 类中添加新回调属性（如 `on_hit`），并在技能使用等时机调用。