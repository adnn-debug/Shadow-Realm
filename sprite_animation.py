import os
import pygame

HERO_REF_HEIGHT = 144


class SpriteAnimation:
    """Reusable delta-time sprite animation player."""

    def __init__(self, frames, fps=14.0, loop=False):
        self.frames = frames or []
        self.fps = max(1.0, float(fps))
        self.loop = loop
        self.current_index = 0
        self.timer = 0.0
        self.playing = loop and len(self.frames) > 1

    def start(self, duration=None):
        self.current_index = 0
        self.timer = 0.0
        if duration is not None and len(self.frames) > 1:
            self.fps = max(6.0, len(self.frames) / max(0.18, float(duration)))
        self.playing = len(self.frames) > 1

    def stop(self):
        self.current_index = 0
        self.timer = 0.0
        self.playing = False

    def set_frames(self, frames, fps=None, loop=None):
        if frames is self.frames:
            return
        self.frames = frames or []
        if fps is not None:
            self.fps = max(1.0, float(fps))
        if loop is not None:
            self.loop = loop
        self.current_index = 0
        self.timer = 0.0
        self.playing = len(self.frames) > 1

    def update(self, dt):
        if not self.playing or len(self.frames) <= 1:
            self.playing = False
            return

        self.timer += dt
        frame_duration = 1.0 / self.fps

        while self.timer >= frame_duration:
            self.timer -= frame_duration
            self.current_index += 1
            if self.current_index >= len(self.frames):
                if self.loop:
                    self.current_index = 0
                else:
                    self.current_index = 0
                    self.playing = False
                    break

    def get_frame(self, facing=1):
        if not self.frames:
            return None
        frame = self.frames[self.current_index]
        if facing < 0:
            return pygame.transform.flip(frame, True, False)
        return frame


def resolve_assets_roots(base_dir):
    """Return all existing asset directories (handles both direct extract & nested subfolder extract)."""
    roots = []
    candidates = (
        os.path.join(base_dir, "assests"),
        os.path.join(base_dir, "assets"),
        os.path.join(base_dir, "shadow_realm_gothic_update", "assests"),
        os.path.join(base_dir, "shadow_realm_gothic_update", "assets"),
    )
    for path in candidates:
        if os.path.isdir(path) and path not in roots:
            roots.append(path)
    if not roots:
        roots.append(os.path.join(base_dir, "assests"))
    return roots


def resolve_assets_root(base_dir):
    return resolve_assets_roots(base_dir)[0]


def _smart_scale(surface, size):
    """Use crisp nearest-neighbor when upscaling small pixel art (zero blur), smoothscale when downscaling."""
    src_w, src_h = surface.get_size()
    dst_w, dst_h = size
    if dst_w >= src_w or dst_h >= src_h:
        return pygame.transform.scale(surface, (dst_w, dst_h))
    return pygame.transform.smoothscale(surface, (dst_w, dst_h))


def scale_pixel_art(surface, size, keep_aspect=False, min_height=None):
    """Crisp pixel-art scaling; preserves aspect ratio and enforces minimum height without upscaling blur."""
    target_w, target_h = size
    if min_height is not None:
        target_h = max(target_h, int(min_height))
    if not keep_aspect:
        return _smart_scale(surface, (target_w, target_h))

    src_w, src_h = surface.get_size()
    if src_w <= 0 or src_h <= 0:
        return _smart_scale(surface, (target_w, target_h))

    scale = target_h / float(src_h)
    new_w = max(1, int(round(src_w * scale)))
    new_h = max(1, int(round(src_h * scale)))
    scaled = _smart_scale(surface, (new_w, new_h))

    canvas_w = max(target_w, new_w)
    canvas = pygame.Surface((canvas_w, new_h), pygame.SRCALPHA)
    canvas.blit(scaled, ((canvas_w - new_w) // 2, 0))
    return canvas


def _is_fg_pixel(color):
    return color.a > 25 and not (color.r > 235 and color.g > 235 and color.b > 235)


def is_4x4_sprite_sheet(surf):
    """Detect if a Surface is a 4x4 grid sprite sheet (so it is never rendered whole)."""
    w, h = surf.get_size()
    if w < 320 or h < 320:
        return False
    ratio = w / float(h)
    if ratio < 0.80 or ratio > 1.25:
        return False

    samples = 64
    mid_y = h // 2
    mid_x = w // 2
    h_fg = 0
    v_fg = 0
    for i in range(samples):
        sx = int((i + 0.5) * w / samples)
        sy = int((i + 0.5) * h / samples)
        if _is_fg_pixel(surf.get_at((sx, mid_y))):
            h_fg += 1
        if _is_fg_pixel(surf.get_at((mid_x, sy))):
            v_fg += 1
    if (h_fg / float(samples)) > 0.14 or (v_fg / float(samples)) > 0.14:
        return False

    cw, ch = w // 4, h // 4
    filled_cells = 0
    for r in range(4):
        for c in range(4):
            found = False
            for gy in (0.3, 0.5, 0.7):
                for gx in (0.3, 0.5, 0.7):
                    px = min(w - 1, int(c * cw + gx * cw))
                    py = min(h - 1, int(r * ch + gy * ch))
                    if _is_fg_pixel(surf.get_at((px, py))):
                        found = True
                        break
                if found:
                    break
            if found:
                filled_cells += 1
    return filled_cells >= 12


def _strip_solid_bg_if_opaque(surf):
    """If an image has an opaque solid white, black, or magenta background, key it out cleanly."""
    w, h = surf.get_size()
    if w <= 2 or h <= 2:
        return surf
    c0 = surf.get_at((0, 0))
    if c0.a < 240:
        return surf

    is_white = c0.r > 238 and c0.g > 238 and c0.b > 238
    is_black = c0.r < 18 and c0.g < 18 and c0.b < 18
    if not (is_white or is_black):
        return surf

    # Verify at least 3 corners share the same background color
    corners = (surf.get_at((w - 1, 0)), surf.get_at((0, h - 1)), surf.get_at((w - 1, h - 1)))
    matches = sum(
        1 for c in corners
        if c.a >= 240 and abs(c.r - c0.r) < 24 and abs(c.g - c0.g) < 24 and abs(c.b - c0.b) < 24
    )
    if matches < 2:
        return surf

    out = surf.copy()
    out.lock()
    for py in range(h):
        for px in range(w):
            r, g, b, a = out.get_at((px, py))
            if a <= 0:
                continue
            if is_white and r > 235 and g > 235 and b > 235:
                out.set_at((px, py), (r, g, b, 0))
            elif is_black and r < 20 and g < 20 and b < 20:
                out.set_at((px, py), (r, g, b, 0))
    out.unlock()
    return out


def _find_existing_file(folders, stems):
    if isinstance(folders, str):
        folders = (folders,)
    exts = ("", ".png", ".png.png", ".webp", ".jpg", ".jpeg")
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        for stem in stems:
            for ext in exts:
                path = os.path.join(folder, stem + ext)
                if os.path.isfile(path):
                    return path
    return None


def _trim_and_scale_cell(cell, scale_to=None, keep_aspect=True, min_height=None, min_pixels=18):
    bbox = cell.get_bounding_rect()
    if bbox.width * bbox.height < min_pixels:
        return None
    trimmed = cell.subsurface(bbox).copy()
    if scale_to:
        trimmed = scale_pixel_art(trimmed, scale_to, keep_aspect=keep_aspect, min_height=min_height)
    return trimmed


def slice_grid_surface(sheet, rows=4, cols=4, scale_to=None, keep_aspect=True, min_height=None):
    """Slice an already-loaded Surface representing a rows x cols sprite sheet."""
    sheet = _strip_solid_bg_if_opaque(sheet)
    sw, sh = sheet.get_size()
    cw = sw / float(max(1, cols))
    ch = sh / float(max(1, rows))
    if cw < 4 or ch < 4:
        return []

    grid_rows = []
    for r in range(rows):
        row_frames = []
        y0 = int(round(r * ch))
        y1 = int(round((r + 1) * ch))
        cell_h = max(1, y1 - y0)
        for c in range(cols):
            x0 = int(round(c * cw))
            x1 = int(round((c + 1) * cw))
            cell_w = max(1, x1 - x0)
            rect = pygame.Rect(x0, y0, cell_w, cell_h)
            cell = pygame.Surface((cell_w, cell_h), pygame.SRCALPHA)
            cell.blit(sheet, (0, 0), rect)
            trimmed = _trim_and_scale_cell(cell, scale_to=scale_to, keep_aspect=keep_aspect, min_height=min_height)
            if trimmed is not None:
                row_frames.append(trimmed)
        grid_rows.append(row_frames)
    return grid_rows


def slice_grid_sheet(path, rows=4, cols=4, scale_to=None, keep_aspect=True, min_height=None):
    """Slice a multi-row grid sprite sheet (e.g. 4x4 = 16 frames) into a list of rows of Surfaces."""
    if not path or not os.path.isfile(path):
        return []
    try:
        sheet = pygame.image.load(path).convert_alpha()
    except pygame.error as error:
        print(f"Could not load grid sheet {path}: {error}")
        return []
    return slice_grid_surface(sheet, rows=rows, cols=cols, scale_to=scale_to, keep_aspect=keep_aspect, min_height=min_height)


def build_hero_grid_dict(rows, combat_rows=None):
    """Build clean, single-move animation sets (strictly 1 coherent action per move, never mixed)."""
    if len(rows) < 4 or not rows[0]:
        return None
    idle = rows[0][:4]
    walk = rows[1][:4] if rows[1] else idle
    light = rows[2][:4] if rows[2] else walk
    heal_row = rows[3][:4] if rows[3] else light

    if combat_rows and len(combat_rows) >= 4:
        c_walk = combat_rows[0][:4] if combat_rows[0] else walk
        c_heavy = combat_rows[1][:4] if combat_rows[1] else light
        c_ult = combat_rows[2][:4] if combat_rows[2] else c_heavy
        c_dodge = combat_rows[3][:2] if len(combat_rows[3]) >= 2 else c_walk[:2]
        c_guard = combat_rows[3][2:4] if len(combat_rows[3]) >= 4 else idle[:2]
        return {
            "idle": idle,
            "walk": c_walk,
            "light": light,
            "heavy": c_heavy,
            "special": c_heavy,
            "ult": c_ult,
            "dodge": c_dodge,
            "guard": c_guard,
            "heal": heal_row,
        }

    return {
        "idle": idle,
        "walk": walk,
        "light": light,
        "heavy": light,
        "special": heal_row,
        "ult": heal_row,
        "dodge": walk[:2],
        "guard": idle[:2],
        "heal": heal_row,
    }


def build_hero_strip_dict(frames, idle_frame=None):
    """Map a high-res attack strip into strictly 4-frame single-swing actions (never cycling all moves at once)."""
    if not frames or len(frames) < 2:
        return None
    n = len(frames)
    calm = [idle_frame] if idle_frame is not None else [frames[0]]
    if n >= 16:
        light = frames[0:4]
        heavy = frames[4:8]
        special = frames[8:12]
        ult = frames[12:16]
    elif n >= 8:
        light = frames[0:4]
        heavy = frames[4:8]
        special = frames[4:8]
        ult = frames[max(0, n - 4):n]
    else:
        seg = frames[:4]
        light = seg
        heavy = seg
        special = seg
        ult = seg

    return {
        "idle": calm,
        "walk": calm,
        "light": light,
        "heavy": heavy,
        "special": special,
        "ult": ult,
        "dodge": calm,
        "guard": calm,
        "heal": calm,
    }


def _detect_strip_frame_count(sheet):
    """Infer frame count of a horizontal strip (supports 19, 16, 12, 10, 8, 6, 4 or square-ish ratio)."""
    sw, sh = sheet.get_size()
    if sh <= 0 or sw <= sh * 1.45:
        return 1
    approx = max(2, int(round(sw / float(sh))))
    # Common exact multiples first
    for candidate in (19, 16, 12, 10, 8, 6, 4):
        if abs(approx - candidate) <= 1 and sw >= candidate * 16:
            return candidate
    return max(2, min(24, approx))


def slice_horizontal_surface(sheet, count=None, scale_to=None, keep_aspect=True, min_height=None):
    """Slice a horizontal strip Surface into trimmed, uniformly scaled frames."""
    sheet = _strip_solid_bg_if_opaque(sheet)
    sw, sh = sheet.get_size()
    n = count if (count and count > 0) else _detect_strip_frame_count(sheet)
    fw = sw / float(max(1, n))
    if fw < 4 or sh < 4:
        return []

    frames = []
    for i in range(n):
        x0 = int(round(i * fw))
        x1 = int(round((i + 1) * fw))
        cell_w = max(1, x1 - x0)
        rect = pygame.Rect(x0, 0, cell_w, sh)
        cell = pygame.Surface((cell_w, sh), pygame.SRCALPHA)
        cell.blit(sheet, (0, 0), rect)
        trimmed = _trim_and_scale_cell(cell, scale_to=scale_to, keep_aspect=keep_aspect, min_height=min_height)
        if trimmed is not None:
            frames.append(trimmed)
    return frames


def slice_horizontal_strip(path, count=None, scale_to=None, keep_aspect=True, min_height=None):
    """Slice an evenly-spaced horizontal PNG strip into trimmed frames."""
    if not path or not os.path.isfile(path):
        return []
    try:
        sheet = pygame.image.load(path).convert_alpha()
    except pygame.error as error:
        print(f"Could not load strip {path}: {error}")
        return []
    return slice_horizontal_surface(sheet, count=count, scale_to=scale_to, keep_aspect=keep_aspect, min_height=min_height)


def load_combined_warriors_row(base_dir, row_index, scale_to=(150, 150)):
    """Load a hero's attack row from Warriors-Attack8-128.* (works at full or shrunk resolution)."""
    if row_index < 0 or row_index >= 6:
        return None
    roots = resolve_assets_roots(base_dir)
    folders = []
    for r in roots:
        folders.extend((os.path.join(r, "characters"), os.path.join(r, "characters", "six_heroes"), r))
    path = _find_existing_file(folders, ("Warriors-Attack8-128", "warriors-attack8-128", "six_heroes_sheet", "heroes_attack"))
    if not path:
        return None
    try:
        sheet = pygame.image.load(path).convert_alpha()
    except pygame.error as error:
        print(f"Could not load combined hero sheet {path}: {error}")
        return None

    sheet = _strip_solid_bg_if_opaque(sheet)
    sw, sh = sheet.get_size()
    if sw < 120 or sh < 60:
        return None

    # Reject shrunk low-res strips (< 56px per row) so tiny blurred frames never replace crisp hero sprites
    row_h = sh / 6.0
    if row_h < 56.0:
        print(f"Skipping low-res shrunk hero sheet {os.path.basename(path)} ({sw}x{sh}, row_h={row_h:.1f}px) to keep hero sharp.")
        return None
    cols = max(4, min(24, int(round(sw / max(1.0, row_h)))))
    if 17 <= cols <= 21:
        cols = 19

    y0 = int(round(row_index * row_h))
    y1 = int(round((row_index + 1) * row_h))
    cell_h = max(1, y1 - y0)
    col_w = sw / float(cols)

    frames = []
    for c in range(cols):
        x0 = int(round(c * col_w))
        x1 = int(round((c + 1) * col_w))
        cell_w = max(1, x1 - x0)
        cell = pygame.Surface((cell_w, cell_h), pygame.SRCALPHA)
        cell.blit(sheet, (0, 0), pygame.Rect(x0, y0, cell_w, cell_h))
        trimmed = _trim_and_scale_cell(cell, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
        if trimmed is not None:
            frames.append(trimmed)

    if len(frames) >= 2:
        print(f"Combined hero row {row_index} loaded ({len(frames)} frames) from {os.path.basename(path)}")
        return frames
    return None


def load_hero_grid_animations(base_dir, hero_key, row_index=None, scale_to=(150, 150)):
    """Load full animated hero frames from 4x4 grid sheet, horizontal strip, or combined 6-hero sheet."""
    roots = resolve_assets_roots(base_dir)
    folders = []
    for r in roots:
        folders.extend((
            os.path.join(r, "characters", "six_heroes"),
            os.path.join(r, "characters"),
        ))

    def _load_preview_idle():
        p_path = _find_existing_file(folders, (f"{hero_key}_preview",))
        if not p_path:
            return None
        try:
            img = pygame.image.load(p_path).convert_alpha()
            if is_4x4_sprite_sheet(img):
                return None
            return _trim_and_scale_cell(img, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
        except pygame.error:
            return None

    # 1. Explicit 4x4 (16-frame) sprite sheet + optional companion 4x4 combat sheet (32 frames total!)
    grid_stems = (f"{hero_key}_sheet", f"{hero_key}_spritesheet", f"{hero_key}_16")
    grid_path = _find_existing_file(folders, grid_stems)
    if grid_path:
        try:
            raw = pygame.image.load(grid_path).convert_alpha()
            rw, rh = raw.get_size()
            ratio = rw / float(max(1, rh))
            if 0.75 <= ratio <= 1.35:
                rows = slice_grid_surface(raw, rows=4, cols=4, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
                combat_rows = None
                combat_path = _find_existing_file(folders, (f"{hero_key}_combat_sheet", f"{hero_key}_combat"))
                if combat_path:
                    combat_rows = slice_grid_sheet(combat_path, rows=4, cols=4, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
                grid_dict = build_hero_grid_dict(rows, combat_rows=combat_rows)
                if grid_dict:
                    total_tag = "32-frame" if combat_rows else "16-frame"
                    print(f"Hero {total_tag} sheet [{hero_key}] loaded from {os.path.basename(grid_path)}")
                    return grid_dict
            elif ratio > 1.45 and rh >= 56:
                frames = slice_horizontal_surface(raw, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
                strip_dict = build_hero_strip_dict(frames, idle_frame=_load_preview_idle())
                if strip_dict:
                    print(f"Hero strip [{hero_key}] ({len(frames)} frames) loaded from {os.path.basename(grid_path)}")
                    return strip_dict
        except pygame.error as error:
            print(f"Could not load hero sheet {grid_path}: {error}")

    # 2. Per-hero horizontal strip (hero_1_strip, hero_1_attack, hero_1.png if wide)
    strip_stems = (f"{hero_key}_strip", f"{hero_key}_attack", f"{hero_key}_anim", f"{hero_key}_frames", hero_key)
    strip_path = _find_existing_file(folders, strip_stems)
    if strip_path:
        try:
            raw = pygame.image.load(strip_path).convert_alpha()
            rw, rh = raw.get_size()
            ratio = rw / float(max(1, rh))
            if is_4x4_sprite_sheet(raw):
                rows = slice_grid_surface(raw, rows=4, cols=4, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
                grid_dict = build_hero_grid_dict(rows)
                if grid_dict:
                    print(f"Hero auto-4x4 [{hero_key}] loaded from {os.path.basename(strip_path)}")
                    return grid_dict
            elif ratio > 1.55 and rh >= 56:
                frames = slice_horizontal_surface(raw, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
                strip_dict = build_hero_strip_dict(frames, idle_frame=_load_preview_idle())
                if strip_dict:
                    print(f"Hero strip [{hero_key}] ({len(frames)} frames) loaded from {os.path.basename(strip_path)}")
                    return strip_dict
        except pygame.error:
            pass

    # 3. Combined 6-hero attack sheet (Warriors-Attack8-128.*) for hero_1..hero_6
    if row_index is not None and 0 <= row_index < 6:
        row_frames = load_combined_warriors_row(base_dir, row_index, scale_to=scale_to)
        if row_frames:
            return build_hero_strip_dict(row_frames, idle_frame=_load_preview_idle())

    return None


def load_strip_frames(path, frame_w=128, frame_h=128, num_frames=19, scale_to=(140, 140)):
    if not os.path.isfile(path):
        return []
    try:
        strip = pygame.image.load(path).convert_alpha()
    except pygame.error as error:
        print(f"Could not load strip {path}: {error}")
        return []

    frames = []
    sheet_w, sheet_h = strip.get_size()
    effective_w = frame_w
    if sheet_w % frame_w != 0 and num_frames > 0 and sheet_w % num_frames == 0:
        effective_w = sheet_w // num_frames
    actual_frames = min(num_frames, sheet_w // max(1, effective_w))

    for i in range(actual_frames):
        rect = pygame.Rect(i * effective_w, 0, effective_w, min(frame_h, sheet_h))
        frame = pygame.Surface((effective_w, frame_h), pygame.SRCALPHA)
        frame.blit(strip, (0, 0), rect)
        if scale_to:
            frame = scale_pixel_art(frame, scale_to)
        frames.append(frame)

    return frames


def load_row_from_sheet(sheet_path, row_index, frame_w=128, frame_h=128, num_frames=19, scale_to=(140, 140)):
    if not os.path.isfile(sheet_path):
        return []
    try:
        sheet = pygame.image.load(sheet_path).convert_alpha()
    except pygame.error as error:
        print(f"Could not load sheet {sheet_path}: {error}")
        return []

    sheet_w, sheet_h = sheet.get_size()
    y = row_index * frame_h
    if y + frame_h > sheet_h:
        return []

    frames = []
    actual_frames = min(num_frames, sheet_w // max(1, frame_w))

    for i in range(actual_frames):
        rect = pygame.Rect(i * frame_w, y, frame_w, frame_h)
        frame = pygame.Surface((frame_w, frame_h), pygame.SRCALPHA)
        frame.blit(sheet, (0, 0), rect)
        if scale_to:
            frame = scale_pixel_art(frame, scale_to)
        frames.append(frame)

    return frames


def load_folder_frames(folder_path, scale_to=(115, 115), max_frames=36, keep_aspect=False, min_height=None):
    if not os.path.isdir(folder_path):
        return []

    png_files = sorted(
        f for f in os.listdir(folder_path)
        if f.lower().endswith(".png")
    )[:max_frames]

    frames = []
    for filename in png_files:
        full_path = os.path.join(folder_path, filename)
        try:
            img = pygame.image.load(full_path).convert_alpha()
            bbox = img.get_bounding_rect()
            if bbox.width > 0 and bbox.height > 0:
                img = img.subsurface(bbox).copy()
            if scale_to:
                img = scale_pixel_art(img, scale_to, keep_aspect=keep_aspect, min_height=min_height)
            frames.append(img)
        except pygame.error as error:
            print(f"Could not load frame {full_path}: {error}")
    return frames


def load_moss_goblin_animations(base_dir, scale_to=(144, 144)):
    candidates = []
    for assets_root in resolve_assets_roots(base_dir):
        candidates.extend([
            os.path.join(assets_root, "characters", "FantasyHeroesMonsters_MossGoblin", "HD", "Characters", "M01_MossGoblin", "Frames"),
            os.path.join(assets_root, "characters", "FantasyHeroesMonsters_MossGoblin", "Mobile", "Characters", "M01_MossGoblin", "Frames"),
            os.path.join(assets_root, "FantasyHeroesMonsters_MossGoblin", "HD", "Characters", "M01_MossGoblin", "Frames"),
            os.path.join(assets_root, "FantasyHeroesMonsters_MossGoblin", "Mobile", "Characters", "M01_MossGoblin", "Frames"),
        ])
    frames_root = next((p for p in candidates if os.path.isdir(p)), None)
    if not frames_root:
        print("Moss Goblin Frames folder not found.")
        return {}

    subfolders = sorted(
        d for d in os.listdir(frames_root)
        if os.path.isdir(os.path.join(frames_root, d))
    )

    def pick_folder(keywords):
        for kw in keywords:
            for folder in subfolders:
                if kw in folder.lower():
                    return os.path.join(frames_root, folder)
        return None

    anim_map = {}
    mapping = {
        "walk": ["walk", "run", "move"],
        "attack": ["attack_01", "attack"],
        "idle": ["idle"],
        "hurt": ["hurt", "hit", "damage"],
    }

    for state, keywords in mapping.items():
        folder = pick_folder(keywords)
        if folder:
            loaded = load_folder_frames(folder, scale_to=scale_to, keep_aspect=True, min_height=HERO_REF_HEIGHT)
            if loaded:
                anim_map[state] = loaded

    if anim_map and "walk" not in anim_map:
        anim_map["walk"] = next(iter(anim_map.values()))
    if anim_map and "attack" not in anim_map:
        anim_map["attack"] = anim_map["walk"]

    print("Moss Goblin animations loaded:", list(anim_map.keys()))
    return anim_map


def load_sheet_monsters(base_dir):
    """Load 4x4 (16-frame) and 4-frame horizontal monster & boss sprite sheets across all asset roots."""
    sheets_dirs = [os.path.join(r, "monsters", "sheets") for r in resolve_assets_roots(base_dir)]
    loaded = {}

    grid_spec = {
        "bone_ravager": (("monster_bone_ravager_sheet", "bone_ravager_sheet"), (160, 166), int(HERO_REF_HEIGHT * 1.15)),
        "banshee_siren": (("monster_banshee_siren_sheet", "banshee_siren_sheet", "monster_banshee_siren", "banshee_siren"), (168, 172), int(HERO_REF_HEIGHT * 1.20)),
        "elemental": (("monster_rift_elemental_sheet", "rift_elemental_sheet", "monster_elemental_sheet"), (164, 168), int(HERO_REF_HEIGHT * 1.16)),
        "thorn_dryad": (("monster_thorn_dryad_sheet", "thorn_dryad_sheet", "monster_thorn_dryad", "thorn_dryad"), (172, 178), int(HERO_REF_HEIGHT * 1.24)),
        "shadow_wraith": (("monster_shadow_wraith_sheet", "shadow_wraith_sheet"), (164, 170), int(HERO_REF_HEIGHT * 1.18)),
        "mythic": (("monster_mythic_stalker_sheet", "mythic_stalker_sheet", "monster_mythic_sheet"), (174, 178), int(HERO_REF_HEIGHT * 1.24)),
        "golem": (("monster_runic_golem_sheet", "runic_golem_sheet", "monster_golem_sheet"), (188, 194), int(HERO_REF_HEIGHT * 1.35)),
        "boss_gothic_empress": (("boss_gothic_empress_sheet", "gothic_empress_sheet", "boss_gothic_empress", "gothic_empress"), (230, 232), int(HERO_REF_HEIGHT * 1.62)),
    }
    for kind, (stems, scale_to, min_h) in grid_spec.items():
        path = _find_existing_file(sheets_dirs, stems)
        if not path:
            continue
        rows = slice_grid_sheet(path, rows=4, cols=4, scale_to=scale_to, keep_aspect=True, min_height=min_h)
        if len(rows) >= 4:
            loaded[kind] = {
                "idle": rows[0],
                "walk": rows[1],
                "attack": rows[2],
                "defend": rows[3][:2],
                "teleport": rows[3][2:],
                "hurt": rows[3][2:],
            }
            print(f"16-frame grid sheet [{kind}] loaded from {os.path.basename(path)}")

    strip_spec = {
        "boss_blight_conjurer": (("boss_blight_conjurer",), (210, 215), int(HERO_REF_HEIGHT * 1.52)),
        "boss_rift_warlord": (("boss_rift_warlord",), (215, 220), int(HERO_REF_HEIGHT * 1.58)),
        "boss_abyssal_knight": (("boss_abyssal_knight",), (220, 225), int(HERO_REF_HEIGHT * 1.62)),
        "boss_eclipse_sovereign": (("boss_eclipse_sovereign",), (235, 235), int(HERO_REF_HEIGHT * 1.68)),
        "shadow_wraith": (("monster_shadow_wraith", "shadow_wraith"), (160, 165), int(HERO_REF_HEIGHT * 1.18)),
        "bone_ravager": (("monster_bone_ravager", "bone_ravager"), (155, 160), int(HERO_REF_HEIGHT * 1.12)),
    }

    for kind, (stems, scale_to, min_h) in strip_spec.items():
        if kind in loaded:
            continue
        path = _find_existing_file(sheets_dirs, stems)
        if not path:
            continue
        try:
            raw = pygame.image.load(path).convert_alpha()
        except pygame.error:
            continue
        if is_4x4_sprite_sheet(raw):
            rows = slice_grid_surface(raw, rows=4, cols=4, scale_to=scale_to, keep_aspect=True, min_height=min_h)
            if len(rows) >= 4:
                loaded[kind] = {
                    "idle": rows[0],
                    "walk": rows[1],
                    "attack": rows[2],
                    "defend": rows[3][:2],
                    "teleport": rows[3][2:],
                    "hurt": rows[3][2:],
                }
                print(f"Auto-detected 4x4 sheet [{kind}] from {os.path.basename(path)}")
                continue

        frames = slice_horizontal_strip(path, 4, scale_to=scale_to, keep_aspect=True, min_height=min_h)
        if len(frames) >= 4:
            loaded[kind] = {
                "idle": [frames[0]],
                "walk": [frames[0], frames[1]],
                "attack": [frames[2], frames[3]],
            }
            print(f"Sprite sheet [{kind}] loaded from {os.path.basename(path)}")
    return loaded


def load_necromancer_animations(base_dir, scale_to=(210, 220)):
    """Fallback boss bank if a specific realm boss sheet is missing."""
    sheet_monsters = load_sheet_monsters(base_dir)
    for key in ("boss_gothic_empress", "boss_blight_conjurer", "boss_rift_warlord", "boss_abyssal_knight", "boss_eclipse_sovereign"):
        if key in sheet_monsters:
            return sheet_monsters[key]

    for assets_root in resolve_assets_roots(base_dir):
        mythic_dir = os.path.join(assets_root, "monsters", "mythic")
        if os.path.isdir(mythic_dir):
            all_pngs = sorted(f for f in os.listdir(mythic_dir) if f.lower().endswith(".png"))
            frames = []
            for fname in all_pngs[-12:]:
                path = os.path.join(mythic_dir, fname)
                try:
                    img = pygame.image.load(path).convert_alpha()
                    bbox = img.get_bounding_rect()
                    if bbox.width > 0 and bbox.height > 0:
                        img = img.subsurface(bbox).copy()
                    frames.append(scale_pixel_art(img, scale_to, keep_aspect=True, min_height=int(HERO_REF_HEIGHT * 1.55)))
                except pygame.error:
                    pass
            if frames:
                return {"idle": frames, "walk": frames, "attack": frames}
    return {}


def load_extra_monsters(base_dir, goblin_fallback=None):
    """Load mythic PNGs plus the 16-frame and 4-frame monster & boss sheets."""
    loaded = load_sheet_monsters(base_dir)

    for assets_root in resolve_assets_roots(base_dir):
        mythic_dir = os.path.join(assets_root, "monsters", "mythic")
        if not os.path.isdir(mythic_dir):
            continue
        all_pngs = sorted(f for f in os.listdir(mythic_dir) if f.lower().endswith(".png"))
        groups = {
            "elemental": (("001_", "002_", "003_", "004_", "005_", "006_"), int(HERO_REF_HEIGHT * 1.15)),
            "mythic": (("007_", "008_", "009_", "010_", "011_", "012_"), int(HERO_REF_HEIGHT * 1.22)),
            "golem": (("013_", "014_", "015_", "016_", "017_", "018_"), int(HERO_REF_HEIGHT * 1.32)),
        }
        for kind, (prefixes, min_h) in groups.items():
            if kind in loaded:
                continue
            matched = [os.path.join(mythic_dir, f) for f in all_pngs if f.startswith(prefixes)]
            frames = []
            for path in matched[:18]:
                try:
                    img = pygame.image.load(path).convert_alpha()
                    bbox = img.get_bounding_rect()
                    if bbox.width > 0 and bbox.height > 0:
                        img = img.subsurface(bbox).copy()
                    frames.append(scale_pixel_art(img, (170, 180), keep_aspect=True, min_height=min_h))
                except pygame.error:
                    pass
            if frames:
                loaded[kind] = {"idle": frames, "walk": frames, "attack": frames}

    def _make_distinct_variant(base_bank, scale_factor=1.0, add_rgb=(0, 0, 0)):
        if not base_bank:
            return None
        out_bank = {}
        for state, flist in base_bank.items():
            new_frames = []
            for surf in flist:
                w, h = surf.get_size()
                nw, nh = max(1, int(round(w * scale_factor))), max(1, int(round(h * scale_factor)))
                copy_s = _smart_scale(surf, (nw, nh)) if scale_factor != 1.0 else surf.copy()
                if add_rgb != (0, 0, 0):
                    copy_s.fill((*add_rgb, 0), special_flags=pygame.BLEND_RGB_ADD)
                new_frames.append(copy_s)
            out_bank[state] = new_frames
        return out_bank

    # Ensure every realm boss has a visually distinct look even if its optional sheet isn't on disk
    boss_variants = {
        "boss_blight_conjurer": ("thorn_dryad", 1.32, (20, 75, 25)),
        "boss_rift_warlord": ("mythic", 1.35, (85, 20, 15)),
        "boss_abyssal_knight": ("bone_ravager", 1.40, (25, 45, 95)),
        "boss_eclipse_sovereign": ("boss_gothic_empress", 1.08, (65, 20, 85)),
    }
    for b_kind, (src_kind, sc, tint) in boss_variants.items():
        if b_kind not in loaded and src_kind in loaded:
            variant = _make_distinct_variant(loaded[src_kind], scale_factor=sc, add_rgb=tint)
            if variant:
                loaded[b_kind] = variant

    if goblin_fallback:
        fallback_tints = {
            "elemental": (15, 65, 95),
            "mythic": (85, 20, 20),
            "golem": (55, 55, 40),
            "shadow_wraith": (55, 20, 95),
            "bone_ravager": (75, 55, 20),
            "banshee_siren": (20, 75, 85),
            "thorn_dryad": (15, 70, 30),
        }
        for kind, tint in fallback_tints.items():
            if kind not in loaded:
                loaded[kind] = _make_distinct_variant(goblin_fallback, scale_factor=1.08, add_rgb=tint) or goblin_fallback

    return loaded


def load_ui_icons(base_dir):
    """Load and slice ui_icons.png (9 icons), weapons.png (5 icons), and armour.png (5 icons)."""
    icons_dirs = [os.path.join(r, "icons") for r in resolve_assets_roots(base_dir)]
    bank = {"ui": {}, "weapons": [], "armour": []}

    ui_path = _find_existing_file(icons_dirs, ("ui_icons", "ui_icon", "icons"))
    if ui_path:
        names = ["gold", "potion", "heart", "shield", "skull", "lock", "star", "special", "ultimate"]
        sliced = slice_horizontal_strip(ui_path, 9, scale_to=(34, 34), keep_aspect=True, min_height=30)
        for name, surf in zip(names, sliced):
            bank["ui"][name] = surf
        print(f"UI icons loaded ({len(bank['ui'])}): {list(bank['ui'].keys())}")

    w_path = _find_existing_file(icons_dirs, ("weapons", "weapon_icons", "weapon"))
    if w_path:
        bank["weapons"] = slice_horizontal_strip(w_path, 5, scale_to=(92, 92), keep_aspect=True, min_height=88)
        print(f"Weapon tier icons loaded: {len(bank['weapons'])}")

    a_path = _find_existing_file(icons_dirs, ("armour", "armor", "armour_icons", "armor_icons"))
    if a_path:
        bank["armour"] = slice_horizontal_strip(a_path, 5, scale_to=(92, 92), keep_aspect=True, min_height=88)
        print(f"Armour tier icons loaded: {len(bank['armour'])}")

    return bank


def load_vfx_effects(base_dir):
    effects = {"hit": [], "big": []}
    for assets_root in resolve_assets_roots(base_dir):
        vfx_dir = os.path.join(assets_root, "vfx")
        if not effects["hit"]:
            effects["hit"] = load_folder_frames(os.path.join(vfx_dir, "Effect_BloodImpact_1"), scale_to=(96, 96), max_frames=16)
        if not effects["big"]:
            effects["big"] = load_folder_frames(os.path.join(vfx_dir, "Effect_BigHit_1"), scale_to=(168, 168), max_frames=16)
    return effects


def load_sfx_bank(base_dir):
    """Load the .ogg sound effects from assests/sfx into a mixer bank."""
    bank = {}
    sfx_dirs = [os.path.join(r, "sfx") for r in resolve_assets_roots(base_dir) if os.path.isdir(os.path.join(r, "sfx"))]
    if not sfx_dirs:
        return bank
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except pygame.error:
        return bank

    files = {
        "attack_light": ("MossGoblin_Attack_01.ogg",),
        "attack_heavy": ("MossGoblin_Attack_02.ogg", "MossGoblin_Special_01.ogg"),
        "special": ("MossGoblin_Special_01.ogg", "MossGoblin_Special_02.ogg"),
        "ultimate": ("MossGoblin_Special_02.ogg",),
        "hurt": ("MossGoblin_Hurt.ogg", "MossGoblin_Stun.ogg"),
        "death": ("MossGoblin_Death.ogg",),
        "boss": ("MossGoblin_Jump.ogg",),
        "hit": ("MossGoblin_Hurt.ogg",),
    }
    for key, candidates in files.items():
        for sfx_dir in sfx_dirs:
            found = False
            for fname in candidates:
                full = os.path.join(sfx_dir, fname)
                if os.path.isfile(full):
                    try:
                        snd = pygame.mixer.Sound(full)
                        snd.set_volume(0.45)
                        bank[key] = snd
                        found = True
                        break
                    except pygame.error:
                        pass
            if found:
                break
    return bank

# --- Correct pose mapping for the 19-pose hero strips ---
_old_hero_loader = load_hero_grid_animations


def load_hero_grid_animations(base_dir, hero_key, row_index=None, scale_to=(150, 150)):
    for root in resolve_assets_roots(base_dir):
        path = os.path.join(root, "characters", "six_heroes", hero_key + "_attack.png")
        if not os.path.isfile(path):
            continue
        sheet = _strip_solid_bg_if_opaque(pygame.image.load(path).convert_alpha())
        width, height = sheet.get_size()
        if height < 56 or width != height * 19:
            continue
        cells = [sheet.subsurface((i * height, 0, height, height)).copy() for i in range(19)]
        # One shared crop and scale, so the hero keeps the same size and foot line
        boxes = [c.get_bounding_rect() for c in cells]
        top = min(b.top for b in boxes)
        bottom = max(b.bottom for b in boxes)
        scale = HERO_REF_HEIGHT / float(boxes[0].height)
        size = (round(height * scale), round((bottom - top) * scale))
        f = [pygame.transform.scale(c.subsurface((0, top, height, bottom - top)), size) for c in cells]
        return {
            "idle": f[0:3],
            "walk": f[3:7],
            "light": [f[7], f[10], f[11], f[12], f[14]],
            "heavy": f[7:15],
            "special": [f[8], f[9], f[10], f[11], f[12], f[13]],
            "ult": [f[8], f[9], f[10], f[11], f[9], f[10], f[11], f[13]],
            "dodge": f[3:5],
            "guard": [f[7]],
            "heal": f[1:3],
        }
    return _old_hero_loader(base_dir, hero_key, row_index, scale_to)
