"""Renderizador 2.5D: capas de profundidad, camara suave, neon sobre fondo oscuro.
Keywords del guion disparan visuales sincronizadas. 1080x1920, 30 fps.

Usage: python3 render_video.py previews | frames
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
    "PARADIGMA": VIOLET, "CONSCIENTE": CYAN, "SUBCONSCIENTE": VIOLET,
    "12%": CYAN, "88%": VIOLET, "IMÁGENES": CYAN, "GRABADOS": VIOLET,
    "PROGRAMA": CYAN, "RESULTADOS": CYAN, "LIMITANTE": RED,
    "REPROGRAMAR": LIME, "CAMBIAN": LIME,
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
    G["font_pop"] = ImageFont.truetype(FONT_XBOLD, 92)
    G["font_label"] = ImageFont.truetype(FONT_XBOLD, 44)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 36)
    G["font_card_title"] = ImageFont.truetype(FONT_XBOLD, 84)
    G["font_card_sub"] = ImageFont.truetype(FONT_BOLD, 42)
    G["font_card_kicker"] = ImageFont.truetype(FONT_BOLD, 36)


# ---------------------------------------------------------------- camara 2.5D

def get_cam(t, scene_id):
    lt = t - SCENES[scene_id - 1]["start"]
    cam = {
        "x": 40 * math.sin(t * 0.25),
        "y": -60 + 30 * math.sin(t * 0.18),
        "z": 950 - 90 * smoothstep(0, 6, lt) + 25 * math.sin(t * 0.3),
        "f": 950.0,
    }
    if scene_id == 4:
        cam["z"] = 900 - 120 * smoothstep(0, 5, lt)
    if scene_id == 6:
        cam["z"] = 900 + 300 * smoothstep(0, 4, lt)  # alejamiento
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
    pts = []
    for k in range(n):
        th = 2 * np.pi * k / n
        pts.append((x + rx * math.cos(th), y + ry * math.sin(th), z))
    if fill:
        poly = [proj(cam, *p) for p in pts]
        d.polygon([(p[0], p[1]) for p in poly], fill=(*fill, 90))
    neon_line(d, cam, pts, color, alpha, width, closed=True)


def draw_stars(d, cam, t, brightness=1.0):
    for li, st in enumerate(G["stars"]):
        for i in range(len(st["x"])):
            x, y, z = st["x"][i], st["y"][i], st["z"][i]
            sx, sy, s = proj(cam, x, y, z)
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
    base = screen(base, arr[:, :, :3] * arr[:, :, 3:4] * 0.5)
    return base


# ---------------------------------------------------------------- objetos 2.5D

def brain_blob_points(cx, cy, z, rx, ry, n=60, bump=0.10):
    pts = []
    for k in range(n):
        th = 2 * np.pi * k / n
        r = 1 + bump * math.sin(5 * th) + 0.05 * math.sin(9 * th)
        pts.append((cx + rx * r * math.cos(th), cy + ry * r * math.sin(th), z))
    return pts


def draw_brain(d, cam, t, split):
    # Cerebro extruido en z: varias capas que dan volumen 2.5D
    for z in range(-70, 71, 28):
        a = int(50 + 120 * (1 - abs(z) / 90))
        neon_line(d, cam, brain_blob_points(0, 0, z, 330, 250), VIOLET, a, 2, closed=True)
    neon_line(d, cam, brain_blob_points(0, 0, 72, 330, 250), CYAN, 230, 4, closed=True)
    if split <= 0:
        return
    # Zonas: consciente (arriba, pequena) y subconsciente (abajo, grande)
    cy_c = -120
    cy_s = 130
    a_c = int(230 * split)
    a_s = int(230 * split)
    neon_ellipse(d, cam, 0, cy_c, 76, 200, 105, CYAN, a_c, 4, fill=(6, 20, 32))
    neon_ellipse(d, cam, 0, cy_s, 76, 285, 150, VIOLET, a_s, 4, fill=(18, 10, 34))
    # Etiquetas rotuladas dentro de cada zona
    ev_c = EV.get(("02_mentes", "CONSCIENTE"), 6.54)
    ev_s = EV.get(("02_mentes", "SUBCONSCIENTE"), 9.85)
    ev_12 = EV.get(("02_mentes", "12%"), 7.95)
    ev_88 = EV.get(("02_mentes", "88%"), 10.92)
    zones = [
        ("CONSCIENTE", "12%", ev_c, ev_12, cy_c, CYAN),
        ("SUBCONSCIENTE", "88%", ev_s, ev_88, cy_s, VIOLET),
    ]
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


def draw_thought_card(d, cam, x, y, z, alpha, scale=1.0):
    # Tarjeta de "imagen de pensamiento" con icono de paisaje
    w, h = 95 * scale, 68 * scale
    pts = [(x - w, y - h, z), (x + w, y - h, z), (x + w, y + h, z), (x - w, y + h, z)]
    poly = [proj(cam, *p) for p in pts]
    d.polygon([(p[0], p[1]) for p in poly], fill=(10, 16, 34, int(200 * alpha)))
    neon_line(d, cam, pts, CYAN, 230 * alpha, 3, closed=True)
    # Icono: sol + montana
    sx, sy, s = proj(cam, x + 30 * scale, y - 22 * scale, z)
    r = 10 * scale * s
    d.ellipse([sx - r, sy - r, sx + r, sy + r], outline=(*WHITE, int(220 * alpha)), width=2)
    neon_line(d, cam, [(x - 60 * scale, y + 30 * scale, z), (x - 20 * scale, y - 10 * scale, z),
                       (x + 10 * scale, y + 20 * scale, z), (x + 45 * scale, y - 5 * scale, z),
                       (x + 70 * scale, y + 30 * scale, z)], WHITE, 200 * alpha, 2)


def core_state(t):
    t_lim = EV.get(("05_reprograma", "LIMITANTE"), 27.39)
    t_re = EV.get(("05_reprograma", "REPROGRAMAR"), 30.23)
    t_cam = EV.get(("05_reprograma", "CAMBIAN"), 31.98)
    if t < t_lim:
        return "normal"
    if t < t_re:
        return "limitante"
    if t < t_cam:
        return "transicion"
    return "liberado"


def draw_core(d, cam, t, cx, cy, cz, size=150, alpha=1.0):
    state = core_state(t)
    if state == "normal":
        col = VIOLET
    elif state == "limitante":
        col = RED
    elif state == "transicion":
        u = smoothstep(EV.get(("05_reprograma", "REPROGRAMAR"), 30.23),
                       EV.get(("05_reprograma", "CAMBIAN"), 31.98), t)
        col = tuple(int(RED[i] + (LIME[i] - RED[i]) * u) for i in range(3))
    else:
        col = LIME
    ang = t * (0.5 if state != "limitante" else 1.6)
    jitter = 8 if state == "limitante" else 0
    verts = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                x = dx * size
                y = dy * size
                z = dz * size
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
    return col


def draw_result_icons(d, cam, t, cx, cy, cz, col, released=False):
    for i in range(4):
        ang = t * 0.6 + i * np.pi / 2
        x = cx + 340 * math.cos(ang)
        y = cy + 240 * math.sin(ang)
        z = cz + 120 * math.sin(ang * 0.7)
        sx, sy, s = proj(cam, x, y, z)
        r = 26 * s
        if released or i % 2 == 0:
            # flecha hacia arriba (resultado positivo)
            d.line([sx, sy + r, sx, sy - r], fill=(*col, 230), width=max(2, int(4 * s)))
            d.line([sx, sy - r, sx - r * 0.6, sy - r * 0.3], fill=(*col, 230), width=max(2, int(4 * s)))
            d.line([sx, sy - r, sx + r * 0.6, sy - r * 0.3], fill=(*col, 230), width=max(2, int(4 * s)))
        else:
            # barras de grafico (resultado Repeat/limitante)
            for b in range(3):
                bh = r * (0.5 + 0.5 * b)
                d.rectangle([sx - r + b * r * 0.8, sy + r - bh, sx - r + b * r * 0.8 + r * 0.5, sy + r],
                            outline=(*col, 220), width=2)


# ---------------------------------------------------------------- escenas

def scene_gancho(base, t):
    cam = get_cam(t, 1)
    d = ImageDraw.Draw(G["layer"])
    draw_floor_grid(d, cam, t)
    draw_stars(d, cam, t, 0.9)
    # Cubos flotantes de "realidad exterior" en capas de profundidad
    for i, (x, y, z, sz) in enumerate([(-420, -260, -260, 70), (430, -180, -180, 90),
                                       (-380, 260, 60, 80), (400, 300, 140, 60)]):
        draw_core_small(d, cam, x, y + 20 * math.sin(t * 0.6 + i), z, sz, CYAN if i % 2 else VIOLET, 0.5)
    ev_p = EV.get(("01_gancho", "PARADIGMA"), 4.08)
    if t >= ev_p - 0.2:
        a = smoothstep(ev_p - 0.2, ev_p + 0.4, t)
        draw_core(d, cam, t, 0, 60, 0, 120, a)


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


def scene_mentes(base, t):
    cam = get_cam(t, 2)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.6)
    split = smoothstep(EV.get(("02_mentes", "CONSCIENTE"), 6.54),
                       EV.get(("02_mentes", "CONSCIENTE"), 6.54) + 0.8, t)
    draw_brain(d, cam, t, split)


def scene_entrada(base, t):
    cam = get_cam(t, 3)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.5)
    # Zonas del cerebro simplificadas como destino del camino
    neon_ellipse(d, cam, 0, -150, 60, 210, 110, CYAN, 180, 3)
    neon_ellipse(d, cam, 0, 170, 60, 290, 155, VIOLET, 180, 3)
    sx, sy, s = proj(cam, 0, -150, 80)
    d.text((sx, sy), "CONSCIENTE", font=G["font_small"], fill=(*CYAN, 220), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, 180))
    sx, sy, s = proj(cam, 0, 170, 80)
    d.text((sx, sy), "SUBCONSCIENTE", font=G["font_small"], fill=(*VIOLET, 220), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, 180))
    t_graba = EV.get(("03_entrada", "GRABADOS"), 18.35)
    slots = [(-140, 130), (0, 130), (140, 130), (-70, 230), (70, 230)]
    for i in range(5):
        t0 = 14.1 + i * 0.5
        t_record = max(t0 + 2.1, t_graba + i * 0.18)
        if t < t0:
            continue
        u = clamp((t - t0) / (t_record - t0))
        # Camino: entra por arriba (consciente) y baja al subconsciente, con z variable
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
            draw_thought_card(d, cam, x, y, z, alpha=1.0, scale=1.0)
        else:
            a = smoothstep(t_record, t_record + 0.25, t)
            sx, sy, s = proj(cam, slots[i][0], slots[i][1], 70)
            r = (10 + 6 * (1 - a)) * s
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*VIOLET, int(240 * a)))
            d.ellipse([sx - r * 2.2, sy - r * 2.2, sx + r * 2.2, sy + r * 2.2],
                      outline=(*MAGENTA, int(150 * a)), width=2)


def scene_paradigma(base, t):
    cam = get_cam(t, 4)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.5)
    ev_p = EV.get(("04_paradigma", "PARADIGMA"), 22.10)
    a = smoothstep(ev_p - 0.3, ev_p + 0.5, t)
    if a <= 0:
        # Los nodos grabados fluyen hacia el centro antes de formarse el nucleo
        for i in range(5):
            u = clamp((t - (20.3 + i * 0.25)) / 1.6)
            if u <= 0:
                continue
            x = (-140 + (i % 3) * 140) * (1 - u)
            y = 130 + (i // 3) * 100 - u * 130
            sx, sy, s = proj(cam, x, y, 60)
            r = 9 * s
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(*VIOLET, int(220 * (1 - u * 0.5))))
        return
    col = draw_core(d, cam, t, 0, 40, 0, 140, a)
    ev_pr = EV.get(("04_paradigma", "PROGRAMA"), 23.04)
    ev_r = EV.get(("04_paradigma", "RESULTADOS"), 24.44)
    if t >= ev_pr:
        aa = smoothstep(ev_pr, ev_pr + 0.3, t)
        sx, sy, s = proj(cam, 0, 40, 190)
        label = "PROGRAMA INVISIBLE"
        font = G["font_label"]
        tw = font.getlength(label)
        d.text((sx - tw * s / 2, sy), label, font=font, fill=(*CYAN, int(240 * aa)),
               anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, int(200 * aa)))
    if t >= ev_r:
        aa = smoothstep(ev_r, ev_r + 0.4, t)
        draw_result_icons(d, cam, t, 0, 40, 0, col, released=False)


def scene_reprograma(base, t):
    cam = get_cam(t, 5)
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.5)
    state = core_state(t)
    col = draw_core(d, cam, t, 0, 40, 0, 140, 1.0)
    released = state in ("liberado",)
    icon_col = LIME if released else (RED if state in ("limitante", "transicion") else VIOLET)
    draw_result_icons(d, cam, t, 0, 40, 0, icon_col, released=released)
    if state == "limitante":
        # Anillo de repeticion
        sx, sy, s = proj(cam, 0, 40, 0)
        r = 300 * s
        d.arc([sx - r, sy - r, sx + r, sy + r], 20, 320, fill=(*RED, 120), width=3)


def scene_cierre(base, t):
    cam = get_cam(t, 6)
    d = ImageDraw.Draw(G["layer"])
    draw_floor_grid(d, cam, t, alpha=30)
    draw_stars(d, cam, t, 0.8)
    draw_core(d, cam, t, 0, 60, -200, 90, 0.8)


def scene_tarjeta(base, t):
    cam = get_cam(t, 7)
    cam["z"] = 1100
    d = ImageDraw.Draw(G["layer"])
    draw_stars(d, cam, t, 0.9)
    draw_core(d, cam, t, 0, 60, -260, 110, 0.35)


SCENE_FUNCS = {1: scene_gancho, 2: scene_mentes, 3: scene_entrada, 4: scene_paradigma,
               5: scene_reprograma, 6: scene_cierre, 7: scene_tarjeta}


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
    # Halo detras del keyword
    d.rounded_rectangle([W / 2 - tw / 2 - 26, y - size * 0.62, W / 2 + tw / 2 + 26, y + size * 0.62],
                        radius=18, fill=(4, 6, 16, int(170 * a)),
                        outline=(*color, int(200 * a)), width=3)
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
                # Subraya la palabra que se esta diciendo
                d.line([x, ys[li] + 40, x + widths[wi] - font.getlength(" ") - 6, ys[li] + 40],
                       fill=(*CYAN, alpha), width=5)
            else:
                color = WHITE
            d.text((x, ys[li]), w["text"], font=font, fill=(*color, alpha), anchor="lm",
                   stroke_width=3, stroke_fill=(0, 0, 0, int(210 * fade)))
            x += widths[wi]


def draw_final_card(img, t):
    sc = SCENES[6]
    lt = t - sc["start"]
    fade = smoothstep(0.2, 1.0, lt)
    if fade <= 0:
        return
    d = ImageDraw.Draw(img)
    alpha = int(255 * fade)
    items = [
        (G["font_card_kicker"], FINAL_CARD["kicker"], CYAN, 560),
        (G["font_card_title"], FINAL_CARD["title"], WHITE, 680),
        (G["font_card_sub"], FINAL_CARD["subtitle"], (190, 205, 230), 800),
    ]
    for font, text, color, y in items:
        tw = font.getlength(text)
        d.text((W / 2 - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
               stroke_width=3, stroke_fill=(2, 4, 10, int(alpha * 0.85)))
    accent_a = int(220 * smoothstep(0.8, 1.5, lt))
    d.line([W / 2 - 130, 900, W / 2 + 130, 900], fill=(*VIOLET, accent_a), width=4)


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

    draw_keyword_popup(img, t)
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
        for t in [2.0, 4.5, 8.5, 11.5, 16.5, 19.0, 23.0, 25.0, 28.5, 31.0, 32.5, 35.5, 40.0]:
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
