import os
import pygame
from config import PLAYER_FOLDERS, BOSS_FOLDERS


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
                aura.set_at((x, y), (50, 255, 110, 115))
    return aura


def tint_trail_to_green(surf):
    res = surf.copy().convert_alpha()
    w, h = res.get_size()
    for y in range(h):
        for x in range(w):
            r, g, b, a = res.get_at((x, y))
            if a == 0:
                continue
            if y < h * 0.75 and r > 170 and r > b + 45:
                nr = max(30, int(g * 0.35))
                ng = min(255, int(r * 0.95 + 25))
                nb = min(255, int(b * 0.65 + 45))
                res.set_at((x, y), (nr, ng, nb, a))
    return res


def slice_sheet(
    path,
    scale=2.0,
    enemy_tint=False,
    expected_frames=None,
    skip_indices=None,
    frame_order=None,
    green_trail=False,
):
    raw = pygame.image.load(path).convert_alpha()
    w, h = raw.get_size()
    raw_cells = []
    skip_indices = skip_indices or set()

    if h > w * 1.1:
        if h >= w * 1.65:
            cols, rows = 4, 4
        else:
            cols, rows = 3, 3
        fw, fh = w // cols, h // rows
        for r in range(rows):
            for c in range(cols):
                sub = raw.subsurface(pygame.Rect(c * fw, r * fh, fw, fh)).copy()
                sub = strip_bg_and_shadow(sub)
                if sub.get_bounding_rect().width == 0:
                    continue
                if enemy_tint:
                    sub = tint_enemy_surface(sub)
                if green_trail:
                    sub = tint_trail_to_green(sub)
                sub = pygame.transform.scale(sub, (int(fw * scale), int(fh * scale)))
                raw_cells.append(sub)
    else:
        if expected_frames:
            num_frames = expected_frames
        elif "_strip_" in os.path.basename(path).lower():
            try:
                part = os.path.basename(path).lower().split("_strip_")[1].split("_")[0]
                num_frames = int(part.split("x")[1])
            except Exception:
                num_frames = max(1, round(w / (h * 0.68)))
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
            sub = raw.subsurface(pygame.Rect(i * fw, 0, fw, h)).copy()
            sub = strip_bg_and_shadow(sub)
            if enemy_tint:
                sub = tint_enemy_surface(sub)
            if green_trail:
                sub = tint_trail_to_green(sub)
            sub = pygame.transform.scale(sub, (int(fw * scale), int(h * scale)))
            raw_cells.append(sub)

    if frame_order:
        frames = [raw_cells[idx] for idx in frame_order if 0 <= idx < len(raw_cells)]
    else:
        frames = [cell for i, cell in enumerate(raw_cells) if i not in skip_indices]

    return frames if frames else raw_cells


def find_file_in_folders(pattern, folders):
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        for fname in os.listdir(folder):
            if pattern.lower() in fname.lower() and fname.lower().endswith(".png"):
                return os.path.join(folder, fname)
    return None


def _build_fallback(scale, color):
    fallback = pygame.Surface((int(64 * scale), int(96 * scale)), pygame.SRCALPHA)
    pygame.draw.rect(
        fallback,
        color,
        (15, 20, fallback.get_width() - 30, fallback.get_height() - 25),
        border_radius=8,
    )
    pygame.draw.circle(fallback, (235, 185, 145), (fallback.get_width() // 2, 22), 16)
    return [fallback] * 8


def load_evgen_animations(scale=1.95):
    anims = {}
    loaded_count = 0

    # Раздельные спрайт-листы для ходьбы (walk) и бега (run)
    mapping = {
        "idle": (
            ["idle_", "1796528821239", "1796528092347", "1796528008566", "breathing"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            False,
        ),
        "walk": (
            ["walk_", "1796527924082", "walking"],
            [1, 2, 3, 4, 5, 6, 7],
            False,
        ),
        "run": (
            ["run_", "1796528165335", "running", "dash"],
            [1, 2, 3, 4, 5, 6, 7],
            False,
        ),
        "jump": (
            ["jump_", "1796528210700", "jump"],
            [1, 3, 4, 5, 6, 7, 8],
            False,
        ),
        "block": (
            ["block_", "1796530156270", "guard", "shield"],
            [1, 2, 3, 4, 5],
            False,
        ),
        "punch1": (
            ["punch1_", "1796529632434", "1796529271758", "jab"],
            [1, 2, 3, 4, 5, 6, 7],
            False,
        ),
        "punch2": (
            ["punch2_", "1796530016702", "1796531311304", "cross"],
            [1, 2, 3, 4, 5, 6, 7],
            False,
        ),
        "punch3": (
            ["punch3_", "1796529398746", "1796530773397", "bag-swing"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            False,
        ),
        "uppercut": (
            ["uppercut_", "1796529596164", "1796529024147", "uppercut"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            False,
        ),
        "slam": (
            ["slam_", "1796531588435", "1796531488269", "spinning-bag"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            False,
        ),
        "belly": (
            ["belly_", "1796531686271", "dropkick"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            False,
        ),
        "high_super": (
            ["high_super_", "1796528979725", "1796529024147", "front-flip"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            True,
        ),
        "hurt": (
            ["hurt_", "1796531654159", "hurt"],
            [1, 2, 3, 4, 5],
            False,
        ),
        "knockdown": (
            ["knockdown_", "1796531055236", "1796530358236", "knockdown"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            False,
        ),
        "launched": (
            ["launched_", "1796530309050", "1796531174628", "launched"],
            [1, 2, 3, 4, 5, 6, 7, 8],
            False,
        ),
    }

    for state, (keys, order, use_green_trail) in mapping.items():
        for key in keys:
            fpath = find_file_in_folders(key, PLAYER_FOLDERS)
            if fpath:
                anims[state] = slice_sheet(
                    fpath,
                    scale=scale,
                    enemy_tint=False,
                    frame_order=order,
                    green_trail=use_green_trail,
                )
                loaded_count += 1
                break

    if "walk" not in anims and "run" in anims:
        anims["walk"] = anims["run"]
    if "run" not in anims and "walk" in anims:
        anims["run"] = anims["walk"]

    if "walk" not in anims:
        print(f"[Sprites] ВНИМАНИЕ: спрайты Евгения не найдены в {PLAYER_FOLDERS}")
        anims["walk"] = _build_fallback(scale, (46, 125, 68))
        anims["run"] = anims["walk"]
    else:
        print(f"[Sprites] Загружено анимаций Евгения: {loaded_count}")

    if "idle" not in anims:
        anims["idle"] = [anims["walk"][0]]

    if "jump" not in anims:
        anims["jump"] = anims.get("belly", anims["walk"])

    if "block" not in anims:
        anims["block"] = anims.get("hurt", anims["idle"])

    for req in [
        "punch1",
        "punch2",
        "punch3",
        "uppercut",
        "slam",
        "belly",
        "high_super",
        "hurt",
        "knockdown",
        "launched",
    ]:
        if req not in anims:
            anims[req] = anims["walk"]

    anims["super"] = anims["high_super"]
    return anims


def load_boss_animations(scale=2.15, enemy_tint=False):
    anims = {}
    loaded_count = 0

    c1 = find_file_in_folders("combo_hit1", BOSS_FOLDERS)
    c2 = find_file_in_folders("combo_hit2", BOSS_FOLDERS)
    c3 = find_file_in_folders("combo_hit3", BOSS_FOLDERS)
    if c1:
        anims["punch1"] = slice_sheet(c1, scale, enemy_tint, expected_frames=4)
        loaded_count += 1
    if c2:
        anims["punch2"] = slice_sheet(c2, scale, enemy_tint, expected_frames=4)
        loaded_count += 1
    if c3:
        anims["punch3"] = slice_sheet(c3, scale, enemy_tint, expected_frames=5)
        loaded_count += 1

    mapping = {
        "walk": (["1796522626110", "walking", "walk"], None, None),
        "punch1": (["1796522422974", "punch", "cross"], None, None),
        "punch2": (["1796522133392", "combo"], None, None),
        "punch3": (["1796522379094", "jab", "fist"], None, None),
        "uppercut": (["1796522478100", "uppercut"], None, [1, 3, 4, 5, 6, 6, 7, 8]),
        "slam": (["1796522521414", "1796522262122", "slam"], None, None),
        "super": (["1796522222726", "power", "super"], None, None),
        "belly_dive": (["1796522015196", "image_VgkbGX"], None, None),
        "belly_recover": (["1796521939663"], None, None),
        "hurt": (["1796522809937", "1796522767738", "hurt"], None, None),
        "block": (["1796523093952", "1796522809937", "hurt"], None, [0, 1, 2]),
        "knockdown": (
            ["1796522936174", "1796522884298", "1796522980144", "knockdown"],
            None,
            None,
        ),
        "launched": (["1796522980144", "1796523225061"], None, None),
    }

    for state, (keys, skip_set, order) in mapping.items():
        if state in anims:
            continue
        for key in keys:
            fpath = find_file_in_folders(key, BOSS_FOLDERS)
            if fpath:
                anims[state] = slice_sheet(
                    fpath, scale, enemy_tint, skip_indices=skip_set, frame_order=order
                )
                loaded_count += 1
                break

    if "walk" not in anims:
        print(f"[Sprites] ВНИМАНИЕ: спрайты босса не найдены в {BOSS_FOLDERS}")
        anims["walk"] = _build_fallback(scale, (55, 65, 95))
    else:
        print(f"[Sprites] Загружено анимаций босса: {loaded_count}")

    anims["run"] = anims["walk"]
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
        anims["high_super"] = (dive[1:7] if len(dive) >= 7 else dive[1:]) + [
            anims["walk"][0]
        ]
    else:
        anims["high_super"] = anims.get("super", anims["walk"])

    anims["belly"] = anims["high_super"]
    anims["jump"] = anims["high_super"]

    for req in [
        "punch1",
        "punch2",
        "punch3",
        "uppercut",
        "slam",
        "super",
        "hurt",
        "block",
        "knockdown",
        "launched",
    ]:
        if req not in anims:
            anims[req] = anims["walk"]

    return anims
