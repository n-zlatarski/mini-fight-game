import pygame
import sys
import random

pygame.init()

# ── Window ────────────────────────────────────────────────────────────────────
WIDTH, HEIGHT = 1920, 1080
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Mini Fight Game")
clock = pygame.time.Clock()

# ── Fonts ─────────────────────────────────────────────────────────────────────
font_big = pygame.font.SysFont("Consolas", 28, bold=True)
font_med = pygame.font.SysFont("Consolas", 20)
font_small = pygame.font.SysFont("Consolas", 16)

# ── Colors ────────────────────────────────────────────────────────────────────
WHITE = (255, 255, 255)
BLACK = (0,   0,   0)
RED = (200, 40,  40)
GREEN = (50,  200, 80)
BLUE = (50,  120, 220)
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

# ── Sprite sheet slicer ───────────────────────────────────────────────────────


def load_sheet_all_rows(path, num_frames, display_size=(128, 128)):
    try:
        sheet = pygame.image.load(path).convert_alpha()
        sw, sh = sheet.get_size()
        frame_w = 64
        frame_h = 64
        cols_in_sheet = sw // frame_w
        rows_in_sheet = sh // frame_h
        print(f"Loaded {path} | grid={cols_in_sheet}x{rows_in_sheet}")
        all_rows = []
        for row in range(rows_in_sheet):
            frames = []
            count = 0
            for col in range(cols_in_sheet):
                if count >= num_frames:
                    break
                frame_surf = pygame.Surface(
                    (frame_w, frame_h), pygame.SRCALPHA)
                frame_surf.blit(sheet, (0, 0), pygame.Rect(
                    col * frame_w, row * frame_h, frame_w, frame_h))
                pixel_count = sum(
                    1 for x in range(0, frame_w, 4)
                    for y in range(0, frame_h, 4)
                    if frame_surf.get_at((x, y))[3] > 30
                )
                if pixel_count < 5:
                    count += 1
                    continue
                scaled = pygame.transform.scale(frame_surf, display_size)
                frames.append(scaled)
                count += 1
            if frames:
                all_rows.append(frames)
        return all_rows
    except Exception as e:
        print(f"FAILED to load {path}: {e}")
        surf = pygame.Surface(display_size, pygame.SRCALPHA)
        surf.fill((180, 60, 200, 200))
        return [[surf]]


def load_sheet(path, num_frames, display_size=(128, 128), cols=None):
    all_rows = load_sheet_all_rows(path, num_frames, display_size)
    if len(all_rows) >= 3:
        return all_rows[2]
    return all_rows[0] if all_rows else [pygame.Surface(display_size, pygame.SRCALPHA)]


# ── Assets ────────────────────────────────────────────────────────────────────
bg_img = load_img("assets/terrace.png",    (WIDTH, HEIGHT))
boss_img = load_img("assets/Attack_000.png", (300, 300))

WARRIOR_SHEETS = {
    "idle":        ("assets/Swordsman_lvl3_Idle_with_shadow.png",         12),
    "attack":      ("assets/Swordsman_lvl3_attack_with_shadow.png",        8),
    "hurt":        ("assets/Swordsman_lvl3_Hurt_with_shadow.png",          5),
    "death":       ("assets/Swordsman_lvl3_Death_with_shadow.png",         7),
    "run":         ("assets/Swordsman_lvl3_Run_with_shadow.png",           8),
    "run_attack":  ("assets/Swordsman_lvl3_Run_Attack_with_shadow.png",    8),
    "walk":        ("assets/Swordsman_lvl3_Walk_with_shadow.png",          6),
    "walk_attack": ("assets/Swordsman_lvl3_Walk_Attack_with_shadow.png",   6),
}

DISPLAY_SIZE = (220, 220)

warrior_anims = {}
for anim_name, (path, frames) in WARRIOR_SHEETS.items():
    warrior_anims[anim_name] = load_sheet(path, frames, DISPLAY_SIZE)

# ── Directional walk/run/idle rows ────────────────────────────────────────────
_walk_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Walk_with_shadow.png",       6,  DISPLAY_SIZE)
_idle_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Idle_with_shadow.png",       12, DISPLAY_SIZE)
_run_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Run_with_shadow.png",        8,  DISPLAY_SIZE)
_atk_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_attack_with_shadow.png",     8,  DISPLAY_SIZE)
_run_atk_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Run_Attack_with_shadow.png", 8,  DISPLAY_SIZE)
_hurt_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Hurt_with_shadow.png",       5,  DISPLAY_SIZE)
_death_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Death_with_shadow.png",      7,  DISPLAY_SIZE)


def dir_frames(rows, direction):
    """Pick the right row for a direction. Falls back to row 0 if not enough rows."""
    idx = {"down": 0, "right": 2, "left": 1, "up": 3}.get(direction, 0)
    if idx < len(rows):
        return rows[idx]
    return rows[0]


archer_img = load_img("assets/archer.png", (160, 200))
mage_img = load_img("assets/mage.png",   (160, 200))
hero_imgs = {"Archer": archer_img, "Mage": mage_img}

# ── Game data ─────────────────────────────────────────────────────────────────
CLASS_STATS = {
    "Archer":  dict(health=100, stamina=200, attack={
        "1": (15,  10, "Quick Arrow Shot"),
        "2": (50,  20, "Multi-Shot"),
        "3": (80,  40, "Power Shot"),
        "4": (120, 60, "Enchanted Crystal Arrow"),
    }),
    "Warrior": dict(health=120, stamina=260, attack={
        "1": (20,  20, "Quick Attack"),
        "2": (60,  30, "Heavy Swing"),
        "3": (90,  45, "Spin Slash"),
        "4": (150, 100, "Berserker Rage"),
    }),
    "Mage":    dict(health=80,  stamina=200, attack={
        "1": (15,  10, "Fireball"),
        "2": (40,  20, "Light Binding"),
        "3": (90,  20, "Lightning Bolt"),
        "4": (130, 70, "Final Spark"),
    }),
}
BOSS_MAX_HP = 500

# ── Helpers ───────────────────────────────────────────────────────────────────


def draw_bar(surf, x, y, w, h, val, max_val, color, label):
    pygame.draw.rect(surf, (60, 60, 60), (x, y, w, h), border_radius=4)
    fill = int(w * max(0, val) / max_val)
    pygame.draw.rect(surf, color, (x, y, fill, h), border_radius=4)
    pygame.draw.rect(surf, WHITE, (x, y, w, h), 1, border_radius=4)
    txt = font_small.render(f"{label}: {max(0, val)}/{max_val}", True, WHITE)
    surf.blit(txt, (x, y - 18))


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
        self.timer = 0
        self.one_shot = False
        self.done = False

    def play(self, name, frames=None, one_shot=False):
        # frames: override the frame list directly (for directional anims)
        if frames is not None:
            self.anims[name] = frames
        if self.current != name or frames is not None:
            self.current = name
            self.frame_idx = 0
            self.timer = 0
            self.one_shot = one_shot
            self.done = False

    def update(self, dt):
        frames = self.anims.get(self.current, list(self.anims.values())[0])
        self.timer += dt
        ms_per_frame = 1000 / self.fps
        if self.timer >= ms_per_frame:
            self.timer -= ms_per_frame
            self.frame_idx += 1
            if self.frame_idx >= len(frames):
                if self.one_shot:
                    self.frame_idx = len(frames) - 1
                    self.done = True
                else:
                    self.frame_idx = 0

    def get_frame(self):
        frames = self.anims.get(self.current, list(self.anims.values())[0])
        return frames[min(self.frame_idx, len(frames)-1)]

# ══════════════════════════════════════════════════════════════════════════════
# SCREEN 0 — Name input
# ══════════════════════════════════════════════════════════════════════════════


def name_input_screen():
    name = ""
    cursor_visible = True
    cursor_timer = 0
    while True:
        screen.blit(bg_img, (0, 0))
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "MINI FIGHT GAME", font_big,
                  YELLOW, WIDTH//2 - 180, HEIGHT//2 - 180)
        draw_text(screen, "Enter your name:", font_med,
                  WHITE, WIDTH//2 - 130, HEIGHT//2 - 80)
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
        name_surf = font_big.render(display_text, True, WHITE)
        screen.blit(name_surf, (box_x + 14, box_y + 10))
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
    classes = ["Archer", "Warrior", "Mage"]
    warrior_preview = Animator(warrior_anims, default="idle", fps=8)
    positions = {
        "Archer":  (WIDTH//2 - 260, HEIGHT//2 - 40),
        "Warrior": (WIDTH//2 - 80,  HEIGHT//2 - 40),
        "Mage":    (WIDTH//2 + 100, HEIGHT//2 - 40),
    }
    last_time = pygame.time.get_ticks()
    while True:
        now = pygame.time.get_ticks()
        dt = now - last_time
        last_time = now
        warrior_preview.update(dt)
        screen.blit(bg_img, (0, 0))
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))
        draw_text(screen, "MINI FIGHT GAME", font_big,
                  YELLOW, WIDTH//2 - 150, 60)
        draw_text(screen, "Choose your class:",
                  font_med, WHITE, WIDTH//2 - 110, 110)
        mouse = pygame.mouse.get_pos()
        for cls in classes:
            cx, cy = positions[cls]
            frame = warrior_preview.get_frame(
            ) if cls == "Warrior" else hero_imgs[cls]
            iw, ih = frame.get_size()
            card_x, card_y, card_w, card_h = cx-10, cy-10, iw+20, ih+40
            is_hovered = card_x < mouse[0] < card_x + \
                card_w and card_y < mouse[1] < card_y+card_h
            draw_panel(screen, card_x, card_y, card_w, card_h)
            if is_hovered:
                pygame.draw.rect(
                    screen, YELLOW, (card_x, card_y, card_w, card_h), 2, border_radius=6)
            screen.blit(frame, (cx, cy))
            lbl = font_med.render(cls, True, YELLOW if is_hovered else WHITE)
            screen.blit(lbl, (cx + iw//2 - lbl.get_width()//2, cy + ih + 6))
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
                    iw, ih = DISPLAY_SIZE if cls == "Warrior" else hero_imgs[cls].get_size(
                    )
                    card_x, card_y, card_w, card_h = cx-10, cy-10, iw+20, ih+40
                    if card_x < mouse[0] < card_x+card_w and card_y < mouse[1] < card_y+card_h:
                        return cls

# ══════════════════════════════════════════════════════════════════════════════
# SCREEN 2 — Boss fight
# ══════════════════════════════════════════════════════════════════════════════


def boss_fight_screen(hero_class, hero_name):
    stats = CLASS_STATS[hero_class]
    hero_hp = stats["health"]
    hero_max_hp = stats["health"]
    attacks = stats["attack"]

    boss_hp = BOSS_MAX_HP
    boss_name = "Elden Lord"

    log = []
    result = None
    shake = 0

    # ── attack cooldown ──
    ATTACK_COOLDOWN = 800   # ms between normal attacks
    RUN_ATK_COOLDOWN = 1200  # ms between run attacks
    last_attack_time = 0
    last_run_atk_time = 0

    # ── stamina for warrior (used for run attack cost) ──
    stamina = stats.get("stamina", 260)
    max_stamina = stamina

    # ── Animator ──
    anim = None
    direction = "right"
    if hero_class == "Warrior":
        anim = Animator(warrior_anims.copy(), default="idle", fps=8)

    last_time = pygame.time.get_ticks()

    def add_log(msg, color=WHITE):
        log.append((msg, color))
        if len(log) > 5:
            log.pop(0)

    def play_dir(anim_name, rows, one_shot=False):
        """Play a directional animation using the correct row for current direction."""
        if anim:
            frames = dir_frames(rows, direction)
            anim.play(anim_name, frames=frames, one_shot=one_shot)

    state = {
        "boss_hp":  boss_hp,
        "hero_hp":  hero_hp,
        "stamina":  stamina,
        "result":   None,
        "shake":    0,
    }

    hero_pos = [120, HEIGHT - 420]
    WALK_SPEED = 3
    RUN_SPEED = 6

    def do_attack(is_run_atk):
        nonlocal last_attack_time, last_run_atk_time, direction
        now = pygame.time.get_ticks()

        if is_run_atk:
            if now - last_run_atk_time < RUN_ATK_COOLDOWN:
                return
            if state["stamina"] < 30:
                add_log("Not enough stamina for run attack!", YELLOW)
                return
            state["stamina"] = max(0, state["stamina"] - 30)
            dmg = random.randint(60, 100)
            last_run_atk_time = now
            play_dir("run_attack", _run_atk_rows, one_shot=True)
            add_log(f"Run Attack! {dmg} dmg!", GREEN)
        else:
            if now - last_attack_time < ATTACK_COOLDOWN:
                return
            dmg = random.randint(15, 40)
            last_attack_time = now
            play_dir("attack", _atk_rows, one_shot=True)
            add_log(f"Attack! {dmg} dmg!", GREEN)

        state["boss_hp"] = max(0, state["boss_hp"] - dmg)
        state["shake"] = 8
        if state["boss_hp"] <= 0:
            state["result"] = "win"
            return

        boss_dmg = random.randint(0, 25)
        state["hero_hp"] -= boss_dmg
        add_log(f"Boss hits back for {boss_dmg}!", RED)
        if state["hero_hp"] <= 0:
            state["result"] = "lose"
            play_dir("death", _death_rows, one_shot=True)
        else:
            play_dir("hurt", _hurt_rows, one_shot=True)

    while True:
        now = pygame.time.get_ticks()
        dt = now - last_time
        last_time = now

        keys = pygame.key.get_pressed()
        sprinting = keys[pygame.K_LSHIFT]
        speed = RUN_SPEED if sprinting else WALK_SPEED
        moving = False

        if not state["result"]:
            prev_dir = direction
            if keys[pygame.K_a]:
                hero_pos[0] = max(0, hero_pos[0] - speed)
                direction = "left"
                moving = True
            elif keys[pygame.K_d]:
                hero_pos[0] = min(WIDTH - 220, hero_pos[0] + speed)
                direction = "right"
                moving = True
            if keys[pygame.K_w]:
                hero_pos[1] = max(0, hero_pos[1] - speed)
                moving = True
                if not keys[pygame.K_a] and not keys[pygame.K_d]:
                    direction = "up"
            elif keys[pygame.K_s]:
                hero_pos[1] = min(HEIGHT - 220, hero_pos[1] + speed)
                moving = True
                if not keys[pygame.K_a] and not keys[pygame.K_d]:
                    direction = "down"

            # stamina regen while not sprinting
            if not sprinting:
                state["stamina"] = min(max_stamina, state["stamina"] + 0.03)

        # ── animation state machine ──
        if anim:
            anim.update(dt)
            cur = anim.current
            # only override when not in a one-shot action
            if cur not in ("attack", "run_attack", "hurt", "death") or anim.done:
                if state["result"] == "lose":
                    if cur != "death":
                        play_dir("death", _death_rows, one_shot=True)
                elif moving and sprinting:
                    play_dir("run",  _run_rows,  one_shot=False)
                elif moving:
                    play_dir("walk", _walk_rows, one_shot=False)
                else:
                    play_dir("idle", _idle_rows, one_shot=False)

        # ── screen shake ──
        ox = random.randint(-5, 5) if state["shake"] > 0 else 0
        oy = random.randint(-4, 4) if state["shake"] > 0 else 0
        if state["shake"] > 0:
            state["shake"] -= 1

        screen.blit(bg_img, (ox, oy))
        mouse = pygame.mouse.get_pos()

        # ── Boss ──
        bx_pos = WIDTH - 400 + ox
        by_pos = HEIGHT - 500 + oy
        screen.blit(boss_img, (bx_pos, by_pos))
        draw_text(screen, boss_name, font_med, RED, bx_pos + 10, by_pos - 24)

        # ── Hero ──
        hero_x = hero_pos[0] + ox
        hero_y = hero_pos[1] + oy
        if hero_class == "Warrior" and anim:
            screen.blit(anim.get_frame(), (hero_x, hero_y))
        else:
            img = hero_imgs[hero_class]
            if direction == "left":
                img = pygame.transform.flip(img, True, False)
            screen.blit(img, (hero_x, hero_y))

        # name above hero, centered
        name_w = font_small.size(hero_name)[0]
        draw_text(screen, hero_name, font_small, GREEN,
                  hero_x + DISPLAY_SIZE[0]//2 - name_w//2, hero_y + 40)

        # ── HUD bars ──
        draw_bar(screen, 20, 50,  300, 18,
                 state["boss_hp"], BOSS_MAX_HP,  RED,   "Boss HP")
        draw_bar(screen, 20, 100, 300, 18,
                 state["hero_hp"], hero_max_hp,  GREEN, "Your HP")
        draw_bar(screen, 20, 150, 300, 18, int(
            state["stamina"]), max_stamina, BLUE, "Stamina")

        # ── Controls hint panel ──
        hint_x, hint_y = 20, HEIGHT - 160
        draw_panel(screen, hint_x, hint_y, 360, 140)
        draw_text(screen, "Controls", font_small, YELLOW,
                  hint_x+8, hint_y+8, shadow=False)
        draw_text(screen, "WASD       — Move",           font_small,
                  WHITE, hint_x+8, hint_y+32,  shadow=False)
        draw_text(screen, "LShift     — Sprint",         font_small,
                  WHITE, hint_x+8, hint_y+54,  shadow=False)
        draw_text(screen, "LClick     — Attack",         font_small,
                  WHITE, hint_x+8, hint_y+76,  shadow=False)
        draw_text(screen, "LShift+LClick — Run Attack",  font_small,
                  WHITE, hint_x+8, hint_y+98,  shadow=False)
        draw_text(screen, "R          — Recover stamina", font_small,
                  WHITE, hint_x+8, hint_y+120, shadow=False)

        # ── Battle log ──
        log_x, log_y = WIDTH - 500, HEIGHT - 220
        draw_panel(screen, log_x, log_y, 480, 200)
        draw_text(screen, "Battle Log", font_small,
                  YELLOW, log_x+8, log_y+6, shadow=False)
        for li, (msg, col) in enumerate(log):
            draw_text(screen, msg, font_small, col, log_x +
                      8, log_y+28+li*32, shadow=False)

        # ── Stamina warning ──
        if state["stamina"] <= 10:
            draw_text(screen, "LOW STAMINA — press R to recover!",
                      font_small, YELLOW, 20, HEIGHT - 200)

        # ── Result overlay ──
        if state["result"]:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))
            if state["result"] == "win":
                draw_text(screen, "VICTORY!",
                          font_big, YELLOW, WIDTH//2-80,  HEIGHT//2-30)
                draw_text(screen, "You defeated the Elden Lord!",
                          font_med, WHITE,  WIDTH//2-150, HEIGHT//2+20)
            else:
                draw_text(screen, "DEFEATED...",
                          font_big, RED,   WIDTH//2-90,  HEIGHT//2-30)
                draw_text(screen, "The Elden Lord has defeated you!",
                          font_med, WHITE, WIDTH//2-150, HEIGHT//2+20)
            draw_text(screen, "Press ESC to quit", font_small,
                      (180, 180, 180), WIDTH//2-80, HEIGHT//2+70)

        pygame.display.flip()
        clock.tick(60)

        # ── Events ──
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_r and not state["result"]:
                    state["stamina"] = min(max_stamina, state["stamina"] + 60)
                    add_log("Recovered stamina!", BLUE)
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1 and not state["result"]:  # left click
                    is_run = keys[pygame.K_LSHIFT]
                    do_attack(is_run_atk=is_run)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
hero_name = name_input_screen()
chosen_class = class_select_screen()
boss_fight_screen(chosen_class, hero_name)
pygame.quit()
