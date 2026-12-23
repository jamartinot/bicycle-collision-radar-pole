"""
Right-Hook Collision Simulator
================================
Scenario:
  - Car is driving straight, then turns RIGHT at an intersection (has green).
  - Cyclist is riding on the bike lane (same direction, to the right of the car).
  - Both approach a pedestrian crossing simultaneously.
  - The car driver must DECIDE: brake or turn (ignoring the bike = collision).

This file contains:
  1. CollisionEnv  — a Gymnasium-compatible environment for RL training
  2. Manual / demo mode  — run with `python sim.py --demo` to watch
  3. Headless mode  — run with `python sim.py --headless` for pure RL training

Controls (demo mode):
  SPACE  — car brakes
  Enter  — car proceeds with turn (no brake)
  R      — reset episode
  Q      — quit
"""

import argparse
import math
import sys
import time
import numpy as np

# ── Gymnasium (optional at import time — only needed for RL) ──────────────────
try:
    import gymnasium as gym
    from gymnasium import spaces
    GYM_AVAILABLE = True
except ImportError:
    GYM_AVAILABLE = False

# ── Pygame (optional — only for rendering) ────────────────────────────────────
RENDER = False
pg = None

def _init_pygame():
    global pg, RENDER
    import pygame
    pg = pygame
    pg.init()
    pg.font.init()
    RENDER = True

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────
W, H         = 900, 700          # window size px
SCALE        = 10                # 1 px = 0.1 m  (so 10 px = 1 m)
FPS          = 60
DT           = 1.0 / FPS        # seconds per frame

# Road geometry (px)
ROAD_TOP     = 280               # top edge of main road (car drives here)
ROAD_BOT     = 380               # bottom edge of main road
BIKE_LANE_Y  = 400               # centre of bike lane (just below road)
BIKE_LANE_TOP= 385
BIKE_LANE_BOT= 420

CROSSWALK_X  = 560               # x position of pedestrian crossing
CROSSWALK_W  = 40

TURN_START_X = 500               # car starts indicating right turn here
INTERSECTION_X = CROSSWALK_X

# Colors
C_BG         = (18,  22,  32)
C_ASPHALT    = (38,  42,  55)
C_LANE_MARK  = (60,  65,  80)
C_BIKE_LANE  = (30,  60,  45)
C_CROSSWALK  = (200, 200, 190)
C_CAR        = (220,  60,  60)
C_CAR_BRAKE  = (255, 120,  40)
C_BIKE       = (50,  200, 255)
C_WHITE      = (255, 255, 255)
C_YELLOW     = (255, 210,  50)
C_GREEN      = ( 50, 240, 100)
C_RED        = (255,  60,  60)
C_SIGNAL_BOX = ( 28,  32,  45)
C_DETECT_RAY = (255, 220,  50, 80)

# ─────────────────────────────────────────────────────────────────────────────
# Physics helpers
# ─────────────────────────────────────────────────────────────────────────────
def kmh_to_pxs(kmh):
    """km/h → pixels per second"""
    return kmh / 3.6 * SCALE

def brake_distance_px(speed_kmh, decel_ms2=5.0):
    """Minimum braking distance in pixels"""
    v = speed_kmh / 3.6
    return (v**2 / (2 * decel_ms2)) * SCALE

def time_to_crosswalk(x, speed_pxs):
    if speed_pxs <= 0:
        return float('inf')
    return (CROSSWALK_X - x) / speed_pxs

# ─────────────────────────────────────────────────────────────────────────────
# Agent classes
# ─────────────────────────────────────────────────────────────────────────────
class Car:
    W, H = 52, 28

    def __init__(self, speed_kmh=40.0):
        self.x        = 80.0
        self.y        = float(ROAD_TOP + (ROAD_BOT - ROAD_TOP)//2 - 10)
        self.speed    = kmh_to_pxs(speed_kmh)
        self.init_speed = self.speed
        self.angle    = 0.0           # degrees, 0=right, positive=clockwise
        self.braking  = False
        self.turning  = False
        self.turn_progress = 0.0      # 0→1, how far through the right turn
        self.collided = False
        self.stopped  = False
        self.decel    = kmh_to_pxs(6.0) * DT   # px/frame deceleration
        self.indicator_on = False
        # Vision ray
        self.look_angle = 0.0         # degrees offset from heading for look ray
        self.look_dist  = 220.0       # how far ahead car can "see" (px)

    def update(self, action=None):
        """
        action: None (autonomous/scripted), 0=do nothing, 1=brake
        """
        if action == 1:
            self.braking = True

        # Brake
        if self.braking:
            self.speed = max(0, self.speed - self.decel * 3)
            if self.speed == 0:
                self.stopped = True
        else:
            # Restore speed slightly if released (coasting)
            self.speed = min(self.init_speed, self.speed + self.decel * 0.1)

        # Turn indicator starts early
        if self.x > TURN_START_X and not self.braking:
            self.indicator_on = True

        # Execute right turn once at intersection
        if self.x >= INTERSECTION_X - 10 and not self.braking and not self.stopped:
            self.turning = True

        if self.turning:
            turn_rate = 1.2  # degrees per frame
            self.angle = min(90.0, self.angle + turn_rate)
            self.turn_progress = self.angle / 90.0

        rad = math.radians(self.angle)
        self.x += math.cos(rad) * self.speed * DT
        self.y += math.sin(rad) * self.speed * DT

    def get_look_ray(self):
        """Returns (x1,y1,x2,y2) of the car's forward-right look ray"""
        # Car looks slightly right of its heading to check bike lane
        ray_angle = math.radians(self.angle + 35)
        x2 = self.x + math.cos(ray_angle) * self.look_dist
        y2 = self.y + math.sin(ray_angle) * self.look_dist
        return self.x, self.y, x2, y2

    def rect(self):
        return (self.x - self.W//2, self.y - self.H//2, self.W, self.H)

    @property
    def kmh(self):
        return self.speed / SCALE * 3.6


class Cyclist:
    W, H = 14, 26

    def __init__(self, speed_kmh=22.0):
        self.x        = 40.0
        self.y        = float(BIKE_LANE_Y)
        self.speed    = kmh_to_pxs(speed_kmh)
        self.init_speed = self.speed
        self.braking  = False
        self.collided = False
        self.decel    = kmh_to_pxs(4.0) * DT
        self.helmet   = True

    def update(self):
        if self.braking:
            self.speed = max(0, self.speed - self.decel * 2)
        self.x += self.speed * DT

    def rect(self):
        return (self.x - self.W//2, self.y - self.H//2, self.W, self.H)

    @property
    def kmh(self):
        return self.speed / SCALE * 3.6


# ─────────────────────────────────────────────────────────────────────────────
# Collision Gymnasium Environment
# ─────────────────────────────────────────────────────────────────────────────
class RightHookEnv:
    """
    Gymnasium-compatible environment.

    Observation space (8 floats, all normalised 0–1):
      0: car x (normalised by W)
      1: car speed (normalised by max speed)
      2: bike x (normalised by W)
      3: bike speed (normalised by max speed)
      4: lateral gap between car and bike lane (normalised)
      5: time-to-crosswalk car (clipped & normalised)
      6: time-to-crosswalk bike (clipped & normalised)
      7: car indicator on (0/1)

    Action space (Discrete 2):
      0 — keep going (no brake)
      1 — brake now

    Reward:
      +100  safe stop (no collision, car stopped in time)
      +20   near miss (passed without collision)
      -100  collision
      -0.1  per frame (time pressure — don't wait forever)
       +0.5 per frame while correctly not braking when bike is far
    """
    metadata = {"render_modes": ["human", "rgb_array"]}

    MAX_SPEED_KMH = 80.0
    MAX_TIME      = 5.0   # seconds, clip for normalisation

    def __init__(self, render_mode=None,
                 car_speed_kmh=None, bike_speed_kmh=None,
                 randomise=True):
        self.render_mode     = render_mode
        self.randomise       = randomise
        self._car_speed_kmh  = car_speed_kmh
        self._bike_speed_kmh = bike_speed_kmh

        if GYM_AVAILABLE:
            self.observation_space = spaces.Box(
                low=0.0, high=1.0, shape=(8,), dtype=np.float32)
            self.action_space = spaces.Discrete(2)

        self.car    = None
        self.bike   = None
        self._steps = 0
        self._max_steps = int(FPS * 12)  # 12 second episodes max
        self._rendering_init = False

    # ── Gym API ───────────────────────────────────────────────────────────────
    def reset(self, seed=None, options=None):
        if self.randomise:
            cspd = np.random.uniform(25, 65)
            bspd = np.random.uniform(12, 38)
        else:
            cspd = self._car_speed_kmh or 40.0
            bspd = self._bike_speed_kmh or 22.0

        self.car    = Car(speed_kmh=cspd)
        self.bike   = Cyclist(speed_kmh=bspd)
        self._steps = 0
        self._done  = False
        self._result = None   # 'collision' | 'safe_stop' | 'near_miss' | 'timeout'
        return self._obs(), {}

    def step(self, action):
        assert not self._done, "Call reset() first"

        self.car.update(action=action)
        self.bike.update()
        self._steps += 1

        obs     = self._obs()
        reward  = -0.1  # time penalty each frame
        terminated = False
        truncated  = False
        info = {}

        # ── Check collision ──────────────────────────────────────────────────
        if self._check_collision():
            reward      = -100.0
            terminated  = True
            self._result = 'collision'
            self.car.collided = self.bike.collided = True

        # ── Car cleared intersection safely ─────────────────────────────────
        elif self.car.y > BIKE_LANE_BOT + 40:
            # Car completed the turn
            if not self.bike.collided:
                if self.car.stopped:
                    reward = +100.0
                    self._result = 'safe_stop'
                else:
                    reward = +20.0
                    self._result = 'near_miss'
            terminated = True

        # ── Both past crosswalk going straight ──────────────────────────────
        elif self.bike.x > CROSSWALK_X + 80 and self.car.x < CROSSWALK_X - 20:
            reward = +100.0 if self.car.stopped else +20.0
            self._result = 'safe_stop' if self.car.stopped else 'near_miss'
            terminated = True

        # ── Reward for NOT braking when bike is still far ────────────────────
        elif action == 0 and self._bike_dist() > 180:
            reward += 0.5

        # ── Timeout ──────────────────────────────────────────────────────────
        if self._steps >= self._max_steps:
            truncated    = True
            self._result = 'timeout'

        self._done = terminated or truncated
        info['result'] = self._result
        return obs, reward, terminated, truncated, info

    def render(self):
        if self.render_mode == "human":
            self._render_pygame()

    def close(self):
        if RENDER and pg:
            pg.quit()

    # ── Internals ─────────────────────────────────────────────────────────────
    def _obs(self):
        car, bike = self.car, self.bike
        ttc_car  = time_to_crosswalk(car.x,  car.speed)
        ttc_bike = time_to_crosswalk(bike.x, bike.speed)
        lat_gap  = abs(bike.y - car.y)
        return np.array([
            np.clip(car.x  / W, 0, 1),
            np.clip(car.kmh  / self.MAX_SPEED_KMH, 0, 1),
            np.clip(bike.x / W, 0, 1),
            np.clip(bike.kmh / self.MAX_SPEED_KMH, 0, 1),
            np.clip(lat_gap / 120.0, 0, 1),
            np.clip(ttc_car  / self.MAX_TIME, 0, 1),
            np.clip(ttc_bike / self.MAX_TIME, 0, 1),
            float(car.indicator_on),
        ], dtype=np.float32)

    def _bike_dist(self):
        return math.hypot(self.car.x - self.bike.x, self.car.y - self.bike.y)

    def _check_collision(self):
        car, bike = self.car, self.bike
        # Expanded hitboxes for realism
        car_rect  = (car.x  - 30, car.y  - 18, 60, 36)
        bike_rect = (bike.x - 10, bike.y - 16, 20, 32)
        return rects_overlap(car_rect, bike_rect)

    # ── Pygame rendering ──────────────────────────────────────────────────────
    def _ensure_pygame(self):
        if not self._rendering_init:
            _init_pygame()
            self._screen = pg.display.set_mode((W, H))
            pg.display.set_caption("Right-Hook Collision Sim")
            self._clock  = pg.time.Clock()
            self._font_sm  = pg.font.SysFont("monospace", 13)
            self._font_med = pg.font.SysFont("monospace", 16, bold=True)
            self._font_big = pg.font.SysFont("monospace", 32, bold=True)
            self._rendering_init = True

    def _render_pygame(self):
        self._ensure_pygame()
        screen = self._screen
        screen.fill(C_BG)

        _draw_scene(screen, self._font_sm, self._font_med, self._font_big,
                    self.car, self.bike, self._steps, self._done, self._result)

        pg.display.flip()
        self._clock.tick(FPS)


# ─────────────────────────────────────────────────────────────────────────────
# Drawing helpers
# ─────────────────────────────────────────────────────────────────────────────
def rects_overlap(r1, r2):
    x1,y1,w1,h1 = r1;  x2,y2,w2,h2 = r2
    return (x1 < x2+w2 and x1+w1 > x2 and y1 < y2+h2 and y1+h1 > y2)

def draw_dashed_line(surf, color, x1, y1, x2, y2, dash=18, gap=10):
    dx, dy = x2-x1, y2-y1
    length = math.hypot(dx, dy)
    if length == 0: return
    ux, uy = dx/length, dy/length
    pos = 0
    drawing = True
    while pos < length:
        end = min(pos + (dash if drawing else gap), length)
        if drawing:
            pg.draw.line(surf, color,
                         (int(x1+ux*pos), int(y1+uy*pos)),
                         (int(x1+ux*end), int(y1+uy*end)), 2)
        pos = end
        drawing = not drawing

def _draw_scene(screen, font_sm, font_med, font_big, car, bike, steps, done, result):
    # ── Road ──────────────────────────────────────────────────────────────────
    pg.draw.rect(screen, C_ASPHALT, (0, ROAD_TOP, W, ROAD_BOT - ROAD_TOP))

    # Bike lane
    pg.draw.rect(screen, C_BIKE_LANE, (0, BIKE_LANE_TOP, W, BIKE_LANE_BOT - BIKE_LANE_TOP))

    # Bike lane border
    pg.draw.line(screen, (60, 140, 80), (0, BIKE_LANE_TOP), (W, BIKE_LANE_TOP), 2)
    pg.draw.line(screen, (60, 140, 80), (0, BIKE_LANE_BOT), (W, BIKE_LANE_BOT), 2)

    # Bike lane symbol (every 120px)
    for bx in range(80, W, 120):
        _draw_bike_symbol(screen, bx, BIKE_LANE_Y, (60, 160, 90), size=12)

    # Road center dashes
    draw_dashed_line(screen, C_LANE_MARK, 0, (ROAD_TOP+ROAD_BOT)//2,
                     W, (ROAD_TOP+ROAD_BOT)//2)

    # Road edge lines
    pg.draw.line(screen, C_LANE_MARK, (0, ROAD_TOP), (W, ROAD_TOP), 2)
    pg.draw.line(screen, C_LANE_MARK, (0, ROAD_BOT), (W, ROAD_BOT), 2)

    # Pedestrian crossing
    for i in range(6):
        stripe_x = CROSSWALK_X - CROSSWALK_W//2 + i * (CROSSWALK_W//6)
        pg.draw.rect(screen, C_CROSSWALK, (stripe_x, ROAD_TOP, 6, ROAD_BOT - ROAD_TOP + 35))

    # Crosswalk label
    lbl = font_sm.render("CROSSWALK", True, (130,130,120))
    screen.blit(lbl, (CROSSWALK_X - 35, ROAD_BOT + 22))

    # ── Turn arrow on road ────────────────────────────────────────────────────
    _draw_turn_arrow(screen, TURN_START_X + 30, ROAD_TOP + 30, (70, 75, 95))

    # ── Traffic light ─────────────────────────────────────────────────────────
    _draw_traffic_light(screen, CROSSWALK_X + 30, ROAD_TOP - 70, 'green')

    # ── Sight-line ray (car looking right) ────────────────────────────────────
    if not done and car.x > TURN_START_X - 60:
        rx1, ry1, rx2, ry2 = car.get_look_ray()
        ray_surf = pg.Surface((W, H), pg.SRCALPHA)
        alpha = max(0, min(180, int(180 * (car.x - (TURN_START_X-60)) / 150)))
        pg.draw.line(ray_surf, (255, 220, 50, alpha),
                     (int(rx1), int(ry1)), (int(rx2), int(ry2)), 1)
        screen.blit(ray_surf, (0, 0))

    # ── Car ───────────────────────────────────────────────────────────────────
    _draw_car(screen, car)

    # ── Bike ──────────────────────────────────────────────────────────────────
    _draw_cyclist(screen, bike)

    # ── Collision FX ─────────────────────────────────────────────────────────
    if car.collided:
        cx = (car.x + bike.x) / 2
        cy = (car.y + bike.y) / 2
        for r, alpha in [(50, 180), (80, 100), (120, 50)]:
            s = pg.Surface((r*2, r*2), pg.SRCALPHA)
            pg.draw.circle(s, (255, 120, 20, alpha), (r, r), r)
            screen.blit(s, (int(cx)-r, int(cy)-r))

    # ── HUD ──────────────────────────────────────────────────────────────────
    _draw_hud(screen, font_sm, font_med, car, bike, steps)

    # ── Result overlay ────────────────────────────────────────────────────────
    if done and result:
        _draw_result(screen, font_big, font_med, result, car, bike)


def _draw_car(screen, car):
    # Draw rotated car rectangle
    cx, cy = int(car.x), int(car.y)
    surf = pg.Surface((Car.W + 10, Car.H + 10), pg.SRCALPHA)
    color = C_CAR_BRAKE if car.braking else C_CAR
    pg.draw.rect(surf, color, (5, 5, Car.W, Car.H), border_radius=5)
    # Windshield
    pg.draw.rect(surf, (150, 200, 230, 160), (Car.W - 16, 8, 14, Car.H - 16), border_radius=2)
    # Brake lights
    if car.braking:
        pg.draw.rect(surf, (255, 80, 80), (5, 6, 7, 8))
        pg.draw.rect(surf, (255, 80, 80), (5, Car.H - 3, 7, 8))
    # Indicator
    if car.indicator_on:
        ind_color = C_YELLOW if (int(time.time()*4) % 2 == 0) else (80, 60, 0)
        pg.draw.rect(surf, ind_color, (Car.W - 2, Car.H//2 - 4, 8, 8))

    rotated = pg.transform.rotate(surf, -car.angle)
    rect = rotated.get_rect(center=(cx, cy))
    screen.blit(rotated, rect)

    # Speed label
    spd_lbl = pg.font.SysFont("monospace", 11).render(
        f"{car.kmh:.0f}km/h", True, (255,200,200))
    screen.blit(spd_lbl, (cx - 20, cy - Car.H - 12))


def _draw_cyclist(screen, bike):
    cx, cy = int(bike.x), int(bike.y)
    color = C_RED if bike.collided else C_BIKE

    # Shadow
    pg.draw.ellipse(screen, (0,0,0,60), (cx-12, cy+14, 24, 8))
    # Wheels
    pg.draw.circle(screen, (40,40,60), (cx, cy+10), 7)
    pg.draw.circle(screen, (40,40,60), (cx, cy-10), 7)
    pg.draw.circle(screen, color, (cx, cy+10), 5, 2)
    pg.draw.circle(screen, color, (cx, cy-10), 5, 2)
    # Frame
    pg.draw.line(screen, color, (cx, cy-10), (cx-5, cy+3), 2)
    pg.draw.line(screen, color, (cx, cy-10), (cx+5, cy+3), 2)
    pg.draw.line(screen, color, (cx-5, cy+3), (cx+5, cy+3), 2)
    pg.draw.line(screen, color, (cx-5, cy+3), (cx, cy+10), 2)
    pg.draw.line(screen, color, (cx+5, cy+3), (cx, cy+10), 2)
    # Rider body
    pg.draw.line(screen, color, (cx, cy+3), (cx, cy-7), 3)
    # Head
    pg.draw.circle(screen, color, (cx, cy-12), 5)
    # Helmet
    pg.draw.arc(screen, (255, 200, 50), (cx-6, cy-18, 12, 10),
                math.radians(0), math.radians(180), 4)

    spd_lbl = pg.font.SysFont("monospace", 11).render(
        f"{bike.kmh:.0f}km/h", True, (150, 220, 255))
    screen.blit(spd_lbl, (cx - 18, cy - 36))


def _draw_bike_symbol(screen, x, y, color, size=14):
    pg.draw.circle(screen, color, (x - size, y), size//3, 1)
    pg.draw.circle(screen, color, (x + size, y), size//3, 1)
    pg.draw.line(screen, color, (x-size, y), (x, y-size//2), 1)
    pg.draw.line(screen, color, (x, y-size//2), (x+size, y), 1)
    pg.draw.line(screen, color, (x-size, y), (x+size, y), 1)


def _draw_turn_arrow(screen, x, y, color):
    # Right-turn arrow on road surface
    pts = [(x, y+20),(x, y-5),(x-6, y+8),(x, y-5),(x+8, y+6)]
    pg.draw.lines(screen, color, False, pts, 2)


def _draw_traffic_light(screen, x, y, state):
    pg.draw.rect(screen, C_SIGNAL_BOX, (x-12, y-35, 24, 70), border_radius=4)
    colors = {
        'red':    [(255,50,50),  (40,40,40),  (40,40,40)],
        'yellow': [(40,40,40),   (255,200,50),(40,40,40)],
        'green':  [(40,40,40),   (40,40,40),  (50,230,80)],
    }[state]
    for i, c in enumerate(colors):
        pg.draw.circle(screen, c, (x, y - 22 + i*22), 8)
    # Pole
    pg.draw.rect(screen, (50,55,70), (x-2, y+35, 4, 30))


def _draw_hud(screen, font_sm, font_med, car, bike, steps):
    t_sim = steps * DT

    def label(txt, x, y, color=C_WHITE):
        surf = font_sm.render(txt, True, color)
        screen.blit(surf, (x, y))

    # Background panels
    pg.draw.rect(screen, (15,18,28,200), (10, 10, 200, 110), border_radius=6)
    pg.draw.rect(screen, (15,18,28,200), (10, 130, 200, 80), border_radius=6)
    pg.draw.rect(screen, (15,18,28,200), (W-210, 10, 200, 80), border_radius=6)

    label("─── CAR ───────────────", 18, 14, (200,80,80))
    label(f"  Speed :  {car.kmh:5.1f} km/h", 18, 30)
    label(f"  X pos :  {car.x/SCALE:5.1f} m", 18, 46)
    label(f"  Braking:  {'YES' if car.braking else 'no'}", 18, 62,
          (C_CAR_BRAKE if car.braking else (140,140,160)))
    label(f"  Turning:  {'YES →' if car.turning else 'no'}", 18, 78)
    label(f"  Angle  :  {car.angle:4.1f}°", 18, 94)

    label("─── CYCLIST ────────────", 18, 134, (80,180,255))
    label(f"  Speed :  {bike.kmh:5.1f} km/h", 18, 150)
    label(f"  X pos :  {bike.x/SCALE:5.1f} m", 18, 166)
    label(f"  Dist to cross: {max(0,(CROSSWALK_X-bike.x)/SCALE):.1f} m", 18, 182)

    label(f"T: {t_sim:.2f}s   frame: {steps}", W-205, 14, (100,100,130))
    ttc = time_to_crosswalk(bike.x, bike.speed)
    label(f"TTC bike: {min(ttc,99):.2f}s", W-205, 30, C_YELLOW)
    ttc_car = time_to_crosswalk(car.x, car.speed)
    label(f"TTC car : {min(ttc_car,99):.2f}s", W-205, 46, (255,160,100))

    # Controls reminder
    ctrl = font_sm.render("[SPACE] Brake   [ENTER] Proceed   [R] Reset", True, (70,75,90))
    screen.blit(ctrl, (W//2 - ctrl.get_width()//2, H - 22))

    # Scenario title
    title = font_med.render("RIGHT-HOOK SCENARIO  —  Both have GREEN", True, (60, 200, 80))
    screen.blit(title, (W//2 - title.get_width()//2, ROAD_TOP - 52))


def _draw_result(screen, font_big, font_med, result, car, bike):
    overlay = pg.Surface((W, H), pg.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    screen.blit(overlay, (0, 0))

    messages = {
        'collision':  ("COLLISION",       (255, 70, 70),  "Cyclist struck during right-hook turn"),
        'safe_stop':  ("SAFE STOP",        (50, 240, 100), "Car braked — cyclist passed safely"),
        'near_miss':  ("NEAR MISS",        (255, 200, 50), "Vehicles passed without contact"),
        'timeout':    ("TIMEOUT",          (150,150,150),  "Episode exceeded time limit"),
    }
    title, color, subtitle = messages.get(result, ("DONE", C_WHITE, ""))

    t_surf = font_big.render(title, True, color)
    screen.blit(t_surf, (W//2 - t_surf.get_width()//2, H//2 - 50))

    s_surf = font_med.render(subtitle, True, (200, 200, 200))
    screen.blit(s_surf, (W//2 - s_surf.get_width()//2, H//2 + 10))

    detail = font_med.render(
        f"Car: {car.kmh:.0f} km/h  |  Bike: {bike.kmh:.0f} km/h", True, (160,160,160))
    screen.blit(detail, (W//2 - detail.get_width()//2, H//2 + 40))

    hint = pg.font.SysFont("monospace", 14).render("[R] to reset", True, (80,80,100))
    screen.blit(hint, (W//2 - hint.get_width()//2, H//2 + 80))


# ─────────────────────────────────────────────────────────────────────────────
# Demo / Manual mode
# ─────────────────────────────────────────────────────────────────────────────
def run_demo(car_speed=40, bike_speed=22):
    _init_pygame()
    screen = pg.display.set_mode((W, H))
    pg.display.set_caption("Right-Hook Collision Sim — Manual Mode")
    clock  = pg.time.Clock()
    font_sm  = pg.font.SysFont("monospace", 13)
    font_med = pg.font.SysFont("monospace", 16, bold=True)
    font_big = pg.font.SysFont("monospace", 32, bold=True)

    def new_episode(cs=car_speed, bs=bike_speed):
        return Car(cs), Cyclist(bs), 0, False, None

    car, bike, steps, done, result = new_episode()
    action_taken = False

    print("\nRight-Hook Collision Simulator — Manual Mode")
    print("   SPACE  → car brakes")
    print("   ENTER  → car proceeds (no brake)")
    print("   R      → reset")
    print("   Q      → quit\n")

    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT or (event.type == pg.KEYDOWN and event.key == pg.K_q):
                pg.quit(); sys.exit()
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_r:
                    car, bike, steps, done, result = new_episode()
                    action_taken = False
                if not done:
                    if event.key == pg.K_SPACE and not action_taken:
                        car.braking = True
                        action_taken = True
                        print("  → Brake applied")
                    if event.key == pg.K_RETURN and not action_taken:
                        action_taken = True
                        print("  → Proceeding (no brake)")

        if not done:
            car.update()
            bike.update()
            steps += 1

            # Check collision
            car_rect  = (car.x-30, car.y-18, 60, 36)
            bike_rect = (bike.x-10, bike.y-16, 20, 32)
            if rects_overlap(car_rect, bike_rect):
                car.collided = bike.collided = True
                done = True; result = 'collision'
                print(f"  COLLISION at T={steps*DT:.2f}s")

            # Completion
            car_through = car.y > BIKE_LANE_BOT + 40
            bike_through = car.stopped and bike.x > CROSSWALK_X + 80
            if (car_through or bike_through) and not car.collided:
                done = True
                result = 'safe_stop' if car.stopped else 'near_miss'
                print(f"  {result.upper()} at T={steps*DT:.2f}s")

            if steps > FPS * 15:
                done = True; result = 'timeout'

        screen.fill(C_BG)
        _draw_scene(screen, font_sm, font_med, font_big,
                    car, bike, steps, done, result)
        pg.display.flip()
        clock.tick(FPS)


# ─────────────────────────────────────────────────────────────────────────────
# Headless training example
# ─────────────────────────────────────────────────────────────────────────────
def run_headless(episodes=500):
    """Quick rule-based agent demo to show env works."""
    env = RightHookEnv(render_mode=None, randomise=True)
    results = {'collision': 0, 'safe_stop': 0, 'near_miss': 0, 'timeout': 0}

    for ep in range(episodes):
        obs, _ = env.reset()
        done = False
        while not done:
            # Simple rule: brake if bike TTC ≈ car TTC (within 0.5s)
            ttc_car  = obs[5] * RightHookEnv.MAX_TIME
            ttc_bike = obs[6] * RightHookEnv.MAX_TIME
            car_x    = obs[0] * W

            if car_x > TURN_START_X and abs(ttc_car - ttc_bike) < 0.6:
                action = 1  # brake
            else:
                action = 0  # proceed

            obs, reward, terminated, truncated, info = env.step(action)
            done = terminated or truncated

        r = info.get('result', 'timeout')
        results[r] = results.get(r, 0) + 1

        if (ep+1) % 100 == 0:
            print(f"  Episode {ep+1:4d} | "
                  f"collisions={results['collision']} | "
                  f"safe={results['safe_stop']} | "
                  f"near_miss={results['near_miss']}")

    print("\n── Final Results ──────────────────────────────")
    total = sum(results.values())
    for k, v in results.items():
        print(f"  {k:12s}: {v:4d}  ({100*v/total:.1f}%)")


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Right-Hook Collision Simulator")
    parser.add_argument("--demo",      action="store_true", help="Run visual demo (manual control)")
    parser.add_argument("--headless",  action="store_true", help="Run headless RL test (500 episodes)")
    parser.add_argument("--car-speed",  type=float, default=40.0, help="Car speed km/h")
    parser.add_argument("--bike-speed", type=float, default=22.0, help="Bike speed km/h")
    args = parser.parse_args()

    if args.headless:
        print("\nRunning headless rule-based agent (500 episodes)…")
        run_headless(500)
    else:
        run_demo(car_speed=args.car_speed, bike_speed=args.bike_speed)
