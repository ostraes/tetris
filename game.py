import pygame
import sys
import random

pygame.init()
pygame.joystick.init()

# ------------------- CONFIG -------------------
WIDTH, HEIGHT = 700, 720
GRID_SIZE = 30
COLS, ROWS = 10, 20
PLAY_WIDTH = COLS * GRID_SIZE
PLAY_HEIGHT = ROWS * GRID_SIZE
OFFSET_X = 200
OFFSET_Y = 60

FPS = 60
BG_COLOR = (10, 10, 20)
GRID_COLOR = (35, 35, 55)
NEON = (0, 255, 255)
FALL_SPEED = 0.6
SOFT_DROP_SPEED = 0.05

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Modern Neon Controller Tetris")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Segoe UI", 22)

# ---------------- CONTROLLER -----------------
if pygame.joystick.get_count() == 0:
    print("No controller detected")
    sys.exit()
joystick = pygame.joystick.Joystick(0)
joystick.init()

AXIS_L2 = 4
AXIS_R2 = 5

# ----------------- SHAPES -------------------
SHAPES = [
    [[1,1,1,1]],
    [[1,1],[1,1]],
    [[0,1,0],[1,1,1]],
    [[1,1,0],[0,1,1]],
    [[0,1,1],[1,1,0]],
    [[1,0,0],[1,1,1]],
    [[0,0,1],[1,1,1]]
]
COLORS = [
    (0,255,255),(255,255,0),(180,0,255),
    (0,255,0),(255,0,0),(0,120,255),(255,140,0)
]

# ---------------- PARTICLE -------------------
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.dx = random.uniform(-2,2)
        self.dy = random.uniform(-4,-1)
        self.life = 30
        self.color = color
    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.dy += 0.1
        self.life -= 1
    def draw(self):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), 3)

# ---------------- PIECE ----------------------
class Piece:
    def __init__(self, x, y, shape):
        self.x = x
        self.y = y
        self.shape = shape
        self.color = COLORS[SHAPES.index(shape)]  # assign once, rotation safe
    def rotate(self):
        self.shape = [list(row) for row in zip(*self.shape[::-1])]

# ---------------- GRID & VALIDATION ----------
def create_grid(locked):
    grid = [[None for _ in range(COLS)] for _ in range(ROWS)]
    for (x, y), color in locked.items():
        if y > -1:
            grid[y][x] = color
    return grid

def valid_space(piece, grid):
    for y, row in enumerate(piece.shape):
        for x, cell in enumerate(row):
            if cell:
                px = piece.x + x
                py = piece.y + y
                if px < 0 or px >= COLS or py >= ROWS:
                    return False
                if py >= 0 and grid[py][px] != None:
                    return False
    return True

def clear_rows(grid, locked):
    cleared_rows = []
    for y in range(ROWS-1, -1, -1):
        if None not in grid[y]:
            cleared_rows.append(y)
            for x in range(COLS):
                if (x,y) in locked:
                    del locked[(x,y)]
    if cleared_rows:
        for key in sorted(list(locked), key=lambda k: k[1])[::-1]:
            x, py = key
            shift = sum(1 for row in cleared_rows if row < py)
            if shift > 0:
                locked[(x, py + shift)] = locked.pop((x, py))
    return len(cleared_rows)

def ghost_position(piece, grid):
    ghost = Piece(piece.x, piece.y, [row[:] for row in piece.shape])
    while valid_space(ghost, grid):
        ghost.y += 1
    ghost.y -= 1
    return ghost

# ---------------- DRAWING -------------------
def draw_block(x, y, color, ghost=False):
    rect = (OFFSET_X + x * GRID_SIZE, OFFSET_Y + y * GRID_SIZE, GRID_SIZE-2, GRID_SIZE-2)
    if ghost:
        pygame.draw.rect(screen, (100,100,100), rect, 1)
    else:
        pygame.draw.rect(screen, color, rect, border_radius=6)

def draw_piece(piece):
    for y, row in enumerate(piece.shape):
        for x, cell in enumerate(row):
            if cell:
                draw_block(piece.x + x, piece.y + y, piece.color)

def draw_preview(piece, px, py):
    for y, row in enumerate(piece.shape):
        for x, cell in enumerate(row):
            if cell:
                pygame.draw.rect(screen, piece.color, (px + x*20, py + y*20, 18,18), border_radius=4)

def neon_rect(rect):
    pygame.draw.rect(screen, (30,30,50), rect)
    pygame.draw.rect(screen, NEON, rect, 2, border_radius=8)

# ----------------- GAME STATE -----------------
locked_positions = {}
particles = []
current_piece = Piece(3,0, random.choice(SHAPES))
next_piece = Piece(3,0, random.choice(SHAPES))
hold_piece = None
can_hold = True
fall_time = 0
soft_drop = False
score = 0
level = 1
lines = 0
game_over = False

# Input triggers
soft_drop_hat = False
soft_drop_axis = False
hard_drop_triggered = False
rotate_triggered = False

# ---------------- MAIN LOOP -----------------
def restart_game():
    global locked_positions, particles, current_piece, next_piece, hold_piece, can_hold, fall_time, soft_drop, score, level, lines, game_over
    locked_positions = {}
    particles = []
    current_piece = Piece(3,0, random.choice(SHAPES))
    next_piece = Piece(3,0, random.choice(SHAPES))
    hold_piece = None
    can_hold = True
    fall_time = 0
    soft_drop = False
    score = 0
    level = 1
    lines = 0
    game_over = False

def try_rotate(piece, grid):
    piece.rotate()
    if not valid_space(piece, grid):
        piece.x -= 1
        if not valid_space(piece, grid):
            piece.x += 2
            if not valid_space(piece, grid):
                piece.x -= 1
                for _ in range(3):
                    piece.rotate()  # rotate back

while True:
    dt = clock.tick(FPS)
    if not game_over:
        grid = create_grid(locked_positions)
        fall_time += dt
        speed = max(0.1, FALL_SPEED - (level*0.05))
        if soft_drop:
            speed = SOFT_DROP_SPEED
        if fall_time/1000 >= speed:
            fall_time = 0
            current_piece.y += 1
            if not valid_space(current_piece, grid):
                current_piece.y -= 1
                for y, row in enumerate(current_piece.shape):
                    for x, cell in enumerate(row):
                        if cell:
                            px = current_piece.x + x
                            py = current_piece.y + y
                            locked_positions[(px, py)] = current_piece.color
                            for _ in range(5):
                                particles.append(Particle(OFFSET_X + px*GRID_SIZE, OFFSET_Y + py*GRID_SIZE, current_piece.color))
                cleared = clear_rows(grid, locked_positions)
                if cleared:
                    score += cleared*100
                    lines += cleared
                    level = 1 + lines//10
                    grid = create_grid(locked_positions)  # update immediately
                current_piece = next_piece
                next_piece = Piece(3,0, random.choice(SHAPES))
                can_hold = True
                # Check game over
                for x in range(COLS):
                    if (x,0) in locked_positions:
                        game_over = True

    # ---------------- EVENTS -----------------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.JOYHATMOTION:
            hat = joystick.get_hat(0)
            soft_drop_hat = hat[1] == -1
            if not game_over:
                if hat[0] == -1:
                    current_piece.x -= 1
                    if not valid_space(current_piece, grid):
                        current_piece.x += 1
                if hat[0] == 1:
                    current_piece.x += 1
                    if not valid_space(current_piece, grid):
                        current_piece.x -= 1
                if hat[1] == 1 and not rotate_triggered:
                    try_rotate(current_piece, grid)
                    rotate_triggered = True
        if event.type == pygame.JOYBUTTONDOWN:
            if not game_over:
                if event.button == 4 and can_hold:  # L2
                    if hold_piece is None:
                        hold_piece = current_piece
                        current_piece = next_piece
                        next_piece = Piece(3,0, random.choice(SHAPES))
                    else:
                        hold_piece, current_piece = current_piece, hold_piece
                    current_piece.x = 3
                    current_piece.y = 0
                    can_hold = False
                if event.button == 5 and not hard_drop_triggered:  # R2 hard drop
                    while valid_space(current_piece, grid):
                        current_piece.y += 1
                    current_piece.y -= 1
                    hard_drop_triggered = True
            else:
                if event.button == 0:  # Restart
                    restart_game()
        if event.type == pygame.JOYBUTTONUP:
            soft_drop_hat = False
            hard_drop_triggered = False
            rotate_triggered = False
        if event.type == pygame.JOYAXISMOTION and not game_over:
            # L2 hold (alternative)
            if event.axis == AXIS_L2 and event.value > 0.5 and can_hold:
                if hold_piece is None:
                    hold_piece = current_piece
                    current_piece = next_piece
                    next_piece = Piece(3,0, random.choice(SHAPES))
                else:
                    hold_piece, current_piece = current_piece, hold_piece
                current_piece.x, current_piece.y = 3, 0
                can_hold = False
            # R2 hard drop
            if event.axis == AXIS_R2:
                if event.value > 0.5 and not hard_drop_triggered:
                    while valid_space(current_piece, grid):
                        current_piece.y += 1
                    current_piece.y -= 1
                    hard_drop_triggered = True
                elif event.value <= 0.5:
                    hard_drop_triggered = False

    # Right Stick Smooth Movement
    if not game_over:
        axis_x = joystick.get_axis(2)
        axis_y = joystick.get_axis(3)
        # Joystick up -> rotate (once per press)
        if axis_y < -0.6 and not rotate_triggered:
            try_rotate(current_piece, grid)
            rotate_triggered = True
        elif axis_y > -0.6:
            rotate_triggered = False
        # Joystick down -> soft drop
        soft_drop_axis = axis_y > 0.6
        soft_drop = soft_drop_hat or soft_drop_axis
        # Horizontal movement
        if axis_x < -0.6:
            current_piece.x -= 1
            if not valid_space(current_piece, grid):
                current_piece.x += 1
        if axis_x > 0.6:
            current_piece.x += 1
            if not valid_space(current_piece, grid):
                current_piece.x -= 1

    # ---------------- DRAWING -----------------
    screen.fill(BG_COLOR)
    neon_rect((OFFSET_X-6, OFFSET_Y-6, PLAY_WIDTH+12, PLAY_HEIGHT+12))
    for y in range(ROWS):
        for x in range(COLS):
            pygame.draw.rect(screen, GRID_COLOR, (OFFSET_X+x*GRID_SIZE, OFFSET_Y+y*GRID_SIZE, GRID_SIZE, GRID_SIZE), 1)
    for (x, y), color in locked_positions.items():
        draw_block(x, y, color)
    if not game_over:
        ghost = ghost_position(current_piece, grid)
        for y, row in enumerate(ghost.shape):
            for x, cell in enumerate(row):
                if cell:
                    draw_block(ghost.x + x, ghost.y + y, (120,120,120), True)
        draw_piece(current_piece)
    for p in particles[:]:
        p.update()
        p.draw()
        if p.life <= 0:
            particles.remove(p)
    neon_rect((40,120,120,120))
    neon_rect((540,120,120,120))
    if hold_piece:
        draw_preview(hold_piece, 60, 150)
    draw_preview(next_piece, 560, 150)
    screen.blit(font.render("HOLD", True, (200,200,255)), (65,125))
    screen.blit(font.render("NEXT", True, (200,200,255)), (565,125))
    screen.blit(font.render(f"Score: {score}", True, (220,220,255)), (40,20))
    screen.blit(font.render(f"Level: {level}", True, (220,220,255)), (260,20))
    if game_over:
        go_text = font.render("GAME OVER! Press [A] to Restart", True, (255,50,50))
        screen.blit(go_text, (WIDTH//2 - go_text.get_width()//2, HEIGHT//2 - 20))
    pygame.display.update()