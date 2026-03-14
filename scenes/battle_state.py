def remove_dead_characters(scene):
    scene.all_characters = [c for c in scene.all_characters if c.is_alive()]
    scene.players = [p for p in scene.players if p.is_alive()]
    scene.enemies = [e for e in scene.enemies if e.is_alive()]
    scene.pending_queue = [c for c in scene.pending_queue if c.is_alive()]


def get_current_character(scene):
    return scene.current_char


def get_action_order(scene, max_count=6):
    alive = [c for c in scene.all_characters if c.is_alive()]
    alive.sort(key=lambda c: (0 if c in scene.pending_queue else 1, c.action_value))
    return alive[:max_count]


def get_round_remaining_time(scene):
    if scene.current_round == 1:
        end_time = 150
    else:
        end_time = 150 + (scene.current_round - 1) * 100
    return max(0, end_time - scene.elapsed_time)


def add_message(scene, msg):
    if msg is not None:
        scene.messages.append((str(msg), scene.message_timer))
        if len(scene.messages) > scene.max_messages:
            scene.messages.pop(0)
