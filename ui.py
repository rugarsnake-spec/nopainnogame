import os
import math
import pygame
from config import WIDTH, HEIGHT, ARENA_TOP

_ASSET_CACHE = {}


def _load_hud_assets():
    if "loaded" in _ASSET_CACHE:
        return _ASSET_CACHE

    _ASSET_CACHE["loaded"] = True
    _ASSET_CACHE["hud_evgen_base"] = None
    _ASSET_CACHE["portrait_evgen"] = None
    _ASSET_CACHE["portrait_stas"] = None

    search_dirs = ["extracted_assets", "ui_assets", "."]
    files = {
        "hud_evgen_base": "hud_evgen_base.png",
        "portrait_evgen": "portrait_evgen.png",
        "portrait_stas": "portrait_stas.png",
    }

    for key, fname in files.items():
        for folder in search_dirs:
            path = os.path.join(folder, fname)
            if os.path.exists(path):
                surf = pygame.image.load(path).convert_alpha()
                # Масштабируем 1.5x без сглаживания, сохраняя четкие пиксели
                sw = int(surf.get_width() * 1.5)
                sh = int(surf.get_height() * 1.5)
                _ASSET_CACHE[key] = pygame.transform.scale(surf, (sw, sh))
                break

    return _ASSET_CACHE


def draw_hud(screen, player, enemy, combo, font_small):
    assets = _load_hud_assets()
    base_hud = assets.get("hud_evgen_base")

    # === ЛЕВЫЙ HUD (из вырезанного спрайта скриншота + динамические полоски) ===
    px, py = 18, 14
    if base_hud is not None:
        screen.blit(base_hud, (px, py))
        bw, bh = base_hud.get_size()

        # Координаты полоски здоровья внутри масштабированного (1.5x) спрайта hud_evgen_base.png
        hp_x = px + int(bw * 0.195)
        hp_y = py + int(bh * 0.250)
        hp_w = int(bw * 0.775)
        hp_h = max(6, int(bh * 0.230))

        # Закрашиваем область HP темно-красной подложкой и рисуем актуальное здоровье
        pygame.draw.rect(screen, (145, 28, 28), (hp_x, hp_y, hp_w, hp_h))
        p_ratio = max(0.0, min(1.0, player.hp / max(1, player.max_hp)))
        fill_hp = int(hp_w * p_ratio)
        if fill_hp > 0:
            pygame.draw.rect(screen, (48, 210, 68), (hp_x, hp_y, fill_hp, hp_h))
            pygame.draw.rect(screen, (115, 245, 130), (hp_x, hp_y, fill_hp, max(2, hp_h // 4)))

        # Координаты шкалы суперудара внутри hud_evgen_base.png
        sup_x = px + int(bw * 0.195)
        sup_y = py + int(bh * 0.565)
        sup_w = int(bw * 0.485)
        sup_h = max(4, int(bh * 0.145))

        pygame.draw.rect(screen, (42, 34, 28), (sup_x, sup_y, sup_w, sup_h))
        s_ratio = max(0.0, min(1.0, player.super_meter / max(1, player.max_super)))
        is_ready = player.super_meter >= player.max_super
        if is_ready:
            pulse = int(205 + 50 * math.sin(pygame.time.get_ticks() * 0.018))
            sup_col = (255, pulse, 40)
        else:
            sup_col = (238, 175, 38)

        fill_sup = int(sup_w * s_ratio)
        if fill_sup > 0:
            pygame.draw.rect(screen, sup_col, (sup_x, sup_y, fill_sup, sup_h))

        if is_ready:
            st_lbl = font_small.render("SUPER READY [C]", True, (255, 230, 75))
            screen.blit(st_lbl, (px + 4, py + bh + 4))
    else:
        # Запасная векторная отрисовка, если PNG-файлы не найдены в папке
        pygame.draw.rect(screen, (25, 28, 36), (20, 16, 260, 22))
        p_ratio = max(0.0, player.hp / max(1, player.max_hp))
        pygame.draw.rect(screen, (48, 210, 68), (22, 18, int(256 * p_ratio), 18))

    # === ПРАВЫЙ HUD (ПРОТИВНИК / БОСС) ===
    hp_w, hp_h = 210, 16
    card_size = 56
    ex = WIDTH - 18 - card_size
    ey = 14

    pygame.draw.rect(screen, (18, 20, 26), (ex, ey, card_size, card_size))
    pygame.draw.rect(screen, (220, 60, 60), (ex + 2, ey + 2, card_size - 4, card_size - 4), 3)
    stas_port = assets.get("portrait_stas")
    if stas_port is not None:
        scaled_p = pygame.transform.scale(stas_port, (card_size - 10, card_size - 10))
        screen.blit(scaled_p, (ex + 5, ey + 5))

    e_bar_x = ex - 8 - hp_w
    e_ratio = max(0.0, min(1.0, enemy.hp / max(1, enemy.max_hp)))
    pygame.draw.rect(screen, (14, 15, 20), (e_bar_x - 2, ey + 6, hp_w + 4, hp_h + 4))
    pygame.draw.rect(screen, (145, 28, 28), (e_bar_x, ey + 8, hp_w, hp_h))
    e_fill = int(hp_w * e_ratio)
    if e_fill > 0:
        pygame.draw.rect(screen, (225, 58, 58), (e_bar_x + (hp_w - e_fill), ey + 8, e_fill, hp_h))
        pygame.draw.rect(screen, (255, 115, 115), (e_bar_x + (hp_w - e_fill), ey + 8, e_fill, max(2, hp_h // 4)))

    e_name = font_small.render(f"RIVAL CHIEF  {enemy.hp}/{enemy.max_hp}", True, (245, 245, 250))
    screen.blit(e_name, (e_bar_x + hp_w - e_name.get_width(), ey + 28))

    # Рекорд комбо по центру сверху
    if combo.max_combo >= 2:
        rec = font_small.render(f"MAX COMBO: {combo.max_combo}", True, (255, 215, 70))
        screen.blit(rec, (WIDTH // 2 - rec.get_width() // 2, 16))


def draw_arena(screen, offset_x, offset_y):
    screen.fill((36, 40, 50))
    pygame.draw.rect(screen, (48, 54, 68), (offset_x, offset_y, WIDTH, ARENA_TOP - 25))
    pygame.draw.line(
        screen,
        (85, 95, 115),
        (offset_x, ARENA_TOP - 25 + offset_y),
        (WIDTH + offset_x, ARENA_TOP - 25 + offset_y),
        4,
    )
    pygame.draw.rect(
        screen,
        (62, 68, 82),
        (offset_x, ARENA_TOP - 25 + offset_y, WIDTH, HEIGHT - ARENA_TOP + 25),
    )
    for x in range(80, WIDTH, 160):
        pygame.draw.line(
            screen,
            (74, 82, 98),
            (x + offset_x, ARENA_TOP - 20 + offset_y),
            (x - 45 + offset_x, HEIGHT + offset_y),
            2,
        )


def draw_end_overlay(screen, victory, player, combo, font_huge, font_title, font_small):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((12, 14, 20, 175))
    screen.blit(overlay, (0, 0))

    box_w, box_h = 460, 290
    bx = WIDTH // 2 - box_w // 2
    by = HEIGHT // 2 - box_h // 2
    pygame.draw.rect(screen, (28, 33, 44), (bx, by, box_w, box_h), border_radius=12)
    border_col = (255, 210, 55) if victory else (225, 65, 65)
    pygame.draw.rect(screen, border_col, (bx, by, box_w, box_h), 3, border_radius=12)

    title_txt = "STAGE CLEAR!" if victory else "GAME OVER"
    t_surf = font_huge.render(title_txt, True, border_col)
    screen.blit(t_surf, (WIDTH // 2 - t_surf.get_width() // 2, by + 26))

    stats = [
        f"TOTAL DAMAGE DEALT:  {player.total_damage_dealt}",
        f"MAX COMBO STREAK:    {combo.max_combo} HITS",
        f"HIGH SUPERS USED:    {player.supers_used}",
    ]
    for i, line in enumerate(stats):
        s_surf = font_title.render(line, True, (235, 240, 250))
        screen.blit(s_surf, (WIDTH // 2 - s_surf.get_width() // 2, by + 105 + i * 38))

    hint = font_small.render("Press [R] to Fight Again", True, (175, 230, 180))
    screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, by + 245))
