import pygame
import sys
import random
import os
import math

pygame.init()

WIDTH, HEIGHT = 1920, 1080
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Mini Fight Game")
clock = pygame.time.Clock()

font_big = pygame.font.SysFont("Consolas", 28, bold=True)
font_med = pygame.font.SysFont("Consolas", 20)
font_small = pygame.font.SysFont("Consolas", 16)

WHITE = (255, 255, 255)
BLACK = (0,   0,   0)
RED = (200, 40,  40)
GREEN = (50,  200, 80)
YELLOW = (255, 220, 50)

# ── Asset loader ──────────────────────────────────────────────────────────────


def load_img(path, size):
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size)
    except Exception:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((180, 60, 200, 200))
        return surf

# ── Sprite sheet loader ───────────────────────────────────────────────────────


def load_sheet_all_rows(path, num_cols, num_rows, display_size=(128, 128)):
    try:
        sheet = pygame.image.load(path).convert_alpha()
        sw, sh = sheet.get_size()
        frame_w = sw // num_cols
        frame_h = sh // num_rows
        print(
            f"Loaded {path} | {num_cols}x{num_rows} grid | frame={frame_w}x{frame_h}")
        all_rows = []
        for row in range(num_rows):
            frames = []
            for col in range(num_cols):
                frame_surf = pygame.Surface(
                    (frame_w, frame_h), pygame.SRCALPHA)
                frame_surf.fill((0, 0, 0, 0))
                frame_surf.blit(sheet, (0, 0), pygame.Rect(
                    col * frame_w, row * frame_h, frame_w, frame_h))
                pixel_count = sum(
                    1 for x in range(0, frame_w, 4)
                    for y in range(0, frame_h, 4)
                    if frame_surf.get_at((x, y))[3] > 30
                )
                if pixel_count < 5:
                    continue
                scaled = pygame.transform.scale(frame_surf, display_size)
                frames.append(scaled)
            if frames:
                all_rows.append(frames)
        return all_rows
    except Exception as e:
        print(f"FAILED to load {path}: {e}")
        surf = pygame.Surface(display_size, pygame.SRCALPHA)
        surf.fill((180, 60, 200, 200))
        return [[surf]]


def load_sheet(path, num_cols, num_rows, display_size=(128, 128)):
    all_rows = load_sheet_all_rows(path, num_cols, num_rows, display_size)
    if len(all_rows) >= 2:
        return all_rows[1]
    return all_rows[0] if all_rows else [pygame.Surface(display_size, pygame.SRCALPHA)]


def dir_frames(rows, direction):
    idx = {"down": 0, "left": 1, "right": 2, "up": 3}.get(direction, 0)
    if idx < len(rows):
        return rows[idx]
    return rows[0]


def vamp_dir_frames(rows, direction):
    idx = {"down": 0, "up": 1, "left": 2, "right": 3}.get(direction, 0)
    if idx < len(rows):
        return rows[idx]
    return rows[0]


def resolve_path(path):
    if os.path.exists(path):
        return path
    folder, fname = os.path.split(path)
    candidates = [
        os.path.join(folder, fname.replace("_", " ")),
        os.path.join(folder, fname.replace(" ", "_")),
        os.path.join(folder, fname.replace("_", "")),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    # try case-insensitive match within the folder as a last resort
    if os.path.isdir(folder):
        for entry in os.listdir(folder):
            if entry.lower() == fname.lower():
                return os.path.join(folder, entry)
    return path


def load_side_sheet_raw(path, frame_size=128):
    path = resolve_path(path)
    try:
        sheet = pygame.image.load(path).convert_alpha()
        sw, sh = sheet.get_size()
        num_frames = max(1, sw // frame_size)
        frames = []
        for i in range(num_frames):
            frame_surf = pygame.Surface((frame_size, sh), pygame.SRCALPHA)
            frame_surf.blit(sheet, (0, 0), pygame.Rect(
                i * frame_size, 0, frame_size, sh))
            frames.append(frame_surf)
        return frames
    except Exception as e:
        print(f"FAILED to load {path}: {e}")
        surf = pygame.Surface((frame_size, frame_size), pygame.SRCALPHA)
        surf.fill((180, 60, 200, 200))
        return [surf]


def _frame_bbox(surface):
    mask = pygame.mask.from_surface(surface)
    rects = mask.get_bounding_rects()
    if not rects:
        return None
    r = rects[0]
    for rr in rects[1:]:
        r = r.union(rr)
    return r


def union_bbox(frame_lists, fallback_size):
    result = None
    for frames in frame_lists:
        for f in frames:
            b = _frame_bbox(f)
            if b is None:
                continue
            result = b if result is None else result.union(b)
    if result is None:
        return pygame.Rect(0, 0, *fallback_size)
    return result


def crop_and_fit_height(frame, crop_rect, target_h):
    cropped = pygame.Surface(
        (crop_rect.width, crop_rect.height), pygame.SRCALPHA)
    cropped.blit(frame, (0, 0), crop_rect)
    scale = target_h / max(1, crop_rect.height)
    new_w = max(1, round(crop_rect.width * scale))
    new_h = max(1, round(crop_rect.height * scale))
    return pygame.transform.scale(cropped, (new_w, new_h))


def flip_frames(frames):
    return [pygame.transform.flip(f, True, False) for f in frames]


# ── Assets ────────────────────────────────────────────────────────────────────
DISPLAY_SIZE = (220, 220)

# ── Stages ────────────────────────────────────────────────────────────────────
STAGE_BG_FILES = {
    "dead_forest": "assets/dead forest.png",
    "terrace":     "assets/terrace.png",
    "castle":      "assets/castle.png",
    "throne_room": "assets/throne room.png",
}
STAGE_BGS = {key: load_img(path, (WIDTH, HEIGHT))
             for key, path in STAGE_BG_FILES.items()}

STAGES = [
    {"name": "Dead Forest",  "bg": "dead_forest",
     "enemies": ["skeleton_archer", "skeleton_spearman", "skeleton_warrior"], "wave_mult": 1.0},
    {"name": "Castle",       "bg": "castle",
     "enemies": ["skeleton_archer", "skeleton_spearman", "skeleton_warrior"], "wave_mult": 1.4},
    {"name": "Terrace",      "bg": "terrace",
     "enemies": ["knight1", "knight2", "knight3"], "wave_mult": 1.0},
    {"name": "Throne Room",  "bg": "throne_room",
     "enemies": ["knight1", "knight2", "knight3"], "wave_mult": 1.4, "boss": "vampire"},
]

# ── Enemy types ───────────────────────────────────────────────────────────────
ENEMY_TYPES = {
    "knight1":           dict(folder="assets/Knight_1",           hp=70, dmg=(10, 18), speed=1.8, display=(195, 195)),
    "knight2":           dict(folder="assets/Knight_2",           hp=70, dmg=(10, 18), speed=1.8, display=(195, 195)),
    "knight3":           dict(folder="assets/Knight_3",           hp=70, dmg=(10, 18), speed=1.8, display=(195, 195)),
    "skeleton_archer":   dict(folder="assets/Skeleton_Archer",   hp=40, dmg=(6, 12),  speed=1.4, display=(180, 180), ranged=True, atk_range=520),
    "skeleton_spearman": dict(folder="assets/Skeleton_Spearman", hp=50, dmg=(8, 14),  speed=1.6, display=(185, 185)),
    "skeleton_warrior":  dict(folder="assets/Skeleton_Warrior",  hp=55, dmg=(9, 16),  speed=1.7, display=(185, 185)),
}
# Vampire boss uses a separate 4-directional sheet pipeline (see below,
# next to the Warrior sheets) since its sprite pack is laid out like the
# Swordsman's, not like the single-row knight/skeleton packs.
VAMPIRE_STATS = dict(hp=220, dmg=(14, 22), speed=1.7)

ENEMY_ANIM_FILES = {
    "idle": "Idle.png", "walk": "Walk.png", "attack": "Attack_1.png",
    "hurt": "Hurt.png", "dead": "Dead.png",
}
# Each entry: {"right": {anim_name: [frames]}, "left": {anim_name: [frames]}}
ENEMY_ANIM_SETS = {}
ENEMY_CANVAS_SIZE = {}
for _etype, _cfg in ENEMY_TYPES.items():
    _raw = {}
    for _name, _fname in ENEMY_ANIM_FILES.items():
        _path = f"{_cfg['folder']}/{_fname}"
        _raw[_name] = load_side_sheet_raw(_path)
    # Crop out the empty padding baked into each 128x128 cell, using the
    # union bbox across EVERY animation (idle/walk/attack/hurt/dead) so a
    # weapon swing never gets clipped. Scale by height only (not
    # width-constrained) so there's no letterboxing shrink either — a
    # wide attack swing just produces a wider frame, which is correct.
    _crop = union_bbox(_raw.values(), fallback_size=(128, 128))
    _target_h = _cfg["display"][1]
    _right = {
        _name: [crop_and_fit_height(f, _crop, _target_h) for f in _frames]
        for _name, _frames in _raw.items()
    }
    _left = {_name: flip_frames(_frames) for _name, _frames in _right.items()}
    ENEMY_ANIM_SETS[_etype] = {"right": _right, "left": _left}
    ENEMY_CANVAS_SIZE[_etype] = _right["idle"][0].get_size()

ARROW_IMG = load_img("assets/Skeleton_Archer/Arrow.png", (56, 20))

# ── Warrior sheets (256x256, 4 rows) ─────────────────────────────────────────
WARRIOR_SHEETS = {
    "idle":        ("assets/Swordsman/Swordsman_lvl3_Idle_with_shadow.png",         12, 4),
    "attack":      ("assets/Swordsman/Swordsman_lvl3_attack_with_shadow.png",        8, 4),
    "hurt":        ("assets/Swordsman/Swordsman_lvl3_Hurt_with_shadow.png",          5, 4),
    "death":       ("assets/Swordsman/Swordsman_lvl3_Death_with_shadow.png",         7, 4),
    "run":         ("assets/Swordsman/Swordsman_lvl3_Run_with_shadow.png",           8, 4),
    "run_attack":  ("assets/Swordsman/Swordsman_lvl3_Run_Attack_with_shadow.png",    8, 4),
    "walk":        ("assets/Swordsman/Swordsman_lvl3_Walk_with_shadow.png",          6, 4),
    "walk_attack": ("assets/Swordsman/Swordsman_lvl3_Walk_Attack_with_shadow.png",   6, 4),
}
warrior_anims = {}
for name, (path, cols, rows) in WARRIOR_SHEETS.items():
    warrior_anims[name] = load_sheet(path, cols, rows, DISPLAY_SIZE)

_w_idle_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_Idle_with_shadow.png",         12, 4, DISPLAY_SIZE)
_w_walk_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_Walk_with_shadow.png",          6, 4, DISPLAY_SIZE)
_w_run_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_Run_with_shadow.png",           8, 4, DISPLAY_SIZE)
_w_atk_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_attack_with_shadow.png",        8, 4, DISPLAY_SIZE)
_w_run_atk_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_Run_Attack_with_shadow.png",    8, 4, DISPLAY_SIZE)
_w_walk_atk_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_Walk_Attack_with_shadow.png",   6, 4, DISPLAY_SIZE)
_w_hurt_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_Hurt_with_shadow.png",          5, 4, DISPLAY_SIZE)
_w_death_rows = load_sheet_all_rows(
    "assets/Swordsman/Swordsman_lvl3_Death_with_shadow.png",         7, 4, DISPLAY_SIZE)

# ── Vampire boss (4-directional sheets, same layout style as the Swordsman) ──
VAMPIRE_DISPLAY = (230, 230)
VAMPIRE_SHEETS = {
    "idle":   ("assets/vampire/Vampires2_Idle_with_shadow.png",   4,  4),
    "walk":   ("assets/vampire/Vampires2_Walk_with_shadow.png",   6,  4),
    "run":    ("assets/vampire/Vampires2_Run_with_shadow.png",    8,  4),
    "attack": ("assets/vampire/Vampires2_Attack_with_shadow.png", 12, 4),
    "hurt":   ("assets/vampire/Vampires2_Hurt_with_shadow.png",   4,  4),
    "dead":   ("assets/vampire/Vampires2_Death_with_shadow.png",  11, 4),
}
VAMPIRE_ANIMS = {
    name: load_sheet_all_rows(path, cols, rows, VAMPIRE_DISPLAY)
    for name, (path, cols, rows) in VAMPIRE_SHEETS.items()
}

# ── Portraits ─────────────────────────────────────────────────────────────────
portrait_imgs = {
    "Warrior": load_img("assets/Swordsman/swordsmanpic.png", (80, 80)),
}

# ── Game data ─────────────────────────────────────────────────────────────────
CLASS_STATS = {
    "Warrior": dict(health=120, stamina=260),
}

# ── Helpers ───────────────────────────────────────────────────────────────────


def draw_text(surf, text, font, color, x, y, shadow=True):
    if shadow:
        surf.blit(font.render(text, True, BLACK), (x+1, y+1))
    surf.blit(font.render(text, True, color), (x, y))


def draw_panel(surf, x, y, w, h):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((10, 10, 20, 180))
    surf.blit(s, (x, y))
    pygame.draw.rect(surf, (80, 80, 120), (x, y, w, h), 1, border_radius=6)

# ══════════════════════════════════════════════════════════════════════════════
# Animator
# ══════════════════════════════════════════════════════════════════════════════


class Animator:
    def __init__(self, anims, default="idle", fps=8):
        self.anims = anims
        self.current = default
        self.frame_idx = 0
        self.fps = fps
        self.fps_overrides = {}   # anim_name -> custom fps
        self.timer = 0
        self.one_shot = False
        self.done = False
        self.locked = False

    def play(self, name, frames=None, one_shot=False, force=False, fps=None):
        if self.locked and not force:
            return
        if fps is not None:
            self.fps_overrides[name] = fps

        switching_anim = self.current != name
        frames_changed = frames is not None and self.anims.get(
            name) is not frames

        if frames is not None:
            self.anims[name] = frames

        if switching_anim or frames_changed or force:
            self.current = name
            self.frame_idx = 0
            self.timer = 0
            self.one_shot = one_shot
            self.done = False
            self.locked = one_shot

    def update(self, dt):
        frames = self.anims.get(self.current, list(self.anims.values())[0])
        current_fps = self.fps_overrides.get(self.current, self.fps)
        self.timer += dt
        ms_per_frame = 1000 / current_fps
        if self.timer >= ms_per_frame:
            self.timer -= ms_per_frame
            self.frame_idx += 1
            if self.frame_idx >= len(frames):
                if self.one_shot:
                    self.frame_idx = len(frames) - 1
                    self.done = True
                    self.locked = False
                else:
                    self.frame_idx = 0

    def get_frame(self):
        frames = self.anims.get(self.current, list(self.anims.values())[0])
        return frames[min(self.frame_idx, len(frames)-1)]

# ══════════════════════════════════════════════════════════════════════════════
# Enemy
# ══════════════════════════════════════════════════════════════════════════════


class Projectile:
    SPEED = 9
    MAX_LIFETIME = 3000

    def __init__(self, x, y, target_x, target_y, dmg):
        self.pos = [x, y]
        dx, dy = target_x - x, target_y - y
        dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
        self.vel = [self.SPEED * dx / dist, self.SPEED * dy / dist]
        self.dmg = dmg
        self.alive = True
        self.age = 0
        angle = -math.degrees(math.atan2(dy, dx))
        self.image = pygame.transform.rotate(ARROW_IMG, angle)

    def update(self, dt):
        self.pos[0] += self.vel[0] * (dt / 16.0)
        self.pos[1] += self.vel[1] * (dt / 16.0)
        self.age += dt
        if self.age > self.MAX_LIFETIME:
            self.alive = False
        if not (-100 <= self.pos[0] <= WIDTH + 100 and -100 <= self.pos[1] <= HEIGHT + 100):
            self.alive = False

    def draw(self, screen, ox, oy):
        rect = self.image.get_rect(
            center=(self.pos[0] + ox, self.pos[1] + oy))
        screen.blit(self.image, rect)


class Enemy:
    ATTACK_RANGE = 110
    ATTACK_COOLDOWN = 1000
    FPS = 8
    HURT_DURATION = 300

    def __init__(self, etype, x, y):
        self.etype = etype
        self.pos = [x, y]
        self.directional = (etype == "vampire")
        if self.directional:
            self.display = VAMPIRE_DISPLAY
            self.hp = VAMPIRE_STATS["hp"]
            self.max_hp = VAMPIRE_STATS["hp"]
            self.dmg_range = VAMPIRE_STATS["dmg"]
            self.speed = VAMPIRE_STATS["speed"]
            self.direction = "down"
            self.ranged = False
            self.atk_range = self.ATTACK_RANGE
        else:
            cfg = ENEMY_TYPES[etype]
            self.display = ENEMY_CANVAS_SIZE[etype]
            self.hp = cfg["hp"]
            self.max_hp = cfg["hp"]
            self.dmg_range = cfg["dmg"]
            self.speed = cfg["speed"]
            self.facing_left = True
            self.ranged = cfg.get("ranged", False)
            self.atk_range = cfg.get("atk_range", self.ATTACK_RANGE)
        self.state = "idle"
        self.frame_idx = 0.0
        self.attack_cd = random.randint(0, 400)
        self.hurt_timer = 0
        self.dead = False
        self.dead_done = False
        self.is_boss = False
        # A fixed random angle around the hero this enemy tries to circle
        # to, instead of every enemy beelining to the exact same point.
        self.approach_angle = random.uniform(0, 2 * math.pi)

    def set_stats(self, hp, dmg_range):
        self.hp = hp
        self.max_hp = hp
        self.dmg_range = dmg_range

    def _frames(self):
        if self.directional:
            rows = VAMPIRE_ANIMS.get(self.state, VAMPIRE_ANIMS["idle"])
            return vamp_dir_frames(rows, self.direction)
        side = "left" if self.facing_left else "right"
        anims = ENEMY_ANIM_SETS[self.etype][side]
        return anims.get(self.state, anims["idle"])

    def center(self):
        return (self.pos[0] + self.display[0] / 2, self.pos[1] + self.display[1] / 2)

    def take_damage(self, dmg):
        if self.dead:
            return
        self.hp -= dmg
        if self.hp <= 0:
            self.hp = 0
            self.dead = True
            self.state = "dead"
            self.frame_idx = 0
        else:
            self.state = "hurt"
            self.hurt_timer = self.HURT_DURATION
            self.frame_idx = 0

    def update(self, dt, hero_center, on_hit_hero, spawn_projectile=None, other_positions=None):
        if self.dead:
            frames = self._frames()
            self.frame_idx += dt * self.FPS / 1000
            if self.frame_idx >= len(frames):
                self.frame_idx = len(frames) - 1
                self.dead_done = True
            return

        if self.hurt_timer > 0:
            self.hurt_timer -= dt
            frames = self._frames()
            self.frame_idx += dt * self.FPS / 1000
            if self.frame_idx >= len(frames):
                self.frame_idx = 0
            if self.hurt_timer <= 0:
                self.state = "idle"
            return

        ex, ey = self.center()
        hx, hy = hero_center
        dx, dy = hx - ex, hy - ey
        dist = (dx * dx + dy * dy) ** 0.5
        if dist > 4:
            if self.directional:
                if abs(dx) > abs(dy):
                    self.direction = "left" if dx < 0 else "right"
                else:
                    self.direction = "up" if dy < 0 else "down"
            else:
                self.facing_left = dx < 0

        if self.attack_cd > 0:
            self.attack_cd -= dt

        if dist <= self.atk_range:
            self.state = "attack"
            if self.attack_cd <= 0:
                self.attack_cd = self.ATTACK_COOLDOWN
                if self.ranged and spawn_projectile is not None:
                    spawn_projectile(self, hero_center)
                elif not self.ranged:
                    on_hit_hero(random.randint(*self.dmg_range))
        else:
            self.state = "walk"
            # Head for a point around the hero (this enemy's own angle)
            # rather than the hero's exact position, so several enemies
            # spread out instead of stacking on the same spot.
            stand_radius = max(40, self.atk_range * 0.7)
            tx = hx + stand_radius * math.cos(self.approach_angle)
            ty = hy + stand_radius * math.sin(self.approach_angle)
            mdx, mdy = tx - ex, ty - ey
            mdist = (mdx * mdx + mdy * mdy) ** 0.5
            if mdist > 2:
                vx, vy = mdx / mdist, mdy / mdist
            else:
                vx, vy = 0.0, 0.0
            # Separation: nudge away from any other enemy that's crowding in
            if other_positions:
                for (ox, oy) in other_positions:
                    sdx, sdy = ex - ox, ey - oy
                    sd = (sdx * sdx + sdy * sdy) ** 0.5
                    if 0 < sd < 70:
                        push = (70 - sd) / 70
                        vx += (sdx / sd) * push
                        vy += (sdy / sd) * push
                vnorm = (vx * vx + vy * vy) ** 0.5
                if vnorm > 0:
                    vx, vy = vx / vnorm, vy / vnorm
            self.pos[0] += self.speed * vx
            self.pos[1] += self.speed * vy

        frames = self._frames()
        self.frame_idx += dt * self.FPS / 1000
        if self.frame_idx >= len(frames):
            self.frame_idx = 0

    def draw(self, screen, ox, oy):
        frames = self._frames()
        idx = min(int(self.frame_idx), len(frames) - 1)
        frame = frames[idx]
        x, y = self.pos[0] + ox, self.pos[1] + oy
        screen.blit(frame, (x, y))
        if not self.dead and not self.is_boss:
            bar_w = 64
            bar_x = x + self.display[0] / 2 - bar_w / 2
            bar_y = y - 14
            pygame.draw.rect(screen, (30, 10, 10), (bar_x, bar_y, bar_w, 6))
            fill_w = int(bar_w * self.hp / self.max_hp)
            pygame.draw.rect(screen, (200, 50, 50),
                             (bar_x, bar_y, fill_w, 6))


# ══════════════════════════════════════════════════════════════════════════════
# PAUSE MENU
# ══════════════════════════════════════════════════════════════════════════════


def pause_menu():
    options = ["Resume", "Options", "Change Class", "Exit Game"]
    btn_w, btn_h = 300, 55
    btn_x = WIDTH // 2 - btn_w // 2
    spacing = 70
    start_y = HEIGHT // 2 - (len(options) * spacing) // 2

    while True:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "PAUSED", font_big, YELLOW,
                  WIDTH//2 - 60, start_y - 70)
        mouse = pygame.mouse.get_pos()
        clicked = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return "Resume"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clicked = True

        for i, label in enumerate(options):
            bx = btn_x
            by = start_y + i * spacing
            hovered = bx < mouse[0] < bx + btn_w and by < mouse[1] < by + btn_h
            col = (90, 90, 130) if hovered else (60, 60, 80)
            pygame.draw.rect(
                screen, col, (bx, by, btn_w, btn_h), border_radius=8)
            pygame.draw.rect(screen, YELLOW if hovered else (100, 100, 140),
                             (bx, by, btn_w, btn_h), 2, border_radius=8)
            lbl = font_med.render(label, True, YELLOW if hovered else WHITE)
            screen.blit(lbl, (bx + btn_w//2 - lbl.get_width()//2,
                              by + btn_h//2 - lbl.get_height()//2))
            if clicked and hovered:
                return label

        pygame.display.flip()
        clock.tick(60)


def options_menu():
    btn_w, btn_h = 300, 55
    btn_x = WIDTH // 2 - btn_w // 2
    btn_y = HEIGHT // 2 + 160
    controls = [
        ("WASD",          "Move"),
        ("LShift",        "Sprint"),
        ("LClick",        "Attack"),
        ("LShift+LClick", "Run Attack"),
        ("R",             "Recover stamina"),
        ("ESC",           "Pause menu"),
    ]
    while True:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "OPTIONS", font_big, YELLOW,
                  WIDTH//2 - 70, HEIGHT//2 - 180)
        draw_text(screen, "Controls", font_med, YELLOW,
                  WIDTH//2 - 220, HEIGHT//2 - 110)
        for i, (key, action) in enumerate(controls):
            row_y = HEIGHT//2 - 70 + i * 26
            draw_text(screen, key,    font_small, WHITE,
                      WIDTH//2 - 220, row_y, shadow=False)
            draw_text(screen, action, font_small, (200, 200, 200),
                      WIDTH//2 - 20, row_y, shadow=False)
        mouse = pygame.mouse.get_pos()
        hovered = btn_x < mouse[0] < btn_x + \
            btn_w and btn_y < mouse[1] < btn_y + btn_h
        col = (90, 90, 130) if hovered else (60, 60, 80)
        pygame.draw.rect(screen, col, (btn_x, btn_y,
                         btn_w, btn_h), border_radius=8)
        pygame.draw.rect(screen, YELLOW if hovered else (100, 100, 140),
                         (btn_x, btn_y, btn_w, btn_h), 2, border_radius=8)
        lbl = font_med.render("Back", True, YELLOW if hovered else WHITE)
        screen.blit(lbl, (btn_x + btn_w//2 - lbl.get_width()//2,
                          btn_y + btn_h//2 - lbl.get_height()//2))
        pygame.display.flip()
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and hovered:
                return

# ══════════════════════════════════════════════════════════════════════════════
# SCREEN 0 — Name input
# ══════════════════════════════════════════════════════════════════════════════


def name_input_screen():
    name = ""
    cursor_visible = True
    cursor_timer = 0
    while True:
        screen.blit(STAGE_BGS["terrace"], (0, 0))
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "Final Cut", font_big,
                  YELLOW, WIDTH//2 - 280, HEIGHT//2 - 180)
        draw_text(screen, "Enter your name:", font_med,
                  WHITE, WIDTH//2 - 190, HEIGHT//2 - 80)
        box_w, box_h = 400, 55
        box_x = WIDTH//2 - box_w//2
        box_y = HEIGHT//2 - 20
        pygame.draw.rect(screen, (30, 30, 50),
                         (box_x, box_y, box_w, box_h), border_radius=8)
        pygame.draw.rect(screen, YELLOW, (box_x, box_y,
                         box_w, box_h), 2, border_radius=8)
        cursor_timer += clock.get_time()
        if cursor_timer > 500:
            cursor_visible = not cursor_visible
            cursor_timer = 0
        display_text = name + ("|" if cursor_visible else " ")
        screen.blit(font_big.render(display_text, True, WHITE),
                    (box_x + 14, box_y + 10))
        draw_text(screen, "Press ENTER to continue", font_small,
                  (180, 180, 180), WIDTH//2 - 120, HEIGHT//2 + 60)
        pygame.display.flip()
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and name.strip():
                    return name.strip()
                elif event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif len(name) < 16 and event.unicode.isprintable():
                    name += event.unicode

# ══════════════════════════════════════════════════════════════════════════════
# SCREEN 1 — Class selection
# ══════════════════════════════════════════════════════════════════════════════


def class_select_screen():
    classes = ["Warrior"]

    warrior_preview_anims = warrior_anims.copy()
    warrior_preview_anims["idle"] = dir_frames(_w_idle_rows, "down")

    previews = {
        "Warrior": Animator(warrior_preview_anims, default="idle", fps=8),
    }
    descriptions = {
        "Warrior": ["HP: 120  Stamina: 260", "Heavy sword fighter.", "High HP, strong attacks."],
    }
    CARD_W = DISPLAY_SIZE[0] + 20
    CARD_H = DISPLAY_SIZE[1] + 110
    GAP = 40
    total_w = CARD_W * 1
    start_x = WIDTH // 2 - total_w // 2
    card_y = HEIGHT // 2 - CARD_H // 2
    positions = {
        "Warrior": (start_x, card_y),
    }
    last_time = pygame.time.get_ticks()
    while True:
        now = pygame.time.get_ticks()
        dt = min(now - last_time, 50)  # cap so huge dt can't skip animations
        last_time = pygame.time.get_ticks()
        for p in previews.values():
            p.update(dt)
        screen.blit(STAGE_BGS["terrace"], (0, 0))
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "Final Cut", font_big,
                  YELLOW, WIDTH//2 - 280, 60)
        draw_text(screen, "Choose your class:",
                  font_med, WHITE, WIDTH//2 - 110, 110)
        mouse = pygame.mouse.get_pos()
        for cls in classes:
            cx, cy = positions[cls]
            frame = previews[cls].get_frame()
            _, ih = frame.get_size()
            card_x, card_y2, card_w, card_h = cx, cy, CARD_W, CARD_H
            is_hovered = card_x < mouse[0] < card_x + \
                card_w and card_y2 < mouse[1] < card_y2+card_h
            draw_panel(screen, card_x, card_y2, card_w, card_h)
            if is_hovered:
                pygame.draw.rect(
                    screen, YELLOW, (card_x, card_y2, card_w, card_h), 2, border_radius=6)
            screen.blit(frame, (cx + 10, cy + 10))
            lbl = font_med.render(cls, True, YELLOW if is_hovered else WHITE)
            screen.blit(
                lbl, (cx + CARD_W//2 - lbl.get_width()//2, cy + ih + 14))
            for di, line in enumerate(descriptions[cls]):
                dl = font_small.render(line, True, (200, 200, 200))
                screen.blit(dl, (cx + CARD_W//2 - dl.get_width() //
                            2, cy + ih + 36 + di * 18))
        draw_text(screen, "Click a class to begin", font_small,
                  (180, 180, 180), WIDTH//2-100, HEIGHT-50)
        pygame.display.flip()
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                for cls in classes:
                    cx, cy = positions[cls]
                    if cx < mouse[0] < cx+CARD_W and cy < mouse[1] < cy+CARD_H:
                        return cls
# ══════════════════════════════════════════════════════════════════════════════
# SCREEN 2 — Stage fight
# ══════════════════════════════════════════════════════════════════════════════


def spawn_enemies(stage):
    enemies = []
    mult = stage.get("wave_mult", 1.0)
    slots = [
        (WIDTH - 750, HEIGHT - 620),
        (WIDTH - 520, HEIGHT - 500),
        (WIDTH - 750, HEIGHT - 350),
    ]
    for i, etype in enumerate(stage["enemies"]):
        cfg = ENEMY_TYPES[etype]
        sx, sy = slots[i % len(slots)]
        sx += random.randint(-30, 30)
        sy += random.randint(-30, 30)
        e = Enemy(etype, sx, sy)
        e.set_stats(int(cfg["hp"] * mult),
                    (int(cfg["dmg"][0] * mult), int(cfg["dmg"][1] * mult)))
        enemies.append(e)
    return enemies


def stage_screen(hero_class, hero_name, stage_idx):
    stage = STAGES[stage_idx]
    bg_img = STAGE_BGS[stage["bg"]]

    stats = CLASS_STATS[hero_class]
    hero_hp = stats["health"]
    hero_max_hp = stats["health"]
    stamina = stats["stamina"]
    max_stamina = stamina

    ATTACK_COOLDOWN = 800
    RUN_ATK_COOLDOWN = 1200
    ATTACK_RANGE = 170
    last_attack_time = 0
    last_run_atk_time = 0

    direction = "right"
    anim = Animator(warrior_anims.copy(), default="idle", fps=8)
    idle_rows, walk_rows, run_rows = _w_idle_rows, _w_walk_rows, _w_run_rows
    atk_rows, run_atk_rows = _w_atk_rows,  _w_run_atk_rows
    walk_atk_rows = _w_walk_atk_rows
    death_rows = _w_death_rows
    has_run_attack = True

    last_time = pygame.time.get_ticks()
    log = []

    def add_log(msg, color=WHITE):
        log.append((msg, color))
        if len(log) > 5:
            log.pop(0)

    def play_dir(anim_name, rows_or_frames, one_shot=False, force=False, fps=None):
        frames = dir_frames(rows_or_frames, direction)
        anim.play(anim_name, frames=frames,
                  one_shot=one_shot, force=force, fps=fps)

    state = {
        "hero_hp": hero_hp,
        "stamina": stamina,
        "result":  None,
        "shake":   0,
        "boss_spawned": False,
    }

    hero_pos = [120, HEIGHT - 450]
    enemies = spawn_enemies(stage)
    projectiles = []

    FEET_OFFSET = {
        "Warrior": 115,
    }
    TOP_BORDER_Y = HEIGHT - 700
    WALK_SPEED = 3
    RUN_SPEED = 5

    def hero_center():
        return (hero_pos[0] + DISPLAY_SIZE[0] / 2, hero_pos[1] + DISPLAY_SIZE[1] / 2)

    def hurt_hero(dmg):
        if state["result"]:
            return
        state["hero_hp"] -= dmg
        state["shake"] = 6
        add_log(f"Hit for {dmg}!", RED)
        if state["hero_hp"] <= 0:
            state["hero_hp"] = 0
            state["result"] = "lose"

    def do_attack(is_run_atk, is_moving, is_sprinting):
        nonlocal last_attack_time, last_run_atk_time
        now = pygame.time.get_ticks()

        if is_run_atk and has_run_attack:
            if now - last_run_atk_time < RUN_ATK_COOLDOWN:
                return
            if state["stamina"] < 30:
                add_log("Not enough stamina!", YELLOW)
                return
            state["stamina"] = max(0, state["stamina"] - 30)
            dmg = random.randint(60, 100)
            last_run_atk_time = now
            anim_name = "run_attack"
            rows = run_atk_rows
        elif is_moving and not is_sprinting:
            if now - last_attack_time < ATTACK_COOLDOWN:
                return
            dmg = random.randint(15, 40)
            last_attack_time = now
            anim_name = "walk_attack"
            rows = walk_atk_rows
        else:
            if now - last_attack_time < ATTACK_COOLDOWN:
                return
            dmg = random.randint(15, 40)
            last_attack_time = now
            anim_name = "attack"
            rows = atk_rows

        play_dir(anim_name, rows, one_shot=True, force=True)
        resolve_attack_hit(dmg)

    def resolve_attack_hit(dmg):
        hx, hy = hero_center()
        hit_any = False
        for e in enemies:
            if e.dead:
                continue
            ex, ey = e.center()
            dist = ((ex - hx) ** 2 + (ey - hy) ** 2) ** 0.5
            if dist <= ATTACK_RANGE:
                e.take_damage(dmg)
                hit_any = True
        state["shake"] = 8
        if hit_any:
            add_log(f"Attack! {dmg} dmg!", GREEN)
        else:
            add_log("Swing and a miss!", YELLOW)

    while True:
        now = pygame.time.get_ticks()
        dt = min(now - last_time, 50)
        last_time = now

        keys = pygame.key.get_pressed()
        sprinting = keys[pygame.K_LSHIFT] and state["stamina"] > 0
        speed = RUN_SPEED if sprinting else WALK_SPEED
        moving = False

        if not state["result"]:
            if keys[pygame.K_a]:
                hero_pos[0] = max(0, hero_pos[0] - speed)
                direction = "left"
                moving = True
            elif keys[pygame.K_d]:
                hero_pos[0] = min(WIDTH - DISPLAY_SIZE[0], hero_pos[0] + speed)
                direction = "right"
                moving = True
            if keys[pygame.K_w]:
                new_y = hero_pos[1] - speed
                if new_y + FEET_OFFSET[hero_class] < TOP_BORDER_Y:
                    new_y = TOP_BORDER_Y - FEET_OFFSET[hero_class]
                hero_pos[1] = new_y
                moving = True
                if not keys[pygame.K_a] and not keys[pygame.K_d]:
                    direction = "up"
            elif keys[pygame.K_s]:
                hero_pos[1] = min(
                    HEIGHT - FEET_OFFSET[hero_class], hero_pos[1] + speed)
                moving = True
                if not keys[pygame.K_a] and not keys[pygame.K_d]:
                    direction = "down"
            if sprinting and moving:
                state["stamina"] = max(0, state["stamina"] - 0.35)
            elif not sprinting:
                state["stamina"] = min(max_stamina, state["stamina"] + 0.03)

            def _spawn_projectile(enemy, target_center):
                ex, ey = enemy.center()
                dmg = random.randint(*enemy.dmg_range)
                projectiles.append(Projectile(
                    ex, ey, target_center[0], target_center[1], dmg))

            for e in enemies:
                others = [o.center()
                          for o in enemies if o is not e and not o.dead]
                e.update(dt, hero_center(), hurt_hero,
                         spawn_projectile=_spawn_projectile, other_positions=others)

            hx, hy = hero_center()
            for p in projectiles:
                p.update(dt)
                if p.alive:
                    dist = ((p.pos[0] - hx) ** 2 + (p.pos[1] - hy) ** 2) ** 0.5
                    if dist <= 50:
                        hurt_hero(p.dmg)
                        p.alive = False
            projectiles[:] = [p for p in projectiles if p.alive]

            if not state["result"] and enemies and all(e.dead and e.dead_done for e in enemies):
                boss_type = stage.get("boss")
                if boss_type and not state["boss_spawned"]:
                    boss_cfg = VAMPIRE_STATS if boss_type == "vampire" else ENEMY_TYPES[boss_type]
                    mult = stage.get("wave_mult", 1.0)
                    boss = Enemy(boss_type, WIDTH - 640, HEIGHT - 520)
                    boss.set_stats(int(boss_cfg["hp"] * mult),
                                   (int(boss_cfg["dmg"][0] * mult), int(boss_cfg["dmg"][1] * mult)))
                    boss.is_boss = True
                    enemies.append(boss)
                    state["boss_spawned"] = True
                    add_log("The Vampire emerges!", RED)
                else:
                    state["result"] = "cleared"

        # ── animation state machine ──
        if anim:
            anim.update(dt)

            if not anim.locked:
                if state["result"] == "lose":
                    if not state.get("death_played"):
                        play_dir("death", death_rows,
                                 one_shot=True, force=True)
                        state["death_played"] = True
                elif moving and sprinting:
                    play_dir("run",  run_rows,  one_shot=False)
                elif moving:
                    play_dir("walk", walk_rows, one_shot=False)
                else:
                    play_dir("idle", idle_rows, one_shot=False)

        ox = random.randint(-5, 5) if state["shake"] > 0 else 0
        oy = random.randint(-4, 4) if state["shake"] > 0 else 0
        if state["shake"] > 0:
            state["shake"] -= 1

        screen.fill((0, 0, 0))
        screen.blit(bg_img, (ox, oy))
        mouse = pygame.mouse.get_pos()

        # ── Enemies (back-to-front by y) ──
        for e in sorted(enemies, key=lambda e: e.pos[1]):
            e.draw(screen, ox, oy)

        # ── Projectiles ──
        for p in projectiles:
            p.draw(screen, ox, oy)

        # ── Hero ──
        hero_x = hero_pos[0] + ox
        hero_y = hero_pos[1] + oy
        screen.blit(anim.get_frame(), (hero_x, hero_y))
        name_w = font_small.size(hero_name)[0]
        draw_text(screen, hero_name, font_small, GREEN,
                  hero_x + DISPLAY_SIZE[0]//2 - name_w//2, hero_y + 40)

        # ── Stage name — top center ──
        stage_lbl = pygame.font.SysFont("Georgia", 20, italic=True).render(
            f"{stage['name']}  ({stage_idx + 1}/{len(STAGES)})", True, (210, 200, 180))
        screen.blit(stage_lbl, (WIDTH // 2 - stage_lbl.get_width() // 2, 20))

        # ── Boss HP bar — bottom center, Elden Ring style ──
        boss_enemy = next((e for e in enemies if e.is_boss), None)
        if boss_enemy is not None:
            boss_bar_w = 560
            boss_bar_x = WIDTH // 2 - boss_bar_w // 2
            boss_bar_y = HEIGHT - 90
            name_lbl = pygame.font.SysFont("Georgia", 22, italic=True).render(
                "VAMPIRE", True, (215, 195, 160))
            screen.blit(
                name_lbl, (WIDTH // 2 - name_lbl.get_width() // 2, boss_bar_y - 28))
            pygame.draw.rect(screen, (10, 10, 12),
                             (boss_bar_x, boss_bar_y, boss_bar_w, 10))
            fw = int(boss_bar_w * max(0, boss_enemy.hp) / boss_enemy.max_hp)
            pygame.draw.rect(screen, (150, 25, 35),
                             (boss_bar_x, boss_bar_y, fw, 10))
            pygame.draw.rect(screen, (120, 110, 90),
                             (boss_bar_x, boss_bar_y, boss_bar_w, 10), 1)

        # ── Portrait + bars top left ──
        P_SIZE = 80
        P_X, P_Y = 16, 16
        pygame.draw.rect(screen, (20, 20, 25), (P_X-2, P_Y-2,
                         P_SIZE+4, P_SIZE+4), border_radius=4)
        pygame.draw.rect(screen, (80, 80, 90), (P_X-2, P_Y-2,
                         P_SIZE+4, P_SIZE+4), 2, border_radius=4)
        portrait = portrait_imgs.get(hero_class)
        if portrait:
            screen.blit(portrait, (P_X, P_Y))

        BAR_X, BAR_W, BAR_H, BAR_GAP = P_X + P_SIZE + 10, 260, 12, 36

        def draw_hud_bar(x, y, w, h, val, max_val, color, label):
            pygame.draw.rect(screen, (15, 15, 15),
                             (x, y, w, h), border_radius=3)
            fill = int(w * max(0, val) / max_val)
            pygame.draw.rect(screen, color, (x, y, fill, h), border_radius=3)
            pygame.draw.rect(screen, (min(color[0]+60, 255), min(color[1]+60, 255), min(color[2]+60, 255)),
                             (x, y, fill, h//3), border_radius=3)
            pygame.draw.rect(screen, (70, 70, 80),
                             (x, y, w, h), 1, border_radius=3)
            lbl = font_small.render(
                f"{label}  {max(0, int(val))}/{max_val}", True, (200, 200, 200))
            screen.blit(lbl, (x, y - 16))

        draw_hud_bar(BAR_X, P_Y+18,         BAR_W, BAR_H,
                     state["hero_hp"],      hero_max_hp, (180, 40, 40),  "HP")
        draw_hud_bar(BAR_X, P_Y+18+BAR_GAP, BAR_W, BAR_H,
                     int(state["stamina"]), max_stamina, (40, 160, 200), "Stamina")

        # ── Low stamina warning ──
        if state["stamina"] <= 10:
            draw_text(screen, "LOW STAMINA — press R to recover!",
                      font_small, YELLOW, 16, P_Y + P_SIZE + 10)

        # ── Result overlay ──
        if state["result"]:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))
            if state["result"] == "cleared":
                draw_text(screen, "STAGE CLEAR!",
                          font_big, YELLOW, WIDTH//2-110,  HEIGHT//2-30)
                if stage_idx + 1 < len(STAGES):
                    draw_text(screen, "Press ENTER to continue",
                              font_med, WHITE,  WIDTH//2-160, HEIGHT//2+20)
                else:
                    draw_text(screen, "You cleared every stage!",
                              font_med, WHITE,  WIDTH//2-160, HEIGHT//2+20)
                    draw_text(screen, "Press ENTER to finish",
                              font_small, (180, 180, 180), WIDTH//2-100, HEIGHT//2+50)
            else:
                draw_text(screen, "DEFEATED...",
                          font_big, RED,   WIDTH//2-90,  HEIGHT//2-30)
                draw_text(screen, "Press ENTER to retry the stage",
                          font_med, WHITE, WIDTH//2-190, HEIGHT//2+20)
            draw_text(screen, "Press ESC for menu", font_small,
                      (180, 180, 180), WIDTH//2-80, HEIGHT//2+70)

        pygame.display.flip()
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    choice = pause_menu()
                    if choice == "Exit Game":
                        pygame.quit()
                        sys.exit()
                    elif choice == "Options":
                        options_menu()
                    elif choice == "Change Class":
                        return "change_class"
                if event.key == pygame.K_r and not state["result"]:
                    state["stamina"] = min(max_stamina, state["stamina"] + 60)
                if event.key == pygame.K_RETURN and state["result"] == "cleared":
                    return "next"
                if event.key == pygame.K_RETURN and state["result"] == "lose":
                    return "retry"
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1 and not state["result"]:
                    do_attack(is_run_atk=keys[pygame.K_LSHIFT],
                              is_moving=moving, is_sprinting=sprinting)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
hero_name = name_input_screen()
chosen_class = class_select_screen()
stage_idx = 0
while True:
    result = stage_screen(chosen_class, hero_name, stage_idx)
    if result == "change_class":
        chosen_class = class_select_screen()
    elif result == "retry":
        continue
    elif result == "next":
        stage_idx += 1
        if stage_idx >= len(STAGES):
            break
    else:
        break
pygame.quit()
