import pygame


def draw_character_name(scene, screen, char, x, y, name_color):
    for anim in scene.animation_targets:
        if anim["char"] is char:
            text_surf = scene.font.render(char.name, True, name_color)
            text_surf.set_alpha(anim["alpha"])
            screen.blit(text_surf, (x, y + anim["offset"]))
            return
    text_surf = scene.font.render(char.name, True, name_color)
    screen.blit(text_surf, (x, y))


def update_animations(scene, dt):
    to_remove = []
    for anim in scene.animation_targets:
        anim["timer"] -= dt
        if anim["timer"] <= 0:
            to_remove.append(anim)
            continue
        t = 1.0 - anim["timer"] / 0.3
        anim["offset"] = -10 * (t * (1 - t)) * 4
        anim["alpha"] = int(255 * (1 - (t * (1 - t)) * 2))
    for anim in to_remove:
        scene.animation_targets.remove(anim)
