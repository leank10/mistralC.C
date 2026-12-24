"""Render del primer Short del canal: fotos reales con licencia + Ken Burns + subtitulos karaoke.
1080x1920, 30 fps, 45 s. Usage: python3 render_video.py previews | frames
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
FOTOS = os.path.join(BASE, "recursos", "fotos")

AZUL = (33, 150, 243)
VIOLETA = (139, 92, 246)
DORADO = (255, 201, 60)
WHITE = (235, 242, 255)
GRIS = (170, 185, 210)

FONT_BOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-Bold.ttf")
FONT_XBOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-ExtraBold.ttf")

# Escena -> (foto, modo, credito en pantalla)
SCENE_PHOTOS = {
    1: ("manos_agua.jpg", "cover", "Foto: Bill Branson · dominio público"),
    2: ("agua_fria.jpg", "card", "Foto: cogdogblog · CC0"),
    3: ("manos_globos.jpg", "card", "Foto: Agnali · CC0"),
    4: ("manos_agua.jpg", "cover", "Foto: Bill Branson · dominio público"),
    5: ("cerebro.jpg", "card", "Foto: NIH · dominio público"),
    6: ("manos_globos.jpg", "card", "Foto: Agnali · CC0"),
}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoothstep(a, b, x):
    u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)


G = {}


def cover_prep(img, out_w, out_h, max_zoom=1.15):
    scale = max(out_w / img.width, out_h / img.height) * max_zoom
    return img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1), Image.LANCZOS)


def card_prep(img, box_w, box_h, max_zoom=1.10):
    scale = min(box_w / img.width, box_h / img.height) * max_zoom
    pw, ph = max(1, int(img.width * scale)), max(1, int(img.height * scale))
    cw, ch = int(box_w * max_zoom), int(box_h * max_zoom)
    canvas = Image.new("RGB", (cw, ch), (5, 8, 24))
    canvas.paste(img.resize((pw, ph), Image.LANCZOS), ((cw - pw) // 2, (ch - ph) // 2))
    return canvas


def kenburns(big, out_w, out_h, u, pan_x=0.35):
    max_x = max(0, big.width - out_w)
    max_y = max(0, big.height - out_h)
    x = int(max_x * (0.5 + pan_x * math.sin(u * math.pi)))
    y = int(max_y * u)
    x = min(x, max_x)
    y = min(y, max_y)
    return big.crop((x, y, x + out_w, y + out_h))


def make_background():
    top = np.array([5, 8, 24], dtype=np.float32)
    mid = np.array([8, 16, 52], dtype=np.float32)
    bot = np.array([4, 6, 20], dtype=np.float32)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = np.where(y < 0.55, top + (mid - top) * (y / 0.55), mid + (bot - mid) * ((y - 0.55) / 0.45))
    return Image.fromarray((np.repeat(bg, W, axis=1) / 255.0 * 255).astype(np.uint8))


def make_gradient():
    # Oscurece arriba y abajo para legibilidad del texto sobre fotos
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    for y in range(H):
        u = y / H
        a_top = max(0, 1 - u / 0.30) * 150
        a_bot = max(0, (u - 0.62) / 0.38) * 185
        arr[y, :, 3] = int(min(200, a_top + a_bot))
    arr[:, :, 0:3] = 3
    return Image.fromarray(arr, "RGBA")


def init_worker():
    G["bg"] = make_background()
    G["grad"] = make_gradient()
    G["photos"] = {name: Image.open(os.path.join(FOTOS, name)).convert("RGB")
                   for name, _, _ in SCENE_PHOTOS.values()}
    G["covers"] = {}
    G["cards"] = {}
    for name, mode, _ in SCENE_PHOTOS.values():
        if name in G["covers"] or name in G["cards"]:
            continue
        img = G["photos"][name]
        if mode == "cover":
            G["covers"][name] = cover_prep(img, W, H)
        else:
            G["cards"][name] = card_prep(img, 940, 820)
    rng = np.random.default_rng(7)
    G["part"] = [{
        "x": rng.uniform(0, W, 60), "y": rng.uniform(0, H, 60),
        "r": rng.uniform(1.5, 4.0, 60), "sp": rng.uniform(30, 100, 60),
        "ph": rng.uniform(0, 6.28, 60), "tone": rng.uniform(0, 1, 60),
    }]
    G["font_sub"] = ImageFont.truetype(FONT_BOLD, 56)
    G["font_badge"] = ImageFont.truetype(FONT_BOLD, 38)
    G["font_title"] = ImageFont.truetype(FONT_XBOLD, 66)
    G["font_huge"] = ImageFont.truetype(FONT_XBOLD, 100)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 34)
    G["font_credit"] = ImageFont.truetype(FONT_BOLD, 28)
    G["font_card_title"] = ImageFont.truetype(FONT_XBOLD, 110)
    G["font_card_sub"] = ImageFont.truetype(FONT_BOLD, 44)
    G["font_card_kicker"] = ImageFont.truetype(FONT_BOLD, 36)


def draw_particles(d, t, alpha=1.0):
    p = G["part"][0]
    for i in range(len(p["x"])):
        y = (p["y"][i] - t * p["sp"][i]) % (H + 100) - 50
        x = p["x"][i] + math.sin(t * 0.7 + p["ph"][i]) * 30
        r = p["r"][i]
        a = int((70 + 60 * math.sin(t * 2 + p["ph"][i])) * alpha)
        col = DORADO if p["tone"][i] > 0.66 else (VIOLETA if p["tone"][i] > 0.33 else AZUL)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, max(a, 20)))


def scene_frame(scene_id, t):
    sc = SCENES[scene_id - 1]
    lt = t - sc["start"]
    dur = sc["end"] - sc["start"]
    u = clamp(lt / max(dur, 0.1))
    frame = G["bg"].copy()
    d = ImageDraw.Draw(frame)
    draw_particles(d, t, alpha=0.7)

    if scene_id in SCENE_PHOTOS:
        name, mode, credit = SCENE_PHOTOS[scene_id]
        if mode == "cover":
            photo = kenburns(G["covers"][name], W, H, u)
            frame.paste(photo, (0, 0))
            frame = Image.alpha_composite(frame.convert("RGBA"), G["grad"]).convert("RGB")
            d = ImageDraw.Draw(frame)
            text_center(d, credit, G["font_credit"], 1340, GRIS, 220, 1)
        else:
            box_w, box_h = 940, 820
            big = G["cards"][name]
            photo = kenburns(big, box_w, box_h, u, pan_x=0.2)
            # Tarjeta con esquinas redondeadas y borde neón
            mask = Image.new("L", (box_w, box_h), 0)
            md = ImageDraw.Draw(mask)
            md.rounded_rectangle([0, 0, box_w, box_h], radius=28, fill=255)
            x0, y0 = (W - box_w) // 2, 560
            frame.paste(photo, (x0, y0), mask)
            d = ImageDraw.Draw(frame)
            d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=28,
                                outline=(*AZUL, 200), width=3)
            text_center(d, credit, G["font_credit"], y0 + box_h + 40, GRIS, 220, 1)
    return frame


def text_center(d, text, font, y, color, alpha, stroke=3, cx=None):
    cx = W / 2 if cx is None else cx
    tw = font.getlength(text)
    d.text((cx - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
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
        a = fade_window(lt, 0.15, 5.0)
        if a:
            badge(d, "EXPERIMENTO DE PERCEPCIÓN", 200, AZUL, a)
            text_center(d, "¿UNA MISMA AGUA PUEDE", F["font_title"], 300, WHITE, a, 4)
            text_center(d, "SER FRÍA Y CALIENTE?", F["font_title"], 390, DORADO, a, 4)
    elif scene_id == 2:
        a = fade_window(lt, 0.1, 2.6, fin=0.2, fout=0.2)
        if a:
            badge(d, "PASO 1 · AGUA FRÍA", 200, AZUL, a)
            text_center(d, "MANO EN AGUA FRÍA", F["font_title"], 300, WHITE, a, 4)
            text_center(d, "espera unos segundos", F["font_small"], 400, DORADO, a)
    elif scene_id == 3:
        a = fade_window(lt, 0.1, 4.6, fin=0.2, fout=0.2)
        if a:
            badge(d, "PASO 2 · AGUA TIBIA", 200, VIOLETA, a)
            text_center(d, "LA OTRA MANO", F["font_title"], 300, WHITE, a, 4)
            text_center(d, "EN AGUA TIBIA", F["font_title"], 390, WHITE, a, 4)
            text_center(d, "solo agua tibia · nunca caliente", F["font_small"], 490, DORADO, a)
    elif scene_id == 4:
        a = fade_window(lt, 0.15, 10.0)
        if a:
            badge(d, "PASO 3 · MISMO RECIPIENTE", 200, AZUL, a)
            text_center(d, "LAS DOS MANOS", F["font_title"], 300, WHITE, a, 4)
            text_center(d, "EN EL MISMO RECIPIENTE", F["font_title"], 390, WHITE, a, 4)
        ar = fade_window(lt, 4.2, 10.0)
        if ar:
            text_center(d, "ES LA MISMA AGUA", F["font_huge"], 780, DORADO, ar, 4)
    elif scene_id == 5:
        a = fade_window(lt, 0.15, 7.7)
        if a:
            badge(d, "LA EXPLICACIÓN", 200, VIOLETA, a)
            text_center(d, "TUS TERMORRECEPTORES", F["font_title"], 300, WHITE, a, 4)
            text_center(d, "SE ADAPTAN Y COMPARAN", F["font_title"], 390, WHITE, a, 4)
            text_center(d, "percibes diferencias… pero la temperatura es la misma", F["font_small"], 490, DORADO, a)
            text_center(d, "Fuente: Naked Scientists · Strange Temperatures", F["font_credit"], 540, GRIS, a, 1)
    elif scene_id == 6:
        a = fade_window(lt, 0.15, 5.2)
        if a:
            badge(d, "CIERRE", 200, DORADO, a)
            text_center(d, "¿QUÉ OTRA ILUSIÓN", F["font_title"], 300, WHITE, a, 4)
            text_center(d, "QUIERES VER?", F["font_title"], 390, WHITE, a, 4)
            text_center(d, "SUSCRÍBETE", F["font_huge"], 1250, DORADO, a, 4)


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
    text_center(d, FINAL_CARD["kicker"], G["font_card_kicker"], 500, AZUL, alpha)
    text_center(d, FINAL_CARD["title"], G["font_card_title"], 640, DORADO, alpha, 4)
    text_center(d, FINAL_CARD["subtitle"], G["font_card_sub"], 790, WHITE, alpha)
    text_center(d, "Seguridad: solo agua tibia y fría segura · nunca caliente",
                G["font_small"], 900, DORADO, alpha)
    text_center(d, "Fotos con licencia verificada · ver CREDITOS_FOTOS.md",
                G["font_credit"], 990, GRIS, alpha, 1)
    accent_a = int(220 * smoothstep(0.6, 1.2, lt))
    d.line([W / 2 - 130, 1090, W / 2 + 130, 1090], fill=(*DORADO, accent_a), width=4)


def scene_at(t):
    for sc in SCENES:
        if sc["start"] <= t < sc["end"]:
            return sc
    return SCENES[-1]


def render_frame(i):
    t = i / FPS
    sc = scene_at(t)
    img = scene_frame(sc["id"], t)
    idx = SCENES.index(sc)
    xf = 0.12
    if idx > 0 and t < sc["start"] + xf:
        prev_img = scene_frame(SCENES[idx - 1]["id"], t)
        img = Image.blend(prev_img, img, smoothstep(sc["start"] - xf, sc["start"] + xf, t))
    elif idx < len(SCENES) - 1:
        nxt = SCENES[idx + 1]
        if t > nxt["start"] - xf:
            next_img = scene_frame(nxt["id"], t)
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
        for t in [2.0, 6.0, 9.5, 15.0, 19.0, 25.0, 28.0, 33.0, 38.0, 42.0]:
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
