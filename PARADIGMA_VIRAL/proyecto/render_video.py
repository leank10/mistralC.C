"""Renderizador 2.5D viral v2: cold open impactante, camara dinamica, neon, keywords sync.
1080x1920, 30 fps. Usage: python3 render_video.py previews | frames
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
EVENTS = TL["keyword_events"]
FINAL_CARD = TL["final_card"]

CYAN = (0, 229, 255)
VIOLET = (139, 92, 246)
MAGENTA = (255, 47, 214)
RED = (255, 59, 92)
LIME = (163, 255, 18)
WHITE = (235, 242, 255)
POPUP_COLORS = {
    "REALIDAD": VIOLET, "INTERPRETACIÓN": CYAN, "PROGRAMA": CYAN,
    "BOB PROCTOR": VIOLET, "PARADIGMA": VIOLET, "CONSCIENTE": CYAN,
    "SUBCONSCIENTE": VIOLET, "12%": CYAN, "88%": VIOLET, "IMAGEN": CYAN,
    "GRABADO": VIOLET, "COMBINAN": CYAN, "RESULTADOS": CYAN, "LIMITANTE": RED,
    "DISCO RAYADO": MAGENTA, "REESCRIBIR": LIME, "REEMPLAZA": LIME, "CAMBIARLO": LIME,
}
EV = {(e["seg"], e["key"]): e["t"] for e in EVENTS}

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
    top = np.array([3, 4, 10], dtype=np.float32)
    mid = np.array([8, 10, 28], dtype=np.float32)
    bot = np.array([4, 4, 12], dtype=np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = np.where(y < 0.55, top + (mid - top) * (y / 0.55), mid + (bot - mid) * ((y - 0.55) / 0.45))
    return np.repeat(bg, W, axis=1).astype(np.float32) / 255.0


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    r = np.sqrt(dx * dx + dy * dy) / 1.414
    return (1.0 - 0.45 * np.clip(r * 1.25, 0, 1) ** 1.6)[:, :, None].astype(np.float32)


def screen(base, layer):
    return 1 - (1 - base) * (1 - np.clip(layer, 0, 1))


G = {}


def init_worker():
    G["bg"] = make_background()
    G["vig"] = make_vignette()
    rng = np.random.default_rng(7)
    G["stars"] = [{
        "x": rng.uniform(-900, 900, 70), "y": rng.uniform(-700, 700, 70),
        "z": rng.uniform(-800, -350, 70), "r": rng.uniform(1.0, 2.6, 70),
        "ph": rng.uniform(0, 6.28, 70),
    } for _ in range(2)]
    G["fg_part"] = {
        "x": rng.uniform(-700, 700, 22), "y": rng.uniform(-800, 800, 22),
        "z": rng.uniform(280, 420, 22), "r": rng.uniform(6, 16, 22),
        "sp": rng.uniform(10, 30, 22), "ph": rng.uniform(0, 6.28, 22),
    }
    G["font_sub"] = ImageFont.truetype(FONT_BOLD, 56)
    G["font_badge"] = ImageFont.truetype(FONT_BOLD, 36)
    G["font_title"] = ImageFont.truetype(FONT_XBOLD, 64)
    G["font_huge"] = ImageFont.truetype(FONT_XBOLD, 110)
    G["font_label"] = ImageFont.truetype(FONT_XBOLD, 44)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 36)
    G["font_card_title"] = ImageFont.truetype(FONT_XBOLD, 76)
    G["font_card_sub"] = ImageFont.truetype(FONT_BOLD, 42)
    G["font_card_kicker"] = ImageFont.truetype(FONT_BOLD, 36)


# ---------------------------------------------------------------- camara 2.5D

def get_cam(t, scene_id):
    lt = t - SCENES[scene_id - 1]["start"]
    cam = {"x": 40 * math.sin(t * 0.25), "y": -60 + 30 * math.sin(t * 0.18),
           "z": 950 - 90 * smoothstep(0, 6, lt) + 25 * math.sin(t * 0.3), "f": 950.0}
    if scene_id == 1:
        # Cold open: arranca en primer plano y hace zoom out rapido
        cam["z"] = 320 + 640 * ease_out(lt / 2.6) + 25 * math.sin(t * 0.3)
        cam["y"] = -60 + 120 * (1 - ease_out(lt / 2.6))
    if scene_id == 2:
        cam["x"] = 150 * math.sin(lt * 0.5)  # orbita alrededor del nucleo
    if scene_id == 5:
        cam["z"] = 900 - 120 * smoothstep(0, 5, lt)
    if scene_id == 6:
        t_disco = EV.get(("06_loop", "DISCO RAYADO"), 41.14)
        cam["z"] = 950 - 350 * smoothstep(t_disco - 0.3, t_disco + 0.8, t)
    if scene_id == 8:
        cam["z"] = 900 + 320 * smoothstep(0, 5, lt)
    return cam


def proj(cam, x, y, z):
    depth = max(120.0, z + cam["z"])
    s = cam["f"] / depth
    return (W / 2 + (x - cam["x"]) * s, H / 2 + (y - cam["y"]) * s, s)


def neon_line(d, cam, pts3, color, alpha=220, width=3, closed=False):
    pts = [proj(cam, *p) for p in pts3]
    xy = [(p[0], p[1]) for p in pts]
    if closed:
        xy.append(xy[0])
    if len(xy) > 1:
        d.line(xy, fill=(*color, int(alpha)), width=max(1, int(width * pts[0][2])))


def neon_ellipse(d, cam, x, y, z, rx, ry, color, alpha=220, width=3, fill=None, n=48):
    pts = [(x + rx * math.cos(2 * np.pi * k / n), y + ry * math.sin(2 * np.pi * k / n), z)
           for k in range(n)]
    if fill:
        poly = [proj(cam, *p) for p in pts]
        d.polygon([(p[0], p[1]) for p in poly], fill=(*fill, 90))
    neon_line(d, cam, pts, color, alpha, width, closed=True)


def draw_stars(d, cam, t, brightness=1.0):
    for li, st in enumerate(G["stars"]):
        for i in range(len(st["x"])):
            sx, sy, s = proj(cam, st["x"][i], st["y"][i], st["z"][i])
            if not (-20 < sx < W + 20 and -20 < sy < H + 20):
                continue
            tw = 0.55 + 0.45 * math.sin(t * 1.7 + st["ph"][i])
            a = int(200 * st["r"][i] / 2.6 * tw * brightness)
            if a <= 8:
                continue
            r = max(1.0, st["r"][i] * s)
            col = CYAN if (i + li) % 3 == 0 else (190, 215, 255)
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*col, a))


def draw_floor_grid(d, cam, t, color=VIOLET, alpha=46):
    for x in range(-800, 801, 200):
        neon_line(d, cam, [(x, 520, -700), (x, 520, 700)], color, alpha, 2)
    for z in range(-700, 701, 200):
        neon_line(d, cam, [(-800, 520, z), (800, 520, z)], color, alpha, 2)


def draw_fg_bokeh(base, t, cam):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fp = G["fg_part"]
    for i in range(len(fp["x"])):
        x = fp["x"][i] + math.sin(t * 0.3 + fp["ph"][i]) * 40
        y = (fp["y"][i] - t * fp["sp"][i]) % 1600 - 800
        sx, sy, s = proj(cam, x, y, fp["z"][i])
        r = fp["r"][i] * s
        col = CYAN if i % 3 else MAGENTA
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*col, 60))
    layer = layer.filter(ImageFilter.GaussianBlur(18))
    arr = np.asarray(layer, dtype=np.float32) / 255.0
    return screen(base, arr[:, :, :3] * arr[:, :, 3:4] * 0.5)


# ---------------------------------------------------------------- objetos 2.5D

def draw_core(d, cam, t, cx, cy, cz, size=150, alpha=1.0, col=VIOLET, speed=0.5, jitter=0):
    ang = t * speed
    verts = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                x, y, z = dx * size, dy * size, dz * size
                xr = x * math.cos(ang) - z * math.sin(ang)
                zr = x * math.sin(ang) + z * math.cos(ang)
                verts.append((cx + xr + jitter * math.sin(t * 40 + dz),
                              cy + y + jitter * math.cos(t * 37 + dx), cz + zr))
    edges = [(0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7),
             (4, 5), (4, 6), (5, 7), (6, 7)]
    for a, b in edges:
        neon_line(d, cam, [verts[a], verts[b]], col, 235 * alpha, 4)
    for v in verts:
        sx, sy, s = proj(cam, *v)
        r = 5 * s
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*WHITE, int(220 * alpha)))
    # Anillo orbital neón
    ring = []
    for k in range(49):
        th = 2 * np.pi * k / 48
        ring.append((cx + size * 1.7 * math.cos(th + ang * 0.4),
                     cy + size * 0.5 * math.sin(th + ang * 0.4), cz + size * 1.2 * math.sin(th)))
    neon_line(d, cam, ring, col, 120 * alpha, 2)


def draw_core_small(d, cam, x, y, z, size, col, alpha):
    ang = 0.6
    verts = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                xr = dx * size * math.cos(ang) - dz * size * math.sin(ang)
                zr = dx * size * math.sin(ang) + dz * size * math.cos(ang)
                verts.append((x + xr, y + dy * size, z + zr))
    edges = [(0, 1), (0, 2), (0, 4), (1, 3), (1, 5), (2, 3), (2, 6), (3, 7),
             (4, 5), (4, 6), (5, 7), (6, 7)]
    for a, b in edges:
        neon_line(d, cam, [verts[a], verts[b]], col, 130 * alpha, 2)


def brain_blob_points(cx, cy, z, rx, ry, n=60, bump=0.10):
    pts = []
    for k in range(n):
        th = 2 * np.pi * k / n
        r = 1 + bump * math.sin(5 * th) + 0.05 * math.sin(9 * th)
        pts.append((cx + rx * r * math.cos(th), cy + ry * r * math.sin(th), z))
    return pts


def draw_brain(d, cam, t, split):
    for z in range(-70, 71, 28):
        a = int(50 + 120 * (1 - abs(z) / 90))
        neon_line(d, cam, brain_blob_points(0, 0, z, 330, 250), VIOLET, a, 2, closed=True)
    neon_line(d, cam, brain_blob_points(0, 0, 72, 330, 250), CYAN, 230, 4, closed=True)
    # Circunvoluciones (gyri): surcos curvos en la cara frontal
    fold_a = int(150 * (1 - split))
    if fold_a > 4:
        for fi in range(5):
            pts = []
            for k in range(25):
                u = k / 24
                x = -240 + 480 * u
                y = -160 + fi * 80 + 36 * math.sin(u * 3.2 + fi * 1.1)
                pts.append((x, y, 76))
            neon_line(d, cam, pts, VIOLET, fold_a, 3)
    if split <= 0:
        return
    cy_c, cy_s = -120, 130
    neon_ellipse(d, cam, 0, cy_c, 76, 200, 105, CYAN, int(230 * split), 4, fill=(6, 20, 32))
    neon_ellipse(d, cam, 0, cy_s, 76, 285, 150, VIOLET, int(230 * split), 4, fill=(18, 10, 34))
    ev_c = EV.get(("03_mentes", "CONSCIENTE"), 14.80)
    ev_s = EV.get(("03_mentes", "SUBCONSCIENTE"), 20.98)
    ev_12 = EV.get(("03_mentes", "12%"), 16.10)
    ev_88 = EV.get(("03_mentes", "88%"), 18.93)
    zones = [("CONSCIENTE", "12%", ev_c, ev_12, cy_c, CYAN),
             ("SUBCONSCIENTE", "88%", ev_s, ev_88, cy_s, VIOLET)]
    for label, pct, ev_l, ev_p, yz, col in zones:
        a_l = smoothstep(ev_l, ev_l + 0.3, t) * split
        a_p = smoothstep(ev_p, ev_p + 0.3, t) * split
        if a_l > 0:
            sx, sy, s = proj(cam, 0, yz - 18, 90)
            font = G["font_label"]
            tw = font.getlength(label)
            d.text((sx - tw * s / 2, sy), label, font=font, fill=(*col, int(255 * a_l)),
                   anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0, int(200 * a_l)))
        if a_p > 0:
            sx, sy, s = proj(cam, 0, yz + 42, 90)
            font = G["font_label"]
            tw = font.getlength(pct)
            d.text((sx - tw * s / 2, sy), pct, font=font, fill=(*WHITE, int(255 * a_p)),
                   anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0, int(200 * a_p)))


def draw_thought_card(d, cam, x, y, z, alpha, icon=0, col=CYAN):
    w, h = 95, 68
    pts = [(x - w, y - h, z), (x + w, y - h, z), (x + w, y + h, z), (x - w, y + h, z)]
    poly = [proj(cam, *p) for p in pts]
    d.polygon([(p[0], p[1]) for p in poly], fill=(10, 16, 34, int(200 * alpha)))
    neon_line(d, cam, pts, col, 230 * alpha, 3, closed=True)
    if icon == 0:  # sol + montana
        sx, sy, s = proj(cam, x + 30, y - 22, z)
        r = 10 * s
        d.ellipse([sx - r, sy - r, sx + r, sy + r], outline=(*WHITE, int(220 * alpha)), width=2)
        neon_line(d, cam, [(x - 60, y + 30, z), (x - 20, y - 10, z), (x + 10, y + 20, z),
                           (x + 45, y - 5, z), (x + 70, y + 30, z)], WHITE, 200 * alpha, 2)
    elif icon == 1:  # corazon
        neon_line(d, cam, [(x, y + 34, z), (x - 42, y - 6, z), (x - 30, y - 34, z),
                           (x, y - 12, z), (x + 30, y - 34, z), (x + 42, y - 6, z), (x, y + 34, z)],
                  MAGENTA, 220 * alpha, 3)
    elif icon == 2:  # estrella
        pts_star = []
        for k in range(11):
            th = -np.pi / 2 + k * np.pi / 5
            r = 40 if k % 2 == 0 else 17
            pts_star.append((x + r * math.cos(th), y + r * math.sin(th), z))
        neon_line(d, cam, pts_star, WHITE, 220 * alpha, 3, closed=True)
    elif icon == 3:  # rayo
        neon_line(d, cam, [(x + 12, y - 40, z), (x - 20, y + 2, z), (x + 6, y + 2, z),
                           (x - 12, y + 40, z), (x + 26, y - 8, z), (x, y - 8, z), (x + 12, y - 40, z)],
                  CYAN, 220 * alpha, 3)
    else:  # moneda
        neon_ellipse(d, cam, x, y, z, 34, 34, WHITE, 220 * alpha, 3)
        neon_ellipse(d, cam, x, y, z, 20, 20, WHITE, 160 * alpha, 2)


def draw_vinyl(d, cam, t, cx, cy, cz, alpha=1.0, scratched=False):
    # Disco 2.5D extruido: varias capas z + surcos + etiqueta central
    for z in (-30, 0, 30):
        neon_ellipse(d, cam, cx, cy, cz + z, 300, 300, VIOLET, 120 * alpha, 3)
    for r in (250, 205, 160, 115):
        neon_ellipse(d, cam, cx, cy, cz + 32, r, r, CYAN, 70 * alpha, 2)
    neon_ellipse(d, cam, cx, cy, cz + 34, 70, 70, MAGENTA, 220 * alpha, 3, fill=(30, 8, 30))
    # Linea radial girando (velocidad)
    ang = t * 3.2
    neon_line(d, cam, [(cx, cy, cz + 36), (cx + 290 * math.cos(ang), cy + 290 * math.sin(ang), cz + 36)],
              CYAN, 160 * alpha, 3)
    sx, sy, s = proj(cam, cx, cy, cz + 36)
    d.ellipse([sx - 6 * s, sy - 6 * s, sx + 6 * s, sy + 6 * s], fill=(*WHITE, int(230 * alpha)))
    if scratched:
        for k in range(3):
            pts = [(cx - 260 + k * 180, cy - 240, cz + 40), (cx - 200 + k * 180, cy - 60, cz + 40),
                   (cx - 240 + k * 180, cy + 90, cz + 40), (cx - 170 + k * 180, cy + 250, cz + 40)]
            neon_line(d, cam, pts, RED, 220 * alpha, 4)


def draw_result_icons(d, cam, t, cx, cy, cz, col, released=False, alpha=1.0):
    for i in range(4):
        ang = t * 0.6 + i * np.pi / 2
        x = cx + 340 * math.cos(ang)
        y = cy + 240 * math.sin(ang)
        z = cz + 120 * math.sin(ang * 0.7)
        sx, sy, s = proj(cam, x, y, z)
        r = 26 * s
        if released or i % 2 == 0:
            d.line([sx, sy + r, sx, sy - r], fill=(*col, int(230 * alpha)), width=max(2, int(4 * s)))
            d.line([sx, sy - r, sx - r * 0.6, sy - r * 0.3], fill=(*col, int(230 * alpha)), width=max(2, int(4 * s)))
            d.line([sx, sy - r, sx + r * 0.6, sy - r * 0.3], fill=(*col, int(230 * alpha)), width=max(2, int(4 * s)))
        else:
            for b in range(3):
                bh = r * (0.5 + 0.5 * b)
                d.rectangle([sx - r + b * r * 0.8, sy + r - bh, sx - r + b * r * 0.8 + r * 0.5, sy + r],
                            outline=(*col, int(220 * alpha)), width=2)


# ---------------------------------------------------------------- titulos cineticos

def T(text, key=None):
    return (text, key)


SCENE_TITLES = {
    1: [{"t0": 0.15, "t1": 2.75, "y0": 250, "blocks": [
        {"kind": "huge", "lines": [[T("LO QUE VES")]]},
        {"kind": "title", "gap": 20, "lines": [[T("NO ES LA")], [T("REALIDAD", "violet")]]},
    ]}],
    8: [{"t0": 0.25, "t1": 6.4, "y0": 250, "blocks": [
        {"kind": "title", "lines": [[T("¿QUÉ"), T("PROGRAMA")], [T("ESTÁS"), T("REPITIENDO?")]]},
    ]}],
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
            draw.text((W / 2 - tw / 2, y), text, font=font, fill=(*CYAN, alpha), anchor="lm",
                      stroke_width=2, stroke_fill=(0, 0, 0, int(alpha * 0.8)))
            y += heights[kind]
            continue
        for line in block["lines"]:
            space = font.getlength(" ")
            widths = [font.getlength(w) for w, _ in line]
            total_w = sum(widths) + space * (len(line) - 1)
            x = W / 2 - total_w / 2
            for wi, (word, key) in enumerate(line):
                color = {"cyan": CYAN, "violet": VIOLET}.get(key, WHITE if kind != "small" else (190, 205, 230))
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
            fade = min(smoothstep(entry["t0"], entry["t0"] + 0.25, lt),
                       1 - smoothstep(entry["t1"] - 0.25, entry["t1"], lt))
            if fade > 0:
                draw_blocks(ImageDraw.Draw(img), entry["blocks"], entry["y0"], int(255 * fade))


# ---------------------------------------------------------------- escenas

def scene_coldopen(base, t):
    cam = get_cam(t, 1)
    d = ImageDraw.Draw(G["layer"])
    draw_floor_grid(d, cam, t)
    draw_stars(d, cam, t, 0.9)
    # Nucleo gigante en primer plano que se aleja: gancho visual desde el frame 0
    draw_core(d, cam, t, 0, 60, 0, 260, 1.0, col=MAGENTA, speed=1.2)
    for i, (x, y, z, sz) in enumerate([(-420, -260, -260, 70), (430, -180, -180, 90),
                                       (-380, 260, 60, 80), (400, 300, 140, 60)]):
        draw_core_small(d, cam, x, y + 20 * math.sin(t * 0.6 + i), z, sz, CYAN if i % 2 else VIOLET, 0.5)


def scene_proctor(base, t):
    cam = get_cam(t, 2)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.6)
    draw_floor_grid(d, cam, t, alpha=30)
    draw_core(d, cam, t, 0, 60, 0, 150, 1.0, col=VIOLET, speed=0.6)


def scene_mentes(base, t):
    cam = get_cam(t, 3)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.6)
    split = smoothstep(EV.get(("03_mentes", "CONSCIENTE"), 14.80),
                       EV.get(("03_mentes", "CONSCIENTE"), 14.80) + 0.8, t)
    draw_brain(d, cam, t, split)


def scene_entrada(base, t):
    cam = get_cam(t, 4)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.5)
    neon_ellipse(d, cam, 0, -150, 60, 210, 110, CYAN, 180, 3)
    neon_ellipse(d, cam, 0, 170, 60, 290, 155, VIOLET, 180, 3)
    sx, sy, s = proj(cam, 0, -150, 80)
    d.text((sx, sy), "CONSCIENTE", font=G["font_small"], fill=(*CYAN, 220), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, 180))
    sx, sy, s = proj(cam, 0, 170, 80)
    d.text((sx, sy), "SUBCONSCIENTE", font=G["font_small"], fill=(*VIOLET, 220), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, 180))
    t_graba = EV.get(("04_entrada", "GRABADO"), 27.38)
    slots = [(-140, 130), (0, 130), (140, 130), (-70, 230), (70, 230)]
    for i in range(5):
        t0 = 24.2 + i * 0.45
        t_record = max(t0 + 1.9, t_graba + i * 0.18)
        if t < t0:
            continue
        u = clamp((t - t0) / (t_record - t0))
        if u < 0.45:
            v = u / 0.45
            x = -260 + i * 130
            y = -750 + v * 600
            z = 260 - v * 220
        else:
            v = (u - 0.45) / 0.55
            x = (-260 + i * 130) * (1 - v) + slots[i][0] * v
            y = -150 + v * (slots[i][1] + 150)
            z = 40 * (1 - v)
        if t < t_record:
            draw_thought_card(d, cam, x, y, z, alpha=1.0, icon=i % 5)
        else:
            a = smoothstep(t_record, t_record + 0.25, t)
            sx, sy, s = proj(cam, slots[i][0], slots[i][1], 70)
            r = (10 + 6 * (1 - a)) * s
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*VIOLET, int(240 * a)))
            # Pulso de grabacion
            pr = (t - t_record)
            if pr < 0.8:
                rr = (20 + pr * 160) * s
                d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], outline=(*WHITE, int(200 * (1 - pr / 0.8))), width=3)
            d.ellipse([sx - r * 2.2, sy - r * 2.2, sx + r * 2.2, sy + r * 2.2],
                      outline=(*MAGENTA, int(150 * a)), width=2)


def scene_paradigma(base, t):
    cam = get_cam(t, 5)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.5)
    ev_c = EV.get(("05_paradigma", "COMBINAN"), 31.18)
    ev_p = EV.get(("05_paradigma", "PARADIGMA"), 32.06)
    if t < ev_p:
        # Los nodos grabados se combinan hacia el centro
        for i in range(5):
            u = clamp((t - (ev_c - 0.6 + i * 0.18)) / 1.4)
            if u <= 0:
                continue
            x = (-140 + (i % 3) * 140) * (1 - u)
            y = 130 + (i // 3) * 100 - u * 130
            sx, sy, s = proj(cam, x, y, 60)
            r = 9 * s
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*VIOLET, int(220 * (1 - u * 0.5))))
        return
    a = smoothstep(ev_p - 0.2, ev_p + 0.4, t)
    draw_core(d, cam, t, 0, 40, 0, 140, a, col=VIOLET, speed=0.6)
    ev_pr = EV.get(("05_paradigma", "PROGRAMA"), 33.11)
    ev_r = EV.get(("05_paradigma", "RESULTADOS"), 34.56)
    if t >= ev_pr:
        aa = smoothstep(ev_pr, ev_pr + 0.3, t)
        sx, sy, s = proj(cam, 0, 40, 190)
        label = "PROGRAMA INVISIBLE"
        font = G["font_label"]
        tw = font.getlength(label)
        d.text((sx - tw * s / 2, sy), label, font=font, fill=(*CYAN, int(240 * aa)),
               anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, int(200 * aa)))
    if t >= ev_r:
        draw_result_icons(d, cam, t, 0, 40, 0, VIOLET, released=False, alpha=smoothstep(ev_r, ev_r + 0.4, t))


def scene_loop(base, t):
    cam = get_cam(t, 6)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.5)
    t_lim = EV.get(("06_loop", "LIMITANTE"), 38.34)
    t_disco = EV.get(("06_loop", "DISCO RAYADO"), 41.14)
    # Nucleo limitante rojo con glitch a un costado
    draw_core(d, cam, t, -380, -160, -100, 80, 0.9, col=RED, speed=1.8, jitter=8 if t >= t_lim else 0)
    # Disco rayado que se repite
    a_disc = smoothstep(t_disco - 1.2, t_disco - 0.4, t)
    if a_disc > 0:
        draw_vinyl(d, cam, t, 60, 120, 0, alpha=a_disc, scratched=t >= t_lim)
    else:
        draw_vinyl(d, cam, t, 60, 120, 0, alpha=0.35, scratched=t >= t_lim)
    # Resultados que se repiten en loop
    t_res = EV.get(("06_loop", "RESULTADOS"), 40.01)
    if t >= t_res:
        draw_result_icons(d, cam, t, 60, 120, 0, RED, released=False, alpha=0.8)


def scene_reprograma(base, t):
    cam = get_cam(t, 7)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.5)
    t_re = EV.get(("07_reprograma", "REESCRIBIR"), 46.70)
    t_rep = EV.get(("07_reprograma", "REEMPLAZA"), 50.15)
    # Transicion de color del nucleo: rojo -> lima
    u = smoothstep(t_re, t_rep, t)
    col = tuple(int(RED[i] + (LIME[i] - RED[i]) * u) for i in range(3))
    draw_core(d, cam, t, 0, 20, 0, 140, 1.0, col=col, speed=0.6 + u * 1.2,
              jitter=8 * (1 - u) if t >= t_re else 0)
    # Grabacion vieja que se disuelve y nueva imagen que la reemplaza
    slots = [(-140, 130), (0, 130), (140, 130)]
    for i, (nx, ny) in enumerate(slots):
        sx, sy, s = proj(cam, nx, ny + 260, 70)
        if t < t_rep + i * 0.2:
            a_old = 1 - smoothstep(t_rep + i * 0.2 - 0.3, t_rep + i * 0.2, t)
            r = 11 * s
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*VIOLET, int(230 * a_old)))
        a_new = smoothstep(t_rep + i * 0.2, t_rep + i * 0.2 + 0.3, t)
        if a_new > 0:
            r = (11 + 8 * (1 - a_new)) * s
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*LIME, int(240 * a_new)))
            rr = (20 + (1 - a_new) * 120) * s
            d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], outline=(*LIME, int(180 * a_new)), width=3)
    # Nueva tarjeta-imagen brillando arriba
    if t >= t_re:
        a_card = smoothstep(t_re, t_re + 0.5, t)
        draw_thought_card(d, cam, 0, -320 + 20 * math.sin(t * 2), 120, alpha=a_card, icon=2, col=LIME)
    # Antes/despues: loop rojo a la izquierda, flechas lima a la derecha
    if t >= t_rep:
        a_ab = smoothstep(t_rep, t_rep + 0.5, t)
        sx, sy, s = proj(cam, -380, -220, 0)
        r = 46 * s
        d.arc([sx - r, sy - r, sx + r, sy + r], 30, 330, fill=(*RED, int(200 * a_ab)), width=4)
        sx, sy, s = proj(cam, 380, -220, 0)
        for k in range(3):
            x = sx + (k - 1) * 34 * s
            h = (30 + k * 22) * s
            d.line([x, sy + r * 0.6, x, sy + r * 0.6 - h], fill=(*LIME, int(220 * a_ab)), width=4)
            d.line([x, sy + r * 0.6 - h, x - 8 * s, sy + r * 0.6 - h + 12 * s], fill=(*LIME, int(220 * a_ab)), width=4)
            d.line([x, sy + r * 0.6 - h, x + 8 * s, sy + r * 0.6 - h + 12 * s], fill=(*LIME, int(220 * a_ab)), width=4)


def scene_cierre(base, t):
    cam = get_cam(t, 8)
    d = ImageDraw.Draw(G["layer"])
    draw_floor_grid(d, cam, t, alpha=30)
    draw_stars(d, cam, t, 0.8)
    draw_core(d, cam, t, 0, 60, -200, 90, 0.8, col=LIME, speed=0.8)


def scene_tarjeta(base, t):
    cam = get_cam(t, 9)
    cam["z"] = 1100
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.9)
    draw_core(d, cam, t, 0, 60, -260, 110, 0.35, col=VIOLET, speed=0.4)


SCENE_FUNCS = {1: scene_coldopen, 2: scene_proctor, 3: scene_mentes, 4: scene_entrada,
               5: scene_paradigma, 6: scene_loop, 7: scene_reprograma, 8: scene_cierre,
               9: scene_tarjeta}


def scene_rgb(scene_id, t):
    base = G["bg"].copy()
    G["layer"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENE_FUNCS[scene_id](base, t)
    cam = get_cam(t, scene_id)
    layer = G["layer"]
    emissive = np.asarray(layer, dtype=np.float32) / 255.0
    emissive = emissive[:, :, :3] * emissive[:, :, 3:4]
    glow_img = Image.fromarray((np.clip(emissive, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(14))
    glow = np.asarray(glow_img, dtype=np.float32) / 255.0
    base = screen(base, emissive)
    base = screen(base, glow * 0.9)
    base *= G["vig"]
    base = draw_fg_bokeh(base, t, cam)
    return Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))


# ---------------------------------------------------------------- keywords y subtitulos

def draw_keyword_popup(img, t):
    active = None
    for i, ev in enumerate(EVENTS):
        if ev["t"] <= t:
            active = (i, ev)
        else:
            break
    if active is None:
        return
    i, ev = active
    next_t = EVENTS[i + 1]["t"] if i + 1 < len(EVENTS) else ev["t"] + 1.8
    t_end = min(next_t, ev["t"] + 2.4)
    if t > t_end:
        return
    lt = t - ev["t"]
    a = smoothstep(0, 0.25, lt) * (1 - smoothstep(t_end - 0.22, t_end, t))
    if a <= 0:
        return
    scale = 0.6 + 0.4 * ease_out(lt / 0.25)
    size = max(28, int(92 * scale))
    font = ImageFont.truetype(FONT_XBOLD, size)
    text = ev["key"]
    color = POPUP_COLORS.get(text, CYAN)
    d = ImageDraw.Draw(img)
    tw = font.getlength(text)
    y = 330 + (1 - ease_out(lt / 0.25)) * 50
    d.rounded_rectangle([W / 2 - tw / 2 - 26, y - size * 0.62, W / 2 + tw / 2 + 26, y + size * 0.62],
                        radius=18, fill=(4, 6, 16, int(170 * a)), outline=(*color, int(200 * a)), width=3)
    d.text((W / 2, y), text, font=font, fill=(*color, int(255 * a)), anchor="mm",
           stroke_width=3, stroke_fill=(0, 0, 0, int(220 * a)))


def active_caption(t):
    for cap in CAPTIONS:
        if cap["start"] <= t <= cap["end"]:
            return cap
    return None


def draw_caption(img, cap, t):
    fade = min(smoothstep(cap["start"], cap["start"] + 0.1, t),
               1 - smoothstep(cap["end"] - 0.1, cap["end"], t))
    if fade <= 0:
        return
    d = ImageDraw.Draw(img)
    font = G["font_sub"]
    lines = cap["lines"]
    ys = [1465] if len(lines) == 1 else [1420, 1510]
    alpha = int(255 * fade)
    for li, line in enumerate(lines):
        widths = [font.getlength(w["text"] + " ") for w in line]
        total_w = sum(widths) - font.getlength(" ")
        x = W / 2 - total_w / 2
        for wi, w in enumerate(line):
            speaking = w["t0"] <= t <= w["t1"] + 0.12
            if speaking:
                color = CYAN
                d.line([x, ys[li] + 40, x + widths[wi] - font.getlength(" ") - 6, ys[li] + 40],
                       fill=(*CYAN, alpha), width=5)
            else:
                color = WHITE
            d.text((x, ys[li]), w["text"], font=font, fill=(*color, alpha), anchor="lm",
                   stroke_width=3, stroke_fill=(0, 0, 0, int(210 * fade)))
            x += widths[wi]


def draw_final_card(img, t):
    sc = SCENES[8]
    lt = t - sc["start"]
    fade = smoothstep(0.2, 1.0, lt)
    if fade <= 0:
        return
    d = ImageDraw.Draw(img)
    alpha = int(255 * fade)
    # Dividir el titulo en dos lineas balanceadas para no desbordar el ancho
    words = FINAL_CARD["title"].split()
    font_t = G["font_card_title"]
    best_i, best_d = None, None
    for i in range(1, len(words)):
        w1 = font_t.getlength(" ".join(words[:i]))
        w2 = font_t.getlength(" ".join(words[i:]))
        if max(w1, w2) <= 960 and (best_d is None or abs(w1 - w2) < best_d):
            best_i, best_d = i, abs(w1 - w2)
    if best_i is None:
        best_i = len(words) // 2
    line1 = " ".join(words[:best_i])
    line2 = " ".join(words[best_i:])
    items = [
        (G["font_card_kicker"], FINAL_CARD["kicker"], CYAN, 500),
        (font_t, line1, WHITE, 620),
        (font_t, line2, WHITE, 716),
        (G["font_card_sub"], FINAL_CARD["subtitle"], (190, 205, 230), 830),
    ]
    for font, text, color, y in items:
        tw = font.getlength(text)
        d.text((W / 2 - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
               stroke_width=3, stroke_fill=(2, 4, 10, int(alpha * 0.85)))
    accent_a = int(220 * smoothstep(0.8, 1.5, lt))
    d.line([W / 2 - 130, 930, W / 2 + 130, 930], fill=(*VIOLET, accent_a), width=4)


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
    boundary = None
    if idx > 0 and t < sc["start"] + xf:
        prev_img = scene_rgb(SCENES[idx - 1]["id"], t)
        img = Image.blend(prev_img, img, smoothstep(sc["start"] - xf, sc["start"] + xf, t))
        boundary = sc["start"]
    elif idx < len(SCENES) - 1:
        nxt = SCENES[idx + 1]
        if t > nxt["start"] - xf:
            next_img = scene_rgb(nxt["id"], t)
            img = Image.blend(img, next_img, smoothstep(nxt["start"] - xf, nxt["start"] + xf, t))
            boundary = nxt["start"]
    # Flash neon en los cortes
    if boundary is not None and abs(t - boundary) < 0.14:
        fa = (1 - abs(t - boundary) / 0.14) * 0.16
        arr = np.asarray(img, dtype=np.float32) / 255.0
        tint = np.array([0.6, 0.9, 1.0], dtype=np.float32)
        arr = 1 - (1 - arr) * (1 - tint * fa)
        img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))

    draw_scene_titles(img, sc["id"], t)
    draw_keyword_popup(img, t)
    if sc["id"] == 9:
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
        for t in [0.5, 2.0, 4.5, 10.5, 17.0, 21.5, 26.0, 28.5, 33.0, 36.0, 39.5, 42.5, 47.5, 51.0, 55.5, 58.5, 63.0]:
            img = render_frame(int(t * FPS))
            img.save(os.path.join(BASE, "previews", f"preview_{t:04.1f}.png"))
            print("preview", t)
    elif mode == "frames":
        os.makedirs(os.path.join(BASE, "frames"), exist_ok=True)
        n_chunks = 140
        chunk = N_FRAMES // n_chunks + 1
        tasks = [(s, min(s + chunk, N_FRAMES)) for s in range(0, N_FRAMES, chunk)]
        done = 0
        with Pool(5, initializer=init_worker) as pool:
            for n in pool.imap_unordered(render_chunk, tasks):
                done += n
                print(f"{done}/{N_FRAMES} frames", flush=True)
        print("Render completo.")


main()
