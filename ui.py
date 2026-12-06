import math
import os
import pygame
from config import BASE_DIR, WIDTH, HEIGHT, ARENA_TOP

_ASSET_CACHE = {}
_HP_LAG = {"player": None, "enemy": None}


def _load_asset(filename, scale=2):
    key = (filename, scale)
    if key in _ASSET_CACHE:
        return _ASSET_CACHE[key]

    search_paths = [
        os.path.join(BASE_DIR, filename),
        os.path.join(BASE_DIR, "extracted_assets", filename),
        filename,
    ]
    for path in search_paths:
        if os.path.exists(path):
            img = pygame.image.load(path).convert_alpha()
            if scale != 1:
                img = pygame.transform.scale(
                    img, (int(img.get_width() * scale), int(img.get_height() * scale))
                )
            _ASSET_CACHE[key] = img
            return img

    _ASSET_CACHE[key] = None
    return None


def _draw_fallback_portrait(screen, x, y, size, fighter, border_col):
    pygame.draw.rect(screen, (14, 15, 20), (x, y, size, size))
    pygame.draw.rect(screen, border_col, (x + 2, y + 2, size - 4, size - 4), 2)
    frames = fighter.anims_right.get("idle", [])
    if frames:
        base = frames[0]
        bw, bh = base.get_size()
        crop = pygame.Rect(
            int(bw * 0.28),
            int(bh * 0.04),
            max(12, int(bw * 0.44)),
            max(12, int(bh * 0.35)),
        )
        face = pygame.transform.scale(base.subsurface(crop), (size - 8, size - 8))
        screen.blit(face, (x + 4, y + 4))


def draw_hud(screen, player, enemy, combo, font_small):
    ticks = pygame.time.get_ticks()

    # === 1. ЛЕВАЯ ПАНЕЛЬ (ЕВГЕН) ===
    px, py = 18, 14
    p_size = 56
    icon = _load_asset("evgen_hud_icon_64x64.png", scale=1)
    if icon:
        icon_scaled = pygame.transform.scale(icon, (p_size, p_size))
        screen.blit(icon_scaled, (px, py))
    else:
        _draw_fallback_portrait(screen, px, py, p_size, player, (235, 195, 55))

    bx = px + p_size + 6
    by = py + 2

    if _HP_LAG["player"] is None:
        _HP_LAG["player"] = float(player.hp)
    else:
        _HP_LAG["player"] += (player.hp - _HP_LAG["player"]) * 0.12

    bars_frame = _load_asset("hud_bars_clean.png", scale=2)
    if bars_frame:
        screen.blit(bars_frame, (bx, by))
    else:
        pygame.draw.rect(screen, (14, 15, 20), (bx, by, 252, 22))
        pygame.draw.rect(screen, (14, 15, 20), (bx, by + 26, 174, 20))

    hp_inner_x, hp_inner_y, hp_inner_w, hp_inner_h = bx + 4, by + 4, 244, 14
    pygame.draw.rect(screen, (68, 72, 78), (hp_inner_x, hp_inner_y, hp_inner_w, hp_inner_h))

    lag_ratio = max(0.0, min(1.0, _HP_LAG["player"] / max(1, player.max_hp)))
    lag_w = int(hp_inner_w * lag_ratio)
    if lag_w > 0:
        pygame.draw.rect(screen, (185, 48, 48), (hp_inner_x, hp_inner_y, lag_w, hp_inner_h))

    hp_ratio = max(0.0, min(1.0, player.hp / max(1, player.max_hp)))
    hp_w = int(hp_inner_w * hp_ratio)
    if hp_w > 0:
        if hp_ratio < 0.25:
            pulse = int(185 + 70 * math.sin(ticks * 0.02))
            hp_col = (pulse, 65, 55)
        else:
            hp_col = (84, 194, 62)

        pygame.draw.rect(screen, hp_col, (hp_inner_x, hp_inner_y, hp_w, hp_inner_h))
        pygame.draw.rect(screen, (140, 232, 110), (hp_inner_x, hp_inner_y, hp_w, 3))

        sheen_x = ((ticks // 7) % (hp_inner_w + 60)) - 30
        if 0 <= sheen_x < hp_w - 14:
            sheen_surf = pygame.Surface((14, hp_inner_h), pygame.SRCALPHA)
            sheen_surf.fill((255, 255, 255, 75))
            screen.blit(sheen_surf, (hp_inner_x + sheen_x, hp_inner_y))

    sp_inner_x, sp_inner_y, sp_inner_w, sp_inner_h = bx + 4, by + 30, 166, 12
    pygame.draw.rect(screen, (45, 48, 54), (sp_inner_x, sp_inner_y, sp_inner_w, sp_inner_h))

    s_ratio = max(0.0, min(1.0, player.super_meter / max(1, player.max_super)))
    is_ready = player.super_meter >= player.max_super
    sp_w = int(sp_inner_w * s_ratio)

    if sp_w > 0:
        for i in range(sp_w):
            t = i / max(1, sp_inner_w)
            if t < 0.45:
                k = t / 0.45
                col = (246, int(222 - 55 * k), int(125 - 85 * k))
            else:
                k = (t - 0.45) / 0.55
                col = (int(246 - 10 * k), int(167 - 125 * k), int(40 - 15 * k))

            if is_ready:
                glow = int(35 * math.sin(ticks * 0.025))
                col = (
                    max(0, min(255, col[0] + glow)),
                    max(0, min(255, col[1] + glow)),
                    max(0, min(255, col[2] + glow)),
                )
            pygame.draw.line(
                screen, col, (sp_inner_x + i, sp_inner_y), (sp_inner_x + i, sp_inner_y + sp_inner_h - 1)
            )

        stripe_shift = (ticks // 45) % 10
        for sx in range(-12 + stripe_shift, sp_w, 10):
            x1 = sp_inner_x + max(0, sx)
            x2 = sp_inner_x + min(sp_w - 1, sx + 5)
            if x2 > x1:
                pygame.draw.line(
                    screen, (255, 240, 185), (x1, sp_inner_y + sp_inner_h - 1), (x2, sp_inner_y), 1
                )

    bonus_pts = getattr(player, "bonus_points", 3)
    for d in range(3):
        cx = bx + 188 + d * 24
        cy = by + 36
        if not bars_frame:
            pygame.draw.circle(screen, (14, 15, 20), (cx, cy), 9)
        if d < bonus_pts:
            pulse_r = int(175 + 65 * math.sin(ticks * 0.012 + d))
            pygame.draw.circle(screen, (pulse_r, 38, 68), (cx, cy), 5)
            pygame.draw.circle(screen, (255, 165, 185), (cx - 1, cy - 1), 2)
        else:
            pygame.draw.circle(screen, (72, 76, 84), (cx, cy), 5)

    if is_ready:
        st_lbl = font_small.render("SPECIAL READY! [C]", True, (255, 230, 75))
        screen.blit(st_lbl, (bx, by + 50))

    # === 2. ПРАВАЯ ПАНЕЛЬ (БОСС / ОХРАННИК) ===
    ex = WIDTH - 18 - p_size
    ey = 14
    _draw_fallback_portrait(screen, ex, ey, p_size, enemy, (220, 60, 60))

    if _HP_LAG["enemy"] is None:
        _HP_LAG["enemy"] = float(enemy.hp)
    else:
        _HP_LAG["enemy"] += (enemy.hp - _HP_LAG["enemy"]) * 0.12

    e_bar_w = 244
    e_bar_h = 16
    e_bx = ex - 8 - e_bar_w
    e_by = ey + 6

    pygame.draw.rect(screen, (14, 15, 20), (e_bx - 3, e_by - 3, e_bar_w + 6, e_bar_h + 6))
    pygame.draw.rect(screen, (68, 72, 78), (e_bx, e_by, e_bar_w, e_bar_h))

    e_lag_w = int(e_bar_w * max(0.0, min(1.0, _HP_LAG["enemy"] / max(1, enemy.max_hp))))
    if e_lag_w > 0:
        pygame.draw.rect(screen, (240, 180, 60), (e_bx + (e_bar_w - e_lag_w), e_by, e_lag_w, e_bar_h))

    e_fill = int(e_bar_w * max(0.0, min(1.0, enemy.hp / max(1, enemy.max_hp))))
    if e_fill > 0:
        pygame.draw.rect(screen, (220, 56, 56), (e_bx + (e_bar_w - e_fill), e_by, e_fill, e_bar_h))
        pygame.draw.rect(screen, (255, 115, 115), (e_bx + (e_bar_w - e_fill), e_by, e_fill, 3))

    e_lbl = font_small.render(f"SECURITY BOSS  {enemy.hp}/{enemy.max_hp}", True, (245, 245, 250))
    screen.blit(e_lbl, (e_bx + e_bar_w - e_lbl.get_width(), e_by + 22))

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
