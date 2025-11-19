import pygame
import random
import sys
import os

# ---------- Paths / Base dir ----------
# So sounds always load from the same folder as this file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------- Global Settings ----------
WIDTH, HEIGHT = 900, 450
FPS = 60

# Base speeds for difficulty
SCROLL_SPEED = 320  # will be overridden per difficulty
SCROLL_SPEED_NORMAL = 320
SCROLL_SPEED_HARD = 450

# Ground and ceiling lines where player runs
GROUND_LINE_Y = HEIGHT - 90
CEILING_LINE_Y = 80

PLAYER_W, PLAYER_H = 40, 70
PLAYER_X = 200  # fixed x for the player

# Buttons (static rects)
# (فقط همین‌جا y را از 10 به 120 تغییر دادیم که زیر Sound باشد)
MENU_BTN_RECT = pygame.Rect(10, 120, 100, 32)
SPLASH_START_RECT = pygame.Rect(WIDTH // 2 - 130, HEIGHT // 2 - 30, 260, 60)

# Themes
THEMES = [
    {
        "name": "Classic Green",
        "bg": (200, 244, 210),
        "ground": (120, 80, 40),
        "ceiling": (120, 80, 40),
        "player": (30, 144, 255),
        "obstacle": (231, 76, 60),
        "text": (20, 20, 20),
    },
    {
        "name": "Night Mode",
        "bg": (10, 10, 30),
        "ground": (40, 40, 90),
        "ceiling": (40, 40, 90),
        "player": (241, 196, 15),
        "obstacle": (231, 76, 60),
        "text": (240, 240, 240),
    },
    {
        "name": "Desert Dunes",
        "bg": (245, 222, 179),
        "ground": (210, 180, 140),
        "ceiling": (210, 180, 140),
        "player": (46, 204, 113),
        "obstacle": (142, 68, 173),
        "text": (50, 30, 10),
    },
]

current_theme_index = 0

BG_COLOR = (0, 0, 0)
GROUND_COLOR = (0, 0, 0)
CEILING_COLOR = (0, 0, 0)
PLAYER_COLOR = (0, 0, 0)
OBSTACLE_COLOR = (0, 0, 0)
TEXT_COLOR = (255, 255, 255)

# Sounds (global, set inside main)
flip_sound = None
hit_sound = None
sound_enabled = True  # for mute/unmute


def apply_theme(index):
    global current_theme_index, BG_COLOR, GROUND_COLOR, CEILING_COLOR
    global PLAYER_COLOR, OBSTACLE_COLOR, TEXT_COLOR

    current_theme_index = index % len(THEMES)
    theme = THEMES[current_theme_index]
    BG_COLOR = theme["bg"]
    GROUND_COLOR = theme["ground"]
    CEILING_COLOR = theme["ceiling"]
    PLAYER_COLOR = theme["player"]
    OBSTACLE_COLOR = theme["obstacle"]
    TEXT_COLOR = theme["text"]


def lane_y(mode, h):
    """Return y position for given lane ('ground' or 'ceiling') for a sprite of height h."""
    if mode == "ground":
        return GROUND_LINE_Y - h
    else:
        return CEILING_LINE_Y


def play_sound(snd):
    """Play a sound only if sound is enabled and sound is loaded."""
    if sound_enabled and snd:
        snd.play()


# ---------- Player ----------
class Player:
    def __init__(self):
        self.x = PLAYER_X
        self.w = PLAYER_W
        self.h = PLAYER_H
        self.mode = "ground"  # 'ground' or 'ceiling'
        self.y = lane_y(self.mode, self.h)

        # Flip animation
        self.animating = False
        self.anim_time = 0.0
        self.anim_duration = 0.18  # seconds
        self.anim_start_y = self.y
        self.anim_target_y = self.y

        self.alive = True

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), int(self.w), int(self.h))

    def start_flip_animation(self):
        self.animating = True
        self.anim_time = 0.0
        self.anim_start_y = self.y
        self.anim_target_y = lane_y(self.mode, self.h)

    def toggle_mode(self):
        if not self.alive:
            return
        if self.animating:
            return  # ignore new flip while animating

        # change logical mode first (for collisions)
        if self.mode == "ground":
            self.mode = "ceiling"
        else:
            self.mode = "ground"

        # play flip sound if available
        play_sound(flip_sound)

        # start animation between current y and target y
        self.start_flip_animation()

    def update(self, dt):
        if self.animating:
            self.anim_time += dt
            t = max(0.0, min(1.0, self.anim_time / self.anim_duration))
            self.y = self.anim_start_y + (self.anim_target_y - self.anim_start_y) * t
            if t >= 1.0:
                self.animating = False
                self.y = self.anim_target_y

    def draw_human(self, surf):
        r = self.rect()

        # body
        body_top = r.y + 20
        body_bottom = r.y + self.h - 10
        body_x = r.centerx

        # head
        head_radius = 12
        head_center = (body_x, r.y + head_radius + 2)

        # torso
        pygame.draw.line(surf, PLAYER_COLOR, (body_x, body_top), (body_x, body_bottom - 20), 4)

        # arms
        arm_y = body_top + 12
        pygame.draw.line(surf, PLAYER_COLOR, (body_x, arm_y), (body_x - 16, arm_y + 8), 4)
        pygame.draw.line(surf, PLAYER_COLOR, (body_x, arm_y), (body_x + 16, arm_y + 8), 4)

        # legs
        leg_start = body_bottom - 20
        pygame.draw.line(surf, PLAYER_COLOR, (body_x, leg_start), (body_x - 10, body_bottom), 4)
        pygame.draw.line(surf, PLAYER_COLOR, (body_x, leg_start), (body_x + 10, body_bottom), 4)

        # head
        pygame.draw.circle(surf, PLAYER_COLOR, head_center, head_radius)

        # small crown
        crown_y = head_center[1] - head_radius - 4
        cw = 20
        cx = body_x - cw // 2
        pygame.draw.polygon(
            surf,
            (255, 215, 0),
            [
                (cx, crown_y + 10),
                (cx + cw * 0.2, crown_y),
                (cx + cw * 0.4, crown_y + 10),
                (cx + cw * 0.6, crown_y),
                (cx + cw * 0.8, crown_y + 10),
                (cx + cw, crown_y + 2),
                (cx + cw, crown_y + 14),
                (cx, crown_y + 14),
            ],
        )

    def draw(self, surf):
        self.draw_human(surf)


# ---------- Obstacle ----------
class Obstacle:
    def __init__(self, x, lane, width, height):
        # lane: "ground" or "ceiling"
        self.x = x
        self.lane = lane
        self.w = width
        self.h = height

        if lane == "ground":
            self.y = GROUND_LINE_Y - self.h
        else:
            self.y = CEILING_LINE_Y

    def update(self, dt):
        self.x -= SCROLL_SPEED * dt

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), int(self.w), int(self.h))

    def draw(self, surf):
        pygame.draw.rect(surf, OBSTACLE_COLOR, self.rect())


# ---------- Helpers for sound ----------
def load_sound_safe(candidates):
    """
    Try to load a sound from a list of filenames (relative to BASE_DIR).
    Return pygame.mixer.Sound or None.
    """
    for name in candidates:
        path = os.path.join(BASE_DIR, name)
        if os.path.exists(path):
            try:
                return pygame.mixer.Sound(path)
            except pygame.error:
                continue
    return None


# ---------- Main ----------
def main():
    global flip_sound, hit_sound, SCROLL_SPEED, sound_enabled

    pygame.init()

    # Try to initialize mixer + load sounds (optional)
    try:
        pygame.mixer.init()
        # softer flip first, then normal flip
        flip_sound = load_sound_safe(["flip_soft.wav", "flip.wav"])
        # multiple hit variations
        hit_sound = load_sound_safe(
            ["hit_heavy.wav", "hit_medium.wav", "hit_soft.wav", "hit_crisp.wav", "hit.wav"]
        )
    except pygame.error:
        flip_sound = None
        hit_sound = None

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Gravity Flip Runner")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 26)
    small_font = pygame.font.SysFont("Arial", 20)

    apply_theme(0)

    # game state
    state = "SPLASH"  # SPLASH, MENU, PLAYING, GAME_OVER, THEME
    menu_options = ["Start Game", "Hard Mode", "Select Theme", "Sound", "Exit"]
    selected_menu_index = 0

    theme_selected_index = current_theme_index

    last_score = 0.0
    best_score = 0.0

    player = None
    obstacles = []
    score_time = 0.0
    spawn_timer = 0.0

    # spawn interval ranges (changes with difficulty)
    spawn_interval_min = 0.9
    spawn_interval_max = 1.6
    spawn_interval = 1.2

    difficulty = "normal"  # "normal" or "hard"

    running = True

    def reset_game():
        nonlocal player, obstacles, score_time, spawn_timer
        nonlocal spawn_interval, spawn_interval_min, spawn_interval_max
        global SCROLL_SPEED, SCROLL_SPEED_NORMAL, SCROLL_SPEED_HARD

        player = Player()
        obstacles = []
        score_time = 0.0
        spawn_timer = 0.0

        # difficulty setup
        if difficulty == "normal":
            SCROLL_SPEED = SCROLL_SPEED_NORMAL
            spawn_interval_min, spawn_interval_max = 0.9, 1.6
        else:  # hard
            SCROLL_SPEED = SCROLL_SPEED_HARD
            spawn_interval_min, spawn_interval_max = 0.5, 1.1

        spawn_interval = random.uniform(spawn_interval_min, spawn_interval_max)

    def spawn_obstacle():
        lane = random.choice(["ground", "ceiling"])
        width = random.randint(40, 80)
        height = random.randint(40, 100)
        x = WIDTH + random.randint(0, 100)
        obstacles.append(Obstacle(x, lane, width, height))

    def draw_menu_button(surf):
        pygame.draw.rect(surf, TEXT_COLOR, MENU_BTN_RECT, 2)
        label = small_font.render("Menu", True, TEXT_COLOR)
        surf.blit(label, (MENU_BTN_RECT.x + 18, MENU_BTN_RECT.y + 7))

    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # ----- mouse clicks for Menu button (global) -----
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                # Menu button (in all states except MENU)
                if state != "MENU" and MENU_BTN_RECT.collidepoint(mx, my):
                    if state == "PLAYING":
                        last_score = score_time
                        if score_time > best_score:
                            best_score = score_time
                    state = "MENU"

                # Splash start button
                if state == "SPLASH" and SPLASH_START_RECT.collidepoint(mx, my):
                    difficulty = "normal"
                    reset_game()
                    state = "PLAYING"

            # ----- events by state -----
            if state == "SPLASH":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        difficulty = "normal"
                        reset_game()
                        state = "PLAYING"
                    elif event.key == pygame.K_ESCAPE:
                        state = "MENU"

            elif state == "MENU":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        selected_menu_index = (selected_menu_index - 1) % len(menu_options)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        selected_menu_index = (selected_menu_index + 1) % len(menu_options)
                    elif event.key == pygame.K_ESCAPE:
                        state = "SPLASH"
                    elif event.key == pygame.K_RETURN:
                        option = menu_options[selected_menu_index]
                        if option == "Start Game":
                            difficulty = "normal"
                            reset_game()
                            state = "PLAYING"
                        elif option == "Hard Mode":
                            difficulty = "hard"
                            reset_game()
                            state = "PLAYING"
                        elif option == "Select Theme":
                            theme_selected_index = current_theme_index
                            state = "THEME"
                        elif option == "Sound":
                            sound_enabled = not sound_enabled
                        elif option == "Exit":
                            running = False

            elif state == "THEME":
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        theme_selected_index = (theme_selected_index - 1) % len(THEMES)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        theme_selected_index = (theme_selected_index + 1) % len(THEMES)
                    elif event.key == pygame.K_RETURN:
                        apply_theme(theme_selected_index)
                        state = "MENU"
                    elif event.key == pygame.K_ESCAPE:
                        state = "MENU"

            elif state == "PLAYING":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        player.toggle_mode()

            elif state == "GAME_OVER":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r:
                        reset_game()
                        state = "PLAYING"
                    elif event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                        state = "MENU"

        # ESC to menu while playing (keyboard)
        if state == "PLAYING":
            keys = pygame.key.get_pressed()
            if keys[pygame.K_ESCAPE]:
                last_score = score_time
                if score_time > best_score:
                    best_score = score_time
                state = "MENU"

        # ----- logic by state -----
        if state == "PLAYING":
            # difficulty: increase speed slightly over time (especially in hard mode)
            if difficulty == "hard":
                SCROLL_SPEED = SCROLL_SPEED_HARD + score_time * 10
            else:
                SCROLL_SPEED = SCROLL_SPEED_NORMAL + score_time * 3

            spawn_timer += dt
            if spawn_timer >= spawn_interval:
                spawn_obstacle()
                spawn_timer = 0.0
                spawn_interval = random.uniform(spawn_interval_min, spawn_interval_max)

            for ob in obstacles:
                ob.update(dt)
            obstacles = [ob for ob in obstacles if ob.x + ob.w > -50]

            if player.alive:
                score_time += dt
                player.update(dt)

            if player.alive:
                pr = player.rect()
                for ob in obstacles:
                    # only die if obstacle is in same lane and rectangle overlaps
                    if pr.colliderect(ob.rect()) and player.mode == ob.lane:
                        player.alive = False
                        last_score = score_time
                        if score_time > best_score:
                            best_score = score_time
                        # play hit sound
                        play_sound(hit_sound)
                        state = "GAME_OVER"
                        break

        # ----- drawing -----
        screen.fill(BG_COLOR)

        # ground & ceiling lines
        pygame.draw.rect(screen, CEILING_COLOR, (0, CEILING_LINE_Y - 10, WIDTH, 10))
        pygame.draw.rect(screen, GROUND_COLOR, (0, GROUND_LINE_Y, WIDTH, 10))

        # draw Menu button in all states except MENU
        if state != "MENU":
            draw_menu_button(screen)

        if state in ("PLAYING", "GAME_OVER"):
            for ob in obstacles:
                ob.draw(screen)

            if player:
                player.draw(screen)

            # HUD
            score_text = font.render(f"Score: {int(score_time)}", True, TEXT_COLOR)
            screen.blit(score_text, (10, 10))

            theme_name = small_font.render(f"Theme: {THEMES[current_theme_index]['name']}", True, TEXT_COLOR)
            screen.blit(theme_name, (10, 40))

            mode_text = small_font.render(f"Mode: {difficulty.upper()}", True, TEXT_COLOR)
            screen.blit(mode_text, (10, 65))

            sound_text = small_font.render(f"Sound: {'ON' if sound_enabled else 'OFF'}", True, TEXT_COLOR)
            screen.blit(sound_text, (10, 90))

            hint = small_font.render("Space: Flip floor/ceiling | ESC: Menu", True, TEXT_COLOR)
            screen.blit(hint, (10, HEIGHT - 30))

            if state == "GAME_OVER":
                over_txt = font.render("Game Over!", True, (220, 40, 40))
                screen.blit(over_txt, (WIDTH // 2 - over_txt.get_width() // 2, HEIGHT // 2 - 60))
                info_txt = small_font.render("R: Restart  |  Enter / ESC: Menu", True, TEXT_COLOR)
                screen.blit(info_txt, (WIDTH // 2 - info_txt.get_width() // 2, HEIGHT // 2 - 20))

        elif state == "SPLASH":
            title = font.render("Gravity Flip Runner", True, TEXT_COLOR)
            screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 90))

            last_txt = small_font.render(f"Last Score: {int(last_score)}", True, TEXT_COLOR)
            best_txt = small_font.render(f"Best Score: {int(best_score)}", True, TEXT_COLOR)
            screen.blit(last_txt, (WIDTH // 2 - last_txt.get_width() // 2, 140))
            screen.blit(best_txt, (WIDTH // 2 - best_txt.get_width() // 2, 170))

            # Start button
            pygame.draw.rect(screen, TEXT_COLOR, SPLASH_START_RECT, 2)
            start_txt = font.render("Start Game", True, TEXT_COLOR)
            screen.blit(
                start_txt,
                (
                    SPLASH_START_RECT.centerx - start_txt.get_width() // 2,
                    SPLASH_START_RECT.centery - start_txt.get_height() // 2,
                ),
            )

            hint = small_font.render("Press Enter or Space, or click the button", True, TEXT_COLOR)
            screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 40))

        elif state == "MENU":
            title = font.render("Main Menu", True, TEXT_COLOR)
            screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 70))

            last_txt = small_font.render(f"Last Score: {int(last_score)}", True, TEXT_COLOR)
            best_txt = small_font.render(f"Best Score: {int(best_score)}", True, TEXT_COLOR)
            screen.blit(last_txt, (WIDTH // 2 - last_txt.get_width() // 2, 120))
            screen.blit(best_txt, (WIDTH // 2 - best_txt.get_width() // 2, 150))

            base_y = 180   # منو کمی بالاتر که به متن پایین نچسبد

            for i, option in enumerate(menu_options):
                label = option
                if option == "Sound":
                    label = f"Sound: {'ON' if sound_enabled else 'OFF'}"
                txt = font.render(label, True, TEXT_COLOR)
                x = WIDTH // 2 - txt.get_width() // 2
                y = base_y + i * 50
                is_sel = (i == selected_menu_index)
                if is_sel:
                    pygame.draw.rect(
                        screen,
                        TEXT_COLOR,
                        (x - 20, y - 5, txt.get_width() + 40, txt.get_height() + 10),
                        width=2,
                    )
                screen.blit(txt, (x, y))

            hint = small_font.render("Use ↑/↓ (or W/S) to move, Enter to select, ESC: Back", True, TEXT_COLOR)
            screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 40))

        elif state == "THEME":
            title = font.render("Select Theme", True, TEXT_COLOR)
            screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 70))

            base_y = 160
            for i, th in enumerate(THEMES):
                is_sel = (i == theme_selected_index)
                name = th["name"]
                color_sample = th["player"]
                txt = font.render(name, True, TEXT_COLOR)
                x = WIDTH // 2 - txt.get_width() // 2
                y = base_y + i * 60
                if is_sel:
                    pygame.draw.rect(
                        screen,
                        TEXT_COLOR,
                        (x - 20, y - 5, txt.get_width() + 40, txt.get_height() + 10),
                        width=2,
                    )
                screen.blit(txt, (x, y))
                pygame.draw.rect(screen, color_sample, (x - 50, y + 5, 20, 20))

            hint = small_font.render("↑/↓ to choose, Enter to apply, ESC to back", True, TEXT_COLOR)
            screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 40))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
