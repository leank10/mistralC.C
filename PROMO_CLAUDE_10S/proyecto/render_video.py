"""Render del promo de 10 s: flat 2D motion graphics estilo Kurzgesagt/Vox.
1080x1920, 30 fps, 5 escenas de 2 s. Sin voz, sin subtitulos.
Usage: python3 render_video.py previews | frames
"""
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.join(os.path.dirname(__file__), "..")
W, H = 1080, 1920
FPS = 30
DUR = 10.0
N_FRAMES = int(DUR * FPS)

NAVY = (15, 23, 42)
SLATE = (30, 41, 59)
CORAL = (217, 119, 87)
GREEN = (34, 197, 94)
RED = (239, 68, 68)
WHITE = (248, 250, 252)
DARK = (2, 6, 23)
YELLOW = (250, 204, 21)
SKIN = (253, 186, 116)
HAIR = (30, 27, 75)
CYAN = (56, 189, 248)

FONT_XBOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-ExtraBold.ttf")
FONT_BOLD = os.path.join(BASE, "recursos", "fuentes", "Montserrat-Bold.ttf")

G = {}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoothstep(a, b, x):
    u = clamp((x - a) / (b - a))
    return u * u * (3 - 2 * u)


def ease_out_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def init_worker():
    G["font_huge"] = ImageFont.truetype(FONT_XBOLD, 100)
    G["font_big"] = ImageFont.truetype(FONT_XBOLD, 84)
    G["font_title"] = ImageFont.truetype(FONT_XBOLD, 66)
    G["font_small"] = ImageFont.truetype(FONT_BOLD, 40)


def rr(d, box, radius, fill, outline=DARK, width=8):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def text_center(d, text, font, y, color, stroke=6, cx=None, alpha=255):
    cx = W / 2 if cx is None else cx
    tw = font.getlength(text)
    d.text((cx - tw / 2, y), text, font=font, fill=(*color, alpha), anchor="lm",
           stroke_width=stroke, stroke_fill=(*DARK, alpha))


def base_bg():
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    for y in range(60, H, 120):
        for x in range(60, W, 120):
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(30, 41, 59))
    return img


def draw_programmer(d, cx, cy, mood, t, scale=1.0):
    s = scale
    # Hoodie
    rr(d, [cx - 110 * s, cy + 70 * s, cx + 110 * s, cy + 280 * s], int(40 * s), CORAL)
    # Cuello del hoodie
    d.ellipse([cx - 70 * s, cy + 40 * s, cx + 70 * s, cy + 130 * s], fill=CORAL,
              outline=DARK, width=max(3, int(8 * s)))
    # Cabeza
    d.ellipse([cx - 95 * s, cy - 95 * s, cx + 95 * s, cy + 95 * s], fill=SKIN,
              outline=DARK, width=max(3, int(8 * s)))
    # Pelo desordenado
    spikes = [(-80, -60), (-50, -120), (-20, -80), (10, -130), (40, -85), (75, -115), (85, -50)]
    pts = [(cx + x * s, cy + y * s) for x, y in spikes]
    d.polygon([(cx - 95 * s, cy - 40 * s)] + pts + [(cx + 95 * s, cy - 40 * s)],
              fill=HAIR, outline=DARK)
    # Ojos y boca segun animo
    ey = cy - 10 * s
    if mood == "panic":
        for ex in (-35, 35):
            d.ellipse([cx + (ex - 24) * s, ey - 24 * s, cx + (ex + 24) * s, ey + 24 * s],
                      fill=WHITE, outline=DARK, width=max(2, int(5 * s)))
            d.ellipse([cx + (ex - 7) * s, ey - 7 * s, cx + (ex + 7) * s, ey + 7 * s], fill=DARK)
        d.ellipse([cx - 22 * s, cy + 35 * s, cx + 22 * s, cy + 75 * s], fill=DARK)
        # Gotas de sudor
        for sx, sy in [(-115, -60), (115, -30)]:
            d.ellipse([cx + (sx - 10) * s, cy + (sy - 14) * s, cx + (sx + 10) * s, cy + (sy + 14) * s],
                      fill=CYAN, outline=DARK, width=2)
    elif mood == "typing":
        for ex in (-35, 35):
            d.ellipse([cx + (ex - 8) * s, ey - 8 * s, cx + (ex + 8) * s, ey + 8 * s], fill=DARK)
        d.line([cx - 50 * s, ey - 40 * s, cx - 20 * s, ey - 30 * s], fill=DARK, width=max(3, int(6 * s)))
        d.line([cx + 20 * s, ey - 30 * s, cx + 50 * s, ey - 40 * s], fill=DARK, width=max(3, int(6 * s)))
        d.line([cx - 18 * s, cy + 50 * s, cx + 18 * s, cy + 50 * s], fill=DARK, width=max(3, int(6 * s)))
    elif mood == "tired":
        for ex in (-35, 35):
            d.line([cx + (ex - 18) * s, ey, cx + (ex + 18) * s, ey], fill=DARK, width=max(3, int(7 * s)))
        d.line([cx - 20 * s, cy + 50 * s, cx + 20 * s, cy + 50 * s], fill=DARK, width=max(3, int(7 * s)))
    else:  # happy
        for ex in (-35, 35):
            d.arc([cx + (ex - 20) * s, ey - 14 * s, cx + (ex + 20) * s, ey + 18 * s],
                  start=180, end=360, fill=DARK, width=max(3, int(7 * s)))
        d.arc([cx - 30 * s, cy + 20 * s, cx + 30 * s, cy + 70 * s], start=0, end=180,
              fill=DARK, width=max(3, int(7 * s)))
    # Brazos y manos (mitones, sin dedos) escribiendo
    type_bounce = abs(math.sin(t * 25)) * 18 * s if mood != "tired" else 0
    for side in (-1, 1):
        hx = cx + side * 140 * s
        hy = cy + 300 * s - type_bounce
        d.line([cx + side * 90 * s, cy + 200 * s, hx, hy], fill=CORAL, width=max(4, int(34 * s)))
        d.ellipse([hx - 26 * s, hy - 26 * s, hx + 26 * s, hy + 26 * s], fill=SKIN,
                  outline=DARK, width=max(2, int(6 * s)))


def draw_terminal(d, box, t, fast=False):
    x0, y0, x1, y1 = box
    rr(d, box, 18, SLATE)
    d.line([x0, y0 + 44, x1, y0 + 44], fill=DARK, width=5)
    for k, c in enumerate([RED, YELLOW, GREEN]):
        d.ellipse([x0 + 20 + k * 30, y0 + 14, x0 + 34 + k * 30, y0 + 28], fill=c)
    widths = [220, 320, 180, 280, 240]
    for i, wdt in enumerate(widths):
        u = (t * (3 if fast else 1) + i * 0.4) % 1.0
        lw = int(wdt * (0.35 + 0.65 * u))
        col = GREEN if i % 3 else CORAL
        jitter = rng_jitter(t, i) if fast else 0
        d.rounded_rectangle([x0 + 26 + jitter, y0 + 66 + i * 46, x0 + 26 + lw + jitter, y0 + 82 + i * 46],
                            radius=6, fill=col)


def rng_jitter(t, i):
    return int(6 * math.sin(t * 40 + i * 7))


def draw_clock(d, cx, cy, r, t):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE, outline=DARK, width=14)
    for k in range(12):
        th = k * math.pi / 6
        x1 = cx + (r - 34) * math.sin(th)
        y1 = cy - (r - 34) * math.cos(th)
        x2 = cx + (r - 12) * math.sin(th)
        y2 = cy - (r - 12) * math.cos(th)
        d.line([x1, y1, x2, y2], fill=DARK, width=8)
    # Manecillas lentas
    a_min = t * 0.6
    a_hor = t * 0.05 + 2.6
    d.line([cx, cy, cx + r * 0.75 * math.sin(a_min), cy - r * 0.75 * math.cos(a_min)], fill=DARK, width=14)
    d.line([cx, cy, cx + r * 0.5 * math.sin(a_hor), cy - r * 0.5 * math.cos(a_hor)], fill=CORAL, width=18)
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=DARK)


def draw_warning_sign(d, y_offset=0, alpha=255):
    x0, y0, x1, y1 = 90, 500 + y_offset, 990, 1100 + y_offset
    rr(d, [x0, y0, x1, y1], 30, RED, outline=DARK, width=10)
    cx = 540
    cy = y0 + 110
    d.polygon([(cx, cy - 50), (cx - 50, cy + 38), (cx + 50, cy + 38)], fill=WHITE, outline=DARK)
    d.line([cx, cy - 14, cx, cy + 12], fill=RED, width=10)
    d.ellipse([cx - 6, cy + 20, cx + 6, cy + 32], fill=RED)
    text_center(d, "LÍMITE", G["font_huge"], y0 + 220, WHITE, 8)
    text_center(d, "ALCANZADO", G["font_big"], y0 + 350, WHITE, 8)


def draw_infinity(d, cx, cy, s=1.0, color=GREEN):
    pts = []
    for k in range(61):
        th = 2 * math.pi * k / 60
        x = cx + 90 * s * math.cos(th)
        y = cy + 55 * s * math.sin(th) * math.cos(th)
        pts.append((x, y))
    d.line(pts, fill=color, width=max(4, int(16 * s)), joint="curve")


def draw_check(d, cx, cy, r, alpha=255):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN, outline=DARK, width=6)
    d.line([cx - r * 0.45, cy, cx - r * 0.1, cy + r * 0.35], fill=WHITE, width=max(4, int(r * 0.22)))
    d.line([cx - r * 0.1, cy + r * 0.35, cx + r * 0.5, cy - r * 0.4], fill=WHITE, width=max(4, int(r * 0.22)))


def scene1(t):
    img = base_bg()
    d = ImageDraw.Draw(img)
    draw_programmer(d, 300, 780, "panic" if t >= 1.1 else "typing", t)
    draw_terminal(d, [560, 560, 1000, 960], t, fast=True)
    d.line([120, 1180, 980, 1180], fill=DARK, width=12)
    d.line([120, 1180, 980, 1180], fill=SLATE, width=6)
    if t >= 0.9:
        u = ease_out_back((t - 0.9) / 0.35)
        y_off = -1400 * (1 - u)
        shake = 8 * math.sin(t * 60) if t > 1.25 else 0
        draw_warning_sign(d, y_off + shake)
    return img


def scene2(t):
    lt = t - 2.0
    img = base_bg()
    d = ImageDraw.Draw(img)
    draw_clock(d, 540, 650, 300, lt)
    text_center(d, "5 HORAS", G["font_huge"], 1080, CORAL, 8)
    # Programador derretido en la silla
    draw_programmer(d, 540, 1450, "tired", lt, scale=0.85)
    rr(d, [400, 1620, 680, 1780], 30, SLATE)
    return img


def scene3(t):
    lt = t - 4.0
    img = base_bg()
    d = ImageDraw.Draw(img)
    # Rompecristales del cartel rojo
    if lt < 0.5:
        u = lt / 0.5
        for k in range(8):
            ang = k * math.pi / 4
            px = 540 + math.cos(ang) * u * 700
            py = 800 + math.sin(ang) * u * 700
            sz = 70 * (1 - u * 0.5)
            pts = [(px - sz, py - sz), (px + sz, py - sz * 0.4), (px + sz * 0.3, py + sz)]
            d.polygon(pts, fill=RED, outline=DARK)
        # Grietas
        for k in range(6):
            ang = k * math.pi / 3 + 0.3
            d.line([540, 800, 540 + math.cos(ang) * 400 * u, 800 + math.sin(ang) * 400 * u],
                   fill=WHITE, width=6)
    # Estallido verde
    if 0.15 < lt < 1.0:
        u = (lt - 0.15) / 0.85
        r = u * 900
        a = int(160 * (1 - u))
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.ellipse([540 - r, 800 - r, 540 + r, 800 + r], fill=(*GREEN, a))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        d = ImageDraw.Draw(img)
    # Texto verde gigante con pop
    if lt >= 0.45:
        u = ease_out_back((lt - 0.45) / 0.4)
        s = 0.6 + 0.4 * u
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        font = G["font_huge"]
        for txt, yy in [("CLAUDE CODE", 620), ("ILIMITADO", 760)]:
            ld.text((540, yy), txt, font=font, fill=(*GREEN, 255), anchor="mm",
                    stroke_width=8, stroke_fill=(*DARK, 255))
        tw = font.getlength("ILIMITADO")
        draw_infinity(ld, 540 + tw / 2 + 90, 815, s=1.0)
        # Glow
        glow = layer.filter(ImageFilter.GaussianBlur(24))
        # Escalar alrededor del centro del texto
        cx0, cy0 = 540, 700
        def scaled(im, z):
            nw, nh = int(W * z), int(H * z)
            r = im.resize((nw, nh), Image.LANCZOS)
            return r.crop((int(cx0 * z - cx0), int(cy0 * z - cy0),
                           int(cx0 * z - cx0) + W, int(cy0 * z - cy0) + H))
        layer = scaled(layer, s)
        glow = scaled(glow, s)
        img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
        d = ImageDraw.Draw(img)
    # Programador feliz + terminal en flujo
    draw_programmer(d, 260, 1350, "happy", lt, scale=0.8)
    draw_terminal(d, [520, 1180, 1000, 1560], lt, fast=False)
    return img


def scene4(t):
    lt = t - 6.0
    img = base_bg()
    d = ImageDraw.Draw(img)
    # Landing page (browser)
    rr(d, [70, 380, 560, 900], 20, SLATE)
    d.line([70, 430, 560, 430], fill=DARK, width=5)
    blocks = [[100, 460, 530, 520], [100, 550, 530, 660], [100, 690, 300, 850], [330, 690, 530, 850]]
    for i, b in enumerate(blocks):
        a = smoothstep(0.15 + i * 0.22, 0.4 + i * 0.22, lt)
        if a > 0:
            col = CORAL if i == 1 else CYAN
            rr(d, b, 10, col, outline=DARK, width=5)
    # Mobile app (telefono)
    rr(d, [640, 340, 1000, 940], 40, SLATE)
    rr(d, [670, 400, 970, 880], 20, NAVY, outline=DARK, width=5)
    app_blocks = [[700, 440, 940, 540], [700, 570, 940, 660], [700, 690, 810, 840], [830, 690, 940, 840]]
    for i, b in enumerate(app_blocks):
        a = smoothstep(0.4 + i * 0.22, 0.65 + i * 0.22, lt)
        if a > 0:
            col = GREEN if i == 0 else CORAL
            rr(d, b, 10, col, outline=DARK, width=5)
    # Dashboard
    rr(d, [70, 1080, 1010, 1560], 20, SLATE)
    bars = [140, 260, 200, 340, 280]
    for i, bh in enumerate(bars):
        a = smoothstep(0.7 + i * 0.15, 0.95 + i * 0.15, lt)
        if a > 0:
            x0 = 130 + i * 170
            rr(d, [x0, 1480 - bh * a, x0 + 100, 1480], 8, GREEN if i % 2 else CORAL, outline=DARK, width=5)
    # Checks verdes
    for cx, cy, t0 in [(315, 340, 1.1), (820, 300, 1.35), (540, 1040, 1.6)]:
        a = smoothstep(t0, t0 + 0.2, lt)
        if a > 0:
            draw_check(d, cx, cy, int(46 * (0.6 + 0.4 * a)))
    return img


def scene5(t):
    lt = t - 8.0
    img = base_bg()
    d = ImageDraw.Draw(img)
    # Confeti / chispas
    for k in range(16):
        ang = k * math.pi / 8 + lt * 0.5
        r = 380 + 60 * math.sin(lt * 3 + k)
        x = 540 + r * math.cos(ang)
        y = 830 + r * math.sin(ang) * 1.3
        col = [GREEN, YELLOW, CORAL, CYAN][k % 4]
        sz = 10 + 6 * math.sin(lt * 5 + k)
        d.line([x - sz, y, x + sz, y], fill=col, width=6)
        d.line([x, y - sz, x, y + sz], fill=col, width=6)
    # Boton verde pulsante
    pulse = 1 + 0.04 * math.sin(lt * 7)
    bw, bh = 420 * pulse, 130 * pulse
    rr(d, [540 - bw, 830 - bh, 540 + bw, 830 + bh], 40, GREEN, outline=DARK, width=10)
    text_center(d, "COMENTÁ CLAUDE", G["font_big"], 830, DARK, 0)
    # Flecha hacia abajo
    d.line([540, 1010, 540, 1220], fill=WHITE, width=22)
    d.polygon([(540 - 60, 1200), (540 + 60, 1200), (540, 1300)], fill=WHITE, outline=DARK)
    # Burbujas de comentario
    for bx, by in [(300, 1450), (540, 1520), (780, 1450)]:
        rr(d, [bx - 90, by - 60, bx + 90, by + 60], 30, SLATE, outline=WHITE, width=5)
        d.polygon([(bx - 20, by + 60), (bx + 20, by + 60), (bx - 30, by + 100)], fill=SLATE)
    return img


SCENE_FUNCS = {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5}


def scene_at(t):
    idx = min(4, int(t // 2))
    return idx + 1, SCENE_FUNCS[idx + 1](t)


def whip(old, new, u):
    canvas = Image.new("RGB", (W, H), NAVY)
    canvas.paste(old, (int(-u * W), 0))
    canvas.paste(new, (int((1 - u) * W), 0))
    return Image.blend(canvas, canvas.filter(ImageFilter.GaussianBlur(10)), 0.55)


def zoom_trans(old, new, u):
    def scaled(img, z):
        nw, nh = int(W * z), int(H * z)
        im = img.resize((nw, nh), Image.LANCZOS)
        return im.crop(((nw - W) // 2, (nh - H) // 2, (nw - W) // 2 + W, (nh - H) // 2 + H))
    a = scaled(old, 1 + 0.35 * u)
    b = scaled(new, 1.35 - 0.35 * u)
    return Image.blend(a, b, u)


def render_frame(i):
    t = i / FPS
    sc_id, img = scene_at(t)
    idx = sc_id - 1
    xf = 0.15
    boundary = (idx + 1) * 2.0 if idx < 4 else None
    if idx > 0 and t < sc_id * 0 + (idx) * 2.0 + xf:
        start = idx * 2.0
        if t < start + xf:
            _, old = scene_at(start - 0.01)
            _, new = scene_at(t)
            u = smoothstep(start - xf, start + xf, t)
            if idx in (1, 3):
                img = whip(old, new, u)
            elif idx == 2:
                img = zoom_trans(old, new, u)
                if abs(t - start) < 0.1:
                    arr = np.asarray(img, dtype=np.float32) / 255.0
                    arr = 1 - (1 - arr) * (1 - np.array(GREEN) / 255.0 * 0.25 * (1 - abs(t - start) / 0.1))
                    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
            else:
                img = zoom_trans(old, new, u)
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
        for t in [0.5, 1.5, 2.8, 3.8, 4.3, 5.2, 6.8, 7.6, 8.6, 9.5]:
            img = render_frame(int(t * FPS))
            img.save(os.path.join(BASE, "previews", f"preview_{t:04.1f}.png"))
            print("preview", t)
    elif mode == "frames":
        os.makedirs(os.path.join(BASE, "frames"), exist_ok=True)
        n_chunks = 30
        chunk = N_FRAMES // n_chunks + 1
        tasks = [(s, min(s + chunk, N_FRAMES)) for s in range(0, N_FRAMES, chunk)]
        done = 0
        with Pool(5, initializer=init_worker) as pool:
            for n in pool.imap_unordered(render_chunk, tasks):
                done += n
                print(f"{done}/{N_FRAMES} frames", flush=True)
        print("Render completo.")


main()
