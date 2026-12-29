import asyncio
import os
import sys
import math
import random
import pygame

from game_logic import (
    MAX_WEAPON_LV,
    MAX_ARMOUR_LV,
    Player,
    CombatWorld,
    ProfileData,
    FloatingText,
    VfxBurst,
    get_level_config,
    get_realm_name,
)
from forest_environment import ForestEnvironment
from sprite_animation import (
    SpriteAnimation,
    HERO_REF_HEIGHT,
    resolve_assets_root,
    resolve_assets_roots,
    scale_pixel_art,
    is_4x4_sprite_sheet,
    slice_grid_surface,
    build_hero_grid_dict,
    load_hero_grid_animations,
    load_moss_goblin_animations,
    load_necromancer_animations,
    load_extra_monsters,
    load_ui_icons,
    load_vfx_effects,
    load_sfx_bank,
)


import sys
if sys.platform == "emscripten":
    pygame.mixer.pre_init(44100, -16, 2, 4096)
pygame.init()

WIDTH, HEIGHT = 1000, 600
FPS = 30 if __import__("sys").platform == "emscripten" else 60
VIEW_W = 1334
if sys.platform == "emscripten":
    import platform
    _w, _h = platform.window.innerWidth, platform.window.innerHeight
    VIEW_W = max(WIDTH, min(1450, round(HEIGHT * max(_w, _h) / max(1, min(_w, _h)))))
SIDE = (VIEW_W - WIDTH) // 2
window = pygame.display.set_mode((VIEW_W, HEIGHT))
screen = window.subsurface((SIDE, 0, WIDTH, HEIGHT))


def game_events():
    for event in pygame.event.get():
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            data = dict(event.dict)
            data["pos"] = (event.pos[0] - SIDE, event.pos[1])
            event = pygame.event.Event(event.type, data)
        yield event
pygame.display.set_caption("Shadow Realm - 100 Levels Edition")
clock = pygame.time.Clock()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_PATH = os.path.join(BASE_DIR, "save_data.json")
ASSETS_ROOTS = resolve_assets_roots(BASE_DIR)
ASSETS_ROOT = resolve_assets_root(BASE_DIR)
CHARACTER_DIRS = [os.path.join(r, "characters") for r in ASSETS_ROOTS]
SIX_HEROES_DIRS = [os.path.join(r, "characters", "six_heroes") for r in ASSETS_ROOTS]

WHITE = (245, 242, 255)
MUTED = (165, 165, 190)
GOLD = (238, 194, 94)
RED = (195, 50, 62)
DARK = (14, 15, 28)
PANEL = (18, 20, 38)
PURPLE = (95, 52, 138)
CYAN = (105, 215, 245)
GREEN = (72, 195, 110)

title_font = pygame.font.Font(None, 74)
large_font = pygame.font.Font(None, 46)
medium_font = pygame.font.Font(None, 30)
small_font = pygame.font.Font(None, 23)
tiny_font = pygame.font.Font(None, 18)

forest = ForestEnvironment(VIEW_W, HEIGHT)
goblin_sprites = load_moss_goblin_animations(BASE_DIR, scale_to=(144, 144))
boss_fallback_sprites = load_necromancer_animations(BASE_DIR, scale_to=(210, 220))
extra_monster_sprites = load_extra_monsters(BASE_DIR, goblin_fallback=goblin_sprites)
icon_bank = load_ui_icons(BASE_DIR)
vfx_sprites = load_vfx_effects(BASE_DIR)
sfx_bank = load_sfx_bank(BASE_DIR)

# On-screen touch / mouse combat controls (Mobile, Web & Desktop mouse)
DPAD_RECTS = {
    "up": pygame.Rect(78, 412, 54, 50),
    "down": pygame.Rect(78, 514, 54, 50),
    "left": pygame.Rect(22, 463, 54, 50),
    "right": pygame.Rect(134, 463, 54, 50),
}
ACTION_BTNS = {
    "light": (pygame.Rect(892, 480, 84, 84), "ATK", (175, 55, 65), GOLD),
    "heavy": (pygame.Rect(806, 500, 74, 64), "HVY", (150, 75, 42), GOLD),
    "special": (pygame.Rect(812, 420, 70, 64), "SPC", (55, 95, 165), CYAN),
    "ultimate": (pygame.Rect(896, 400, 76, 64), "ULT", (120, 48, 155), (255, 195, 105)),
    "dodge": (pygame.Rect(722, 420, 74, 64), "DODGE", (36, 118, 138), CYAN),
    "guard": (pygame.Rect(722, 500, 74, 64), "PARRY", (92, 76, 142), GOLD),
    "potion": (pygame.Rect(642, 500, 68, 64), "POT", (42, 125, 72), GREEN),
}
COMBAT_EXIT_BTN = pygame.Rect(910, 84, 74, 30)


def play_sfx(event_name):
    snd = sfx_bank.get(event_name)
    if snd is not None:
        try:
            snd.play()
        except pygame.error:
            pass


def set_text_input(enabled):
    if enabled and hasattr(pygame.key, "start_text_input"):
        pygame.key.start_text_input()
    elif not enabled and hasattr(pygame.key, "stop_text_input"):
        pygame.key.stop_text_input()


set_text_input(False)


def draw_icon(name, x, y, size=None, center=True):
    surf = icon_bank["ui"].get(name)
    if surf is None:
        return False
    if size is not None:
        surf = pygame.transform.smoothscale(surf, (size, size))
    rect = surf.get_rect(center=(int(x), int(y))) if center else surf.get_rect(topleft=(int(x), int(y)))
    screen.blit(surf, rect)
    return True


def draw_gear_icon(category, idx, x, y, size=None):
    arr = icon_bank.get(category) or []
    if not arr:
        return False
    surf = arr[min(len(arr) - 1, max(0, idx))]
    if size is not None:
        surf = pygame.transform.smoothscale(surf, (size, size))
    screen.blit(surf, surf.get_rect(center=(int(x), int(y))))
    return True


def load_image_scaled(path, size, single_frame_only=True):
    if not path or not os.path.isfile(path):
        return None
    try:
        image = pygame.image.load(path).convert_alpha()
        if single_frame_only and is_4x4_sprite_sheet(image):
            rows = slice_grid_surface(image, rows=4, cols=4, scale_to=size, keep_aspect=True)
            if rows and rows[0]:
                return rows[0][0]
        return scale_pixel_art(image, size)
    except pygame.error as error:
        print(f"Could not load image {path}: {error}")
        return None


def list_character_images():
    found = []
    for root in (*SIX_HEROES_DIRS, *CHARACTER_DIRS):
        if not os.path.isdir(root):
            continue
        for fname in sorted(os.listdir(root)):
            low = fname.lower()
            if any(tok in low for tok in ("sheet", "strip", "attack", "walk", "run")):
                continue
            if low.endswith((".png", ".jpg", ".jpeg", ".webp")):
                found.append(os.path.join(root, fname))
    return found


ALL_CHAR_IMAGES = list_character_images()


def load_hero_assets(row_index, hero_key, fallback_filename):
    """Load full animated frames (4x4 sheet, horizontal strip, or Warriors-Attack8-128 row) with clean preview fallback."""
    grid_anim = load_hero_grid_animations(BASE_DIR, hero_key, row_index=row_index, scale_to=(150, 150))
    if grid_anim:
        return grid_anim, grid_anim["idle"][:1]

    for folder in SIX_HEROES_DIRS:
        for name in (f"{hero_key}_preview.png", f"{hero_key}_preview.png.png"):
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                try:
                    raw = pygame.image.load(path).convert_alpha()
                    if is_4x4_sprite_sheet(raw):
                        rows = slice_grid_surface(raw, rows=4, cols=4, scale_to=(150, 150), keep_aspect=True, min_height=HERO_REF_HEIGHT)
                        g = build_hero_grid_dict(rows)
                        if g:
                            print(f"Auto-sliced 4x4 sheet from {name} for [{hero_key}]")
                            return g, g["idle"][:1]
                    return None, [scale_pixel_art(raw, (HERO_REF_HEIGHT, HERO_REF_HEIGHT))]
                except pygame.error:
                    pass

    for folder in CHARACTER_DIRS:
        for name in (fallback_filename, fallback_filename.replace(".png.png", ".png")):
            img = load_image_scaled(os.path.join(folder, name), (110, HERO_REF_HEIGHT))
            if img is not None:
                return None, [img]

    if ALL_CHAR_IMAGES:
        img = load_image_scaled(ALL_CHAR_IMAGES[row_index % len(ALL_CHAR_IMAGES)], (130, HERO_REF_HEIGHT))
        if img is not None:
            return None, [img]

    return None, []


def load_hero_preview(hero_key, frames, size=(84, 84)):
    for folder in SIX_HEROES_DIRS:
        for name in (f"{hero_key}_preview.png", f"{hero_key}_preview.png.png"):
            preview = load_image_scaled(os.path.join(folder, name), size, single_frame_only=True)
            if preview is not None:
                return preview
    return scale_pixel_art(frames[0], size, keep_aspect=True) if frames else None


ROSTER_CONFIG = [
    ("hero_1", "SHADOW KNIGHT", "Whirlwind & Skybreaker", (205, 75, 75), "warrior.png.png"),
    ("hero_2", "ARCANE MAGE", "Tri-Bolt & Nova Barrage", (85, 135, 235), "wizard.png.png"),
    ("hero_3", "NIGHT ASSASSIN", "Phantom Dash & Storm", (70, 190, 115), "rogue.png.png"),
    ("hero_4", "IRON BERSERKER", "Earthshatter & Titan", (220, 150, 70), "warrior.png.png"),
    ("hero_5", "DAWN PALADIN", "Aegis Charge & Dawn", (165, 95, 225), "rogue.png.png"),
    ("hero_6", "ECLIPSE REAPER", "Spirit Slash & Eclipse", (85, 200, 215), "wizard.png.png"),
]

characters = []
for row_idx, (key, display, desc, color, fallback_file) in enumerate(ROSTER_CONFIG):
    grid_anim, frames = load_hero_assets(row_idx, key, fallback_file)
    preview = load_hero_preview(key, frames, (76, 76))
    large_preview = load_hero_preview(key, frames, (156, 156))
    characters.append({
        "name": key,
        "display": display,
        "description": desc,
        "grid_anim": grid_anim,
        "frames": frames,
        "preview": preview,
        "large_preview": large_preview,
        "color": color,
    })


def build_player_anims(entry):
    grid = entry.get("grid_anim")
    frames = entry.get("frames") or []

    if grid:
        return {
            "has_sheet": True,
            "idle": grid["idle"][0],
            "idle_anim": SpriteAnimation(grid["idle"], fps=5.5, loop=True),
            "walk": SpriteAnimation(grid["walk"], fps=10.5, loop=True),
            "light": SpriteAnimation(grid["light"], fps=11.0, loop=False),
            "heavy": SpriteAnimation(grid["heavy"], fps=11.0, loop=False),
            "special": SpriteAnimation(grid["special"], fps=11.0, loop=False),
            "ult": SpriteAnimation(grid.get("ult", grid["special"]), fps=9.5, loop=False),
            "dodge": SpriteAnimation(grid.get("dodge", grid["walk"][:2]), fps=10.0, loop=False),
            "guard": SpriteAnimation(grid.get("guard", grid["idle"][:2]), fps=8.0, loop=False),
            "heal": SpriteAnimation(grid["heal"], fps=8.0, loop=False),
        }

    if not frames:
        empty = SpriteAnimation([], 12.0, False)
        return {
            "has_sheet": False,
            "idle": None,
            "idle_anim": empty,
            "walk": empty,
            "light": empty,
            "heavy": empty,
            "heal": empty,
            "special": empty,
        }

    return {
        "has_sheet": False,
        "idle": frames[0],
        "idle_anim": SpriteAnimation(frames[:1], fps=4.0, loop=True),
        "walk": SpriteAnimation(frames[:1], fps=10.0, loop=True),
        "light": SpriteAnimation(frames, fps=12.0, loop=False),
        "heavy": SpriteAnimation(frames, fps=14.0, loop=False),
        "heal": SpriteAnimation(frames[:1], fps=8.0, loop=False),
        "special": SpriteAnimation(frames, fps=12.0, loop=False),
    }


def get_character_entry(class_name):
    return next((c for c in characters if c["name"] == class_name), characters[0])


@__import__("functools").lru_cache(maxsize=512)
def render_text(font, text, color):
    return font.render(text, True, color)


def draw_text(text, font, color, x, y, center=True, shadow=True):
    surface = render_text(font, str(text), tuple(color))
    rect = surface.get_rect()
    if center:
        rect.center = (int(x), int(y))
    else:
        rect.topleft = (int(x), int(y))
    if shadow:
        s_surf = render_text(font, str(text), (6, 6, 14))
        screen.blit(s_surf, rect.move(2, 2))
    screen.blit(surface, rect)


def draw_panel(rect, fill=PANEL, border=GOLD, alpha=218, radius=12):
    surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(surf, (*fill, alpha), (0, 0, rect.width, rect.height), border_radius=radius)
    pygame.draw.rect(surf, border, (0, 0, rect.width, rect.height), 2, border_radius=radius)
    screen.blit(surf, rect.topleft)


def draw_button(text, rect, color, border=WHITE, font=medium_font, enabled=True):
    fill = color if enabled else (42, 44, 58)
    b_col = border if enabled else (95, 95, 115)
    t_col = WHITE if enabled else MUTED
    pygame.draw.rect(screen, fill, rect, border_radius=9)
    pygame.draw.rect(screen, b_col, rect, 2, border_radius=9)
    draw_text(text, font, t_col, rect.centerx, rect.centery)
    return rect


def draw_bar(x, y, width, height, current, maximum, color):
    pygame.draw.rect(screen, (32, 22, 36), (x, y, width, height), border_radius=5)
    ratio = max(0.0, min(1.0, current / maximum)) if maximum else 0.0
    if ratio > 0:
        pygame.draw.rect(screen, color, (x, y, int(width * ratio), height), border_radius=5)
    pygame.draw.rect(screen, WHITE, (x, y, width, height), 1, border_radius=5)


def draw_top_nav(active_tab, profile):
    surf = pygame.Surface((WIDTH, 60), pygame.SRCALPHA)
    surf.fill((10, 11, 24, 228))
    screen.blit(surf, (0, 0))
    pygame.draw.line(screen, GOLD, (0, 60), (WIDTH, 60), 2)

    tabs = [
        ("levels", "LEVELS 1-100", pygame.Rect(18, 11, 175, 38)),
        ("armory", "WEAPONS & ARMOUR", pygame.Rect(204, 11, 215, 38)),
        ("profile", "HERO PROFILE", pygame.Rect(430, 11, 175, 38)),
    ]
    nav_rects = {}
    for key, label, rect in tabs:
        is_active = (active_tab == key)
        col = PURPLE if is_active else (26, 28, 48)
        bdr = GOLD if is_active else (95, 95, 125)
        draw_button(label, rect, col, border=bdr, font=small_font)
        nav_rects[key] = rect

    stats = profile.get_hero_stats()
    draw_icon("gold", 648, 30, size=28)
    draw_text(f"{profile.gold}", small_font, GOLD, 668, 22, center=False)
    draw_icon("potion", 748, 30, size=26)
    draw_text(f"{profile.potions}", small_font, GREEN, 766, 22, center=False)
    draw_text(f"{stats['display']} LV.{stats['level']}", tiny_font, CYAN, 895, 30)
    return nav_rects


def draw_touch_controls(player):
    """Translucent mobile D-pad and tactical combat buttons."""
    arrows = {"up": "^", "down": "v", "left": "<", "right": ">"}
    for key, rect in DPAD_RECTS.items():
        draw_panel(rect, fill=(22, 24, 44), border=(150, 155, 190), alpha=145, radius=10)
        draw_text(arrows[key], medium_font, WHITE, rect.centerx, rect.centery)

    for action, (rect, label, fill, border) in ACTION_BTNS.items():
        cd = 0.0
        if action == "special":
            cd = player.special_timer
        elif action == "ultimate":
            cd = player.ult_timer
        elif action == "dodge":
            cd = player.dodge_cooldown
        elif action == "guard":
            cd = player.guard_cooldown

        alpha = 180 if cd <= 0 else 95
        draw_panel(rect, fill=fill if cd <= 0 else (35, 35, 50), border=border, alpha=alpha, radius=14)
        if action == "special":
            draw_icon("special", rect.centerx, rect.centery - 9, size=22)
            txt = "SPC" if cd <= 0 else f"{cd:.1f}s"
            draw_text(txt, tiny_font, WHITE, rect.centerx, rect.bottom - 14)
        elif action == "ultimate":
            draw_icon("ultimate", rect.centerx, rect.centery - 9, size=22)
            txt = "ULT" if cd <= 0 else f"{cd:.1f}s"
            draw_text(txt, tiny_font, WHITE, rect.centerx, rect.bottom - 14)
        elif action == "dodge":
            draw_text("DODGE", tiny_font, CYAN if cd <= 0 else MUTED, rect.centerx, rect.centery - 7)
            draw_text("[SHIFT]" if cd <= 0 else f"{cd:.1f}s", tiny_font, WHITE, rect.centerx, rect.bottom - 14)
        elif action == "guard":
            draw_text("PARRY", tiny_font, GOLD if cd <= 0 else MUTED, rect.centerx, rect.centery - 7)
            draw_text("[Q]" if cd <= 0 else f"{cd:.1f}s", tiny_font, WHITE, rect.centerx, rect.bottom - 14)
        elif action == "potion":
            draw_icon("potion", rect.centerx, rect.centery - 9, size=22)
            draw_text(f"x{player.potions}", tiny_font, WHITE, rect.centerx, rect.bottom - 14)
        else:
            draw_text(label, small_font, WHITE, rect.centerx, rect.centery)

    draw_button("EXIT", COMBAT_EXIT_BTN, (45, 30, 58), border=GOLD, font=tiny_font)


def draw_portal(world, ticks, ox=0, oy=0):
    cx = int(world.portal_x + ox)
    cy = int(world.portal_y + oy)
    t = ticks * 0.001

    aura = pygame.Surface((190, 210), pygame.SRCALPHA)
    pygame.draw.ellipse(aura, (85, 25, 165, 55), (12, 145, 166, 46))
    pygame.draw.ellipse(aura, (165, 85, 255, 130), (26, 152, 138, 32), 2)
    pygame.draw.ellipse(aura, (34, 10, 68, 170), (50, 26, 90, 148))
    screen.blit(aura, (cx - 95, cy - 92))

    for idx, radius in enumerate((38, 52)):
        start_ang = t * (1.8 if idx == 0 else -1.2) + idx
        rect = pygame.Rect(cx - radius, cy - int(radius * 1.35), radius * 2, int(radius * 2.7))
        color = (195, 115, 255) if idx == 0 else (115, 225, 255)
        pygame.draw.arc(screen, color, rect, start_ang, start_ang + 2.2, 4)
        pygame.draw.arc(screen, color, rect, start_ang + math.pi, start_ang + math.pi + 1.6, 3)

    if world.portal_flare_timer > 0:
        alpha = int(170 * (world.portal_flare_timer / 0.55))
        flare = pygame.Surface((92, 220), pygame.SRCALPHA)
        pygame.draw.rect(flare, (195, 125, 255, alpha // 3), (24, 0, 44, 220), border_radius=20)
        pygame.draw.rect(flare, (245, 220, 255, alpha), (38, 0, 16, 220), border_radius=8)
        screen.blit(flare, (cx - 46, cy - 115))

    draw_text("SHADOW RIFT", small_font, (225, 190, 255), cx, cy + 84)


def draw_enemy(enemy, enemy_anims, player, dt, ticks=0, ox=0, oy=0):
    sprite_bank = extra_monster_sprites.get(enemy.kind)
    if not sprite_bank:
        sprite_bank = boss_fallback_sprites if enemy.tier == "boss" else goblin_sprites

    cx = int(enemy.x + enemy.width / 2 + ox)
    fy = int(enemy.y + enemy.height + oy)

    if enemy.teleport_windup > 0 and enemy.teleport_target is not None:
        tx = int(enemy.teleport_target[0] + enemy.width / 2 + ox)
        ty = int(enemy.teleport_target[1] + enemy.height + oy)
        rift = pygame.Surface((150, 46), pygame.SRCALPHA)
        pygame.draw.ellipse(rift, (195, 85, 255, 95), (0, 0, 150, 46))
        pygame.draw.ellipse(rift, (240, 180, 255, 220), (8, 5, 134, 36), 3)
        screen.blit(rift, (tx - 75, ty - 23))
        draw_text("BLINK", tiny_font, (235, 175, 255), tx, ty - 34)

    if enemy.shielded:
        aura = pygame.Surface((130, 34), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (95, 195, 255, 105), (0, 0, 130, 34), 4)
        screen.blit(aura, (cx - 65, fy - 18))
    if enemy.enraged:
        aura = pygame.Surface((144, 42), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (255, 65, 55, 125), (0, 0, 144, 42))
        screen.blit(aura, (cx - 72, fy - 20))
    if enemy.telegraph_timer > 0:
        # Bright warning ring so skilled players can time Dodge [SHIFT] or Parry [Q]
        tele = pygame.Surface((156, 48), pygame.SRCALPHA)
        pygame.draw.ellipse(tele, (255, 65, 45, 135), (0, 0, 156, 48))
        pygame.draw.ellipse(tele, (255, 225, 120, 235), (4, 4, 148, 40), 3)
        screen.blit(tele, (cx - 78, fy - 22))

    eid = id(enemy)
    state = enemy.state if (sprite_bank and enemy.state in sprite_bank) else "walk"
    frames = sprite_bank.get(state) if sprite_bank else None

    if frames:
        fps = 8.0 if len(frames) <= 2 else (13.0 if state == "attack" else 10.0)
        if eid not in enemy_anims:
            enemy_anims[eid] = SpriteAnimation(frames, fps=fps, loop=True)
        else:
            enemy_anims[eid].set_frames(frames, fps=fps, loop=True)

        enemy_anims[eid].update(dt)
        frame = enemy_anims[eid].get_frame(enemy.facing)

        if frame is not None:
            if enemy.stun_timer > 0:
                flashed = frame.copy()
                flashed.fill((140, 120, 30, 0), special_flags=pygame.BLEND_RGB_ADD)
                frame = flashed
            elif enemy.teleport_windup > 0:
                flashed = frame.copy()
                flashed.fill((175, 75, 240, 0), special_flags=pygame.BLEND_RGB_ADD)
                flashed.set_alpha(165)
                frame = flashed
            elif enemy.defending:
                flashed = frame.copy()
                flashed.fill((40, 120, 165, 0), special_flags=pygame.BLEND_RGB_ADD)
                frame = flashed
            elif enemy.telegraph_timer > 0:
                flashed = frame.copy()
                flashed.fill((255, 110, 55, 0), special_flags=pygame.BLEND_RGB_ADD)
                frame = flashed
            elif enemy.hit_flash > 0:
                flashed = frame.copy()
                flashed.fill((255, 180, 180, 0), special_flags=pygame.BLEND_RGB_ADD)
                frame = flashed

            rect = frame.get_rect(midbottom=(cx, fy))
            screen.blit(frame, rect)

            # Boss Ward aura ring if hero doesn't have MAXED weapon & armour yet
            boss_warded = (enemy.tier == "boss" and player is not None and not player.is_fully_maxed)
            if boss_warded:
                w_r = max(enemy.width, enemy.height) // 2 + 8
                ward = pygame.Surface((w_r * 2, w_r * 2), pygame.SRCALPHA)
                pygame.draw.circle(ward, (165, 65, 235, 36), (w_r, w_r), w_r)
                pygame.draw.circle(ward, (205, 95, 255, 145), (w_r, w_r), w_r, 3)
                screen.blit(ward, (rect.centerx - w_r, rect.centery - w_r))

            if enemy.defending:
                dome_r = max(enemy.width, enemy.height) // 2 + 14
                dome = pygame.Surface((dome_r * 2, dome_r * 2), pygame.SRCALPHA)
                pygame.draw.circle(dome, (90, 210, 255, 52), (dome_r, dome_r), dome_r)
                pygame.draw.circle(dome, (145, 235, 255, 210), (dome_r, dome_r), dome_r, 4)
                pygame.draw.circle(dome, (245, 220, 120, 165), (dome_r, dome_r), dome_r - 7, 2)
                screen.blit(dome, (rect.centerx - dome_r, rect.centery - dome_r))

            if enemy.stun_timer > 0:
                t = ticks * 0.008
                for i in range(3):
                    sx = int(rect.centerx + math.cos(t + i * 2.1) * 26)
                    sy = int(rect.top - 4 + math.sin(t + i * 2.1) * 7)
                    pygame.draw.circle(screen, (255, 235, 95), (sx, sy), 4)

            bar_w = 148 if enemy.tier == "boss" else 76
            bar_color = (95, 215, 255) if enemy.defending else ((205, 65, 225) if enemy.tier == "boss" else RED)
            draw_bar(rect.centerx - bar_w // 2, rect.top - 16, bar_w, 8, enemy.health, enemy.max_health, bar_color)
            draw_text(enemy.label, tiny_font, GOLD if enemy.tier == "boss" else WHITE, rect.centerx, rect.top - 27)
            if enemy.stun_timer > 0:
                draw_text("[STUNNED!]", tiny_font, (255, 235, 95), rect.centerx, rect.top - 42)
            elif enemy.defending:
                draw_text("[DEFENDING]", tiny_font, (130, 235, 255), rect.centerx, rect.top - 42)
            elif boss_warded:
                draw_text("[WARDED: MAX GEAR 10/10]", tiny_font, (225, 130, 255), rect.centerx, rect.top - 42)
            else:
                tag = enemy.ability_tag()
                if tag:
                    draw_text(f"[{tag}]", tiny_font, CYAN, rect.centerx, rect.top - 42)


def _draw_animated_weapon_swing(acx, acy, direction, atk_prog, weapon_kind, heavy, slash_color):
    """Draws an unmistakable swinging weapon + glowing blade arc synced to atk_prog (0..1)."""
    # Smooth windup -> fast slash -> follow-through angle curve
    if atk_prog < 0.22:
        t = atk_prog / 0.22
        ang_deg = -115.0 - 25.0 * t
    elif atk_prog < 0.72:
        t = (atk_prog - 0.22) / 0.50
        ease = 1.0 - (1.0 - t) ** 2
        ang_deg = -140.0 + 235.0 * ease
    else:
        t = (atk_prog - 0.72) / 0.28
        ang_deg = 95.0 + 18.0 * t

    rad = math.radians(ang_deg)
    hand_x = acx + direction * 18
    hand_y = acy - 6
    blade_len = 84 if heavy else 68
    if weapon_kind in ("spear", "scythe", "staff", "moonstaff"):
        blade_len += 16

    tip_x = hand_x + direction * math.cos(rad) * blade_len
    tip_y = hand_y + math.sin(rad) * blade_len
    mid_x = hand_x + direction * math.cos(rad) * (blade_len * 0.45)
    mid_y = hand_y + math.sin(rad) * (blade_len * 0.45)

    # Sweeping translucent blade motion trail during the strike window
    if 0.18 < atk_prog < 0.88:
        trail_steps = 7
        pts_outer = []
        pts_inner = []
        for s in range(trail_steps):
            a = math.radians(ang_deg - s * 16.0)
            pts_outer.append((hand_x + direction * math.cos(a) * (blade_len + 12), hand_y + math.sin(a) * (blade_len + 12)))
            pts_inner.append((hand_x + direction * math.cos(a) * (blade_len * 0.35), hand_y + math.sin(a) * (blade_len * 0.35)))
        poly = pts_outer + list(reversed(pts_inner))
        if len(poly) >= 3:
            trail_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            alpha = int(155 * math.sin(min(1.0, (atk_prog - 0.18) / 0.70) * math.pi))
            pygame.draw.polygon(trail_surf, (*slash_color, max(25, alpha)), poly)
            screen.blit(trail_surf, (0, 0))

    # Draw crisp weapon silhouette (handle + blade / head / orb)
    pygame.draw.line(screen, (90, 72, 60), (int(hand_x), int(hand_y)), (int(mid_x), int(mid_y)), 6)
    if weapon_kind in ("staff", "moonstaff"):
        pygame.draw.line(screen, (150, 120, 195), (int(hand_x), int(hand_y)), (int(tip_x), int(tip_y)), 5)
        pygame.draw.circle(screen, slash_color, (int(tip_x), int(tip_y)), 12 if heavy else 9)
        pygame.draw.circle(screen, WHITE, (int(tip_x), int(tip_y)), 5)
    elif weapon_kind in ("axe", "hammer"):
        pygame.draw.line(screen, (185, 195, 215), (int(mid_x), int(mid_y)), (int(tip_x), int(tip_y)), 10 if heavy else 8)
        pygame.draw.circle(screen, slash_color, (int(tip_x), int(tip_y)), 14 if heavy else 11)
        pygame.draw.circle(screen, (235, 240, 255), (int(tip_x), int(tip_y)), 6)
    elif weapon_kind == "scythe":
        pygame.draw.line(screen, (165, 175, 200), (int(hand_x), int(hand_y)), (int(tip_x), int(tip_y)), 5)
        hook_rad = rad + 1.15
        hx = tip_x + direction * math.cos(hook_rad) * 34
        hy = tip_y + math.sin(hook_rad) * 34
        pygame.draw.line(screen, slash_color, (int(tip_x), int(tip_y)), (int(hx), int(hy)), 8)
        pygame.draw.line(screen, WHITE, (int(tip_x), int(tip_y)), (int(hx), int(hy)), 3)
    else:
        # Greatsword, rapier, spear, daggers
        pygame.draw.line(screen, slash_color, (int(mid_x), int(mid_y)), (int(tip_x), int(tip_y)), 10 if heavy else 7)
        pygame.draw.line(screen, WHITE, (int(mid_x), int(mid_y)), (int(tip_x), int(tip_y)), 3)


def draw_player_and_effects(player, player_anims, active_anim, world, ticks=0, ox=0, oy=0):
    cx = int(player.x + player.width / 2 + ox)
    cy = int(player.y + player.height / 2 + oy)
    fy = int(player.y + player.height + oy)

    # Dodge & Dash afterimages
    if player_anims and player_anims["idle"] is not None:
        for gx, gy, gface, gtimer in player.afterimages:
            ghost = player_anims["idle"]
            if gface < 0:
                ghost = pygame.transform.flip(ghost, True, False)
            ghost = ghost.copy()
            if player.dodge_timer > 0:
                ghost.fill((65, 195, 235, 0), special_flags=pygame.BLEND_RGB_ADD)
            ghost.set_alpha(int(145 * (gtimer / 0.26)))
            rect = ghost.get_rect(midbottom=(int(gx + player.width / 2 + ox), int(gy + player.height + oy)))
            screen.blit(ghost, rect)

    # Ground shadow
    shadow_rect = pygame.Rect(
        int(player.x + player.width * 0.2 + ox),
        int(player.y + player.height - 14 + oy),
        int(player.width * 0.6),
        16,
    )
    pygame.draw.ellipse(screen, (10, 10, 20), shadow_rect)

    # Counter-Strike Ready aura (after Perfect Dodge or Perfect Parry)
    if player.counter_buff_timer > 0:
        pulse = 44 + int(math.sin(ticks * 0.018) * 6)
        aura = pygame.Surface((pulse * 2 + 12, 34), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (255, 225, 95, 145), (4, 4, pulse * 2 + 4, 26), 3)
        screen.blit(aura, (cx - pulse - 6, fy - 20))

    # Back-layer healing pillar glow
    if player.heal_effect_timer > 0 and player.attack_animation <= 0:
        h_dur = max(0.01, player.heal_effect_duration)
        h_prog = 1.0 - (player.heal_effect_timer / h_dur)
        h_alpha = int(145 * math.sin(min(1.0, h_prog) * math.pi))
        pillar = pygame.Surface((130, 190), pygame.SRCALPHA)
        pygame.draw.ellipse(pillar, (70, 240, 130, h_alpha // 2), (10, 140, 110, 38))
        pygame.draw.rect(pillar, (90, 255, 155, max(0, h_alpha // 3)), (32, 14, 66, 150), border_radius=28)
        pygame.draw.rect(pillar, (190, 255, 215, max(0, h_alpha // 2)), (50, 24, 30, 136), border_radius=14)
        screen.blit(pillar, (cx - 65, fy - 170))

    # Compute crisp integer attack windup -> strike lunge (NO rotozoom rotation so sprites NEVER blur!)
    lunge_x = 0
    lunge_y = 0
    atk_prog = 0.0
    has_sheet = bool(player_anims and player_anims.get("has_sheet"))
    if player.attack_animation > 0:
        atk_prog = 1.0 - player.attack_animation / max(0.01, player.attack_duration)
        if atk_prog < 0.20:
            wind = atk_prog / 0.20
            lunge_x = -int(player.facing * (5 if has_sheet else 10) * wind)
        else:
            strike_t = (atk_prog - 0.20) / 0.80
            swing_curve = math.sin(strike_t * math.pi)
            lunge_scale = 16 if has_sheet else 28
            if player.last_attack_kind in ("special", "ult"):
                lunge_scale = 22 if has_sheet else 34
            lunge_x = int(player.facing * lunge_scale * swing_curve)
            lunge_y = -int((6 if has_sheet else 10) * swing_curve)

    has_walk_frames = bool(player_anims and player_anims.get("walk") and len(player_anims["walk"].frames) > 1)
    bob_y = int(math.sin(player.walk_timer * 15) * (3 if has_walk_frames else 6)) if player.is_moving else 0

    # Choose active animation frame
    frame = None
    if player_anims:
        if active_anim and active_anim.playing:
            frame = active_anim.get_frame(player.facing)
        elif player.dodge_timer > 0 and player_anims.get("dodge") and len(player_anims["dodge"].frames) > 1:
            frame = player_anims["dodge"].get_frame(player.facing)
        elif player.guard_timer > 0 and player_anims.get("guard") and len(player_anims["guard"].frames) > 1:
            frame = player_anims["guard"].get_frame(player.facing)
        elif player.heal_effect_timer > 0 and player_anims.get("heal") and len(player_anims["heal"].frames) > 1:
            frame = player_anims["heal"].get_frame(player.facing)
        elif player.is_moving and player_anims.get("walk") and len(player_anims["walk"].frames) > 1:
            frame = player_anims["walk"].get_frame(player.facing)
        elif player_anims.get("idle_anim") and len(player_anims["idle_anim"].frames) > 1:
            frame = player_anims["idle_anim"].get_frame(player.facing)
        elif player_anims["idle"] is not None:
            frame = player_anims["idle"] if player.facing > 0 else pygame.transform.flip(player_anims["idle"], True, False)

    if frame is not None:

        if player.hurt_flash > 0:
            tinted = frame.copy()
            tinted.fill((220, 50, 50, 0), special_flags=pygame.BLEND_RGB_ADD)
            frame = tinted
        elif player.dodge_timer > 0:
            tinted = frame.copy()
            tinted.fill((45, 145, 195, 0), special_flags=pygame.BLEND_RGB_ADD)
            tinted.set_alpha(205)
            frame = tinted
        elif player.heal_effect_timer > 0:
            tinted = frame.copy()
            tinted.fill((35, 130, 65, 0), special_flags=pygame.BLEND_RGB_ADD)
            frame = tinted
        elif player.attack_animation > 0 and 0.16 < atk_prog < 0.78:
            tinted = frame.copy()
            if player.last_attack_kind == "ult":
                tinted.fill((110, 70, 150, 0), special_flags=pygame.BLEND_RGB_ADD)
            elif player.last_attack_kind == "special":
                tinted.fill((55, 105, 145, 0), special_flags=pygame.BLEND_RGB_ADD)
            elif player.last_heavy:
                tinted.fill((120, 55, 35, 0), special_flags=pygame.BLEND_RGB_ADD)
            else:
                tinted.fill((75, 65, 35, 0), special_flags=pygame.BLEND_RGB_ADD)
            frame = tinted

        frame_rect = frame.get_rect(midbottom=(cx + lunge_x, fy + bob_y + lunge_y))
        screen.blit(frame, frame_rect)

    # Guard / Perfect Parry front energy buckler
    if player.guard_timer > 0:
        sx = cx + player.facing * 42
        sy = cy - 4
        shield_col = (255, 230, 95) if player.parry_window > 0 else (105, 220, 255)
        shield = pygame.Surface((46, 96), pygame.SRCALPHA)
        pygame.draw.ellipse(shield, (*shield_col, 75), (4, 4, 38, 88))
        pygame.draw.ellipse(shield, (*shield_col, 235), (4, 4, 38, 88), 4)
        screen.blit(shield, (sx - 23, sy - 48))

    # Rich attack slash, animated weapon swing (for static fallbacks), & skill shockwaves
    if player.attack_animation > 0:
        direction = player.facing
        swing_sin = math.sin(atk_prog * math.pi)
        reach = 70 + int(48 * swing_sin)
        acx = cx + lunge_x
        acy = cy + lunge_y

        slash_color = (255, 232, 145) if not player.last_heavy else (255, 110, 115)
        if player.character_class == "hero_7":
            slash_color = (250, 75, 130)
        elif player.character_class == "hero_8":
            slash_color = (195, 115, 255)
        elif player.character_class == "hero_9":
            slash_color = (115, 230, 255)

        if not has_sheet:
            _draw_animated_weapon_swing(acx, acy, direction, atk_prog, player.weapon_kind, player.last_heavy, slash_color)

        if player.last_attack_kind == "ult":
            ring_r = int(48 + atk_prog * 215)
            ring_alpha = max(0, int(225 * (1.0 - atk_prog)))
            wave = pygame.Surface((ring_r * 2 + 12, ring_r * 2 + 12), pygame.SRCALPHA)
            pygame.draw.circle(wave, (255, 120, 195, ring_alpha // 3), (ring_r + 6, ring_r + 6), ring_r)
            pygame.draw.circle(wave, (255, 220, 125, ring_alpha), (ring_r + 6, ring_r + 6), ring_r, 6)
            pygame.draw.circle(wave, (255, 255, 255, ring_alpha), (ring_r + 6, ring_r + 6), max(4, ring_r - 10), 2)
            screen.blit(wave, (acx - ring_r - 6, acy - ring_r - 6))
        elif player.last_attack_kind == "special":
            ring_r = int(38 + atk_prog * 150)
            ring_alpha = max(0, int(215 * (1.0 - atk_prog)))
            wave = pygame.Surface((ring_r * 2 + 10, ring_r * 2 + 10), pygame.SRCALPHA)
            pygame.draw.circle(wave, (125, 220, 255, ring_alpha), (ring_r + 5, ring_r + 5), ring_r, 5)
            screen.blit(wave, (acx + direction * 25 - ring_r - 5, acy - ring_r - 5))

        if not has_sheet:
            if player.attack_style == "dash":
                start = (acx + direction * 14, acy - 30)
                end = (acx + direction * (reach + 20), acy + 20)
                pygame.draw.line(screen, slash_color, start, end, 10 if player.last_heavy else 7)
                pygame.draw.line(screen, WHITE, (start[0], start[1] - 3), (end[0], end[1] - 3), 3)
            else:
                arc_rect = pygame.Rect(acx - reach, acy - 62, reach * 2, 124)
                start_a = -1.35 if direction > 0 else 1.85
                end_a = 1.35 if direction > 0 else 4.55
                pygame.draw.arc(screen, slash_color, arc_rect, start_a, end_a, 10 if player.last_heavy else 6)
                pygame.draw.arc(screen, WHITE, arc_rect.inflate(-14, -14), start_a + 0.15, end_a - 0.15, 3)

    # Projectiles
    for proj in world.projectiles:
        for tx, ty, tlife in proj.trail:
            pygame.draw.circle(screen, proj.color, (int(tx + ox), int(ty + oy)), max(3, int(10 * (tlife / 0.16))))
        px, py = int(proj.x + ox), int(proj.y + oy)
        radius = 13 if proj.from_enemy else 16
        pygame.draw.circle(screen, proj.color, (px, py), radius)
        pygame.draw.circle(screen, (255, 235, 240), (px, py), 6)

    # Hit / Explosion VFX bursts
    for burst in world.vfx_bursts:
        frames = vfx_sprites.get(burst.kind) or []
        bx, by = int(burst.x + ox), int(burst.y + oy)
        if frames:
            idx = min(len(frames) - 1, int((burst.anim_timer / burst.duration) * len(frames)))
            surf = frames[idx]
            screen.blit(surf, surf.get_rect(center=(bx, by)))
        else:
            radius = int(18 + (burst.anim_timer / burst.duration) * (58 if burst.kind == "big" else 34))
            color = (255, 195, 80) if burst.kind == "big" else (210, 75, 120)
            pygame.draw.circle(screen, color, (bx, by), radius, 3)

    # Front-layer healing aura rings + rising emerald sparkles
    if player.heal_effect_timer > 0 and player.attack_animation <= 0:
        h_dur = max(0.01, player.heal_effect_duration)
        h_prog = 1.0 - (player.heal_effect_timer / h_dur)
        ring1_r = int(34 + h_prog * 78)
        ring2_r = int(20 + h_prog * 52)
        pygame.draw.circle(screen, (95, 245, 145), (cx, cy), ring1_r, 4)
        pygame.draw.circle(screen, (220, 255, 175), (cx, cy), ring2_r, 2)
        for i in range(8):
            ang = i * (math.tau / 8.0) + h_prog * 2.4
            sx = int(cx + math.cos(ang) * (28 + (i % 3) * 14))
            sy = int(fy - 18 - h_prog * 115 - (i % 4) * 18)
            pygame.draw.line(screen, (150, 255, 185), (sx - 5, sy), (sx + 5, sy), 2)
            pygame.draw.line(screen, (150, 255, 185), (sx, sy - 5), (sx, sy + 5), 2)

    for ft in world.floating_texts:
        draw_text(ft.text, medium_font, ft.color, ft.x + ox, ft.y + oy)


def draw_hud(player, world, status_msg):
    draw_panel(pygame.Rect(16, 14, 336, 134), fill=(12, 12, 26), border=GOLD, alpha=215, radius=10)
    draw_text(f"{player.name}  |  {player.display_title} (LV.{player.level})", small_font, WHITE, 28, 22, center=False)

    draw_icon("heart", 38, 56, size=22)
    draw_bar(56, 48, 280, 16, player.health, player.max_health, RED)
    draw_text(f"{player.health}/{player.max_health}", tiny_font, WHITE, 196, 56)

    draw_icon("shield", 38, 86, size=22)
    gear_col = GREEN if player.is_fully_maxed else GOLD
    draw_text(f"W:{player.weapon_lv}/{MAX_WEAPON_LV}  A:{player.armour_lv}/{MAX_ARMOUR_LV}  STR:{player.strength}", tiny_font, gear_col, 56, 79, center=False)

    draw_icon("potion", 38, 116, size=22)
    draw_text(f"x{player.potions} [H]", tiny_font, GREEN, 56, 109, center=False)
    draw_icon("gold", 168, 116, size=22)
    draw_text(f"+{player.gold_earned}", tiny_font, GOLD, 186, 109, center=False)

    # Skills & Tactical Playstyle HUD
    draw_panel(pygame.Rect(364, 14, 314, 96), fill=(12, 12, 26), border=PURPLE, alpha=210, radius=10)
    draw_icon("special", 390, 34, size=24)
    spec_label = f"[L] {player.special_name}: {'READY' if player.special_timer <= 0 else f'{player.special_timer:.1f}s'}"
    draw_text(spec_label, tiny_font, CYAN, 410, 27, center=False)

    draw_icon("ultimate", 390, 60, size=24)
    ult_label = f"[U] {player.ult_name}: {'READY' if player.ult_timer <= 0 else f'{player.ult_timer:.1f}s'}"
    draw_text(ult_label, tiny_font, (255, 195, 105), 410, 53, center=False)

    dodge_txt = "READY" if player.dodge_cooldown <= 0 else f"{player.dodge_cooldown:.1f}s"
    guard_txt = "READY" if player.guard_cooldown <= 0 else f"{player.guard_cooldown:.1f}s"
    draw_text(f"[SHIFT] Dodge: {dodge_txt}   |   [Q] Parry: {guard_txt}", tiny_font, WHITE, 378, 84, center=False)

    draw_panel(pygame.Rect(690, 14, 294, 62), fill=(12, 12, 26), border=CYAN, alpha=215, radius=10)
    draw_text(f"LEVEL {world.level_num}/100 - {world.cfg['realm']}", tiny_font, GOLD, 837, 30)
    remaining = world.remaining_to_spawn + len(world.enemies)
    draw_text(f"ENEMIES LEFT: {remaining} / {world.total_enemies}", small_font, WHITE, 837, 54)

    # Live Combo / Counter-Strike readout
    if player.combo_count >= 2 or player.counter_buff_timer > 0:
        combo_y = 122
        if player.counter_buff_timer > 0:
            draw_text("COUNTER READY (+45% CRIT!)", small_font, (255, 235, 95), 520, combo_y)
        elif player.combo_count >= 2:
            draw_text(f"COMBO x{player.combo_count}  ({player.combo_multiplier:.2f}x DMG)", small_font, CYAN, 520, combo_y)

    if world.banner_timer > 0 and world.banner_text:
        alpha = min(225, int(world.banner_timer * 180))
        box = pygame.Surface((560, 42), pygame.SRCALPHA)
        pygame.draw.rect(box, (18, 12, 34, alpha), (0, 0, 560, 42), border_radius=8)
        pygame.draw.rect(box, (238, 194, 94, alpha), (0, 0, 560, 42), 2, border_radius=8)
        screen.blit(box, (WIDTH // 2 - 280, 142))
        draw_text(world.banner_text, small_font, GOLD, WIDTH // 2, 163)

    if status_msg:
        draw_text(status_msg, medium_font, GOLD, WIDTH // 2, 52)


async def main():
    profile = ProfileData(SAVE_PATH)
    game_state = "menu"
    name_input = profile.player_name
    name_return_state = "character"

    selected_level = profile.highest_unlocked_level
    level_page = (selected_level - 1) // 20

    player = None
    player_anims = None
    active_anim = None
    world = None
    enemy_anims = {}
    victory_summary = None

    active_fingers = {}
    last_touch_ms = 0

    status_msg = ""
    status_msg_timer = 0.0

    start_button = pygame.Rect(340, 345, 320, 60)
    change_name_menu_btn = pygame.Rect(375, 420, 250, 42)
    change_name_profile_btn = pygame.Rect(366, 84, 108, 26)

    name_save_btn = pygame.Rect(300, 330, 190, 46)
    name_rand_btn = pygame.Rect(510, 330, 190, 46)
    keyboard_keys = []

    nav_rects = {}
    level_rects = []
    prev_page_btn = pygame.Rect(28, 74, 120, 36)
    next_page_btn = pygame.Rect(WIDTH - 148, 74, 120, 36)
    fight_btn = pygame.Rect(WIDTH - 245, HEIGHT - 76, 215, 52)

    weapon_up_btn = pygame.Rect(68, 430, 385, 50)
    armour_up_btn = pygame.Rect(547, 430, 385, 50)
    potion_buy_btn = pygame.Rect(320, 514, 360, 46)

    profile_hero_rects = []
    character_rects = []

    ov_btn_1 = pygame.Rect(160, 420, 210, 54)
    ov_btn_2 = pygame.Rect(395, 420, 210, 54)
    ov_btn_3 = pygame.Rect(630, 420, 210, 54)

    def show_status(text, duration=1.6):
        nonlocal status_msg, status_msg_timer
        status_msg = text
        status_msg_timer = duration

    def open_name_editor(return_to):
        nonlocal game_state, name_input, name_return_state
        name_input = profile.player_name
        name_return_state = return_to
        game_state = "name"
        if hasattr(pygame.key, "set_text_input_rect"):
            pygame.key.set_text_input_rect(pygame.Rect(300, 232, 400, 62))
        set_text_input(True)

    def confirm_name():
        nonlocal game_state, name_input
        cleaned = name_input.strip() or "ShadowHero"
        profile.set_player_name(cleaned)
        set_text_input(False)
        game_state = name_return_state
        if name_return_state in ("profile", "menu"):
            show_status(f"Name changed to {profile.player_name}!")

    def start_level(lv_num):
        nonlocal player, player_anims, active_anim, world, game_state, victory_summary, selected_level
        selected_level = max(1, min(100, lv_num))
        stats = profile.get_hero_stats()
        entry = get_character_entry(profile.active_hero)
        player = Player(profile.player_name or "Hero", profile.active_hero, hero_stats=stats, potions=profile.potions)
        player_anims = build_player_anims(entry)
        active_anim = None
        world = CombatWorld(WIDTH, HEIGHT, level_num=selected_level)
        enemy_anims.clear()
        active_fingers.clear()
        victory_summary = None
        set_text_input(False)
        game_state = "combat"

    def _play_hero_anim(anim, duration):
        nonlocal active_anim
        if active_anim is not None and active_anim is not anim:
            active_anim.stop()
        if anim and len(anim.frames) > 1:
            active_anim = anim
            active_anim.start(duration=duration)
        else:
            active_anim = None

    def trigger_attack(heavy=False):
        if not (player and player.alive and world):
            return
        if world.player_attack(player, heavy=heavy) and player_anims:
            _play_hero_anim(player_anims["heavy" if heavy else "light"], player.attack_duration)

    def trigger_special():
        if player and player.alive and world and world.player_special(player) and player_anims:
            _play_hero_anim(player_anims.get("special") or player_anims.get("heavy"), player.attack_duration)

    def trigger_ultimate():
        if player and player.alive and world and world.player_ultimate(player) and player_anims:
            _play_hero_anim(player_anims.get("ult") or player_anims.get("special"), player.attack_duration)

    def trigger_dodge():
        if not (player and player.alive):
            return
        keys = pygame.key.get_pressed()
        dx = (1 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0) - (1 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0)
        dy = (1 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0) - (1 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0)
        if player.trigger_dodge(dx, dy):
            play_sfx("attack_light")
            if player_anims:
                _play_hero_anim(player_anims.get("dodge"), player.dodge_timer)

    def trigger_guard():
        if player and player.alive and player.trigger_guard():
            play_sfx("hit")
            if player_anims:
                _play_hero_anim(player_anims.get("guard"), player.guard_timer)

    def trigger_potion():
        nonlocal active_anim
        if not (player and player.alive and world):
            return
        gained = player.use_potion()
        if gained > 0:
            profile.potions = player.potions
            profile.save()
            cx = player.x + player.width / 2
            cy = player.y + player.height / 2
            world.floating_texts.append(FloatingText(cx, cy - 36, f"+{gained} HP", (85, 245, 140), 1.1))
            world.vfx_bursts.append(VfxBurst(cx, cy, "hit", 1.15))
            play_sfx("special")
            if player_anims and player_anims.get("heal") and len(player_anims["heal"].frames) > 1:
                _play_hero_anim(player_anims["heal"], player.heal_effect_duration)
            show_status(f"Potion used! +{gained} HP")
        elif player.potions <= 0:
            show_status("No potions left! Buy more in Armory.")
        elif player.health >= player.max_health:
            show_status("HP is already full!")

    def handle_combat_button(pos):
        nonlocal game_state
        if COMBAT_EXIT_BTN.collidepoint(pos):
            profile.potions = player.potions
            profile.save()
            active_fingers.clear()
            game_state = "levels"
            return True
        for action, (rect, _, _, _) in ACTION_BTNS.items():
            if rect.collidepoint(pos):
                if action == "light":
                    trigger_attack(heavy=False)
                elif action == "heavy":
                    trigger_attack(heavy=True)
                elif action == "special":
                    trigger_special()
                elif action == "ultimate":
                    trigger_ultimate()
                elif action == "dodge":
                    trigger_dodge()
                elif action == "guard":
                    trigger_guard()
                elif action == "potion":
                    trigger_potion()
                return True
        for rect in DPAD_RECTS.values():
            if rect.collidepoint(pos):
                return True
        return False

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.04)
        ticks = pygame.time.get_ticks()

        if status_msg_timer > 0:
            status_msg_timer = max(0.0, status_msg_timer - dt)
            if status_msg_timer <= 0:
                status_msg = ""

        if game_state in ("menu", "name", "character"):
            bg_key = "menu"
        elif game_state == "levels":
            bg_key = "levels"
        elif game_state == "armory":
            bg_key = "armory"
        elif game_state == "profile":
            bg_key = "profile"
        elif world is not None:
            bg_key = f"realm_{world.cfg['realm_index']}"
        else:
            bg_key = "realm_1"

        shake_x = random.randint(-1, 1) * world.screen_shake if (world and game_state == "combat" and world.screen_shake > 0) else 0
        shake_y = random.randint(-1, 1) * world.screen_shake if (world and game_state == "combat" and world.screen_shake > 0) else 0
        forest.draw(window, shake_x, shake_y, ticks, key=bg_key)

        for event in game_events():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.FINGERDOWN:
                last_touch_ms = ticks
                tx, ty = int(event.x * VIEW_W) - SIDE, int(event.y * HEIGHT)
                if game_state == "combat":
                    handle_combat_button((tx, ty))
                    active_fingers[event.finger_id] = (tx, ty)

            elif event.type == pygame.FINGERMOTION:
                if event.finger_id in active_fingers:
                    active_fingers[event.finger_id] = (int(event.x * VIEW_W) - SIDE, int(event.y * HEIGHT))

            elif event.type == pygame.FINGERUP:
                active_fingers.pop(event.finger_id, None)

            elif game_state == "menu":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if start_button.collidepoint(event.pos):
                        if profile.has_profile():
                            selected_level = profile.highest_unlocked_level
                            level_page = (selected_level - 1) // 20
                            game_state = "levels"
                        else:
                            open_name_editor("character")
                    elif profile.has_profile() and change_name_menu_btn.collidepoint(event.pos):
                        open_name_editor("menu")
                elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if profile.has_profile():
                        selected_level = profile.highest_unlocked_level
                        level_page = (selected_level - 1) // 20
                        game_state = "levels"
                    else:
                        open_name_editor("character")

            elif game_state == "name":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN and name_input.strip():
                        confirm_name()
                    elif event.key == pygame.K_ESCAPE and profile.has_profile():
                        set_text_input(False)
                        game_state = name_return_state
                    elif event.key == pygame.K_BACKSPACE:
                        name_input = name_input[:-1]
                    elif event.key == pygame.K_SPACE and len(name_input) < 18:
                        name_input += " "
                    elif event.unicode.isprintable() and len(name_input) < 18:
                        name_input += event.unicode
                elif event.type == pygame.TEXTINPUT:
                    name_input = (name_input + event.text)[:18]
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if name_save_btn.collidepoint(event.pos):
                        confirm_name()
                    elif name_rand_btn.collidepoint(event.pos):
                        name_input = random.choice(["ShadowBlade", "RiftWalker", "NightFury", "EclipseOne", "DarkSlayer", "VoidHunter"])
                    else:
                        for label, rect in keyboard_keys:
                            if rect.collidepoint(event.pos):
                                if label == "DEL":
                                    name_input = name_input[:-1]
                                elif label == "SPACE":
                                    if len(name_input) < 18:
                                        name_input += " "
                                elif label == "DONE":
                                    if name_input.strip():
                                        confirm_name()
                                elif len(name_input) < 18:
                                    name_input += label
                                break

            elif game_state == "character":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for index, rect in enumerate(character_rects):
                        if rect.collidepoint(event.pos):
                            profile.select_hero(characters[index]["name"])
                            selected_level = profile.highest_unlocked_level
                            level_page = (selected_level - 1) // 20
                            game_state = "levels"
                            break

            elif game_state in ("levels", "armory", "profile"):
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    pos = event.pos
                    switched_tab = False
                    for tab_key, rect in nav_rects.items():
                        if rect.collidepoint(pos):
                            game_state = tab_key
                            switched_tab = True
                            break
                    if switched_tab:
                        continue

                    if game_state == "levels":
                        if prev_page_btn.collidepoint(pos) and level_page > 0:
                            level_page -= 1
                        elif next_page_btn.collidepoint(pos) and level_page < 4:
                            level_page += 1
                        elif fight_btn.collidepoint(pos) and selected_level <= profile.highest_unlocked_level:
                            start_level(selected_level)
                        else:
                            for lv_num, rect in level_rects:
                                if rect.collidepoint(pos):
                                    if lv_num <= profile.highest_unlocked_level:
                                        if selected_level == lv_num:
                                            start_level(lv_num)
                                        else:
                                            selected_level = lv_num
                                    else:
                                        show_status(f"Clear Level {lv_num - 1} to unlock Level {lv_num}!")
                                    break

                    elif game_state == "armory":
                        if weapon_up_btn.collidepoint(pos):
                            ok, msg = profile.upgrade_weapon()
                            show_status(msg)
                            if ok:
                                play_sfx("special")
                        elif armour_up_btn.collidepoint(pos):
                            ok, msg = profile.upgrade_armour()
                            show_status(msg)
                            if ok:
                                play_sfx("special")
                        elif potion_buy_btn.collidepoint(pos):
                            ok, msg = profile.buy_potion(40)
                            show_status(msg)

                    elif game_state == "profile":
                        if change_name_profile_btn.collidepoint(pos):
                            open_name_editor("profile")
                            continue
                        for hero_key, rect in profile_hero_rects:
                            if rect.collidepoint(pos):
                                profile.select_hero(hero_key)
                                show_status(f"Switched hero to {profile.get_hero_stats()['display']}!")
                                break

                elif event.type == pygame.KEYDOWN:
                    if game_state == "levels":
                        if event.key == pygame.K_LEFT and level_page > 0:
                            level_page -= 1
                        elif event.key == pygame.K_RIGHT and level_page < 4:
                            level_page += 1
                        elif event.key in (pygame.K_RETURN, pygame.K_SPACE) and selected_level <= profile.highest_unlocked_level:
                            start_level(selected_level)

            elif game_state == "combat":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        profile.potions = player.potions
                        profile.save()
                        active_fingers.clear()
                        game_state = "levels"
                    elif event.key in (pygame.K_SPACE, pygame.K_j):
                        trigger_attack(heavy=False)
                    elif event.key == pygame.K_k:
                        trigger_attack(heavy=True)
                    elif event.key == pygame.K_l:
                        trigger_special()
                    elif event.key == pygame.K_u:
                        trigger_ultimate()
                    elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_e):
                        trigger_dodge()
                    elif event.key == pygame.K_q:
                        trigger_guard()
                    elif event.key == pygame.K_h:
                        trigger_potion()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if ticks - last_touch_ms > 220:
                        if event.button == 1:
                            handle_combat_button(event.pos)
                        elif event.button == 3:
                            if not any(rect.collidepoint(event.pos) for rect, _, _, _ in ACTION_BTNS.values()):
                                trigger_guard()

            elif game_state == "victory":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if ov_btn_1.collidepoint(event.pos):
                        next_lv = min(100, selected_level + 1)
                        level_page = (next_lv - 1) // 20
                        start_level(next_lv)
                    elif ov_btn_2.collidepoint(event.pos):
                        game_state = "armory"
                    elif ov_btn_3.collidepoint(event.pos):
                        level_page = (min(100, selected_level + 1) - 1) // 20
                        selected_level = profile.highest_unlocked_level
                        game_state = "levels"
                elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    next_lv = min(100, selected_level + 1)
                    level_page = (next_lv - 1) // 20
                    start_level(next_lv)

            elif game_state == "game_over":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    start_level(selected_level)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if ov_btn_1.collidepoint(event.pos):
                        start_level(selected_level)
                    elif ov_btn_2.collidepoint(event.pos):
                        game_state = "armory"
                    elif ov_btn_3.collidepoint(event.pos):
                        game_state = "levels"

        # ---------------- RENDERING ----------------

        if game_state == "menu":
            draw_panel(pygame.Rect(210, 125, 580, 175), fill=(12, 10, 26), border=GOLD, alpha=185)
            draw_text("SHADOW REALM", title_font, GOLD, WIDTH // 2, 185)
            draw_text("100 Levels  |  9 Legend Heroes  |  Tactical Gothic Edition", medium_font, WHITE, WIDTH // 2, 250)
            label = f"CONTINUE ({profile.player_name})" if profile.has_profile() else "START GAME"
            draw_button(label, start_button, PURPLE, border=GOLD)
            if profile.has_profile():
                draw_button("CHANGE NAME", change_name_menu_btn, (32, 34, 58), border=CYAN, font=small_font)
            if status_msg:
                draw_text(status_msg, small_font, GOLD, WIDTH // 2, 495)

        elif game_state == "name":
            draw_panel(pygame.Rect(240, 135, 520, 285), fill=PANEL, border=GOLD, alpha=225)
            heading = "CHANGE YOUR NAME" if profile.has_profile() else "ENTER YOUR NAME"
            draw_text(heading, large_font, GOLD, WIDTH // 2, 185)
            pygame.draw.rect(screen, DARK, (300, 232, 400, 62), border_radius=8)
            pygame.draw.rect(screen, WHITE, (300, 232, 400, 62), 2, border_radius=8)
            draw_text(name_input + "|", medium_font, WHITE, WIDTH // 2, 263)
            draw_button("SAVE & CONTINUE", name_save_btn, (45, 130, 75), border=GOLD, font=small_font)
            draw_button("RANDOM NAME", name_rand_btn, PURPLE, border=CYAN, font=small_font)
            keyboard_keys = []
            rows = ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")
            for row_index, row in enumerate(rows):
                key_w, key_h, gap = 43, 36, 5
                total_w = len(row) * key_w + (len(row) - 1) * gap
                start_x = (WIDTH - total_w) // 2
                y = 428 + row_index * 42
                for col_index, label in enumerate(row):
                    rect = pygame.Rect(start_x + col_index * (key_w + gap), y, key_w, key_h)
                    keyboard_keys.append((label, rect))
                    draw_button(label, rect, (34, 38, 62), border=(115, 125, 165), font=small_font)
            extras = [("SPACE", pygame.Rect(365, 554, 130, 34)), ("DEL", pygame.Rect(505, 554, 75, 34)), ("DONE", pygame.Rect(590, 554, 90, 34))]
            for label, rect in extras:
                keyboard_keys.append((label, rect))
                draw_button(label, rect, (34, 38, 62), border=(115, 125, 165), font=tiny_font)
            if profile.has_profile():
                draw_text("ESC TO CANCEL", tiny_font, MUTED, WIDTH // 2, 592)

        elif game_state == "character":
            draw_text("CHOOSE YOUR STARTING HERO", large_font, GOLD, WIDTH // 2, 38)
            draw_text(f"Welcome, {profile.player_name} - switch heroes anytime in Hero Profile", small_font, WHITE, WIDTH // 2, 70)
            character_rects = []

            card_w, card_h = 286, 152
            cols, gap_x, gap_y = 3, 24, 14
            start_x = (WIDTH - (cols * card_w + (cols - 1) * gap_x)) // 2
            start_y = 94

            for index, character in enumerate(characters):
                col, row = index % cols, index // cols
                rect = pygame.Rect(start_x + col * (card_w + gap_x), start_y + row * (card_h + gap_y), card_w, card_h)
                character_rects.append(rect)
                draw_panel(rect, fill=(14, 17, 32), border=character["color"], alpha=225)

                if character["preview"] is not None:
                    screen.blit(character["preview"], character["preview"].get_rect(center=(rect.x + 54, rect.centery)))
                else:
                    pygame.draw.circle(screen, character["color"], (rect.x + 54, rect.centery), 30)

                draw_text(character["display"], small_font, GOLD, rect.x + 104, rect.y + 32, center=False)
                draw_text(character["description"], tiny_font, WHITE, rect.x + 104, rect.y + 66, center=False)
                draw_text("CLICK TO SELECT", tiny_font, character["color"], rect.x + 104, rect.y + 106, center=False)

        elif game_state == "levels":
            nav_rects = draw_top_nav("levels", profile)

            start_lv = level_page * 20 + 1
            end_lv = start_lv + 19
            realm = get_realm_name(start_lv)
            draw_button("< PREV", prev_page_btn, PURPLE, enabled=(level_page > 0), font=small_font)
            draw_button("NEXT >", next_page_btn, PURPLE, enabled=(level_page < 4), font=small_font)
            draw_text(f"PAGE {level_page + 1}/5 - {realm.upper()} (LV {start_lv}-{end_lv})", medium_font, GOLD, WIDTH // 2, 92)

            level_rects = []
            cols, rows = 5, 4
            tile_w, tile_h = 172, 80
            gap_x, gap_y = 16, 12
            grid_x = (WIDTH - (cols * tile_w + (cols - 1) * gap_x)) // 2
            grid_y = 122

            for i in range(20):
                lv = start_lv + i
                col, row = i % cols, i // cols
                rect = pygame.Rect(grid_x + col * (tile_w + gap_x), grid_y + row * (tile_h + gap_y), tile_w, tile_h)
                level_rects.append((lv, rect))

                unlocked = lv <= profile.highest_unlocked_level
                cleared = lv in profile.completed_levels
                is_boss = (lv % 5 == 0) or (lv == 100)
                is_sel = (lv == selected_level)

                if not unlocked:
                    fill, bdr = (20, 22, 34), (65, 68, 86)
                elif cleared:
                    fill, bdr = (22, 54, 42), GREEN
                elif is_boss:
                    fill, bdr = (64, 20, 40), (240, 85, 110)
                else:
                    fill, bdr = (30, 26, 58), GOLD

                if is_sel:
                    bdr = CYAN
                draw_panel(rect, fill=fill, border=bdr, alpha=215, radius=10)
                if is_sel:
                    pygame.draw.rect(screen, CYAN, rect, 3, border_radius=10)

                title_col = WHITE if unlocked else MUTED
                draw_text(f"LEVEL {lv}", medium_font, title_col, rect.centerx + 10, rect.y + 26)
                if not unlocked:
                    draw_icon("lock", rect.x + 28, rect.centery, size=26)
                    draw_text("LOCKED", tiny_font, MUTED, rect.centerx + 10, rect.y + 56)
                elif cleared:
                    draw_icon("star", rect.x + 28, rect.centery, size=28)
                    draw_text("BOSS CLEARED" if is_boss else "CLEARED", tiny_font, GREEN, rect.centerx + 10, rect.y + 56)
                elif is_boss:
                    draw_icon("skull", rect.x + 28, rect.centery, size=28)
                    draw_text("BOSS STAGE", tiny_font, (255, 130, 145), rect.centerx + 10, rect.y + 56)
                else:
                    draw_text("UNLOCKED", tiny_font, GOLD, rect.centerx, rect.y + 56)

            info_rect = pygame.Rect(28, HEIGHT - 96, WIDTH - 56, 82)
            draw_panel(info_rect, fill=(14, 15, 30), border=GOLD, alpha=228, radius=10)
            cfg = get_level_config(selected_level)
            stats = profile.get_hero_stats()
            ab_str = ", ".join(a.upper() for a in cfg["abilities"]) if cfg["abilities"] else "NONE"
            boss_txt = f"  |  BOSS: {cfg['boss_name']}" if cfg["is_boss"] else ""
            draw_text(f"STAGE {cfg['level']}: {cfg['realm']}{boss_txt}", small_font, GOLD, 48, HEIGHT - 86, center=False)
            draw_text(
                f"Enemies: {cfg['total_enemies']}   |   Abilities: {ab_str}   |   Reward: +{cfg['gold_reward']}G & +1 Hero LV",
                tiny_font, WHITE, 48, HEIGHT - 58, center=False,
            )
            if cfg["is_boss"]:
                if stats["fully_maxed"]:
                    draw_text("BOSS WARD BROKEN: Weapon & Armour MAXED (10/10) - Full Damage!", tiny_font, GREEN, 48, HEIGHT - 34, center=False)
                else:
                    draw_text(
                        f"BOSS WARD ACTIVE: Max Weapon ({stats['weapon_lv']}/{MAX_WEAPON_LV}) & Armour ({stats['armour_lv']}/{MAX_ARMOUR_LV}) in Armory for full damage!",
                        tiny_font, (255, 130, 165), 48, HEIGHT - 34, center=False,
                    )
            can_play = selected_level <= profile.highest_unlocked_level
            draw_button(f"FIGHT LV {selected_level}", fight_btn, (145, 42, 68), border=GOLD, enabled=can_play)

            if status_msg:
                draw_text(status_msg, small_font, GOLD, WIDTH // 2, HEIGHT - 110)

        elif game_state == "armory":
            nav_rects = draw_top_nav("armory", profile)
            stats = profile.get_hero_stats()

            draw_text(f"FORGE & ARMORY - {stats['display']} (LV.{stats['level']})", large_font, GOLD, WIDTH // 2, 86)
            ward_str = "BOSS WARD: BROKEN (MAX GEAR!)" if stats["fully_maxed"] else f"BOSS WARD: ACTIVE (Max W {stats['weapon_lv']}/{MAX_WEAPON_LV} & A {stats['armour_lv']}/{MAX_ARMOUR_LV} to shatter)"
            ward_col = GREEN if stats["fully_maxed"] else (255, 135, 175)
            draw_text(f"Power: {stats['power']} CP   |   Gold: {profile.gold} G   |   {ward_str}", tiny_font, ward_col, WIDTH // 2, 122)

            w_card = pygame.Rect(48, 144, 425, 354)
            draw_panel(w_card, fill=(22, 16, 34), border=(235, 130, 75), alpha=222)
            draw_text(f"WEAPON UPGRADE ({stats['weapon_lv']}/{MAX_WEAPON_LV})", medium_font, (255, 165, 95), w_card.centerx, 170)
            pygame.draw.circle(screen, (42, 26, 48), (w_card.centerx, 232), 48)
            pygame.draw.circle(screen, (235, 130, 75), (w_card.centerx, 232), 48, 2)
            draw_gear_icon("weapons", stats["weapon_icon_idx"], w_card.centerx, 232, size=80)
            draw_text(stats["weapon_name"], medium_font, GOLD if stats["weapon_maxed"] else WHITE, w_card.centerx, 298)
            draw_bar(w_card.x + 52, 316, w_card.width - 104, 12, stats["weapon_lv"], MAX_WEAPON_LV, (245, 145, 75))
            if stats["weapon_maxed"]:
                draw_text(f"Strength: {stats['strength']} (MAXED)", small_font, GREEN, w_card.centerx, 350)
                draw_text(f"Crit Chance: {int(stats['crit_chance'] * 100)}% (MAXED)", small_font, CYAN, w_card.centerx, 378)
                draw_text("WEAPON MASTERED!", small_font, GOLD, w_card.centerx, 408)
                draw_button("WEAPON MAXED (10/10)", weapon_up_btn, (55, 115, 72), border=GOLD, enabled=False)
            else:
                draw_text(f"Strength: {stats['strength']}  ->  {stats['strength'] + 6} (+6)", small_font, GREEN, w_card.centerx, 350)
                cur_crit = int(stats["crit_chance"] * 100)
                draw_text(f"Crit Chance: {cur_crit}%  ->  {min(55, cur_crit + 3)}% (+3.5%)", small_font, CYAN, w_card.centerx, 378)
                draw_icon("gold", w_card.centerx - 76, 408, size=24)
                draw_text(f"Cost: {stats['weapon_cost']} Gold", small_font, GOLD, w_card.centerx + 12, 408)
                draw_button(
                    f"UPGRADE WEAPON ({stats['weapon_cost']}G)",
                    weapon_up_btn, (155, 65, 45), border=GOLD,
                    enabled=(profile.gold >= stats["weapon_cost"]),
                )

            a_card = pygame.Rect(527, 144, 425, 354)
            draw_panel(a_card, fill=(16, 22, 40), border=CYAN, alpha=222)
            draw_text(f"ARMOUR UPGRADE ({stats['armour_lv']}/{MAX_ARMOUR_LV})", medium_font, CYAN, a_card.centerx, 170)
            pygame.draw.circle(screen, (24, 34, 58), (a_card.centerx, 232), 48)
            pygame.draw.circle(screen, CYAN, (a_card.centerx, 232), 48, 2)
            draw_gear_icon("armour", stats["armour_icon_idx"], a_card.centerx, 232, size=80)
            draw_text(stats["armour_name"], medium_font, GOLD if stats["armour_maxed"] else WHITE, a_card.centerx, 298)
            draw_bar(a_card.x + 52, 316, a_card.width - 104, 12, stats["armour_lv"], MAX_ARMOUR_LV, CYAN)
            if stats["armour_maxed"]:
                draw_text(f"Defense: {stats['defense']} (MAXED)", small_font, GREEN, a_card.centerx, 350)
                draw_text(f"Max Health: {stats['max_health']} (MAXED)", small_font, CYAN, a_card.centerx, 378)
                draw_text("ARMOUR MASTERED!", small_font, GOLD, a_card.centerx, 408)
                draw_button("ARMOUR MAXED (10/10)", armour_up_btn, (55, 115, 72), border=CYAN, enabled=False)
            else:
                draw_text(f"Defense: {stats['defense']}  ->  {stats['defense'] + 4} (+4)", small_font, GREEN, a_card.centerx, 350)
                draw_text(f"Max Health: {stats['max_health']}  ->  {stats['max_health'] + 28} (+28)", small_font, CYAN, a_card.centerx, 378)
                draw_icon("gold", a_card.centerx - 76, 408, size=24)
                draw_text(f"Cost: {stats['armour_cost']} Gold", small_font, GOLD, a_card.centerx + 12, 408)
                draw_button(
                    f"UPGRADE ARMOUR ({stats['armour_cost']}G)",
                    armour_up_btn, (45, 95, 155), border=CYAN,
                    enabled=(profile.gold >= stats["armour_cost"]),
                )

            draw_button(
                f"BUY HEALTH POTION (40G)  [{profile.potions}/9]",
                potion_buy_btn, (40, 125, 72), border=GREEN,
                font=small_font, enabled=(profile.gold >= 40 and profile.potions < 9),
            )
            draw_icon("potion", potion_buy_btn.x + 24, potion_buy_btn.centery, size=26)

            if status_msg:
                draw_text(status_msg, small_font, GOLD, WIDTH // 2, 578)

        elif game_state == "profile":
            nav_rects = draw_top_nav("profile", profile)
            stats = profile.get_hero_stats()
            entry = get_character_entry(profile.active_hero)

            left_panel = pygame.Rect(24, 76, 460, 498)
            draw_panel(left_panel, fill=(16, 17, 34), border=entry["color"], alpha=224)

            draw_text(f"{profile.player_name.upper()}'S PROFILE", small_font, MUTED, 44, 89, center=False)
            draw_button("EDIT NAME", change_name_profile_btn, (36, 38, 66), border=CYAN, font=tiny_font)
            draw_text(stats["display"], large_font, GOLD, left_panel.centerx, 128)
            draw_text(f"{stats['role']}  |  LV.{stats['level']}  |  {stats['power']} CP", small_font, CYAN, left_panel.centerx, 156)

            draw_panel(pygame.Rect(44, 188, 72, 72), fill=(26, 20, 40), border=(235, 130, 75), alpha=235, radius=10)
            draw_gear_icon("weapons", stats["weapon_icon_idx"], 80, 224, size=58)
            draw_text(f"W {stats['weapon_lv']}/{MAX_WEAPON_LV}", tiny_font, GOLD, 80, 272)

            draw_panel(pygame.Rect(392, 188, 72, 72), fill=(20, 26, 44), border=CYAN, alpha=235, radius=10)
            draw_gear_icon("armour", stats["armour_icon_idx"], 428, 224, size=58)
            draw_text(f"A {stats['armour_lv']}/{MAX_ARMOUR_LV}", tiny_font, CYAN, 428, 272)

            pygame.draw.ellipse(screen, (35, 22, 62), (left_panel.centerx - 76, 290, 152, 28))
            if entry["large_preview"] is not None:
                screen.blit(entry["large_preview"], entry["large_preview"].get_rect(center=(left_panel.centerx, 240)))

            stat_rows = [
                ("HEALTH", stats["max_health"], 650, RED),
                ("STRENGTH", stats["strength"], 180, (255, 165, 75)),
                ("DEFENSE", stats["defense"], 100, CYAN),
                ("SPEED", stats["speed"], 360, GREEN),
            ]
            sy = 332
            for lbl, val, cap, col in stat_rows:
                draw_text(f"{lbl}: {val}", tiny_font, WHITE, 48, sy, center=False)
                draw_bar(168, sy + 2, 286, 14, val, cap, col)
                sy += 27

            draw_text(f"Weapon: {stats['weapon_name']}   |   Crit: {int(stats['crit_chance'] * 100)}%", tiny_font, GOLD, 48, 448, center=False)
            draw_text(f"Armour: {stats['armour_name']}", tiny_font, CYAN, 48, 472, center=False)

            draw_icon("special", 58, 506, size=22)
            draw_text(f"[L] {stats['special_name']}", tiny_font, WHITE, 76, 499, center=False)
            draw_icon("ultimate", 252, 506, size=22)
            draw_text(f"[U] {stats['ult_name']}", tiny_font, (255, 195, 105), 270, 499, center=False)

            draw_text(
                f"Cleared: {len(profile.completed_levels)}/100   |   Total Kills: {profile.total_kills}   |   Potions: {profile.potions}",
                tiny_font, GREEN, 48, 538, center=False,
            )

            right_panel = pygame.Rect(504, 76, 472, 498)
            draw_panel(right_panel, fill=(14, 16, 30), border=GOLD, alpha=224)
            draw_text("SWITCH HERO", medium_font, GOLD, right_panel.centerx, 102)
            draw_text("Click any hero to equip immediately", tiny_font, MUTED, right_panel.centerx, 124)

            profile_hero_rects = []
            card_w, card_h = 142, 134
            gap_x, gap_y = 10, 10
            rx0, ry0 = 516, 142

            for idx, char in enumerate(characters):
                col, row = idx % 3, idx // 3
                rect = pygame.Rect(rx0 + col * (card_w + gap_x), ry0 + row * (card_h + gap_y), card_w, card_h)
                profile_hero_rects.append((char["name"], rect))

                h_stats = profile.get_hero_stats(char["name"])
                equipped = (char["name"] == profile.active_hero)
                fill = (38, 28, 66) if equipped else (20, 22, 38)
                bdr = GOLD if equipped else char["color"]
                draw_panel(rect, fill=fill, border=bdr, alpha=235, radius=10)

                if char["preview"] is not None:
                    mini = pygame.transform.smoothscale(char["preview"], (58, 58))
                    screen.blit(mini, mini.get_rect(center=(rect.centerx, rect.y + 34)))
                short_name = char["display"].replace("SHADOW ", "S.").replace("IRON ", "I.").replace("GOTHIC ", "G.")
                draw_text(short_name, tiny_font, GOLD if equipped else WHITE, rect.centerx, rect.y + 74)
                draw_text(f"LV.{h_stats['level']} | W{h_stats['weapon_lv']}/A{h_stats['armour_lv']}", tiny_font, CYAN, rect.centerx, rect.y + 94)
                draw_text("EQUIPPED" if equipped else "SELECT", tiny_font, GREEN if equipped else char["color"], rect.centerx, rect.y + 116)

            if status_msg:
                draw_text(status_msg, small_font, GOLD, WIDTH // 2, 586)

        elif game_state in ("combat", "game_over", "victory"):
            if game_state == "combat" and player and world:
                keys = pygame.key.get_pressed()
                dx = (1 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0) - (
                    1 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0
                )
                dy = (1 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0) - (
                    1 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0
                )

                touch_points = list(active_fingers.values())
                if pygame.mouse.get_pressed()[0]:
                    touch_points.append((pygame.mouse.get_pos()[0] - SIDE, pygame.mouse.get_pos()[1]))
                for pt in touch_points:
                    if DPAD_RECTS["left"].collidepoint(pt):
                        dx = -1
                    elif DPAD_RECTS["right"].collidepoint(pt):
                        dx = 1
                    if DPAD_RECTS["up"].collidepoint(pt):
                        dy = -1
                    elif DPAD_RECTS["down"].collidepoint(pt):
                        dy = 1

                if dx != 0 and dy != 0:
                    dx *= 0.7071
                    dy *= 0.7071

                player.move(dx, dy, dt, WIDTH, HEIGHT)
                player.update_timers(dt, WIDTH, HEIGHT)

                if active_anim and active_anim.playing:
                    active_anim.update(dt)
                if player_anims:
                    if player.heal_effect_timer > 0 and player_anims.get("heal") and player_anims["heal"].playing:
                        player_anims["heal"].update(dt)
                    if player.is_moving and player_anims.get("walk"):
                        player_anims["walk"].update(dt)
                    elif player_anims.get("idle_anim"):
                        player_anims["idle_anim"].update(dt)

                world.update(player, dt)
                for ev in world.pop_events():
                    play_sfx(ev)

                active_ids = {id(g) for g in world.enemies}
                enemy_anims = {eid: anim for eid, anim in enemy_anims.items() if eid in active_ids}

                if world.victory:
                    profile.potions = player.potions
                    victory_summary = profile.record_level_victory(
                        world.level_num, profile.active_hero, player.kills, player.gold_earned
                    )
                    active_fingers.clear()
                    game_state = "victory"
                elif world.game_over:
                    profile.potions = max(2, player.potions)
                    profile.gold += player.gold_earned
                    profile.total_kills += player.kills
                    profile.save()
                    active_fingers.clear()
                    game_state = "game_over"

            if player and world:
                draw_portal(world, ticks, shake_x, shake_y)

                render_queue = []
                for enemy in world.enemies:
                    render_queue.append((enemy.foot_y, "enemy", enemy))
                render_queue.append((player.foot_y, "player", player))
                render_queue.sort(key=lambda item: item[0])

                for _, kind, obj in render_queue:
                    if kind == "enemy":
                        draw_enemy(obj, enemy_anims, player, dt if game_state == "combat" else 0.0, ticks, shake_x, shake_y)
                    else:
                        draw_player_and_effects(obj, player_anims, active_anim, world, ticks, shake_x, shake_y)

                draw_hud(player, world, status_msg)
                if game_state == "combat":
                    draw_touch_controls(player)

            if game_state == "victory" and victory_summary:
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((6, 8, 20, 185))
                screen.blit(overlay, (0, 0)); window.blit(overlay, (0, 0), (0, 0, SIDE, HEIGHT)); window.blit(overlay, (SIDE + WIDTH, 0), (0, 0, SIDE, HEIGHT))
                draw_panel(pygame.Rect(140, 115, 720, 390), fill=(18, 20, 40), border=GOLD, alpha=245)
                draw_text(f"LEVEL {victory_summary['level']} CLEARED!", title_font, GOLD, WIDTH // 2, 175)
                draw_text(
                    f"HERO LEVELED UP!  LV.{victory_summary['old_hero_lv']}  ->  LV.{victory_summary['new_hero_lv']}",
                    medium_font, GREEN, WIDTH // 2, 245,
                )
                draw_text(f"Gold Earned: +{victory_summary['gold_earned']} G   |   Total Gold: {profile.gold} G", medium_font, WHITE, WIDTH // 2, 295)
                if victory_summary["unlocked_next"]:
                    draw_text(f"Level {victory_summary['unlocked_next']} Unlocked!", small_font, CYAN, WIDTH // 2, 342)
                else:
                    draw_text("ALL 100 LEVELS CONQUERED - SHADOW LEGEND!", small_font, GOLD, WIDTH // 2, 342)

                draw_button("NEXT LEVEL", ov_btn_1, (45, 130, 75), border=GOLD, font=small_font)
                draw_button("UPGRADE GEAR", ov_btn_2, PURPLE, border=CYAN, font=small_font)
                draw_button("LEVEL SELECT", ov_btn_3, (40, 50, 82), border=WHITE, font=small_font)

            elif game_state == "game_over":
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))
                screen.blit(overlay, (0, 0)); window.blit(overlay, (0, 0), (0, 0, SIDE, HEIGHT)); window.blit(overlay, (SIDE + WIDTH, 0), (0, 0, SIDE, HEIGHT))
                draw_panel(pygame.Rect(140, 135, 720, 365), fill=(26, 14, 24), border=RED, alpha=245)
                draw_text("YOU HAVE FALLEN", title_font, RED, WIDTH // 2, 195)
                draw_text(f"Level {selected_level}  |  Enemies Defeated: {player.kills}  |  Gold Kept: +{player.gold_earned}G", medium_font, WHITE, WIDTH // 2, 265)
                if world and world.cfg["is_boss"] and not player.is_fully_maxed:
                    draw_text(
                        f"Boss Ward cut your damage! Max Weapon ({player.weapon_lv}/{MAX_WEAPON_LV}) & Armour ({player.armour_lv}/{MAX_ARMOUR_LV}) in Armory.",
                        small_font, (255, 155, 195), WIDTH // 2, 318,
                    )
                else:
                    draw_text("Use [SHIFT] Dodge & [Q] Parry on red telegraphs, or upgrade gear!", small_font, GOLD, WIDTH // 2, 318)
                draw_button("RETRY LEVEL [R]", ov_btn_1, (150, 45, 58), border=GOLD, font=small_font)
                draw_button("UPGRADE GEAR", ov_btn_2, PURPLE, border=CYAN, font=small_font)
                draw_button("LEVEL SELECT", ov_btn_3, (40, 50, 82), border=WHITE, font=small_font)

        pygame.display.flip()
        await asyncio.sleep(0)

    if sys.platform != "emscripten":
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    asyncio.run(main())