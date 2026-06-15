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

# ── Sprite sheet slicer — loads ALL rows as separate directional animations ───
# Row 0 = down, Row 1 = left, Row 2 = right, Row 3 = up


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

        return all_rows  # list of rows, each row = list of frames
    except Exception as e:
        print(f"FAILED to load {path}: {e}")
        surf = pygame.Surface(display_size, pygame.SRCALPHA)
        surf.fill((180, 60, 200, 200))
        return [[surf]]


def load_sheet(path, num_frames, display_size=(128, 128), cols=None):
    # returns only row 2 (right-facing) by default for non-directional use
    all_rows = load_sheet_all_rows(path, num_frames, display_size)
    if len(all_rows) >= 3:
        return all_rows[2]  # row 2 = facing right
    return all_rows[0] if all_rows else [pygame.Surface(display_size, pygame.SRCALPHA)]


# ── Load background + boss ────────────────────────────────────────────────────
bg_img = load_img("assets/terrace.png",    (WIDTH, HEIGHT))
boss_img = load_img("assets/Attack_000.png", (300, 300))

# ── Load Warrior (Swordsman) sprite sheets ────────────────────────────────────
# Format: (filename, num_frames)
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

DISPLAY_SIZE = (220, 220)   # how big to draw each frame on screen

warrior_anims = {}
for anim_name, (path, frames) in WARRIOR_SHEETS.items():
    warrior_anims[anim_name] = load_sheet(path, frames, DISPLAY_SIZE)

# ── Load directional walk rows ────────────────────────────────────────────────
_walk_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Walk_with_shadow.png", 6, DISPLAY_SIZE)
_idle_rows = load_sheet_all_rows(
    "assets/Swordsman_lvl3_Idle_with_shadow.png", 12, DISPLAY_SIZE)
print(f"Walk rows loaded: {len(_walk_rows)}")
print(f"Idle rows loaded: {len(_idle_rows)}")
for i, row in enumerate(_walk_rows):
    print(f"  Walk row {i}: {len(row)} frames")
# Row mapping discovered from debug: 0=down, 1=left, 2=right, 3=up
# If walking left shows right-facing, swap rows 1 and 2
walk_dir_frames = {
    "down":  _walk_rows[0],
    "right": _walk_rows[1],
    "left":  _walk_rows[2],
    "up":    _walk_rows[3],
}
idle_dir_frames = {
    "down":  _idle_rows[0],
    "right": _idle_rows[1],
    "left":  _idle_rows[2],
    "up":    _idle_rows[3],
}

# ── Fallback single images for Archer / Mage ─────────────────────────────────
archer_img = load_img("assets/archer.png", (160, 200))
mage_img = load_img("assets/mage.png",   (160, 200))

hero_imgs = {
    "Archer": archer_img,
    "Mage":   mage_img,
}

# ── Game data ─────────────────────────────────────────────────────────────────
CLASS_STATS = {
    "Archer":  dict(health=100, stamina=190, attack={
        "1": (15,  10, "Quick Arrow Shot"),
        "2": (50,  20, "Multi-Shot"),
        "3": (80,  40, "Power Shot"),
        "4": (120, 60, "Enchanted Crystal Arrow"),
    }),
    "Warrior": dict(health=120, stamina=250, attack={
        "1": (20,  20, "Quick Attack"),
        "2": (60,  30, "Heavy Swing"),
        "3": (90,  45, "Spin Slash"),
        "4": (150, 100, "Berserker Rage"),
    }),
    "Mage":    dict(health=80,  stamina=180, attack={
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
# Animator class — handles frame cycling for one character
# ══════════════════════════════════════════════════════════════════════════════


class Animator:
    def __init__(self, anims, default="idle", fps=8):
        self.anims = anims          # dict of name -> [frames]
        self.current = default        # current animation name
        self.frame_idx = 0             # which frame we're on
        self.fps = fps            # frames per second for animation
        self.timer = 0             # ms accumulator
        self.one_shot = False         # if True, play once then go back to idle
        self.done = False         # True when one-shot finished

    def play(self, name, one_shot=False):
        if self.current != name:
            self.current = name
            self.frame_idx = 0
            self.timer = 0
            self.one_shot = one_shot
            self.done = False

    def update(self, dt):
        """dt = milliseconds since last frame"""
        frames = self.anims.get(self.current, list(self.anims.values())[0])
        self.timer += dt
        ms_per_frame = 1000 / self.fps
        if self.timer >= ms_per_frame:
            self.timer -= ms_per_frame
            self.frame_idx += 1
            if self.frame_idx >= len(frames):
                if self.one_shot:
                    self.frame_idx = len(frames) - 1   # hold last frame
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

        # input box
        box_w, box_h = 400, 55
        box_x = WIDTH//2 - box_w//2
        box_y = HEIGHT//2 - 20
        pygame.draw.rect(screen, (30, 30, 50),
                         (box_x, box_y, box_w, box_h), border_radius=8)
        pygame.draw.rect(screen, YELLOW, (box_x, box_y,
                         box_w, box_h), 2, border_radius=8)

        # blinking cursor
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

    # Idle animator just for Warrior preview card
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

            if cls == "Warrior":
                frame = warrior_preview.get_frame()
                iw, ih = frame.get_size()
            else:
                frame = hero_imgs[cls]
                iw, ih = frame.get_size()

            card_x = cx - 10
            card_y = cy - 10
            card_w = iw + 20
            card_h = ih + 40
            is_hovered = card_x < mouse[0] < card_x + \
                card_w and card_y < mouse[1] < card_y + card_h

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
                    if cls == "Warrior":
                        iw, ih = DISPLAY_SIZE
                    else:
                        iw, ih = hero_imgs[cls].get_size()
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
    stamina = stats["stamina"]
    max_stamina = stats["stamina"]
    attacks = stats["attack"]

    boss_hp = BOSS_MAX_HP
    boss_name = "Elden Lord"

    log = []
    result = None
    shake = 0

    # Button layout
    btn_w, btn_h = 340, 38
    btn_x = 20
    btn_ys = [HEIGHT - 180 + i * 44 for i in range(4)]

    # ── Animator (only for Warrior) ──
    anim = None
    if hero_class == "Warrior":
        anim = Animator(warrior_anims, default="idle", fps=8)

    last_time = pygame.time.get_ticks()

    def add_log(msg, color=WHITE):
        log.append((msg, color))
        if len(log) > 5:
            log.pop(0)

    def trigger_attack():
        nonlocal shake
        if anim:
            anim.play("attack", one_shot=True)
        shake = 6

    def trigger_hurt():
        if anim:
            anim.play("hurt", one_shot=True)

    def trigger_death():
        if anim:
            anim.play("death", one_shot=True)

    def do_attack(key):
        nonlocal boss_hp, hero_hp, result
        dmg, cost, name = attacks[key]
        if stamina < cost:
            add_log(f"Need {cost} stamina! (have {stamina})", YELLOW)
            return
        # deduct stamina (nonlocal)
        return dmg, cost, name

    def draw_attack_buttons(mouse):
        for key in ["1", "2", "3", "4"]:
            dmg, cost, name = attacks[key]
            i = int(key) - 1
            bx, by = btn_x, btn_ys[i]
            hovered = bx < mouse[0] < bx+btn_w and by < mouse[1] < by+btn_h
            enough = stamina >= cost
            col = (50, 80, 50) if enough else (60, 30, 30)
            if hovered and enough:
                col = (70, 110, 70)
            pygame.draw.rect(
                screen, col, (bx, by, btn_w, btn_h), border_radius=5)
            pygame.draw.rect(screen, (120, 180, 120) if enough else (120, 60, 60),
                             (bx, by, btn_w, btn_h), 1, border_radius=5)
            label = f"[{key}] {name}  ({dmg} dmg | {cost} sp)"
            draw_text(screen, label, font_small,
                      WHITE if enough else (140, 100, 100), bx+8, by+10, shadow=False)

    # reference so inner functions can mutate
    state = {"stamina": stamina, "hero_hp": hero_hp,
             "boss_hp": boss_hp, "result": None, "shake": 0,
             "facing_left": False, "direction": "right"}

    def handle_action(key):
        dmg, cost, name = attacks[key]
        if state["stamina"] < cost:
            add_log(f"Need {cost} stamina! (have {state['stamina']})", YELLOW)
            return
        state["stamina"] -= cost
        state["boss_hp"] = max(0, state["boss_hp"] - dmg)
        add_log(f"{name}: {dmg} dmg! Boss HP: {state['boss_hp']}", GREEN)
        trigger_attack()
        if state["boss_hp"] <= 0:
            state["result"] = "win"
        else:
            boss_dmg = random.randint(0, 30)
            state["hero_hp"] -= boss_dmg
            add_log(f"Boss hits you for {boss_dmg}!", RED)
            state["shake"] = 6
            if state["hero_hp"] <= 0:
                state["result"] = "lose"
                trigger_death()
            else:
                trigger_hurt()

    # ── Hero position (moveable) ──
    hero_pos = [120, HEIGHT - 420]
    SPEED = 3

    while True:
        now = pygame.time.get_ticks()
        dt = now - last_time
        last_time = now

        # ── WASD movement ──
        keys = pygame.key.get_pressed()
        moving = False
        direction = state["direction"]
        if not state["result"]:
            if keys[pygame.K_a]:
                hero_pos[0] = max(0, hero_pos[0] - SPEED)
                moving = True
                direction = "left"
            elif keys[pygame.K_d]:
                hero_pos[0] = min(WIDTH - 220, hero_pos[0] + SPEED)
                moving = True
                direction = "right"
            if keys[pygame.K_w]:
                hero_pos[1] = max(0, hero_pos[1] - SPEED)
                moving = True
                if not keys[pygame.K_a] and not keys[pygame.K_d]:
                    direction = "up"
            elif keys[pygame.K_s]:
                hero_pos[1] = min(HEIGHT - 220, hero_pos[1] + SPEED)
                moving = True
                if not keys[pygame.K_a] and not keys[pygame.K_d]:
                    direction = "down"
            state["direction"] = direction

        # ── update animator — pick correct directional frames ──
        if anim and hero_class == "Warrior":
            anim.update(dt)
            if anim.done:
                if state["result"] == "lose":
                    anim.play("death", one_shot=True)
                else:
                    # switch to correct idle direction
                    anim.frames = idle_dir_frames[state["direction"]]
                    anim.play("idle")
            elif anim.current not in ("attack", "hurt", "death"):
                if moving:
                    # swap to correct walk direction frames on the fly
                    anim.anims["walk"] = walk_dir_frames[state["direction"]]
                    anim.anims["idle"] = idle_dir_frames[state["direction"]]
                    anim.play("walk")
                else:
                    anim.anims["idle"] = idle_dir_frames[state["direction"]]
                    anim.play("idle")

        ox = random.randint(-4, 4) if state["shake"] > 0 else 0
        oy = random.randint(-3, 3) if state["shake"] > 0 else 0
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
            frame = anim.get_frame()
            screen.blit(frame, (hero_x, hero_y))
        else:
            img = hero_imgs[hero_class]
            if state["direction"] == "left":
                img = pygame.transform.flip(img, True, False)
            screen.blit(img, (hero_x, hero_y))
        name_w = font_small.size(hero_name)[0]
        draw_text(screen, hero_name, font_small, GREEN,
                  hero_x + DISPLAY_SIZE[0]//2 - name_w//2,
                  hero_y - 22)

        # ── Bars ──
        draw_bar(screen, 20, 30,  220, 14,
                 state["boss_hp"], BOSS_MAX_HP,  RED,   "Boss HP")
        draw_bar(screen, 20, 80,  220, 14,
                 state["hero_hp"], hero_max_hp,  GREEN, "Your HP")
        draw_bar(screen, 20, 130, 220, 14,
                 state["stamina"], max_stamina,  BLUE,  "Stamina")

        # ── Buttons ──
        draw_panel(screen, btn_x - 5, btn_ys[0] - 8, btn_w + 10, 4*44 + 4)
        draw_attack_buttons(mouse)

        # ── Stamina warning ──
        if state["stamina"] <= 0:
            draw_text(screen, "OUT OF STAMINA — press R to recover 40 sp",
                      font_small, YELLOW, 20, HEIGHT - 210)

        # ── Battle log ──
        log_x, log_y = 380, HEIGHT - 200
        draw_panel(screen, log_x, log_y, WIDTH - log_x - 10, 190)
        draw_text(screen, "Battle Log", font_small,
                  YELLOW, log_x+8, log_y+6, shadow=False)
        for li, (msg, col) in enumerate(log):
            draw_text(screen, msg, font_small, col, log_x +
                      8, log_y+28+li*30, shadow=False)

        # ── Result overlay ──
        if state["result"]:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))
            if state["result"] == "win":
                draw_text(screen, "VICTORY!",               font_big,
                          YELLOW, WIDTH//2-80,  HEIGHT//2-30)
                draw_text(screen, "You defeated the Elden Lord!",
                          font_med, WHITE, WIDTH//2-150, HEIGHT//2+20)
            else:
                draw_text(screen, "DEFEATED...",            font_big,
                          RED,    WIDTH//2-90,  HEIGHT//2-30)
                draw_text(screen, "The Elden Lord wins this day.",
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

                if event.key == pygame.K_r and state["stamina"] <= 0 and not state["result"]:
                    state["stamina"] = min(max_stamina, state["stamina"] + 40)
                    add_log("Recovered 40 stamina!", BLUE)
                    boss_dmg = random.randint(0, 30)
                    state["hero_hp"] -= boss_dmg
                    add_log(f"Boss hits you for {boss_dmg}!", RED)
                    if state["hero_hp"] <= 0:
                        state["result"] = "lose"
                        trigger_death()
                    else:
                        trigger_hurt()

                if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4) and not state["result"]:
                    handle_action(str(event.key - pygame.K_0))

            if event.type == pygame.MOUSEBUTTONDOWN and not state["result"]:
                for key in ["1", "2", "3", "4"]:
                    i = int(key) - 1
                    bx, by = btn_x, btn_ys[i]
                    if bx < mouse[0] < bx+btn_w and by < mouse[1] < by+btn_h:
                        handle_action(key)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
hero_name = name_input_screen()
chosen_class = class_select_screen()
boss_fight_screen(chosen_class, hero_name)
pygame.quit()
