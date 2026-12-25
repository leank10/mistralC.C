"""Render del spot publicitario: estetico neon/futurista 2.5D, 5 escenas, 30 s.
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
LEGAL_NOTE = TL["legal_note"]

AZUL = (0, 190, 255)
AZUL_CIAN = (0, 229, 255)
NARANJA = (255, 150, 20)
ROJO = (255, 45, 70)
WHITE = (235, 242, 255)
GRIS = (150, 165, 190)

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
    top = np.array([2, 3, 8], dtype=np.float32)
    mid = np.array([4, 8, 20], dtype=np.float32)
    bot = np.array([2, 3, 8], dtype=np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = np.where(y < 0.5, top + (mid - top) * (y / 0.5), mid + (bot - mid) * ((y - 0.5) / 0.5))
    return Image.fromarray((np.repeat(bg, W, axis=1)).astype(np.uint8))


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    r = np.sqrt(dx * dx + dy * dy) / 1.414
    return (1.0 - 0.42 * np.clip(r * 1.25, 0, 1) ** 1.6)[:, :, None].astype(np.float32)


def screen(base, layer):
    return 1 - (1 - base) * (1 - np.clip(layer, 0, 1))


G = {}


def init_worker():
    G["bg"] = make_background()
    G["vig"] = make_vignette()
    rng = np.random.default_rng(5)
    G["part"] = [{
        "x": rng.uniform(0, W, 90), "y": rng.uniform(0, H, 90),
        "r": rng.uniform(1.5, 4.0, 90), "sp": rng.uniform(40, 140, 90),
        "ph": rng.uniform(0, 6.28, 90), "tone": rng.uniform(0, 1, 90),
    }]
    G["font_sub"] = ImageFont.truetype(FONT_BOLD, 56)
    G["font_badge"] = ImageFont.truetype(FONT_BOLD, 36)
    G["font_title"] = ImageFont.truetype(FONT_XBOLD, 66)
    G["font_huge"] = ImageFont.truetype(FONT_XBOLD, 96)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 36)
    G["font_credit"] = ImageFont.truetype(FONT_BOLD, 28)
    G["font_code"] = ImageFont.truetype(FONT_BOLD, 30)


def draw_particles(d, t, alpha=1.0):
    p = G["part"][0]
    for i in range(len(p["x"])):
        y = (p["y"][i] - t * p["sp"][i]) % (H + 100) - 50
        x = p["x"][i] + math.sin(t * 0.7 + p["ph"][i]) * 26
        r = p["r"][i]
        a = int((70 + 60 * math.sin(t * 2 + p["ph"][i])) * alpha)
        col = NARANJA if p["tone"][i] > 0.7 else (AZUL if p["tone"][i] > 0.35 else AZUL_CIAN)
        d.rectangle([x - r, y - r, x + r, y + r], fill=(*col, max(a, 20)))


def draw_grid(d, t, alpha=40):
    # Piso de grilla en perspectiva simple
    horizon = 1500
    for i in range(-6, 7):
        x0 = W / 2 + i * 90
        d.line([W / 2 + i * 30, horizon, x0 * 1.6 - W * 0.3, H], fill=(*AZUL, alpha), width=2)
    for k in range(6):
        y = horizon + (k / 6) ** 2 * (H - horizon)
        d.line([0, y, W, y], fill=(*AZUL, int(alpha * 0.7)), width=2)


def text_center(d, text, font, y, color, alpha, stroke=3, cx=None):
    cx = W / 2 if cx is None else cx
    tw = font.getlength(text)
    d.text((cx - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
           stroke_width=stroke, stroke_fill=(2, 4, 10, int(alpha * 0.85)))


def badge(d, text, y, color, alpha):
    font = G["font_badge"]
    tw = font.getlength(text)
    d.rounded_rectangle([W / 2 - tw / 2 - 22, y - 26, W / 2 + tw / 2 + 22, y + 26],
                        radius=13, fill=(4, 6, 14, int(200 * alpha / 255)),
                        outline=(*color, alpha), width=3)
    d.text((W / 2, y), text, font=font, fill=(*color, alpha), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, int(alpha * 0.8)))


def fade_window(lt, t0, t1, fin=0.3, fout=0.25):
    if lt < t0 or lt > t1:
        return 0
    return int(255 * min(smoothstep(t0, t0 + fin, lt), 1 - smoothstep(t1 - fout, t1, lt)))


# ---------------------------------------------------------------- objetos neón

def draw_monitor(d, t, dark=0.0):
    x0, y0, x1, y1 = 200, 620, 880, 1000
    a = int(220 * (1 - dark * 0.8))
    d.rounded_rectangle([x0, y0, x1, y1], radius=20, fill=(4, 8, 18, 230),
                        outline=(*AZUL, a), width=4)
    d.line([x0, y0 + 46, x1, y0 + 46], fill=(*AZUL, a), width=2)
    for k, c in enumerate([ROJO, NARANJA, AZUL_CIAN]):
        d.ellipse([x0 + 22 + k * 30, y0 + 16, x0 + 36 + k * 30, y0 + 30], fill=(*c, a))
    # Lineas de codigo animadas (interfaz generica)
    widths = [300, 420, 240, 380, 320, 200]
    for i, wdt in enumerate(widths):
        u = (t * 0.8 + i * 0.37) % 1.0
        lw = int(wdt * (0.4 + 0.6 * u))
        col = AZUL_CIAN if i % 3 else NARANJA
        d.rounded_rectangle([x0 + 34, y0 + 74 + i * 44, x0 + 34 + lw, y0 + 90 + i * 44],
                            radius=6, fill=(*col, int(a * 0.75)))


def draw_person(d, t, shake=0.0):
    cx = 540 + shake * math.sin(t * 40) * 6
    # Cabeza y hombros (silueta)
    d.ellipse([cx - 75, 1105, cx + 75, 1255], fill=(8, 10, 18, 255), outline=(*AZUL, 140), width=3)
    d.rounded_rectangle([cx - 150, 1270, cx + 150, 1440], radius=60,
                        fill=(8, 10, 18, 255), outline=(*AZUL, 120), width=3)
    # Escritorio y teclado
    d.line([240, 1450, 840, 1450], fill=(*AZUL_CIAN, 160), width=4)
    d.rounded_rectangle([450, 1400, 630, 1435], radius=8, outline=(*AZUL, 160), width=2)


def draw_server(d, x, y, color, pulse=0.0):
    w, h = 120, 92
    a = int(200 + 55 * pulse)
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=12,
                        fill=(4, 8, 18, 235), outline=(*color, a), width=3)
    for k in range(3):
        yy = y - 26 + k * 26
        d.line([x - w / 2 + 14, yy, x + w / 2 - 14, yy], fill=(*color, int(a * 0.6)), width=2)
        d.ellipse([x + w / 2 - 24, yy - 5, x + w / 2 - 14, yy + 5],
                  fill=(*(NARANJA if k == 0 else color), a))


def draw_terminal(d, t, lt, web=False):
    x0, y0, x1, y1 = 190, 1130, 890, 1360
    d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(4, 8, 18, 235),
                        outline=(*AZUL_CIAN, 220), width=3)
    if not web:
        widths = [280, 400, 220, 360, 300]
        n_lines = int(clamp((lt - 0.5) / 3.5, 0, 1) * len(widths)) + 1
        for i in range(min(n_lines, len(widths))):
            col = AZUL_CIAN if i % 3 else NARANJA
            d.rounded_rectangle([x0 + 30, y0 + 34 + i * 40, x0 + 30 + widths[i], y0 + 50 + i * 40],
                                radius=5, fill=(*col, 190))
    else:
        # Wireframe de pagina web construyendose por bloques
        blocks = [
            (x0 + 24, y0 + 24, x1 - 24, y0 + 52),      # header
            (x0 + 24, y0 + 70, x1 - 24, y0 + 130),     # hero
            (x0 + 24, y0 + 150, x0 + 260, y1 - 24),    # card 1
            (x0 + 280, y0 + 150, x0 + 516, y1 - 24),   # card 2
            (x0 + 536, y0 + 150, x1 - 24, y1 - 24),    # card 3
        ]
        for i, (bx0, by0, bx1, by1) in enumerate(blocks):
            a = int(220 * smoothstep(5.5 + i * 0.4, 5.9 + i * 0.4, lt))
            if a > 0:
                col = NARANJA if i == 1 else AZUL_CIAN
                d.rounded_rectangle([bx0, by0, bx1, by1], radius=8,
                                    outline=(*col, a), width=3,
                                    fill=(*col, int(a * 0.08)))


def draw_infinity(d, t, cx=540, cy=640, scale=1.0):
    pts = []
    pulse = 1 + 0.05 * math.sin(t * 3)
    a = 260 * scale * pulse
    b = 170 * scale * pulse
    for k in range(121):
        th = 2 * np.pi * k / 120
        x = cx + a * math.cos(th)
        y = cy + b * math.sin(th) * math.cos(th)
        pts.append((x, y))
    d.line(pts, fill=(*NARANJA, 230), width=10, joint="curve")
    d.line(pts, fill=(*WHITE, 160), width=3, joint="curve")


# ---------------------------------------------------------------- escenas

def scene_gancho(base, t):
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t)
    draw_grid(d, t)
    dark = smoothstep(2.6, 3.2, t)
    draw_monitor(d, t, dark=dark)
    shake = smoothstep(1.5, 1.8, t) * (1 - smoothstep(2.6, 3.0, t))
    draw_person(d, t, shake=shake)
    # Alerta roja
    a_alert = fade_window(t, 1.5, 3.4, fin=0.2, fout=0.3)
    if a_alert:
        pulse = 0.6 + 0.4 * math.sin(t * 10)
        x0, y0, x1, y1 = 160, 700, 920, 940
        d.rounded_rectangle([x0, y0, x1, y1], radius=20, fill=(30, 4, 10, 235),
                            outline=(*ROJO, int(255 * pulse)), width=5)
        # Triangulo de advertencia
        cx, cy = 540, 760
        d.polygon([(cx, cy - 34), (cx - 34, cy + 26), (cx + 34, cy + 26)],
                  outline=(*ROJO, 255), width=5)
        d.line([cx, cy - 10, cx, cy + 8], fill=(*ROJO, 255), width=5)
        d.ellipse([cx - 3, cy + 14, cx + 3, cy + 20], fill=(*ROJO, 255))


def scene_solucion(base, t):
    lt = t - 5.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t)
    # Explosion de luz naranja y azul
    if lt < 0.9:
        u = ease_out(lt / 0.9)
        r = u * 1500
        a = int(200 * (1 - lt / 0.9))
        d.ellipse([540 - r, 900 - r, 540 + r, 900 + r], fill=(*NARANJA, int(a * 0.5)))
        d.ellipse([540 - r * 0.7, 900 - r * 0.7, 540 + r * 0.7, 900 + r * 0.7],
                  outline=(*AZUL_CIAN, a), width=10)
    # Interfaz holografica generica (no oficial)
    x0, y0, x1, y1 = 140, 640, 940, 1240
    a = int(230 * smoothstep(0.3, 1.0, lt))
    d.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=(4, 8, 18, 220),
                        outline=(*AZUL_CIAN, a), width=4)
    d.line([x0, y0 + 54, x1, y0 + 54], fill=(*AZUL_CIAN, a), width=2)
    for k, c in enumerate([ROJO, NARANJA, AZUL_CIAN]):
        d.ellipse([x0 + 24 + k * 32, y0 + 18, x0 + 40 + k * 32, y0 + 34], fill=(*c, a))
    # Nucleo brillante con anillos orbitales
    cx, cy = 540, 820
    for k in range(3):
        r = 70 + k * 36 + 8 * math.sin(t * 2 + k)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(*(NARANJA if k % 2 else AZUL_CIAN), int(a * 0.6)), width=3)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(*NARANJA, int(a * 0.85)))
    # Codigo fluyendo en el panel
    widths = [420, 300, 460, 260, 380, 320]
    for i, wdt in enumerate(widths):
        u = (t * 0.9 + i * 0.41) % 1.0
        lw = int(wdt * (0.35 + 0.65 * u))
        col = AZUL_CIAN if i % 3 else NARANJA
        d.rounded_rectangle([x0 + 40, y0 + 90 + i * 66, x0 + 40 + lw, y0 + 108 + i * 66],
                            radius=6, fill=(*col, int(a * 0.7)))
    text_center(d, "INTERFAZ CONCEPTUAL · NO OFICIAL", G["font_credit"], y1 - 34, GRIS, a, 1)


def scene_caracteristicas(base, t):
    lt = t - 11.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, alpha=0.8)
    # Servidores en red
    xs = [150, 345, 540, 735, 930]
    for i, x in enumerate(xs):
        pulse = 0.5 + 0.5 * math.sin(t * 3 + i)
        draw_server(d, x, 740, AZUL_CIAN if i % 2 else NARANJA, pulse)
        if i < len(xs) - 1:
            d.line([x + 60, 740, xs[i + 1] - 60, 740], fill=(*AZUL, 130), width=3)
            # Pulso luminoso por el enlace
            u = (t * 0.7 + i * 0.3) % 1.0
            px = x + 60 + (xs[i + 1] - 60 - (x + 60)) * u
            d.ellipse([px - 6, 734, px + 6, 746], fill=(*WHITE, 200))
    # Tokens fluyendo hacia la terminal
    term_cx = 540
    for i, x in enumerate(xs):
        pts = []
        for k in range(21):
            u = k / 20
            px = x + (term_cx - x) * u
            py = 800 + 300 * u * u
            pts.append((px, py))
        d.line(pts, fill=(*(NARANJA if i % 2 else AZUL), 70), width=2)
        for k in range(2):
            u = (t * 0.5 + i * 0.23 + k * 0.5) % 1.0
            idx = min(20, int(u * 20))
            px, py = pts[idx]
            col = NARANJA if (i + k) % 2 else AZUL_CIAN
            d.rounded_rectangle([px - 10, py - 6, px + 10, py + 6], radius=3, fill=(*col, 220))
    web = lt >= 5.5
    draw_terminal(d, t, lt, web=web)


def scene_transformacion(base, t):
    lt = t - 20.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t)
    draw_grid(d, t, alpha=30)
    draw_person(d, t)
    # Tarjetas flotantes: app, web, automatizacion
    cards = [(190, 700, "APP", AZUL_CIAN), (890, 700, "WEB", NARANJA), (540, 950, "AUTOMATIZACIÓN", AZUL_CIAN)]
    for i, (cx, cy, label, col) in enumerate(cards):
        cy2 = cy + 18 * math.sin(t * 1.6 + i * 2)
        a = int(230 * smoothstep(0.3 + i * 0.3, 0.9 + i * 0.3, lt))
        d.rounded_rectangle([cx - 120, cy2 - 70, cx + 120, cy2 + 70], radius=18,
                            fill=(4, 8, 18, 220), outline=(*col, a), width=3)
        if label == "APP":
            d.rounded_rectangle([cx - 40, cy2 - 34, cx + 40, cy2 + 34], radius=10, outline=(*col, a), width=3)
            d.line([cx - 22, cy2, cx + 22, cy2], fill=(*col, a), width=3)
        elif label == "WEB":
            d.rectangle([cx - 44, cy2 - 34, cx + 44, cy2 + 34], outline=(*col, a), width=3)
            d.line([cx - 44, cy2 - 14, cx + 44, cy2 - 14], fill=(*col, a), width=2)
        else:
            r = 30
            d.ellipse([cx - r, cy2 - r, cx + r, cy2 + r], outline=(*col, a), width=4)
            for k in range(8):
                th = k * np.pi / 4 + t * 0.5
                d.line([cx + r * math.cos(th), cy2 + r * math.sin(th),
                        cx + (r + 12) * math.cos(th), cy2 + (r + 12) * math.sin(th)],
                       fill=(*col, a), width=4)
        text_center(d, label, G["font_credit"], cy2 + 96, col, a, 1, cx=cx)


def scene_cta(base, t):
    lt = t - 25.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t)
    draw_infinity(d, t)
    # Impacto final
    if t >= 29.2:
        u = (t - 29.2) / 0.8
        r = 200 + u * 1200
        d.ellipse([540 - r, 640 - r, 540 + r, 640 + r], outline=(*NARANJA, int(200 * (1 - u))), width=8)


SCENE_FUNCS = {1: scene_gancho, 2: scene_solucion, 3: scene_caracteristicas,
               4: scene_transformacion, 5: scene_cta}


def scene_rgb(scene_id, t):
    base = np.asarray(G["bg"], dtype=np.float32) / 255.0
    G["layer"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENE_FUNCS[scene_id](base, t)
    layer = G["layer"]
    emissive = np.asarray(layer, dtype=np.float32) / 255.0
    emissive = emissive[:, :, :3] * emissive[:, :, 3:4]
    glow_img = Image.fromarray((np.clip(emissive, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(12))
    glow = np.asarray(glow_img, dtype=np.float32) / 255.0
    base = screen(base, emissive)
    base = screen(base, glow * 0.85)
    base *= G["vig"]
    return Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))


# ---------------------------------------------------------------- overlay de textos

def draw_overlay(img, scene_id, t):
    sc = SCENES[scene_id - 1]
    lt = t - sc["start"]
    d = ImageDraw.Draw(img)
    F = G
    if scene_id == 1:
        a_alert = fade_window(lt, 1.5, 3.4, fin=0.2, fout=0.3)
        if a_alert:
            text_center(d, "TE QUEDASTE SIN TOKENS", F["font_title"], 850, ROJO, a_alert, 4)
        a = fade_window(lt, 2.8, 5.0, fin=0.3, fout=0.2)
        if a:
            text_center(d, "¿Y SI TE DIJERA QUE", F["font_title"], 230, WHITE, a, 4)
            text_center(d, "PODÉS USAR", F["font_title"], 320, WHITE, a, 4)
            text_center(d, "CLAUDE CODE", F["font_huge"], 440, AZUL_CIAN, a, 4)
            text_center(d, "GRATIS?", F["font_huge"], 560, NARANJA, a, 4)
    elif scene_id == 2:
        a = fade_window(lt, 0.6, 5.9, fin=0.4, fout=0.25)
        if a:
            text_center(d, "CONOCÉ UNA NUEVA FORMA", F["font_title"], 250, WHITE, a, 4)
            text_center(d, "DE ACCEDER A", F["font_title"], 340, WHITE, a, 4)
            text_center(d, "CLAUDE CODE", F["font_huge"], 460, AZUL_CIAN, a, 4)
    elif scene_id == 3:
        a = fade_window(lt, 0.2, 8.9, fin=0.3, fout=0.25)
        if a:
            text_center(d, "PROGRAMÁ, CREÁ", F["font_title"], 230, AZUL_CIAN, a, 4)
            text_center(d, "Y AUTOMATIZÁ", F["font_title"], 320, NARANJA, a, 4)
        chips = [("CONEXIONES LUMINOSAS", 0.6, AZUL_CIAN), ("FLUJO DE TOKENS", 2.4, NARANJA),
                 ("AUTOMATIZÁ", 4.6, AZUL_CIAN)]
        for text, t0, col in chips:
            ac = fade_window(lt, t0, 8.9, fin=0.3, fout=0.25)
            if ac:
                badge(d, text, 450 + chips.index((text, t0, col)) * 74, col, ac)
    elif scene_id == 4:
        a = fade_window(lt, 0.3, 4.9, fin=0.3, fout=0.2)
        if a:
            text_center(d, "DEJÁ DE LIMITAR", F["font_title"], 250, WHITE, a, 4)
            text_center(d, "TUS IDEAS.", F["font_title"], 340, NARANJA, a, 4)
    elif scene_id == 5:
        a = fade_window(lt, 0.3, 4.9, fin=0.35, fout=0.2)
        if a:
            text_center(d, "¿QUERÉS SABER", F["font_huge"], 950, WHITE, a, 4)
            text_center(d, "CÓMO CONSEGUIRLO?", F["font_title"], 1070, WHITE, a, 4)
            # Boton CTA naranja
            font = F["font_title"]
            text = "ESCRIBIME POR WHATSAPP"
            tw = font.getlength(text)
            d.rounded_rectangle([W / 2 - tw / 2 - 40, 1160, W / 2 + tw / 2 + 40, 1250],
                                radius=22, fill=(*NARANJA, a))
            d.text((W / 2, 1205), text, font=font, fill=(10, 6, 2, a), anchor="mm")
        al = fade_window(lt, 0.8, 4.95, fin=0.4, fout=0.15)
        if al:
            text_center(d, "Publicidad no oficial · Oferta y condiciones a confirmar",
                        F["font_credit"], 1640, GRIS, al, 1)
            text_center(d, "Claude Code es marca de Anthropic", F["font_credit"], 1685, GRIS, al, 1)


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
                color = NARANJA
                d.line([x, ys[li] + 40, x + widths[wi] - font.getlength(" ") - 6, ys[li] + 40],
                       fill=(*NARANJA, alpha), width=5)
            else:
                color = WHITE
            d.text((x, ys[li]), w["text"], font=font, fill=(*color, alpha), anchor="lm",
                   stroke_width=3, stroke_fill=(0, 0, 0, int(210 * fade)))
            x += widths[wi]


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
    xf = 0.12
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
    # Flash de color en los cortes
    if boundary is not None and abs(t - boundary) < 0.12:
        fa = (1 - abs(t - boundary) / 0.12) * 0.22
        arr = np.asarray(img, dtype=np.float32) / 255.0
        col = NARANJA if boundary in (5.0, 25.0) else AZUL_CIAN
        tint = np.array(col, dtype=np.float32) / 255.0
        arr = 1 - (1 - arr) * (1 - tint * fa)
        img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))

    draw_overlay(img, sc["id"], t)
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
        for t in [1.0, 2.2, 4.0, 6.0, 9.0, 12.5, 15.0, 18.0, 22.0, 27.0, 29.5]:
            img = render_frame(int(t * FPS))
            img.save(os.path.join(BASE, "previews", f"preview_{t:04.1f}.png"))
            print("preview", t)
    elif mode == "frames":
        os.makedirs(os.path.join(BASE, "frames"), exist_ok=True)
        n_chunks = 60
        chunk = N_FRAMES // n_chunks + 1
        tasks = [(s, min(s + chunk, N_FRAMES)) for s in range(0, N_FRAMES, chunk)]
        done = 0
        with Pool(5, initializer=init_worker) as pool:
            for n in pool.imap_unordered(render_chunk, tasks):
                done += n
                print(f"{done}/{N_FRAMES} frames", flush=True)
        print("Render completo.")


main()
