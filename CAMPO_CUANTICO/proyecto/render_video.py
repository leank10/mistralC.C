"""Renderizador de animacion 2D programatica: 1080x1920, 30 fps, 45 s.

Uso:
  python3 render_video.py previews   # frames de prueba PNG
  python3 render_video.py frames     # render completo con multiprocessing
"""
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.join(os.path.dirname(__file__), "..")
with open(os.path.join(BASE, "proyecto", "timeline.json")) as f:
    TL = json.load(f)

W, H = TL["width"], TL["height"]
FPS = TL["fps"]
DUR = TL["total_duration"]
N_FRAMES = int(round(DUR * FPS))
SCENES = TL["scenes"]
CAPTIONS = TL["captions"]
KEY_COLORS = TL["keyword_colors"]
FINAL_Q = TL["final_question"]

CYAN = (34, 211, 238)
VIOLET = (167, 139, 250)
WHITE = (235, 242, 255)
KEY_RGB = {"cyan": CYAN, "violet": VIOLET}

FONT_BOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-Bold.ttf")
FONT_XBOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-ExtraBold.ttf")

# ---------------------------------------------------------------- utilidades


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoothstep(a, b, x):
    u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def make_background():
    top = np.array([4, 6, 14], dtype=np.float32)
    mid = np.array([10, 22, 51], dtype=np.float32)
    bot = np.array([5, 6, 12], dtype=np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = np.where(y < 0.55, top + (mid - top) * (y / 0.55), mid + (bot - mid) * ((y - 0.55) / 0.45))
    return np.repeat(bg, W, axis=1).astype(np.float32) / 255.0


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    r = np.sqrt(dx * dx + dy * dy) / 1.414
    return (1.0 - 0.42 * np.clip(r * 1.25, 0, 1) ** 1.6)[:, :, None].astype(np.float32)


def silhouette_points(cx, cy, s, n, seed):
    rng = np.random.default_rng(seed)
    pts = []
    while len(pts) < n:
        x = rng.uniform(cx - 230 * s, cx + 230 * s)
        y = rng.uniform(cy - 270 * s, cy + 340 * s)
        in_head = ((x - cx) / (78 * s)) ** 2 + ((y - (cy - 150 * s)) / (95 * s)) ** 2 <= 1
        in_body = ((x - cx) / (215 * s)) ** 2 + ((y - (cy + 195 * s)) / (180 * s)) ** 2 <= 1 and y > cy + 40 * s
        if in_head or in_body:
            pts.append((x, y))
    return np.array(pts)


def radial_sprite(size, color, power=2.2):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
    a = np.clip(1 - r, 0, 1) ** power
    spr = np.zeros((size, size, 3), dtype=np.float32)
    spr[:] = np.array(color, dtype=np.float32) / 255.0
    return spr * a[:, :, None]


def screen(base, layer):
    return 1 - (1 - base) * (1 - np.clip(layer, 0, 1))


def add_sprite(base, spr, cx, cy, intensity=1.0):
    size = spr.shape[0]
    x0, y0 = int(cx - size / 2), int(cy - size / 2)
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(W, x0 + size), min(H, y0 + size)
    if x1c <= x0c or y1c <= y0c:
        return
    sx0, sy0 = x0c - x0, y0c - y0
    region = base[y0c:y1c, x0c:x1c]
    base[y0c:y1c, x0c:x1c] = screen(region, spr[sy0:sy0 + (y1c - y0c), sx0:sx0 + (x1c - x0c)] * intensity)


# ---------------------------------------------------------------- estado global de worker
G = {}


def init_worker():
    G["bg"] = make_background()
    G["vig"] = make_vignette()
    rng = np.random.default_rng(7)
    G["stars"] = [{
        "x": rng.uniform(0, W, 90), "y": rng.uniform(0, H, 90),
        "r": rng.uniform(0.6, 1.9, 90), "ph": rng.uniform(0, 6.28, 90),
        "speed": rng.uniform(4, 16), "bright": rng.uniform(0.25, 0.8, 90),
    } for _ in range(3)]
    G["sil1"] = silhouette_points(540, 830, 1.0, 520, 11)
    G["sil1_rng"] = np.random.default_rng(12)
    n = len(G["sil1"])
    G["sil1_dir"] = G["sil1_rng"].uniform(0, 2 * np.pi, n)
    G["sil1_vel"] = G["sil1_rng"].uniform(70, 260, n)
    G["sil1_ph"] = G["sil1_rng"].uniform(0, 6.28, n)
    gx, gy = np.meshgrid(np.arange(-80, W + 80, 118), np.arange(-80, H + 80, 118))
    G["grid"] = np.stack([gx.ravel(), gy.ravel()], axis=1).astype(np.float32)
    grng = np.random.default_rng(13)
    G["grid_jit"] = grng.uniform(-16, 16, G["grid"].shape).astype(np.float32)
    G["grid_ph"] = grng.uniform(0, 6.28, len(G["grid"])).astype(np.float32)
    G["exc_times"] = [6.3, 8.9, 11.5, 13.9]
    erng = np.random.default_rng(14)
    G["exc_pos"] = [(erng.uniform(200, 880), erng.uniform(400, 1250)) for _ in G["exc_times"]]
    G["ambient"] = {
        "x": erng.uniform(0, W, 70), "y": erng.uniform(0, H, 70),
        "sp": erng.uniform(20, 70, 70), "ph": erng.uniform(0, 6.28, 70),
        "r": erng.uniform(1.0, 2.6, 70),
    }
    garng = np.random.default_rng(15)
    n_gal = 520
    arm = garng.integers(0, 3, n_gal)
    G["gal"] = {
        "r0": garng.uniform(30, 560, n_gal),
        "a0": arm * (2 * np.pi / 3) + garng.normal(0, 0.42, n_gal),
        "spd": garng.uniform(0.10, 0.30, n_gal),
        "r": garng.uniform(0.8, 2.4, n_gal),
        "tone": garng.uniform(0, 1, n_gal),
        "ph": garng.uniform(0, 6.28, n_gal),
    }
    G["neb"] = [
        (radial_sprite(560, (88, 60, 200)), 300, 620, 0.50),
        (radial_sprite(640, (20, 90, 160)), 800, 1050, 0.42),
        (radial_sprite(480, (120, 50, 170)), 560, 400, 0.36),
    ]
    G["sil4"] = silhouette_points(370, 1500, 0.62, 1, 21)  # solo referencia de forma
    G["thought"] = {
        "x0": np.random.default_rng(16).uniform(470, 610, 90),
        "ph": np.random.default_rng(17).uniform(0, 1, 90),
        "dir": np.random.default_rng(18).uniform(-1, 1, 90),
        "r": np.random.default_rng(19).uniform(1.4, 3.0, 90),
    }
    G["font_sub"] = ImageFont.truetype(FONT_BOLD, 52)
    G["font_q"] = ImageFont.truetype(FONT_XBOLD, 76)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 34)


# ---------------------------------------------------------------- capa destars

def draw_stars(layer_draw, t, brightness=1.0, drift=1.0):
    for li, st in enumerate(G["stars"]):
        for i in range(len(st["x"])):
            x = (st["x"][i] + t * st["speed"] * drift * (li + 1) * 0.35) % W
            y = st["y"][i]
            tw = 0.55 + 0.45 * math.sin(t * 1.7 + st["ph"][i])
            a = int(255 * st["bright"][i] * tw * brightness)
            if a <= 8:
                continue
            r = st["r"][i]
            c = (190, 215, 255, a) if (i + li) % 3 else (150, 230, 255, a)
            layer_draw.ellipse([x - r, y - r, x + r, y + r], fill=c)


# ---------------------------------------------------------------- escenas

def scene_gancho(base, t):
    d = ImageDraw.Draw(G["layer"])
    zoom = 1 + 0.05 * (t / 5.08)
    cx, cy = W / 2, 900

    def tf(p):
        return ((p[0] - cx) * zoom + cx, (p[1] - cy) * zoom + cy)

    dissolve = smoothstep(2.0, 3.7, t)
    fade_in = smoothstep(0.0, 0.6, t)
    pts = G["sil1"]
    for i in range(len(pts)):
        ang = G["sil1_dir"][i]
        vel = G["sil1_vel"][i]
        ph = G["sil1_ph"][i]
        jx = math.sin(t * 2.4 + ph) * 3
        jy = math.cos(t * 2.1 + ph) * 3
        x = pts[i][0] + jx + math.cos(ang) * vel * dissolve + math.sin(dissolve * 5 + ph) * 26 * dissolve
        y = pts[i][1] + jy + math.sin(ang) * vel * dissolve - 40 * dissolve * dissolve
        x, y = tf((x, y))
        pulse = 0.72 + 0.28 * math.sin(t * 3 + ph)
        a = int(235 * fade_in * pulse * (1 - 0.55 * dissolve))
        if a <= 6:
            continue
        r = 2.2 + 1.4 * (1 - dissolve)
        col = CYAN if i % 3 else VIOLET
        if i % 7 == 0:
            col = WHITE
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, a))

    grid_a = smoothstep(2.5, 4.7, t)
    if grid_a > 0:
        for i in range(len(G["grid"])):
            gx = G["grid"][i][0] + G["grid_jit"][i][0]
            gy = G["grid"][i][1] + G["grid_jit"][i][1]
            wave = 0.5 + 0.5 * math.sin(gx * 0.012 + gy * 0.008 - t * 2.0 + G["grid_ph"][i])
            a = int(120 * grid_a * (0.25 + 0.75 * wave ** 6))
            if a <= 6:
                continue
            gx, gy = tf((gx, gy))
            d.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(*CYAN, a))
    draw_stars(d, t, brightness=0.9)


def scene_campo_cuantico(base, t):
    lt = t - SCENES[1]["start"]
    d = ImageDraw.Draw(G["layer"])
    zoom = 1.14 - 0.14 * clamp(lt / 10.6)
    cx, cy = W / 2, 960

    def tf(p):
        return ((p[0] - cx) * zoom + cx + math.sin(lt * 0.3) * 12,
                (p[1] - cy) * zoom + cy)

    for i in range(len(G["grid"])):
        gx = G["grid"][i][0] + G["grid_jit"][i][0]
        gy = G["grid"][i][1] + G["grid_jit"][i][1]
        phase = (gx * 0.6 + gy * 0.8) * 0.011 - lt * 2.4 + G["grid_ph"][i] * 0.15
        band = max(0.0, math.sin(phase)) ** 8
        breathe = 0.5 + 0.5 * math.sin(lt * 1.3 + G["grid_ph"][i])
        a = int(50 + 150 * band + 40 * breathe)
        a = min(a, 235)
        x, y = tf((gx, gy))
        r = 2.0 + 2.6 * band
        col = VIOLET if band < 0.35 else CYAN
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, a))
        if band > 0.55:
            d.line([x - 7, y, x + 7, y], fill=(*CYAN, int(a * 0.5)), width=1)
            d.line([x, y - 7, x, y + 7], fill=(*CYAN, int(a * 0.5)), width=1)

    for k, t0 in enumerate(G["exc_times"]):
        dt = t - t0
        if dt < 0 or dt > 1.6:
            continue
        ex, ey = G["exc_pos"][k]
        p = dt / 1.6
        rad = 20 + ease_out(p) * 210
        a = int(200 * (1 - p))
        d.ellipse([ex - rad, ey - rad, ex + rad, ey + rad], outline=(*CYAN, a), width=3)
        py = ey - ease_out(p) * 340
        px = ex + math.sin(p * 6) * 18
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(*WHITE, a))
        d.ellipse([px - 11, py - 11, px + 11, py + 11], outline=(*CYAN, int(a * 0.6)), width=2)

    amb = G["ambient"]
    for i in range(len(amb["x"])):
        y = (amb["y"][i] - lt * amb["sp"][i]) % H
        x = amb["x"][i] + math.sin(lt * 0.8 + amb["ph"][i]) * 24
        a = int(90 + 60 * math.sin(lt * 2 + amb["ph"][i]))
        r = amb["r"][i]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*VIOLET, max(a, 20)))
    draw_stars(d, t, brightness=0.55)


def scene_electromagnetico(base, t):
    lt = t - SCENES[2]["start"]
    d = ImageDraw.Draw(G["layer"])

    # Atomo estilizado arriba
    ax, ay = W / 2, 470
    for ring_i, rot in enumerate([0.5, -0.5]):
        pts = []
        for k in range(61):
            th = 2 * np.pi * k / 60
            ex = 150 * math.cos(th)
            ey = 52 * math.sin(th)
            rx = ex * math.cos(rot) - ey * math.sin(rot)
            ry = ex * math.sin(rot) + ey * math.cos(rot)
            pts.append((ax + rx, ay + ry))
        d.line(pts, fill=(*VIOLET, 110), width=2)
        th_e = lt * 2.4 + ring_i * np.pi
        ex = 150 * math.cos(th_e)
        ey = 52 * math.sin(th_e)
        rx = ex * math.cos(rot) - ey * math.sin(rot)
        ry = ex * math.sin(rot) + ey * math.cos(rot)
        d.ellipse([ax + rx - 7, ay + ry - 7, ax + rx + 7, ay + ry + 7], fill=(*CYAN, 240))
    for rr, aa in [(26, 220), (14, 255)]:
        d.ellipse([ax - rr, ay - rr, ax + rr, ay + rr], fill=(*VIOLET, aa))

    # Ondas electromagneticas
    cy1, cy2 = 940, 1290
    for wave_i, (cyw, amp, col, speed, wavelength) in enumerate([
        (cy1, 120, CYAN, 2.6, 400), (cy2, 62, VIOLET, 2.6, 400),
    ]):
        pts = []
        for x in range(-20, W + 21, 10):
            y = cyw + amp * math.sin(2 * np.pi * x / wavelength - lt * speed + wave_i * 1.2)
            pts.append((x, y))
        d.line(pts, fill=(*col, 220), width=4)
        pts2 = [(x, y + 16) for x, y in pts]
        d.line(pts2, fill=(*col, 60), width=2)
    for x in range(60, W, 120):
        y1 = cy1 + 120 * math.sin(2 * np.pi * x / 400 - lt * 2.6)
        y2 = cy2 + 62 * math.sin(2 * np.pi * x / 400 - lt * 2.6 + 1.2)
        d.line([x, y1, x, y2], fill=(120, 160, 255, 36), width=1)

    # Rayos de luz
    for k, t0 in enumerate([17.4, 20.6]):
        dt = t - t0
        if 0 <= dt <= 1.1:
            p = dt / 1.1
            a = int(220 * (1 - p))
            x0, y0 = -100 + p * 500, 700
            x1, y1 = 500 + p * 500, 1500
            d.line([x0, y0, x1, y1], fill=(*WHITE, a), width=5)
            d.line([x0 + 26, y0, x1 + 26, y1], fill=(*CYAN, int(a * 0.5)), width=2)

    amb = G["ambient"]
    for i in range(len(amb["x"])):
        y = (amb["y"][i] - lt * amb["sp"][i] * 0.6) % H
        x = amb["x"][i] + math.sin(lt * 0.6 + amb["ph"][i]) * 30
        r = amb["r"][i]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*CYAN, 70))
    draw_stars(d, t, brightness=0.5)


def scene_reflexion(base, t):
    lt = t - SCENES[3]["start"]
    for i, (spr, nx, ny, inten) in enumerate(G["neb"]):
        add_sprite(base, spr, nx + math.sin(lt * 0.12 + i * 2) * 60,
                   ny + math.cos(lt * 0.10 + i) * 40, inten * (0.85 + 0.15 * math.sin(lt * 0.5 + i)))

    d = ImageDraw.Draw(G["layer"])
    g = G["gal"]
    gcx, gcy = W / 2 + 40, 800
    for i in range(len(g["r0"])):
        r = g["r0"][i] * (1 + 0.05 * math.sin(lt * 0.4 + g["ph"][i]))
        ang = g["a0"][i] + lt * g["spd"][i] * (240 / (r + 90))
        x = gcx + r * math.cos(ang)
        y = gcy + r * math.sin(ang) * 0.72
        tw = 0.6 + 0.4 * math.sin(lt * 2 + g["ph"][i])
        a = int(190 * tw)
        col = WHITE if g["tone"][i] > 0.72 else (CYAN if g["tone"][i] > 0.4 else VIOLET)
        rr = g["r"][i]
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(*col, a))

    for k in range(4):
        t0 = SCENES[3]["start"] + 0.4 + k * 1.9
        dt = t - t0
        if 0 <= dt <= 2.6:
            p = dt / 2.6
            rad = 40 + ease_out(p) * 620
            a = int(130 * (1 - p))
            d.ellipse([gcx - rad, gcy - rad * 0.72, gcx + rad, gcy + rad * 0.72],
                      outline=(*CYAN, a), width=2)

    # Silueta con rim light (capa frontal, no aditiva)
    fg = G["fg"]
    fd = ImageDraw.Draw(fg)
    px, py, s = 370, 1500, 0.62
    breath = 1 + 0.012 * math.sin(lt * 1.6)
    hr = 95 * s * breath
    fd.ellipse([px - 78 * s, py - 150 * s - hr, px + 78 * s, py - 150 * s + hr], fill=(4, 6, 12, 255))
    fd.ellipse([px - 215 * s, py + 195 * s - 180 * s, px + 215 * s, py + 195 * s + 180 * s],
               fill=(4, 6, 12, 255))
    fd.rectangle([px - 215 * s, py + 195 * s, px + 215 * s, H], fill=(4, 6, 12, 255))
    rim = G["rim"]
    rd = ImageDraw.Draw(rim)
    rd.ellipse([px - 78 * s - 5, py - 150 * s - hr - 5, px + 78 * s + 5, py - 150 * s + hr + 5],
               outline=(*CYAN, 190), width=4)
    rd.arc([px - 215 * s - 5, py + 195 * s - 180 * s - 5, px + 215 * s + 5, py + 195 * s + 180 * s + 5],
           180, 360, fill=(*CYAN, 150), width=4)
    draw_stars(d, t, brightness=0.8, drift=1.6)


def scene_cierre(base, t):
    lt = t - SCENES[4]["start"]
    calm = clamp(lt / 9.45)
    d = ImageDraw.Draw(G["layer"])

    # Lineas de campo que se calman
    for li in range(5):
        y0 = 480 + li * 210
        amp = 42 * (1 - calm) + 7
        col = CYAN if li % 2 == 0 else VIOLET
        pts = []
        for x in range(-20, W + 21, 14):
            y = y0 + amp * math.sin(2 * np.pi * x / 520 - lt * (1.4 - calm) + li)
            pts.append((x, y))
        d.line(pts, fill=(*col, int(90 - 30 * calm)), width=2)

    # Auroras suaves al final
    aur = smoothstep(5.6, 7.6, lt)
    if aur > 0:
        for k, col in enumerate([CYAN, VIOLET]):
            pts_top, pts_bot = [], []
            for x in range(-20, W + 21, 16):
                yc = 700 + k * 330 + 90 * math.sin(2 * np.pi * x / 700 - lt * 0.7 + k * 2)
                pts_top.append((x, yc - 60))
                pts_bot.append((x, yc + 60))
            poly = pts_top + pts_bot[::-1]
            d.polygon(poly, fill=(*col, int(26 * aur)))

    # Partículas de "pensamiento" que chocan con el campo y se dispersan
    th = G["thought"]
    for i in range(len(th["x0"])):
        lt_i = (lt * 0.42 + th["ph"][i]) % 1.0
        y = 1560 - lt_i * 900
        x0 = th["x0"][i]
        if y > 800:
            x = x0 + math.sin(lt * 2 + i) * 16
            a = int(200 * min(1, lt_i * 6))
        else:
            dy = 800 - y
            x = x0 + th["dir"][i] * dy * 2.1
            a = int(200 * clamp(1 - dy / 420))
        if a <= 6:
            continue
        r = th["r"][i]
        col = VIOLET if i % 2 else CYAN
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, a))
    d.line([120, 800, W - 120, 800], fill=(*CYAN, int(70 + 40 * math.sin(lt * 2))), width=2)
    draw_stars(d, t, brightness=0.65 - 0.25 * calm)


def scene_pregunta(base, t):
    lt = t - SCENES[5]["start"]
    d = ImageDraw.Draw(G["layer"])
    gcx, gcy = W / 2, 900
    for k in range(3):
        dt = (lt + k * 1.6) % 4.8
        rad = 60 + dt * 150
        a = int(70 * (1 - dt / 4.8))
        d.ellipse([gcx - rad, gcy - rad, gcx + rad, gcy + rad], outline=(*VIOLET, a), width=2)
    rng = np.random.default_rng(23)
    for i in range(90):
        x = (rng.uniform(0, W) + lt * rng.uniform(6, 22)) % W
        y = rng.uniform(0, H) + math.sin(lt * 0.5 + i) * 18
        r = rng.uniform(1.0, 2.4)
        a = int(80 + 70 * math.sin(lt * 1.5 + i))
        col = CYAN if i % 3 else VIOLET
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, max(a, 25)))
    draw_stars(d, t, brightness=0.9)


SCENE_FUNCS = {
    1: scene_gancho, 2: scene_campo_cuantico, 3: scene_electromagnetico,
    4: scene_reflexion, 5: scene_cierre, 6: scene_pregunta,
}


def scene_rgb(scene_id, t):
    base = G["bg"].copy()
    G["layer"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    G["fg"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    G["rim"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENE_FUNCS[scene_id](base, t)

    layer = G["layer"]
    emissive = np.asarray(layer, dtype=np.float32) / 255.0
    emissive = emissive[:, :, :3] * emissive[:, :, 3:4]
    glow_img = Image.fromarray((np.clip(emissive, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(14))
    glow = np.asarray(glow_img, dtype=np.float32) / 255.0
    base = screen(base, emissive)
    base = screen(base, glow * 0.85)

    rim = G["rim"]
    if rim.getbbox():
        rim_blur = rim.filter(ImageFilter.GaussianBlur(10))
        rim_np = np.asarray(rim_blur, dtype=np.float32) / 255.0
        base = screen(base, rim_np[:, :, :3] * rim_np[:, :, 3:4] * 0.8)

    base *= G["vig"]
    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))
    fg = G["fg"]
    if fg.getbbox():
        img = Image.alpha_composite(img.convert("RGBA"), fg).convert("RGB")
    return img


# ---------------------------------------------------------------- textos

def active_caption(t):
    for cap in CAPTIONS:
        if cap["start"] <= t <= cap["end"]:
            return cap
    return None


def draw_caption(img, cap, t):
    fade = min(smoothstep(cap["start"], cap["start"] + 0.12, t),
               1 - smoothstep(cap["end"] - 0.12, cap["end"], t))
    if fade <= 0:
        return
    d = ImageDraw.Draw(img)
    font = G["font_sub"]
    lines = cap["lines"]
    ys = [1470] if len(lines) == 1 else [1428, 1512]
    alpha = int(255 * fade)
    for li, line in enumerate(lines):
        widths = [font.getlength(w["text"] + " ") for w in line]
        total_w = sum(widths) - font.getlength(" ")
        x = W / 2 - total_w / 2
        for wi, w in enumerate(line):
            key = KEY_COLORS.get(w["key"])
            color = KEY_RGB[key] if key else WHITE
            color = (*color, alpha)
            d.text((x, ys[li]), w["text"], font=font, fill=color, anchor="lm",
                   stroke_width=3, stroke_fill=(0, 0, 0, int(200 * fade)))
            x += widths[wi]


def draw_final_question(img, t):
    lt = t - SCENES[5]["start"]
    fade = smoothstep(0.25, 1.1, lt)
    if fade <= 0:
        return
    d = ImageDraw.Draw(img)
    font = G["font_q"]
    alpha = int(255 * fade)
    pulse = 1 + 0.012 * math.sin(lt * 2.2)
    lines = [
        [("¿Qué", None), ("parte", None), ("del", None)],
        [("universo", "cyan"), ("todavía", None)],
        [("no", None), ("comprendemos?", None)],
    ]
    ys = [800, 906, 1012]
    for li, line in enumerate(lines):
        space = font.getlength(" ")
        widths = [font.getlength(w) for w, _ in line]
        total_w = sum(widths) + space * (len(line) - 1)
        x = W / 2 - total_w / 2
        for wi, (word, key) in enumerate(line):
            color = KEY_RGB[key] if key else WHITE
            d.text((x, ys[li]), word, font=font, fill=(*color, alpha), anchor="lm",
                   stroke_width=4, stroke_fill=(2, 4, 10, int(220 * fade)))
            x += widths[wi] + space
    accent_a = int(200 * smoothstep(0.9, 1.6, lt))
    d.line([W / 2 - 110, 1130, W / 2 + 110, 1130], fill=(*CYAN, accent_a), width=4)
    d.ellipse([W / 2 - 5, 1125, W / 2 + 5, 1135], fill=(*WHITE, accent_a))


# ---------------------------------------------------------------- frame

def scene_at(t):
    for sc in SCENES:
        if sc["start"] <= t < sc["end"]:
            return sc
    return SCENES[-1]


def render_frame(i):
    t = i / FPS
    sc = scene_at(t)
    img = scene_rgb(sc["id"], t)

    # Crossfade de 0.4 s en los cortes
    idx = SCENES.index(sc)
    xf = 0.2
    if idx > 0 and t < sc["start"] + xf:
        prev = SCENES[idx - 1]
        prev_img = scene_rgb(prev["id"], t)
        img = Image.blend(prev_img, img, smoothstep(sc["start"] - xf, sc["start"] + xf, t))
    elif idx < len(SCENES) - 1:
        nxt = SCENES[idx + 1]
        if t > nxt["start"] - xf:
            next_img = scene_rgb(nxt["id"], t)
            img = Image.blend(img, next_img, smoothstep(nxt["start"] - xf, nxt["start"] + xf, t))

    if sc["id"] == 6:
        draw_final_question(img, t)
    else:
        cap = active_caption(t)
        if cap:
            draw_caption(img, cap, t)
    return img


def render_chunk(args):
    start, end = args
    for i in range(start, end):
        img = render_frame(i)
        img.save(os.path.join(BASE, "frames", f"f_{i:05d}.jpg"), quality=93)
    return end - start


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "previews"
    if mode == "previews":
        init_worker()
        os.makedirs(os.path.join(BASE, "previews"), exist_ok=True)
        for t in [1.2, 3.4, 8.0, 12.5, 18.5, 21.0, 26.5, 29.0, 33.0, 37.5, 42.5, 44.5]:
            img = render_frame(int(t * FPS))
            img.save(os.path.join(BASE, "previews", f"preview_{t:04.1f}.png"))
            print("preview", t)
    elif mode == "frames":
        os.makedirs(os.path.join(BASE, "frames"), exist_ok=True)
        n_chunks = 90
        chunk = N_FRAMES // n_chunks + 1
        tasks = [(s, min(s + chunk, N_FRAMES)) for s in range(0, N_FRAMES, chunk)]
        done = 0
        with Pool(5, initializer=init_worker) as pool:
            for n in pool.imap_unordered(render_chunk, tasks):
                done += n
                print(f"{done}/{N_FRAMES} frames", flush=True)
        print("Render completo.")


main()
