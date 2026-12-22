"""Renderizador 2D estilo 'Asi se hace' (PIEZAVERSO): 1080x1920, 30 fps.

Uso:
  python3 render_video.py previews
  python3 render_video.py frames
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
FINAL_CARD = TL["final_card"]

CYAN = (34, 211, 238)
VIOLET = (167, 139, 250)
WHITE = (235, 242, 255)
KEY_RGB = {"cyan": CYAN, "violet": VIOLET}

FONT_BOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-Bold.ttf")
FONT_XBOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-ExtraBold.ttf")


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


def screen(base, layer):
    return 1 - (1 - base) * (1 - np.clip(layer, 0, 1))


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
    G["sil1"] = silhouette_points(540, 980, 1.0, 520, 11)
    n = len(G["sil1"])
    srng = np.random.default_rng(12)
    G["sil1_dir"] = srng.uniform(0, 2 * np.pi, n)
    G["sil1_vel"] = srng.uniform(70, 260, n)
    G["sil1_ph"] = srng.uniform(0, 6.28, n)
    gx, gy = np.meshgrid(np.arange(-80, W + 80, 118), np.arange(-80, H + 80, 118))
    G["grid"] = np.stack([gx.ravel(), gy.ravel()], axis=1).astype(np.float32)
    grng = np.random.default_rng(13)
    G["grid_jit"] = grng.uniform(-16, 16, G["grid"].shape).astype(np.float32)
    G["grid_ph"] = grng.uniform(0, 6.28, len(G["grid"])).astype(np.float32)
    G["exc_times"] = [8.0, 10.6, 13.2, 15.0]
    erng = np.random.default_rng(14)
    G["exc_pos"] = [(erng.uniform(200, 880), erng.uniform(700, 1350)) for _ in G["exc_times"]]
    G["ambient"] = {
        "x": erng.uniform(0, W, 70), "y": erng.uniform(0, H, 70),
        "sp": erng.uniform(20, 70, 70), "ph": erng.uniform(0, 6.28, 70),
        "r": erng.uniform(1.0, 2.6, 70),
    }
    G["font_sub"] = ImageFont.truetype(FONT_BOLD, 52)
    G["font_badge"] = ImageFont.truetype(FONT_BOLD, 36)
    G["font_title"] = ImageFont.truetype(FONT_XBOLD, 64)
    G["font_huge"] = ImageFont.truetype(FONT_XBOLD, 110)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 38)
    G["font_card_title"] = ImageFont.truetype(FONT_XBOLD, 110)
    G["font_card_sub"] = ImageFont.truetype(FONT_BOLD, 44)


# ---------------------------------------------------------------- textos grandes (estilo PIEZAVERSO)

def T(text, key=None):
    return (text, key)


SCENE_TITLES = {
    1: [{"t0": 0.3, "t1": 6.2, "y0": 240, "blocks": [
        {"kind": "title", "lines": [[T("ASÍ"), T("VIBRA"), T("EL")], [T("UNIVERSO", "cyan")]]},
        {"kind": "title", "gap": 26, "lines": [[T("¿QUÉ"), T("ES"), T("LA")], [T("FRECUENCIA?", "cyan")]]},
    ]}],
    2: [{"t0": 0.25, "t1": 9.2, "y0": 210, "blocks": [
        {"kind": "badge", "text": "PASO 1"},
        {"kind": "title", "lines": [[T("CAMPOS", "violet")], [T("CUÁNTICOS", "violet")]]},
        {"kind": "small", "gap": 18, "lines": [[T("la materia son excitaciones de campo")]]},
    ]}],
    3: [{"t0": 0.25, "t1": 11.6, "y0": 200, "blocks": [
        {"kind": "badge", "text": "PASO 2"},
        {"kind": "title", "lines": [[T("FRECUENCIA", "cyan")]]},
        {"kind": "huge", "gap": 14, "lines": [[T("E", "cyan"), T(" = h · f")]]},
        {"kind": "small", "gap": 10, "lines": [[T("energía de un fotón")]]},
    ]}],
    4: [{"t0": 0.25, "t1": 10.3, "y0": 200, "blocks": [
        {"kind": "badge", "text": "PASO 3"},
        {"kind": "title", "lines": [[T("ENTRELAZAMIENTO", "violet")]]},
        {"kind": "small", "gap": 16, "lines": [[T("dos partículas, un mismo estado")]]},
    ]}],
    5: [
        {"t0": 0.2, "t1": 4.1, "y0": 270, "blocks": [
            {"kind": "title", "lines": [[T("LOS"), T("PENSAMIENTOS")], [T("NO"), T("ATRAEN"), T("COSAS")]]},
        ]},
        {"t0": 4.3, "t1": 8.1, "y0": 270, "blocks": [
            {"kind": "title", "lines": [[T("LA «LEY DE"), T("ATRACCIÓN»")], [T("NO ES UN"), T("PRINCIPIO")], [T("CIENTÍFICO")]]},
        ]},
        {"t0": 8.3, "t1": 12.1, "y0": 270, "blocks": [
            {"kind": "title", "lines": [[T("LA FRECUENCIA SÍ ES")], [T("OSCILACIÓN", "cyan"), T("MEDIBLE", "cyan")]]},
        ]},
    ],
    6: [
        {"t0": 0.2, "t1": 4.9, "y0": 240, "blocks": [
            {"kind": "title", "lines": [[T("¿QUÉ"), T("QUIERES"), T("VER")], [T("POR"), T("DENTRO"), T("LA"), T("PRÓXIMA?")]]},
        ]},
        {"t0": 2.6, "t1": 4.9, "y0": 620, "blocks": [
            {"kind": "huge", "lines": [[T("SUSCRÍBETE", "cyan")]]},
        ]},
    ],
}


def draw_blocks(draw, blocks, y0, alpha):
    fonts = {"badge": G["font_badge"], "title": G["font_title"],
             "huge": G["font_huge"], "small": G["font_small"]}
    heights = {"badge": 56, "title": 82, "huge": 132, "small": 52}
    y = y0
    for bi, block in enumerate(blocks):
        if bi > 0:
            y += block.get("gap", 12)
        kind = block["kind"]
        font = fonts[kind]
        if kind == "badge":
            text = block["text"]
            tw = font.getlength(text)
            x = W / 2 - tw / 2
            draw.text((x, y), text, font=font, fill=(*CYAN, alpha), anchor="lm",
                      stroke_width=2, stroke_fill=(0, 0, 0, int(alpha * 0.8)))
            y += heights[kind]
            continue
        for line in block["lines"]:
            space = font.getlength(" ")
            widths = [font.getlength(w) for w, _ in line]
            total_w = sum(widths) + space * (len(line) - 1)
            x = W / 2 - total_w / 2
            for wi, (word, key) in enumerate(line):
                color = KEY_RGB[key] if key else (WHITE if kind != "small" else (190, 205, 230))
                stroke = 4 if kind in ("title", "huge") else 2
                draw.text((x, y), word, font=font, fill=(*color, alpha), anchor="lm",
                          stroke_width=stroke, stroke_fill=(2, 4, 10, int(alpha * 0.85)))
                x += widths[wi] + space
            y += heights[kind]


def draw_scene_titles(img, scene_id, t):
    sc = SCENES[scene_id - 1]
    lt = t - sc["start"]
    for entry in SCENE_TITLES.get(scene_id, []):
        if entry["t0"] <= lt <= entry["t1"]:
            fade = min(smoothstep(entry["t0"], entry["t0"] + 0.35, lt),
                       1 - smoothstep(entry["t1"] - 0.3, entry["t1"], lt))
            if fade > 0:
                draw_blocks(ImageDraw.Draw(img), entry["blocks"], entry["y0"], int(255 * fade))


# ---------------------------------------------------------------- estrellas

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
    zoom = 1 + 0.05 * (t / 6.54)
    cx, cy = W / 2, 1000

    def tf(p):
        return ((p[0] - cx) * zoom + cx, (p[1] - cy) * zoom + cy)

    dissolve = smoothstep(2.6, 4.6, t)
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
    grid_a = smoothstep(3.4, 5.8, t)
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


def scene_campos(base, t):
    lt = t - SCENES[1]["start"]
    d = ImageDraw.Draw(G["layer"])
    zoom = 1.14 - 0.14 * clamp(lt / 9.5)
    cx, cy = W / 2, 1050

    def tf(p):
        return ((p[0] - cx) * zoom + cx + math.sin(lt * 0.3) * 12,
                (p[1] - cy) * zoom + cy)

    for i in range(len(G["grid"])):
        gx = G["grid"][i][0] + G["grid_jit"][i][0]
        gy = G["grid"][i][1] + G["grid_jit"][i][1]
        phase = (gx * 0.6 + gy * 0.8) * 0.011 - lt * 2.4 + G["grid_ph"][i] * 0.15
        band = max(0.0, math.sin(phase)) ** 8
        breathe = 0.5 + 0.5 * math.sin(lt * 1.3 + G["grid_ph"][i])
        a = min(int(50 + 150 * band + 40 * breathe), 235)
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
    draw_stars(d, t, brightness=0.55)


def scene_frecuencia(base, t):
    lt = t - SCENES[2]["start"]
    d = ImageDraw.Draw(G["layer"])
    boost = smoothstep(8.6, 10.6, lt)  # "mas frecuencia, mas energia"
    cy1, cy2 = 1000, 1330
    for wave_i, (cyw, amp, col) in enumerate([(cy1, 110, CYAN), (cy2, 60, VIOLET)]):
        wavelength = 420 / (1 + 0.9 * boost)
        speed = 2.6 * (1 + 0.7 * boost)
        pts = []
        for x in range(-20, W + 21, 10):
            y = cyw + amp * (1 + 0.35 * boost) * math.sin(2 * np.pi * x / wavelength - lt * speed + wave_i * 1.2)
            pts.append((x, y))
        d.line(pts, fill=(*col, 220), width=4)
        d.line([(x, y + 16) for x, y in pts], fill=(*col, 60), width=2)
    # Fotones: paquetes de energia que viajan con la onda
    n_ph = 10 + int(6 * boost)
    for k in range(n_ph):
        p = (lt * (0.35 + 0.25 * boost) + k / n_ph) % 1.0
        x = p * (W + 120) - 60
        wavelength = 420 / (1 + 0.9 * boost)
        y = cy1 + 110 * (1 + 0.35 * boost) * math.sin(2 * np.pi * x / wavelength - lt * 2.6 * (1 + 0.7 * boost))
        a = int(230 * math.sin(np.pi * p))
        r = 5 + 2 * boost
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*WHITE, a))
        d.ellipse([x - r * 2.4, y - r * 2.4, x + r * 2.4, y + r * 2.4], outline=(*CYAN, int(a * 0.5)), width=2)
        d.line([x - 46, y, x - 12, y], fill=(*CYAN, int(a * 0.35)), width=3)
    amb = G["ambient"]
    for i in range(len(amb["x"])):
        y = (amb["y"][i] - lt * amb["sp"][i] * 0.6) % H
        x = amb["x"][i] + math.sin(lt * 0.6 + amb["ph"][i]) * 30
        r = amb["r"][i]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*CYAN, 60))
    draw_stars(d, t, brightness=0.5)


def scene_conexiones(base, t):
    lt = t - SCENES[3]["start"]
    d = ImageDraw.Draw(G["layer"])
    pairs_y = [620, 920, 1220]
    for i, py in enumerate(pairs_y):
        lx, rx = 290, 790
        phase = math.sin(lt * 1.6 + i * 2.1)
        col = CYAN if phase > 0 else VIOLET
        bright = int(150 + 105 * abs(phase))
        # Enlace de entrelazamiento (arco)
        arc = []
        for k in range(31):
            u = k / 30
            x = lx + (rx - lx) * u
            y = py - 90 * math.sin(np.pi * u)
            arc.append((x, y))
        d.line(arc, fill=(*VIOLET, 90), width=3)
        # Partículas del par: mismo estado, al mismo tiempo
        for px in (lx, rx):
            r = 13 + 4 * abs(phase)
            d.ellipse([px - r, py - r, px + r, py + r], fill=(*col, bright))
            d.ellipse([px - r * 2, py - r * 2, px + r * 2, py + r * 2], outline=(*col, int(bright * 0.4)), width=2)
        # Mediciòn sincronizada: destello blanco simultaneo
        for t0 in [3.0 + i * 0.4, 6.4 + i * 0.4, 9.2]:
            dt = lt - t0
            if 0 <= dt <= 0.7:
                a = int(255 * (1 - dt / 0.7))
                rad = 20 + dt * 90
                for px in (lx, rx):
                    d.ellipse([px - rad, py - rad, px + rad, py + rad], outline=(*WHITE, a), width=3)
                    d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(*WHITE, a))
    amb = G["ambient"]
    for i in range(len(amb["x"])):
        y = (amb["y"][i] - lt * amb["sp"][i] * 0.4) % H
        x = amb["x"][i] + math.sin(lt * 0.5 + amb["ph"][i]) * 26
        r = amb["r"][i]
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*VIOLET, 55))
    draw_stars(d, t, brightness=0.6)


def scene_aclaracion(base, t):
    lt = t - SCENES[4]["start"]
    d = ImageDraw.Draw(G["layer"])
    for li in range(4):
        y0 = 760 + li * 240
        pts = []
        for x in range(-20, W + 21, 14):
            y = y0 + 22 * math.sin(2 * np.pi * x / 560 - lt * 0.8 + li)
            pts.append((x, y))
        col = CYAN if li % 2 == 0 else VIOLET
        d.line(pts, fill=(*col, 60), width=2)
    draw_stars(d, t, brightness=0.5)


def scene_cta(base, t):
    lt = t - SCENES[5]["start"]
    d = ImageDraw.Draw(G["layer"])
    gcx, gcy = W / 2, 1000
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


def scene_tarjeta(base, t):
    lt = t - SCENES[6]["start"]
    d = ImageDraw.Draw(G["layer"])
    rng = np.random.default_rng(31)
    for i in range(70):
        ang = rng.uniform(0, 2 * np.pi)
        rad = rng.uniform(200, 700)
        x = W / 2 + rad * math.cos(ang + lt * 0.15)
        y = 900 + rad * math.sin(ang + lt * 0.15) * 0.8
        r = rng.uniform(1.0, 2.2)
        a = int(60 + 50 * math.sin(lt * 1.2 + i))
        col = CYAN if i % 3 else VIOLET
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, max(a, 20)))
    draw_stars(d, t, brightness=0.9)


SCENE_FUNCS = {1: scene_gancho, 2: scene_campos, 3: scene_frecuencia, 4: scene_conexiones,
               5: scene_aclaracion, 6: scene_cta, 7: scene_tarjeta}


def scene_rgb(scene_id, t):
    base = G["bg"].copy()
    G["layer"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENE_FUNCS[scene_id](base, t)
    layer = G["layer"]
    emissive = np.asarray(layer, dtype=np.float32) / 255.0
    emissive = emissive[:, :, :3] * emissive[:, :, 3:4]
    glow_img = Image.fromarray((np.clip(emissive, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(14))
    glow = np.asarray(glow_img, dtype=np.float32) / 255.0
    base = screen(base, emissive)
    base = screen(base, glow * 0.85)
    base *= G["vig"]
    return Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))


# ---------------------------------------------------------------- subtitulos y tarjeta final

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
            d.text((x, ys[li]), w["text"], font=font, fill=(*color, alpha), anchor="lm",
                   stroke_width=3, stroke_fill=(0, 0, 0, int(200 * fade)))
            x += widths[wi]


def draw_final_card(img, t):
    sc = SCENES[6]
    lt = t - sc["start"]
    fade = smoothstep(0.2, 1.0, lt)
    if fade <= 0:
        return
    d = ImageDraw.Draw(img)
    alpha = int(255 * fade)
    blocks = [
        {"kind": "small", "lines": [[T(FINAL_CARD["kicker"], "cyan")]]},
        {"kind": "card_title", "gap": 30, "lines": [[T(FINAL_CARD["title"], "cyan")]]},
        {"kind": "card_sub", "gap": 34, "lines": [[T(FINAL_CARD["subtitle"])]]},
        {"kind": "small", "gap": 40, "lines": [[T(FINAL_CARD["hashtags"], "violet")]]},
    ]
    fonts = {"small": G["font_small"], "card_title": G["font_card_title"], "card_sub": G["font_card_sub"]}
    heights = {"small": 52, "card_title": 136, "card_sub": 58}
    y = 560
    for bi, block in enumerate(blocks):
        if bi > 0:
            y += block.get("gap", 12)
        kind = block["kind"]
        font = fonts[kind]
        for line in block["lines"]:
            space = font.getlength(" ")
            widths = [font.getlength(w) for w, _ in line]
            total_w = sum(widths) + space * (len(line) - 1)
            x = W / 2 - total_w / 2
            for wi, (word, key) in enumerate(line):
                color = KEY_RGB[key] if key else WHITE
                draw_k = 4 if kind == "card_title" else 2
                d.text((x, y), word, font=font, fill=(*color, alpha), anchor="lm",
                       stroke_width=draw_k, stroke_fill=(2, 4, 10, int(alpha * 0.85)))
                x += widths[wi] + space
            y += heights[kind]
    accent_a = int(220 * smoothstep(0.8, 1.5, lt))
    d.line([W / 2 - 130, 1120, W / 2 + 130, 1120], fill=(*CYAN, accent_a), width=4)
    d.ellipse([W / 2 - 5, 1115, W / 2 + 5, 1125], fill=(*WHITE, accent_a))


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
    idx = SCENES.index(sc)
    xf = 0.2
    if idx > 0 and t < sc["start"] + xf:
        prev_img = scene_rgb(SCENES[idx - 1]["id"], t)
        img = Image.blend(prev_img, img, smoothstep(sc["start"] - xf, sc["start"] + xf, t))
    elif idx < len(SCENES) - 1:
        nxt = SCENES[idx + 1]
        if t > nxt["start"] - xf:
            next_img = scene_rgb(nxt["id"], t)
            img = Image.blend(img, next_img, smoothstep(nxt["start"] - xf, nxt["start"] + xf, t))

    draw_scene_titles(img, sc["id"], t)
    if sc["id"] == 7:
        draw_final_card(img, t)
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
        for t in [2.0, 4.5, 10.0, 20.0, 25.5, 32.0, 36.5, 41.0, 45.5, 49.5, 53.5, 55.5, 58.5]:
            img = render_frame(int(t * FPS))
            img.save(os.path.join(BASE, "previews", f"preview_{t:04.1f}.png"))
            print("preview", t)
    elif mode == "frames":
        os.makedirs(os.path.join(BASE, "frames"), exist_ok=True)
        n_chunks = 120
        chunk = N_FRAMES // n_chunks + 1
        tasks = [(s, min(s + chunk, N_FRAMES)) for s in range(0, N_FRAMES, chunk)]
        done = 0
        with Pool(5, initializer=init_worker) as pool:
            for n in pool.imap_unordered(render_chunk, tasks):
                done += n
                print(f"{done}/{N_FRAMES} frames", flush=True)
        print("Render completo.")


main()
