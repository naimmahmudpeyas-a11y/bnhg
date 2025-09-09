import OpenGL.GL as GL
import OpenGL.GLUT as GLUT
import random, time, math

WIN_W, WIN_H = 800, 600

CATCHER_W = 80
CATCHER_H = 30
CATCHER_Y = 50
CATCHER_SPEED = 300

DIAMOND_SIZE = 15
DIAMOND_SPEED = 100
DIAMOND_ACCEL = 5

BTN_SIZE = 30
BTN_MARGIN = 20
BTN_Y = WIN_H - BTN_SIZE - 10

score = 0
game_over = False
paused = False

diamond_x = 0
diamond_y = 0
diamond_speed = DIAMOND_SPEED
diamond_active = False
diamond_color = [1.0, 1.0, 1.0]

catcher_x = WIN_W // 2
catcher_color = [1.0, 1.0, 1.0]

last_time = 0.0
dt = 0.0

class AABB:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

def has_collided(a, b):
    return (a.x < b.x + b.w and
            a.x + a.w > b.x and
            a.y < b.y + b.h and
            a.y + a.h > b.y)

def find_zone(x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if abs(dx) >= abs(dy):
        if dx >= 0 and dy >= 0: return 0
        if dx < 0 and dy >= 0:  return 3
        if dx < 0 and dy < 0:   return 4
        return 7
    else:
        if dx >= 0 and dy >= 0: return 1
        if dx < 0 and dy >= 0:  return 2
        if dx < 0 and dy < 0:   return 5
        return 6

def to_zone0(x, y, z):
    if z == 0: return x, y
    if z == 1: return y, x
    if z == 2: return y, -x
    if z == 3: return -x, y
    if z == 4: return -x, -y
    if z == 5: return -y, -x
    if z == 6: return -y, x
    if z == 7: return x, -y

def from_zone0(x, y, z):
    if z == 0: return x, y
    if z == 1: return y, x
    if z == 2: return -y, x
    if z == 3: return -x, y
    if z == 4: return -x, -y
    if z == 5: return -y, -x
    if z == 6: return y, -x
    if z == 7: return x, -y

def draw_line(x1, y1, x2, y2):
    if x1 > x2:
        x1, x2 = x2, x1
        y1, y2 = y2, y1
    zone = find_zone(x1, y1, x2, y2)

    x1z, y1z = to_zone0(x1, y1, zone)
    x2z, y2z = to_zone0(x2, y2, zone)
    if x1z > x2z:
        x1z, x2z = x2z, x1z
        y1z, y2z = y2z, y1z

    dx = x2z - x1z
    dy = y2z - y1z
    d = 2*dy - dx
    incE = 2*dy
    incNE = 2*(dy - dx)
    y = y1z

    GL.glBegin(GL.GL_POINTS)
    for x in range(x1z, x2z + 1):
        ox, oy = from_zone0(x, y, zone)
        GL.glVertex2f(ox, oy)
        if d > 0:
            d += incNE
            y += 1
        else:
            d += incE
    GL.glEnd()

def draw_diamond(x, y, size, color):
    GL.glColor3f(*color)
    h = size // 2
    draw_line(x, y + h, x + h, y)
    draw_line(x + h, y, x, y - h)
    draw_line(x, y - h, x - h, y)
    draw_line(x - h, y, x, y + h)

def draw_catcher(x, y, w, h, color):
    GL.glColor3f(*color)
    hw = w // 2
    q = w // 4
    draw_line(x - hw, y, x - hw + q, y - h)
    draw_line(x - hw + q, y - h, x + hw - q, y - h)
    draw_line(x + hw - q, y - h, x + hw, y)
    draw_line(x + hw, y, x - hw, y)

def draw_restart_icon(cx, cy, s):
    GL.glColor3f(0.0, 0.8, 0.8)
    draw_line(cx + s//8, cy - s//4, cx + s//8, cy + s//4)
    draw_line(cx - s//4, cy, cx + s//8, cy + s//4)
    draw_line(cx - s//4, cy, cx + s//8, cy - s//4)

def draw_play_pause_icon(cx, cy, s):
    GL.glColor3f(1.0, 0.75, 0.0)
    if paused:
        draw_line(cx - s//4, cy - s//4, cx - s//4, cy + s//4)
        draw_line(cx - s//4, cy - s//4, cx + s//4, cy)
        draw_line(cx + s//4, cy, cx - s//4, cy + s//4)
    else:
        draw_line(cx - s//8, cy - s//4, cx - s//8, cy + s//4)
        draw_line(cx + s//8, cy - s//4, cx + s//8, cy + s//4)

def draw_exit_icon(cx, cy, s):
    GL.glColor3f(1.0, 0.0, 0.0)
    draw_line(cx - s//4, cy - s//4, cx + s//4, cy + s//4)
    draw_line(cx - s//4, cy + s//4, cx + s//4, cy - s//4)

def spawn_diamond():
    global diamond_x, diamond_y, diamond_active, diamond_color
    diamond_x = random.randint(DIAMOND_SIZE, WIN_W - DIAMOND_SIZE)
    diamond_y = WIN_H
    diamond_active = True
    diamond_color = [random.uniform(0.5, 1.0),
                     random.uniform(0.5, 1.0),
                     random.uniform(0.5, 1.0)]

def reset_game():
    global score, game_over, paused, diamond_speed, catcher_color
    score = 0
    game_over = False
    paused = False
    diamond_speed = DIAMOND_SPEED
    catcher_color = [1.0, 1.0, 1.0]
    spawn_diamond()
    print("Starting Over")

def toggle_pause():
    global paused
    paused = not paused
    print("Game Paused" if paused else "Game Resumed")

def exit_game():
    print(f"Goodbye! Your final score: {score}")
    GLUT.glutLeaveMainLoop()

def display():
    GL.glClear(GL.GL_COLOR_BUFFER_BIT)

    if diamond_active:
        draw_diamond(diamond_x, diamond_y, DIAMOND_SIZE, diamond_color)

    draw_catcher(catcher_x, CATCHER_Y, CATCHER_W, CATCHER_H, catcher_color)

    draw_restart_icon(BTN_MARGIN + BTN_SIZE//2, BTN_Y + BTN_SIZE//2, BTN_SIZE)
    draw_play_pause_icon(WIN_W//2, BTN_Y + BTN_SIZE//2, BTN_SIZE)
    draw_exit_icon(WIN_W - BTN_MARGIN - BTN_SIZE//2, BTN_Y + BTN_SIZE//2, BTN_SIZE)

    GLUT.glutSwapBuffers()

def idle():
    global dt, last_time
    global diamond_y, diamond_active, diamond_speed, score, game_over, catcher_color

    t = time.time()
    dt = 0 if last_time == 0 else (t - last_time)
    last_time = t

    if not game_over and not paused:
        if diamond_active:
            diamond_y -= diamond_speed * dt

            dbox = AABB(diamond_x - DIAMOND_SIZE//2, diamond_y - DIAMOND_SIZE//2,
                        DIAMOND_SIZE, DIAMOND_SIZE)
            cbox = AABB(catcher_x - CATCHER_W//2, CATCHER_Y - CATCHER_H,
                        CATCHER_W, CATCHER_H)

            if has_collided(dbox, cbox):
                score += 1
                print(f"Score: {score}")
                diamond_speed += DIAMOND_ACCEL
                spawn_diamond()
            elif diamond_y - DIAMOND_SIZE//2 <= 0:
                game_over = True
                diamond_active = False
                catcher_color = [1.0, 0.0, 0.0]
                print(f"Game Over! Final score: {score}")
        else:
            spawn_diamond()

    GLUT.glutPostRedisplay()

def special_keys(key, x, y):
    global catcher_x
    if game_over or paused:
        return

    STEP = 15
    if key == GLUT.GLUT_KEY_LEFT:
        catcher_x = max(CATCHER_W//2, catcher_x - STEP)
    elif key == GLUT.GLUT_KEY_RIGHT:
        catcher_x = min(WIN_W - CATCHER_W//2, catcher_x + STEP)

def mouse(button, state, x, y):
    if button != GLUT.GLUT_LEFT_BUTTON or state != GLUT.GLUT_DOWN:
        return

    y = WIN_H - y

    if (BTN_MARGIN <= x <= BTN_MARGIN + BTN_SIZE and
        BTN_Y <= y <= BTN_Y + BTN_SIZE):
        reset_game()
        return

    cx0 = WIN_W//2 - BTN_SIZE//2
    if (cx0 <= x <= cx0 + BTN_SIZE and BTN_Y <= y <= BTN_Y + BTN_SIZE):
        toggle_pause()
        return

    ex0 = WIN_W - BTN_MARGIN - BTN_SIZE
    if (ex0 <= x <= ex0 + BTN_SIZE and BTN_Y <= y <= BTN_Y + BTN_SIZE):
        exit_game()

def init_gl():
    GL.glClearColor(0.0, 0.0, 0.1, 1.0)
    GL.glMatrixMode(GL.GL_PROJECTION)
    GL.glLoadIdentity()
    GL.glOrtho(0, WIN_W, 0, WIN_H, -1, 1)
    GL.glMatrixMode(GL.GL_MODELVIEW)
    GL.glLoadIdentity()
    GL.glPointSize(3.0) 

def main():
    GLUT.glutInit()
    GLUT.glutInitDisplayMode(GLUT.GLUT_DOUBLE | GLUT.GLUT_RGB)
    GLUT.glutInitWindowSize(WIN_W, WIN_H)
    GLUT.glutCreateWindow(b"Catch the Diamonds! - Midpoint Lines")

    init_gl()
    GLUT.glutDisplayFunc(display)
    GLUT.glutIdleFunc(idle)
    GLUT.glutSpecialFunc(special_keys)
    GLUT.glutMouseFunc(mouse)

    reset_game()
    GLUT.glutMainLoop()

if __name__ == "__main__":
    main()










































































































































































