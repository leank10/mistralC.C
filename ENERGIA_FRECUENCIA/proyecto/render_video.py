"""Renderizador 2D plano: azul, violet y dorado. 1080x1920, 30 fps, 45 s.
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
FINAL_CARD = TL["final_card"]

AZUL = (33, 150, 243)
AZUL_DEEP = (30, 90, 255)
VIOLETA = (139, 92, 246)
DORADO = (255, 201, 60)
WHITE = (235, 242, 255)
KEY_RGB = {"azul": AZUL, "violeta": VIOLETA, "dorado": DORADO}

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
    top = np.array([5, 8, 24], dtype=np.float32)
    mid = np.array([8, 16, 52], dtype=np.float32)
    bot = np.array([4, 6, 20], dtype=np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = np.where(y < 0.55, top + (mid - top) * (y / 0.55), mid + (bot - mid) * ((y - 0.55) / 0.45))
    return np.repeat(bg, W, axis=1).astype(np.float32) / 255.0


def make_vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    r = np.sqrt(dx * dx + dy * dy) / 1.414
    return (1.0 - 0.38 * np.clip(r * 1.25, 0, 1) ** 1.6)[:, :, None].astype(np.float32)


def screen(base, layer):
    return 1 - (1 - base) * (1 - np.clip(layer, 0, 1))


G = {}


def init_worker():
    G["bg"] = make_background()
    G["vig"] = make_vignette()
    rng = np.random.default_rng(7)
    G["part"] = [{
        "x": rng.uniform(0, W, 80), "y": rng.uniform(0, H, 80),
        "r": rng.uniform(1.5, 4.5, 80), "sp": rng.uniform(30, 110, 80),
        "ph": rng.uniform(0, 6.28, 80), "tone": rng.uniform(0, 1, 80),
    }]
    G["font_sub"] = ImageFont.truetype(FONT_BOLD, 56)
    G["font_badge"] = ImageFont.truetype(FONT_BOLD, 38)
    G["font_title"] = ImageFont.truetype(FONT_XBOLD, 66)
    G["font_huge"] = ImageFont.truetype(FONT_XBOLD, 100)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 38)
    G["font_panel"] = ImageFont.truetype(FONT_XBOLD, 46)
    G["font_card_title"] = ImageFont.truetype(FONT_XBOLD, 88)
    G["font_card_sub"] = ImageFont.truetype(FONT_BOLD, 40)
    G["font_card_kicker"] = ImageFont.truetype(FONT_BOLD, 36)


def draw_particles(d, t, speed=1.0, alpha=1.0):
    p = G["part"][0]
    for i in range(len(p["x"])):
        y = (p["y"][i] - t * p["sp"][i] * speed) % (H + 100) - 50
        x = p["x"][i] + math.sin(t * 0.7 + p["ph"][i]) * 30
        r = p["r"][i]
        a = int((90 + 80 * math.sin(t * 2 + p["ph"][i])) * alpha)
        col = DORADO if p["tone"][i] > 0.66 else (VIOLETA if p["tone"][i] > 0.33 else AZUL)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, max(a, 25)))


def wave_points(cy, amp, wavelength, phase, x0=-20, x1=W + 20, step=10):
    return [(x, cy + amp * math.sin(2 * np.pi * x / wavelength + phase))
            for x in range(int(x0), int(x1), int(step))]


# ---------------------------------------------------------------- escenas (solo formas animadas)

def scene_gancho(base, t):
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, speed=1.2)
    # Rayo dorado plano central
    cx, cy = W / 2, 1000
    bolt = [(cx + 40, cy - 260), (cx - 130, cy + 30), (cx - 20, cy + 30),
            (cx - 60, cy + 260), (cx + 140, cy - 60), (cx + 20, cy - 60), (cx + 40, cy - 260)]
    pulse = 0.75 + 0.25 * math.sin(t * 4)
    d.polygon(bolt, fill=(*DORADO, int(60 * pulse)))
    d.line(bolt, fill=(*DORADO, int(240 * pulse)), width=6, joint="curve")
    pts = wave_points(1500, 40, 420, -t * 3)
    d.line(pts, fill=(*AZUL, 120), width=3)


def scene_frecuencia(base, t):
    lt = t - SCENES[1]["start"]
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, speed=0.5, alpha=0.5)
    # Eje y onda principal
    d.line([60, 1000, W - 60, 1000], fill=(120, 140, 180, 80), width=2)
    pts = wave_points(1000, 130, 380, -lt * 4)
    d.line(pts, fill=(*AZUL, 230), width=5)
    pts2 = [(x, y + 18) for x, y in pts]
    d.line(pts2, fill=(*AZUL, 70), width=2)
    # Fotones dorados sobre la onda
    for k in range(8):
        p = (lt * 0.4 + k / 8) % 1.0
        x = p * (W + 80) - 40
        y = 1000 + 130 * math.sin(2 * np.pi * x / 380 - lt * 4)
        a = int(230 * math.sin(np.pi * p))
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(*DORADO, a))
        d.ellipse([x - 15, y - 15, x + 15, y + 15], outline=(*DORADO, int(a * 0.5)), width=2)
    # Onda secundaria mas rapida al final (ritmo)
    a2 = smoothstep(7.0, 8.5, lt)
    if a2 > 0:
        pts3 = wave_points(1290, 70, 200, -lt * 7)
        d.line(pts3, fill=(*VIOLETA, int(200 * a2)), width=4)


def scene_ley(base, t):
    lt = t - SCENES[2]["start"]
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, speed=0.4, alpha=0.4)
    cx, cy = W / 2, 1050
    # Corazon/mente plano central
    pulse = 1 + 0.04 * math.sin(lt * 3)
    r = 150 * pulse
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(*VIOLETA, 220), width=5)
    heart = [(cx, cy + 70), (cx - 80, cy - 20), (cx - 55, cy - 75), (cx, cy - 30),
             (cx + 55, cy - 75), (cx + 80, cy - 20), (cx, cy + 70)]
    d.polygon(heart, fill=(*VIOLETA, 70))
    d.line(heart, fill=(*VIOLETA, 230), width=4, joint="curve")
    # Estrellas doradas "atraidas" en curvas hacia el corazon (metafora)
    for k in range(6):
        u = (lt * 0.35 + k / 6) % 1.0
        ang0 = k * 1.05
        rad = 520 * (1 - u) + 190
        x = cx + rad * math.cos(ang0 + u * 1.2)
        y = cy + rad * math.sin(ang0 + u * 1.2) * 0.8
        a = int(230 * math.sin(np.pi * u))
        rr = 9
        pts_star = []
        for j in range(11):
            th = -np.pi / 2 + j * np.pi / 5
            r2 = rr if j % 2 == 0 else rr * 0.45
            pts_star.append((x + r2 * math.cos(th), y + r2 * math.sin(th)))
        d.polygon(pts_star, fill=(*DORADO, a))
    # Burbujas de pensamiento subiendo
    for k in range(4):
        u = (lt * 0.3 + k / 4) % 1.0
        x = cx - 240 + k * 160 + math.sin(lt + k) * 20
        y = 1500 - u * 500
        rr = 16 + 6 * math.sin(lt * 2 + k)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(*AZUL, int(150 * (1 - u))), width=3)


def draw_face(d, cx, cy, r, col, smile=True, alpha=220):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(*col, alpha), width=4)
    er = r * 0.12
    d.ellipse([cx - r * 0.35 - er, cy - r * 0.25 - er, cx - r * 0.35 + er, cy - r * 0.25 + er], fill=(*col, alpha))
    d.ellipse([cx + r * 0.35 - er, cy - r * 0.25 - er, cx + r * 0.35 + er, cy - r * 0.25 + er], fill=(*col, alpha))
    if smile:
        d.arc([cx - r * 0.5, cy - r * 0.1, cx + r * 0.5, cy + r * 0.6], 20, 160, fill=(*col, alpha), width=4)
    else:
        d.arc([cx - r * 0.5, cy + r * 0.25, cx + r * 0.5, cy + r * 0.95], 200, 340, fill=(*col, alpha), width=4)


def scene_vibraciones(base, t):
    lt = t - SCENES[3]["start"]
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, speed=0.4, alpha=0.4)
    # Onda "alta": rapida, pequena amplitud, dorada
    pts = wave_points(850, 45, 150, -lt * 8)
    d.line(pts, fill=(*DORADO, 220), width=4)
    # Onda "baja": lenta, grande amplitud, violeta
    pts2 = wave_points(1250, 120, 460, -lt * 2)
    d.line(pts2, fill=(*VIOLETA, 220), width=4)
    draw_face(d, 150, 850, 55, DORADO, smile=True)
    draw_face(d, 150, 1250, 55, VIOLETA, smile=False)


def scene_nota(base, t):
    lt = t - SCENES[4]["start"]
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, speed=0.3, alpha=0.35)
    # Onda decorativa azul abajo
    pts = wave_points(1560, 30, 380, -lt * 3)
    d.line(pts, fill=(*AZUL, 90), width=3)


def scene_cierre(base, t):
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, speed=1.0)
    cx, cy = W / 2, 1000
    for k in range(3):
        u = (t * 0.4 + k / 3) % 1.0
        r = 120 + u * 420
        a = int(120 * (1 - u))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(*DORADO, a), width=3)


def scene_tarjeta(base, t):
    d = ImageDraw.Draw(G["layer"])
    draw_particles(d, t, speed=0.5, alpha=0.7)


SCENE_FUNCS = {1: scene_gancho, 2: scene_frecuencia, 3: scene_ley, 4: scene_vibraciones,
               5: scene_nota, 6: scene_cierre, 7: scene_tarjeta}


def scene_rgb(scene_id, t):
    base = G["bg"].copy()
    G["layer"] = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    SCENE_FUNCS[scene_id](base, t)
    layer = G["layer"]
    emissive = np.asarray(layer, dtype=np.float32) / 255.0
    emissive = emissive[:, :, :3] * emissive[:, :, 3:4]
    glow_img = Image.fromarray((np.clip(emissive, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(12))
    glow = np.asarray(glow_img, dtype=np.float32) / 255.0
    base = screen(base, emissive)
    base = screen(base, glow * 0.7)
    base *= G["vig"]
    return Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))


# ---------------------------------------------------------------- overlay: textos y UI

def text_center(d, text, font, y, color, alpha, stroke=3):
    tw = font.getlength(text)
    d.text((W / 2 - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
           stroke_width=stroke, stroke_fill=(2, 4, 12, int(alpha * 0.85)))


def badge(d, text, y, color, alpha):
    font = G["font_badge"]
    tw = font.getlength(text)
    d.rounded_rectangle([W / 2 - tw / 2 - 22, y - 28, W / 2 + tw / 2 + 22, y + 28],
                        radius=14, fill=(6, 10, 26, int(200 * alpha / 255)),
                        outline=(*color, alpha), width=3)
    d.text((W / 2, y), text, font=font, fill=(*color, alpha), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0, int(alpha * 0.8)))


def fade_window(lt, t0, t1, fin=0.3, fout=0.25):
    if lt < t0 or lt > t1:
        return 0
    return int(255 * min(smoothstep(t0, t0 + fin, lt), 1 - smoothstep(t1 - fout, t1, lt)))


def draw_overlay(img, scene_id, t):
    sc = SCENES[scene_id - 1]
    lt = t - sc["start"]
    d = ImageDraw.Draw(img)
    F = G
    if scene_id == 1:
        a = fade_window(lt, 0.15, 4.9)
        if a:
            text_center(d, "¿TODO TIENE", F["font_huge"], 300, WHITE, a, 4)
            text_center(d, "ENERGÍA?", F["font_huge"], 420, DORADO, a, 4)
            text_center(d, "y la frecuencia lo explica", F["font_small"], 560, (190, 205, 230), a)
    elif scene_id == 2:
        a = fade_window(lt, 0.15, 9.5)
        if a:
            badge(d, "CIENCIA · Física", 230, AZUL, a)
            text_center(d, "FRECUENCIA", F["font_title"], 330, AZUL, a, 4)
            text_center(d, "oscilaciones por segundo (Hz)", F["font_small"], 420, (190, 205, 230), a)
        a2 = fade_window(lt, 5.6, 9.5)
        if a2:
            text_center(d, "E = h · f", F["font_huge"], 640, DORADO, a2, 4)
            text_center(d, "energía de un fotón", F["font_small"], 740, DORADO, a2)
    elif scene_id == 3:
        a = fade_window(lt, 0.15, 8.9)
        if a:
            badge(d, "CREENCIA ESPIRITUAL", 230, DORADO, a)
            text_center(d, "LEY DE ATRACCIÓN", F["font_title"], 330, VIOLETA, a, 4)
            text_center(d, "metáfora · no hecho científico demostrado", F["font_small"], 1650, DORADO, a)
    elif scene_id == 4:
        a = fade_window(lt, 0.15, 5.6)
        if a:
            badge(d, "METÁFORA / SÍMBOLO", 230, VIOLETA, a)
            text_center(d, "VIBRACIONES", F["font_title"], 330, DORADO, a, 4)
            text_center(d, "«alta» y «baja» = símbolos de tu ánimo", F["font_small"], 1650, (190, 205, 230), a)
        text_center(d, "«ALTA»", F["font_panel"], 700, DORADO, a)
        text_center(d, "«BAJA»", F["font_panel"], 1100, VIOLETA, a)
    elif scene_id == 5:
        a = fade_window(lt, 0.15, 8.1)
        if a:
            text_center(d, "DOS CAMINOS", F["font_title"], 210, WHITE, a, 4)
            text_center(d, "DISTINTOS", F["font_title"], 290, AZUL, a, 4)
            # Paneles laterales
            pw = (W - 200) / 2
            top, bot = 420, 1250
            d.rounded_rectangle([70, top, 70 + pw, bot], radius=24,
                                outline=(*AZUL, a), width=4, fill=(8, 16, 40, int(a * 0.5)))
            d.rounded_rectangle([W - 70 - pw, top, W - 70, bot], radius=24,
                                outline=(*DORADO, a), width=4, fill=(20, 14, 30, int(a * 0.5)))
            text_center_at(d, "CIENCIA", F["font_panel"], 70 + pw / 2, 520, AZUL, a)
            text_center_at(d, "ESPIRITUALIDAD", F["font_small"], W - 70 - pw / 2, 520, DORADO, a)
            for i, txt in enumerate(["medible", "comprobable", "E = h · f"]):
                text_center_at(d, txt, F["font_small"], 70 + pw / 2, 700 + i * 110, WHITE, a)
            for i, txt in enumerate(["creencias", "símbolos", "metáforas"]):
                text_center_at(d, txt, F["font_small"], W - 70 - pw / 2, 700 + i * 110, WHITE, a)
            # Icono onda izquierda / corazon derecha
            pts = wave_points(1080, 40, 160, -lt * 4, x0=100, x1=70 + pw - 30, step=8)
            d.line(pts, fill=(*AZUL, a), width=4)
            cx, cy = W - 70 - pw / 2, 1080
            heart = [(cx, cy + 50), (cx - 60, cy - 15), (cx - 40, cy - 55), (cx, cy - 22),
                     (cx + 40, cy - 55), (cx + 60, cy - 15), (cx, cy + 50)]
            d.line(heart, fill=(*DORADO, a), width=4, joint="curve")
            d.line([W / 2, top + 30, W / 2, bot - 30], fill=(*DORADO, int(a * 0.5)), width=2)
    elif scene_id == 6:
        a = fade_window(lt, 0.1, 2.7, fin=0.25, fout=0.2)
        if a:
            text_center(d, "¿QUÉ ELIGES", F["font_huge"], 820, WHITE, a, 4)
            text_center(d, "CREER... Y POR QUÉ?", F["font_title"], 960, DORADO, a, 4)


def text_center_at(d, text, font, cx, y, color, alpha, stroke=2):
    tw = font.getlength(text)
    d.text((cx - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
           stroke_width=stroke, stroke_fill=(2, 4, 12, int(alpha * 0.85)))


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
                color = DORADO
                d.line([x, ys[li] + 40, x + widths[wi] - font.getlength(" ") - 6, ys[li] + 40],
                       fill=(*DORADO, alpha), width=5)
            else:
                color = WHITE
            d.text((x, ys[li]), w["text"], font=font, fill=(*color, alpha), anchor="lm",
                   stroke_width=3, stroke_fill=(0, 0, 0, int(210 * fade)))
            x += widths[wi]


def draw_final_card(img, t):
    sc = SCENES[6]
    lt = t - sc["start"]
    fade = smoothstep(0.15, 0.8, lt)
    if fade <= 0:
        return
    d = ImageDraw.Draw(img)
    alpha = int(255 * fade)
    text_center(d, FINAL_CARD["kicker"], G["font_card_kicker"], 560, DORADO, alpha)
    text_center(d, "CADA UNA", G["font_card_title"], 690, WHITE, alpha, 4)
    text_center(d, "EN SU LUGAR", G["font_card_title"], 800, DORADO, alpha, 4)
    text_center(d, "Frecuencia: magnitud física", G["font_card_sub"], 930, (190, 205, 230), alpha)
    text_center(d, "Ley de atracción: creencia", G["font_card_sub"], 990, (190, 205, 230), alpha)
    accent_a = int(220 * smoothstep(0.6, 1.2, lt))
    d.line([W / 2 - 130, 1100, W / 2 + 130, 1100], fill=(*DORADO, accent_a), width=4)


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
    xf = 0.15  # transicion suave
    if idx > 0 and t < sc["start"] + xf:
        prev_img = scene_rgb(SCENES[idx - 1]["id"], t)
        img = Image.blend(prev_img, img, smoothstep(sc["start"] - xf, sc["start"] + xf, t))
    elif idx < len(SCENES) - 1:
        nxt = SCENES[idx + 1]
        if t > nxt["start"] - xf:
            next_img = scene_rgb(nxt["id"], t)
            img = Image.blend(img, next_img, smoothstep(nxt["start"] - xf, nxt["start"] + xf, t))

    draw_overlay(img, sc["id"], t)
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
        for t in [2.0, 8.0, 12.5, 17.0, 21.0, 26.0, 28.5, 32.0, 36.0, 39.5, 43.0]:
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
