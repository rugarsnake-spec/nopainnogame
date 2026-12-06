import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

WIDTH, HEIGHT = 960, 600
FPS = 60

ARENA_TOP = 310
ARENA_BOTTOM = 550
ARENA_LEFT = 45
ARENA_RIGHT = WIDTH - 45

PLAYER_FOLDERS = [
    os.path.join(BASE_DIR, "player_sheets"),
    os.path.join(BASE_DIR, "evgen_sheets"),
    BASE_DIR,
]

BOSS_FOLDERS = [
    os.path.join(BASE_DIR, "boss_sheets_no_shadow"),
    os.path.join(BASE_DIR, "boss_sheets"),
    BASE_DIR,
]

PLAYER_SCALE = 1.95
BOSS_SCALE = 2.15
