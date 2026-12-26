"""Render del Short 'Claude Code con mas uso': estetico neon 2.5D, 5 escenas, 37 s.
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
    widths = [300, 420, 240, 380, 320, 200]
    for i, wdt in enumerate(widths):
        u = (t * 0.8 + i * 0.37) % 1.0
        lw = int(wdt * (0.4 + 0.6 * u))
        col = AZUL_CIAN if i % 3 else NARANJA
        d.rounded_rectangle([x0 + 34, y0 + 74 + i * 44, x0 + 34 + lw, y0 + 90 + i * 44],
                            radius=6, fill=(*col, int(a * 0.75)))


def draw_person(d, t):
    cx = 540
    d.ellipse([cx - 75, 1105, cx + 75, 1255], fill=(8, 10, 18, 255), outline=(*AZUL, 140), width=3)
    d.rounded_rectangle([cx - 150, 1270, cx + 150, 1440], radius=60,
                        fill=(8, 10, 18, 255), outline=(*AZUL, 120), width=3)
    d.line([240, 1450, 840, 1450], fill=(*AZUL_CIAN, 160), width=4)
    d.rounded_rectangle([450, 1400, 630, 1435], radius=8, outline=(*AZUL, 160), width=2)


def draw_option_card(d, cx, cy, num, title, subtitle, color, alpha):
    w, h = 460, 110
    d.rounded_rectangle([cx - w, cy - h / 2, cx + w, cy + h / 2], radius=20,
                        fill=(4, 8, 18, 225), outline=(*color, alpha), width=3)
    d.ellipse([cx - w + 24, cy - 34, cx - w + 92, cy + 34], outline=(*color, alpha), width=4)
    d.text((cx - w + 58, cy), str(num), font=G["font_title"], fill=(*color, alpha), anchor="mm")
    d.text((cx - w + 116, cy - 24), title, font=G["font_small"], fill=(*WHITE, alpha), anchor="lm")
    d.text((cx - w + 116, cy + 26), subtitle, font=G["font_credit"], fill=(*GRIS, alpha), anchor="lm")


def draw_terminal(d, t, lt):
    x0, y0, x1, y1 = 190, 900, 890, 1300
    d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=(4, 8, 18, 235),
                        outline=(*AZUL_CIAN, 220), width=3)
    widths = [280, 400, 220, 360, 300, 340]
    n_lines = int(clamp((lt - 0.3) / 3.0, 0, 1) * len(widths)) + 1
    for i in range(min(n_lines, len(widths))):
        col = AZUL_CIAN if i % 3 else NARANJA
        d.rounded_rectangle([x0 + 30, y0 + 34 + i * 52, x0 + 30 + widths[i], y0 + 50 + i * 52],
                            radius=5, fill=(*col, 190))
    # Barra de tokens que se reduce (ahorro)
    u = clamp((lt - 2.5) / 2.5, 0, 1)
    bw = int(600 * (1 - 0.6 * u))
    d.text((x0 + 30, y1 - 60), "TOKENS", font=G["font_credit"], fill=(*GRIS, 220), anchor="lm")
    d.rounded_rectangle([x0 + 150, y1 - 74, x0 + 150 + bw, y1 - 46], radius=8,
                        fill=(*NARANJA, 200))


def draw_infinity(d, t, cx=540, cy=560, scale=1.0):
    pts = []
    pulse = 1 + 0.05 * math.sin(t * 3)
    a = 240 * scale * pulse
    b = 150 * scale * pulse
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
    dark = smoothstep(2.4, 3.0, t)
    draw_monitor(d, t, dark=dark)
    draw_person(d, t)
    a_alert = fade_window(t, 1.2, 3.0, fin=0.2, fout=0.3)
    if a_alert:
        pulse = 0.6 + 0.4 * math.sin(t * 10)
        d.rounded_rectangle([160, 700, 920, 900], radius=20, fill=(30, 4, 10, 235),
                            outline=(*ROJO, int(255 * pulse)), width=5)


def scene_realidad(base, t):
    lt = t - 6.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, alpha=0.8)
    pulse = 0.6 + 0.4 * math.sin(t * 4)
    d.rounded_rectangle([120, 560, 960, 1180], radius=24, fill=(24, 5, 8, 225),
                        outline=(*ROJO, int(200 * pulse)), width=5)
    cx, cy = 540, 680
    d.polygon([(cx, cy - 46), (cx - 46, cy + 34), (cx + 46, cy + 34)],
              outline=(*ROJO, 255), width=6)
    d.line([cx, cy - 14, cx, cy + 10], fill=(*ROJO, 255), width=6)
    d.ellipse([cx - 4, cy + 18, cx + 4, cy + 26], fill=(*ROJO, 255))


def scene_opciones(base, t):
    lt = t - 13.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, alpha=0.7)
    cards = [
        (0.5, 1, "SUSCRIPCIÓN OFICIAL", "Pro / Max de Anthropic", AZUL_CIAN),
        (3.2, 2, "API CON CRÉDITOS", "pago por uso", NARANJA),
        (5.9, 3, "TEAM / ENTERPRISE", "para equipos", AZUL_CIAN),
    ]
    for t0, num, title, subtitle, col in cards:
        a = int(235 * smoothstep(t0, t0 + 0.6, lt))
        if a > 0:
            cy = [640, 900, 1160][num - 1] + 14 * math.sin(t * 1.4 + num)
            draw_option_card(d, 540, cy, num, title, subtitle, col, a)


def scene_optimizar(base, t):
    lt = t - 25.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, alpha=0.8)
    draw_terminal(d, t, lt)


def scene_cta(base, t):
    lt = t - 31.0
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t)
    draw_infinity(d, t)
    if t >= 36.2:
        u = (t - 36.2) / 0.8
        r = 200 + u * 1200
        d.ellipse([540 - r, 560 - r, 540 + r, 560 + r], outline=(*NARANJA, int(200 * (1 - u))), width=8)


SCENE_FUNCS = {1: scene_gancho, 2: scene_realidad, 3: scene_opciones,
               4: scene_optimizar, 5: scene_cta}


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
        a_alert = fade_window(lt, 1.2, 3.0, fin=0.2, fout=0.3)
        if a_alert:
            text_center(d, "SIN TOKENS", F["font_title"], 790, ROJO, a_alert, 4)
        a = fade_window(lt, 2.6, 5.95, fin=0.3, fout=0.2)
        if a:
            text_center(d, "¿EXISTE", F["font_huge"], 250, WHITE, a, 4)
            text_center(d, "CLAUDE CODE", F["font_huge"], 380, AZUL_CIAN, a, 4)
            text_center(d, "ILIMITADO?", F["font_huge"], 510, NARANJA, a, 4)
    elif scene_id == 2:
        a = fade_window(lt, 0.3, 6.9, fin=0.35, fout=0.25)
        if a:
            text_center(d, "NO EXISTE", F["font_title"], 810, WHITE, a, 4)
            text_center(d, "ILIMITADO GRATIS", F["font_title"], 900, ROJO, a, 4)
            text_center(d, "GARANTIZADO", F["font_title"], 990, WHITE, a, 4)
        chips2 = [("EVITÁ LAS ESTAFAS", 2.4, NARANJA), ("NO COMPARTAS CUENTAS", 3.6, AZUL_CIAN)]
        for idx, (text, t0, col) in enumerate(chips2):
            ac = fade_window(lt, t0, 6.9, fin=0.3, fout=0.25)
            if ac:
                badge(d, text, 1260 + idx * 80, col, ac)
    elif scene_id == 3:
        a = fade_window(lt, 0.2, 11.9, fin=0.3, fout=0.25)
        if a:
            text_center(d, "TUS OPCIONES LEGALES", F["font_title"], 300, AZUL_CIAN, a, 4)
    elif scene_id == 4:
        a = fade_window(lt, 0.2, 5.9, fin=0.3, fout=0.2)
        if a:
            text_center(d, "OPTIMIZÁ TU CONSUMO", F["font_title"], 300, NARANJA, a, 4)
        chips4 = [("USÁ EL MODELO CORRECTO", 0.8), ("RECORTÁ CONTEXTO", 2.2), ("AHORRA TOKENS", 3.6)]
        for idx, (text, t0) in enumerate(chips4):
            ac = fade_window(lt, t0, 5.9, fin=0.3, fout=0.2)
            if ac:
                badge(d, text, 480 + idx * 74, AZUL_CIAN if idx % 2 == 0 else NARANJA, ac)
    elif scene_id == 5:
        a = fade_window(lt, 0.3, 5.9, fin=0.35, fout=0.2)
        if a:
            text_center(d, "¿QUERÉS EMPEZAR HOY?", F["font_title"], 850, WHITE, a, 4)
            font = F["font_title"]
            text = "EMPEZAR"
            tw = font.getlength(text)
            d.rounded_rectangle([W / 2 - tw / 2 - 60, 950, W / 2 + tw / 2 + 60, 1060],
                                radius=24, fill=(*NARANJA, a))
            d.text((W / 2, 1005), text, font=font, fill=(10, 6, 2, a), anchor="mm")
            text_center(d, "ESCRIBIME POR WHATSAPP", F["font_small"], 1150, AZUL_CIAN, a, 2)
        al = fade_window(lt, 0.8, 5.95, fin=0.4, fout=0.15)
        if al:
            text_center(d, "Info general · Verificá planes y términos de Anthropic",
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
    if boundary is not None and abs(t - boundary) < 0.12:
        fa = (1 - abs(t - boundary) / 0.12) * 0.22
        arr = np.asarray(img, dtype=np.float32) / 255.0
        col = NARANJA if boundary in (6.0, 31.0) else AZUL_CIAN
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
        for t in [2.0, 4.5, 8.0, 11.0, 15.0, 18.5, 22.0, 27.0, 29.5, 33.0, 36.5]:
            img = render_frame(int(t * FPS))
            img.save(os.path.join(BASE, "previews", f"preview_{t:04.1f}.png"))
            print("preview", t)
    elif mode == "frames":
        os.makedirs(os.path.join(BASE, "frames"), exist_ok=True)
        n_chunks = 74
        chunk = N_FRAMES // n_chunks + 1
        tasks = [(s, min(s + chunk, N_FRAMES)) for s in range(0, N_FRAMES, chunk)]
        done = 0
        with Pool(5, initializer=init_worker) as pool:
            for n in pool.imap_unordered(render_chunk, tasks):
                done += n
                print(f"{done}/{N_FRAMES} frames", flush=True)
        print("Render completo.")


main()
