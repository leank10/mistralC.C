"""Render del Short infantil 'El loro se robo las llaves': personajes del jardin con zoom.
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

IMG_PATH = os.path.join(BASE, "recursos", "personajes.png")
IW, IH = 1672, 941

AMARILLO = (255, 210, 63)
NARRANJA = (255, 140, 0)
CIAN = (0, 194, 255)
ROSA = (255, 92, 168)
VERDE = (80, 200, 120)
WHITE = (255, 255, 255)
DARK = (20, 14, 40)

FONT_BOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-Bold.ttf")
FONT_XBOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-ExtraBold.ttf")

# Rects de zoom 9:16 (cx, cy, ancho) sobre la imagen original
ZOOM_RECTS = {
    2: (640, 470, 500),    # Toby
    3: (960, 560, 420),    # Michi
    4: (1330, 450, 460),   # Nube
    5: (210, 340, 380),    # Loro
}
GROUP_SCENES = {1, 6}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoothstep(a, b, x):
    u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)


G = {}


def init_worker():
    G["img"] = Image.open(IMG_PATH).convert("RGB")
    # Fondo difuminado para escenas grupales
    scale = max(W / IW, H / IH)
    bg = G["img"].resize((int(IW * scale), int(IH * scale)), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2,
                  (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
    G["bg_blur"] = bg.filter(ImageFilter.GaussianBlur(30))
    G["bg_blur"] = Image.blend(G["bg_blur"], Image.new("RGB", (W, H), (10, 8, 26)), 0.35)
    rng = np.random.default_rng(9)
    G["conf"] = [{
        "x": rng.uniform(0, W, 70), "y": rng.uniform(0, H, 70),
        "r": rng.uniform(4, 9, 70), "sp": rng.uniform(60, 160, 70),
        "ph": rng.uniform(0, 6.28, 70), "tone": rng.integers(0, 4, 70),
    }]
    G["font_sub"] = ImageFont.truetype(FONT_BOLD, 56)
    G["font_badge"] = ImageFont.truetype(FONT_BOLD, 38)
    G["font_title"] = ImageFont.truetype(FONT_XBOLD, 66)
    G["font_huge"] = ImageFont.truetype(FONT_XBOLD, 96)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 40)


def clamp_rect(x0, y0, x1, y1):
    x0 = max(0, min(x0, IW - 1))
    y0 = max(0, min(y0, IH - 1))
    x1 = max(x0 + 2, min(x1, IW))
    y1 = max(y0 + 2, min(y1, IH))
    return int(x0), int(y0), int(x1), int(y1)


def zoom_frame(scene_id, u):
    cx, cy, w0 = ZOOM_RECTS[scene_id]
    h0 = w0 * 16 / 9
    z = 1.0 + 0.08 * u
    w = w0 / z
    h = h0 / z
    rect = clamp_rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    return G["img"].crop(rect).resize((W, H), Image.LANCZOS)


def group_frame(u, zoom=1.0):
    frame = G["bg_blur"].copy()
    card_w = int(W * 0.96 * zoom)
    card_h = int(card_w * IH / IW)
    card = G["img"].resize((card_w, card_h), Image.LANCZOS)
    mask = Image.new("L", (card_w, card_h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, card_w, card_h], radius=26, fill=255)
    x0 = (W - card_w) // 2
    y0 = 620 - card_h // 2
    frame.paste(card, (x0, y0), mask)
    d = ImageDraw.Draw(frame)
    d.rounded_rectangle([x0, y0, x0 + card_w, y0 + card_h], radius=26,
                        outline=(*AMARILLO, 255), width=6)
    return frame, (x0, y0, card_w, card_h)


def draw_confetti(d, t, alpha=1.0):
    p = G["conf"][0]
    colors = [AMARILLO, ROSA, CIAN, NARRANJA]
    for i in range(len(p["x"])):
        y = (p["y"][i] + t * p["sp"][i]) % (H + 100) - 50
        x = p["x"][i] + math.sin(t * 1.5 + p["ph"][i]) * 40
        r = p["r"][i]
        col = colors[p["tone"][i]]
        a = int(200 * alpha)
        d.rectangle([x - r, y - r, x + r, y + r], fill=(*col, a))


def draw_keys(d, cx, cy, s=1.0, alpha=255):
    gold = (*AMARILLO, alpha)
    dark = (*DARK, alpha)
    r = int(26 * s)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gold, width=max(3, int(8 * s)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=dark, width=1)
    x0 = cx + r
    d.line([x0, cy, x0 + int(90 * s), cy], fill=gold, width=max(3, int(10 * s)))
    d.line([x0 + int(60 * s), cy, x0 + int(60 * s), cy + int(24 * s)], fill=gold, width=max(3, int(8 * s)))
    d.line([x0 + int(84 * s), cy, x0 + int(84 * s), cy + int(20 * s)], fill=gold, width=max(3, int(8 * s)))


def text_center(d, text, font, y, color, alpha, stroke=4, cx=None):
    cx = W / 2 if cx is None else cx
    tw = font.getlength(text)
    d.text((cx - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
           stroke_width=stroke, stroke_fill=(*DARK, int(alpha * 0.9)))


def badge(d, text, y, color, alpha):
    font = G["font_badge"]
    tw = font.getlength(text)
    d.rounded_rectangle([W / 2 - tw / 2 - 24, y - 28, W / 2 + tw / 2 + 24, y + 28],
                        radius=16, fill=(*DARK, int(210 * alpha / 255)),
                        outline=(*color, alpha), width=3)
    d.text((W / 2, y), text, font=font, fill=(*color, alpha), anchor="mm",
           stroke_width=2, stroke_fill=(*DARK, int(alpha * 0.8)))


def fade_window(lt, t0, t1, fin=0.25, fout=0.2):
    if lt < t0 or lt > t1:
        return 0
    return int(255 * min(smoothstep(t0, t0 + fin, lt), 1 - smoothstep(t1 - fout, t1, lt)))


def scene_rgb(scene_id, t):
    sc = SCENES[scene_id - 1]
    lt = t - sc["start"]
    dur = sc["end"] - sc["start"]
    u = clamp(lt / max(dur, 0.1))
    keys_pos = None
    if scene_id in GROUP_SCENES:
        frame, (x0, y0, cw, ch) = group_frame(1.0 + 0.04 * u)
        d = ImageDraw.Draw(frame, "RGBA")
        draw_confetti(d, t)
        if scene_id == 1:
            # Llaves junto al loro dentro de la tarjeta
            kx = x0 + int(cw * (210 / IW))
            ky = y0 + int(ch * (340 / IH))
            draw_keys(d, kx + 40, ky - 30, s=1.1)
            keys_pos = (kx + 40, ky - 30)
        else:
            draw_keys(d, W // 2, y0 + ch + 90, s=1.2)
    else:
        frame = zoom_frame(scene_id, u).convert("RGBA")
        # Oscurecer un poco arriba y abajo para legibilidad
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for y in range(0, 420):
            od.line([0, y, W, y], fill=(*DARK, int(150 * (1 - y / 420))))
        for y in range(1300, H):
            od.line([0, y, W, y], fill=(*DARK, int(170 * ((y - 1300) / (H - 1300)))))
        frame = Image.alpha_composite(frame, ov)
        d = ImageDraw.Draw(frame, "RGBA")
        draw_confetti(d, t, alpha=0.6)
        if scene_id == 5:
            ky = 900 + 20 * math.sin(t * 3)
            draw_keys(d, 760, ky, s=1.4)
            keys_pos = (760, ky)
    return frame.convert("RGB"), keys_pos


def draw_overlay(img, scene_id, t, keys_pos):
    sc = SCENES[scene_id - 1]
    lt = t - sc["start"]
    d = ImageDraw.Draw(img)
    F = G
    if scene_id == 1:
        a = fade_window(lt, 0.15, 5.9)
        if a:
            badge(d, "AVENTURA EN EL JARDÍN", 170, CIAN, a)
            text_center(d, "¡EL LORO SE ROBÓ", F["font_title"], 270, WHITE, a)
            text_center(d, "LAS LLAVES!", F["font_huge"], 390, AMARILLO, a)
    elif scene_id == 2:
        a = fade_window(lt, 0.15, 6.9)
        if a:
            badge(d, "TOBY EL PERRITO", 170, NARRANJA, a)
            text_center(d, "SALE A BUSCARLAS", F["font_title"], 280, AMARILLO, a)
            text_center(d, "con todo su energía", F["font_small"], 380, WHITE, a)
    elif scene_id == 3:
        a = fade_window(lt, 0.15, 6.9)
        if a:
            badge(d, "MICHI EL GATITO", 170, ROSA, a)
            text_center(d, "VA RAPIDÍSIMO", F["font_title"], 280, ROSA, a)
            text_center(d, "entre las flores", F["font_small"], 380, WHITE, a)
    elif scene_id == 4:
        a = fade_window(lt, 0.15, 6.9)
        if a:
            badge(d, "NUBE LA CABRA", 170, VERDE, a)
            text_center(d, "LAS BUSCA...", F["font_title"], 280, WHITE, a)
            text_center(d, "¡COMIENDO LAS FLORES!", F["font_title"], 370, AMARILLO, a)
    elif scene_id == 5:
        a = fade_window(lt, 0.15, 7.9)
        if a:
            badge(d, "EL LORO CONFESA", 170, CIAN, a)
            text_center(d, "¡ERA UN JUEGO!", F["font_huge"], 290, AMARILLO, a)
        a2 = fade_window(lt, 3.2, 7.9)
        if a2:
            text_center(d, "las llaves estaban en su nido", F["font_small"], 430, WHITE, a2)
    elif scene_id == 6:
        a = fade_window(lt, 0.2, 9.9)
        if a:
            text_center(d, "¡LAS ENCONTRARON!", F["font_title"], 300, VERDE, a)
            text_center(d, "¿QUÉ AVENTURA", F["font_title"], 1250, WHITE, a)
            text_center(d, "QUIERES VER?", F["font_title"], 1340, WHITE, a)
            font = F["font_title"]
            text = "¡SUSCRÍBETE!"
            tw = font.getlength(text)
            d.rounded_rectangle([W / 2 - tw / 2 - 50, 1430, W / 2 + tw / 2 + 50, 1540],
                                radius=26, fill=(*NARRANJA, a))
            d.text((W / 2, 1485), text, font=font, fill=(*DARK, a), anchor="mm")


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
    ys = [1690] if len(lines) == 1 else [1645, 1735]
    alpha = int(255 * fade)
    for li, line in enumerate(lines):
        widths = [font.getlength(w["text"] + " ") for w in line]
        total_w = sum(widths) - font.getlength(" ")
        x = W / 2 - total_w / 2
        for wi, w in enumerate(line):
            speaking = w["t0"] <= t <= w["t1"] + 0.12
            if speaking:
                color = AMARILLO
                d.line([x, ys[li] + 40, x + widths[wi] - font.getlength(" ") - 6, ys[li] + 40],
                       fill=(*AMARILLO, alpha), width=5)
            else:
                color = WHITE
            d.text((x, ys[li]), w["text"], font=font, fill=(*color, alpha), anchor="lm",
                   stroke_width=4, stroke_fill=(*DARK, int(230 * fade)))
            x += widths[wi]


def scene_at(t):
    for sc in SCENES:
        if sc["start"] <= t < sc["end"]:
            return sc
    return SCENES[-1]


def render_frame(i):
    t = i / FPS
    sc = scene_at(t)
    img, _ = scene_rgb(sc["id"], t)
    idx = SCENES.index(sc)
    xf = 0.12
    boundary = None
    if idx > 0 and t < sc["start"] + xf:
        prev_img, _ = scene_rgb(SCENES[idx - 1]["id"], t)
        img = Image.blend(prev_img, img, smoothstep(sc["start"] - xf, sc["start"] + xf, t))
        boundary = sc["start"]
    elif idx < len(SCENES) - 1:
        nxt = SCENES[idx + 1]
        if t > nxt["start"] - xf:
            next_img, _ = scene_rgb(nxt["id"], t)
            img = Image.blend(img, next_img, smoothstep(nxt["start"] - xf, nxt["start"] + xf, t))
            boundary = nxt["start"]
    if boundary is not None and abs(t - boundary) < 0.12:
        fa = (1 - abs(t - boundary) / 0.12) * 0.18
        arr = np.asarray(img, dtype=np.float32) / 255.0
        col = AMARILLO if boundary in (6.0, 35.0) else CIAN
        tint = np.array(col, dtype=np.float32) / 255.0
        arr = 1 - (1 - arr) * (1 - tint * fa)
        img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))

    draw_overlay(img, sc["id"], t, None)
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
        for t in [2.0, 4.5, 8.0, 11.0, 15.0, 18.0, 22.0, 25.0, 29.0, 32.0, 37.0, 42.0]:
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
