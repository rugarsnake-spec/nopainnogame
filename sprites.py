import os
import pygame
from config import SPRITE_FOLDERS


def strip_bg_and_shadow(surf):
    w, h = surf.get_size()
    clean = surf.copy().convert_alpha()
    for y in range(h):
        for x in range(w):
            r, g, b, a = clean.get_at((x, y))
            if a == 0:
                continue
            max_c = max(r, g, b)
            min_c = min(r, g, b)
            sat = max_c - min_c
            if (r > 235 and g > 235 and b > 235) or (
                y > h * 0.72 and sat < 18 and 115 <= max_c <= 245
            ):
                clean.set_at((x, y), (0, 0, 0, 0))
    return clean


def tint_enemy_surface(surf):
    tinted = surf.copy().convert_alpha()
    w, h = tinted.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = tinted.get_at((x, y))
            if a > 0:
                nr = min(255, int(r * 1.18 + 18))
                ng = int(g * 0.86)
                nb = int(b * 0.86)
                tinted.set_at((x, y), (nr, ng, nb, a))
    return tinted


def make_golden_aura(surf):
    aura = surf.copy().convert_alpha()
    w, h = aura.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = aura.get_at((x, y))
            if a > 0:
                aura.set_at((x, y), (255, 220, 60, 110))
    return aura


def slice_sheet(path, scale=2.0, enemy_tint=False, expected_frames=None, skip_indices=None):
    raw = pygame.image.load(path).convert_alpha()
    w, h = raw.get_size()
    frames = []
    skip_indices = skip_indices or set()

    if h > w * 1.1:
        cols, rows = 3, 3
        fw, fh = w // cols, h // rows
        idx = 0
        for r in range(rows):
            for c in range(cols):
                if idx not in skip_indices:
                    sub = raw.subsurface(pygame.Rect(c * fw, r * fh, fw, fh)).copy()
                    sub = strip_bg_and_shadow(sub)
                    if enemy_tint:
                        sub = tint_enemy_surface(sub)
                    sub = pygame.transform.scale(sub, (int(fw * scale), int(fh * scale)))
                    frames.append(sub)
                idx += 1
    else:
        if expected_frames:
            num_frames = expected_frames
        elif w % 9 == 0 and (w // 9) < h:
            num_frames = 9
        elif w % 8 == 0 and (w // 8) < h:
            num_frames = 8
        elif w % 5 == 0 and (w // 5) < h:
            num_frames = 5
        elif w % 4 == 0 and (w // 4) < h:
            num_frames = 4
        else:
            num_frames = max(1, round(w / (h * 0.68)))

        fw = w // num_frames
        for i in range(num_frames):
            if i in skip_indices:
                continue
            sub = raw.subsurface(pygame.Rect(i * fw, 0, fw, h)).copy()
            sub = strip_bg_and_shadow(sub)
            if enemy_tint:
                sub = tint_enemy_surface(sub)
            sub = pygame.transform.scale(sub, (int(fw * scale), int(h * scale)))
            frames.append(sub)

    return frames


def find_file_in_folders(pattern):
    for folder in SPRITE_FOLDERS:
        if not os.path.isdir(folder):
            continue
        for fname in os.listdir(folder):
            if pattern.lower() in fname.lower() and fname.lower().endswith(".png"):
                return os.path.join(folder, fname)
    return None


def load_boss_animations(scale=2.0, enemy_tint=False):
    anims = {}

    c1 = find_file_in_folders("combo_hit1")
    c2 = find_file_in_folders("combo_hit2")
    c3 = find_file_in_folders("combo_hit3")
    if c1:
        anims["punch1"] = slice_sheet(c1, scale, enemy_tint, expected_frames=4)
    if c2:
        anims["punch2"] = slice_sheet(c2, scale, enemy_tint, expected_frames=4)
    if c3:
        anims["punch3"] = slice_sheet(c3, scale, enemy_tint, expected_frames=5)

    mapping = {
        "walk": (["walking", "walk", "1796522626110"], None),
        "punch1": (["1796522422974", "punch", "cross"], None),
        "punch2": (["1796522133392", "combo"], None),
        "punch3": (["1796522379094", "jab", "fist"], None),
        # Оставляем все 9 кадров апперкота, включая 6-й кадр (индекс 5) со шлейфом
        "uppercut": (["1796522478100", "uppercut"], None),
        "slam": (["1796522521414", "1796522262122", "slam"], None),
        "super": (["1796522222726", "power", "super"], None),
        "belly_dive": (["1796522015196", "image_VgkbGX"], None),
        "belly_recover": (["1796521939663"], None),
        "hurt": (["1796522809937", "1796522767738", "hurt"], None),
        "launched": (["1796522980144"], None),
        "knockdown": (["1796522936174", "1796522884298", "knockdown"], None),
    }

    for state, (keys, skip_set) in mapping.items():
        if state in anims:
            continue
        for key in keys:
            fpath = find_file_in_folders(key)
            if fpath:
                anims[state] = slice_sheet(fpath, scale, enemy_tint, skip_indices=skip_set)
                break

    # Улучшенный порядок кадров апперкота:
    # быстрый присед (2, 4) -> мощный выпад со шлейфом (5, 6, 7) -> плавный возврат в стойку (8)
    if "uppercut" in anims and len(anims["uppercut"]) >= 9:
        raw_uc = anims["uppercut"]
        anims["uppercut"] = [
            raw_uc[2],  # подготовка в приседе
            raw_uc[4],  # максимальное сжатие перед рывком
            raw_uc[5],  # 6-й кадр со шлейфом удара
            raw_uc[6],  # верхняя точка удара (кулак вверху)
            raw_uc[6],  # фиксация верхней точки
            raw_uc[7],  # опускание руки
            raw_uc[8],  # возврат в боевую стойку
        ]

    if "walk" not in anims:
        fallback = pygame.Surface((int(64 * scale), int(96 * scale)), pygame.SRCALPHA)
        color = (180, 55, 55) if enemy_tint else (45, 55, 75)
        pygame.draw.rect(
            fallback, color, (15, 20, fallback.get_width() - 30, fallback.get_height() - 25), border_radius=8
        )
        pygame.draw.circle(fallback, (235, 185, 145), (fallback.get_width() // 2, 22), 16)
        anims["walk"] = [fallback] * 8

    anims["idle"] = [anims["walk"][0]]

    if "belly_dive" in anims and "belly_recover" in anims:
        dive = anims["belly_dive"]
        rec = anims["belly_recover"]
        flight_part = dive[1:7] if len(dive) >= 7 else dive[1:]
        standup_part = rec[7:9] if len(rec) >= 9 else [rec[-1]]
        anims["high_super"] = flight_part + standup_part
    elif "belly_recover" in anims:
        rec = anims["belly_recover"]
        anims["high_super"] = rec[1:] if len(rec) > 1 else rec
    elif "belly_dive" in anims:
        dive = anims["belly_dive"]
        anims["high_super"] = (dive[1:7] if len(dive) >= 7 else dive[1:]) + [anims["walk"][0]]
    else:
        anims["high_super"] = anims.get("super", anims["walk"])

    anims["belly"] = anims["high_super"]

    if "launched" not in anims:
        anims["launched"] = anims.get("knockdown", anims["walk"])

    for req in ["punch1", "punch2", "punch3", "uppercut", "slam", "super", "hurt", "knockdown", "launched"]:
        if req not in anims:
            anims[req] = anims["walk"]

    return anims
