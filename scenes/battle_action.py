from models.effect import EffectTarget


def select_next_character(scene):
    """从待行动队列中取出第一个作为当前行动者，若无则从所有角色中选出行动值最小的（≤0）"""
    if scene.pending_queue:
        scene.current_char = scene.pending_queue.pop(0)
        scene.current_char.action_value = 0
    else:
        candidates = [
            c for c in scene.all_characters if c.is_alive() and c.action_value <= 0
        ]
        if not candidates:
            scene.current_char = None
            return
        scene.current_char = min(candidates, key=lambda c: c.action_value)
    turn_msgs = scene.current_char.on_turn_start()
    for m in turn_msgs:
        scene.add_message(m)
    if (
        hasattr(scene.current_char, "equipment_mgr")
        and scene.current_char.equipment_mgr
    ):
        eq_msgs = scene.current_char.equipment_mgr.trigger_hook(
            "on_turn_start", scene.current_char
        )
        for msg in eq_msgs:
            scene.add_message(msg)
    if not scene.current_char.is_alive():
        scene.remove_dead_characters()
        select_next_character(scene)


def finish_turn(scene):
    if (
        scene.current_char
        and hasattr(scene.current_char, "equipment_mgr")
        and scene.current_char.equipment_mgr
    ):
        eq_msgs = scene.current_char.equipment_mgr.trigger_hook(
            "on_turn_end", scene.current_char
        )
        for msg in eq_msgs:
            scene.add_message(msg)
    if scene.current_char and scene.current_char.is_alive():
        scene.current_char.action_value = scene.ACTION_CYCLE / scene.current_char.speed
    scene.state = "action"
    scene.current_char = None
    select_next_character(scene)


def _insert_into_pending_queue(scene, char):
    if char in scene.pending_queue:
        return
    for i, c in enumerate(scene.pending_queue):
        if c.speed <= char.speed:
            scene.pending_queue.insert(i, char)
            return
    scene.pending_queue.append(char)


def modify_action_value(scene, char, percent):
    if char.speed <= 0:
        return
    cycle = scene.ACTION_CYCLE / char.speed
    delta = cycle * percent
    char.action_value -= delta
    char.action_value = max(0, char.action_value)
    if char.action_value <= 0 and char.is_alive():
        char.action_value = 0
        if char not in scene.pending_queue:
            _insert_into_pending_queue(scene, char)
        if scene.current_char is None:
            select_next_character(scene)


def adjust_speed(scene, char, new_speed):
    if char.speed == new_speed:
        return
    old_speed = char.speed
    char.speed = new_speed
    if new_speed <= 0:
        char.action_value = float("inf")
        return
    if char in scene.pending_queue:
        return
    char.action_value = char.action_value * (old_speed / new_speed)
    if char.action_value <= 0 and char.is_alive():
        char.action_value = 0
        if char not in scene.pending_queue:
            _insert_into_pending_queue(scene, char)
