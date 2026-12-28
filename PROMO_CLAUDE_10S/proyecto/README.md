# Proyecto editable — PROMO_CLAUDE_10S

Promo vertical de 10 s en flat 2D (estilo Kurzgesagt/Vox), sin voz, con música y SFX.
10,00 s · 1080×1920 · 30 fps.

## Scripts

1. `synthesize_audio.py` — música 140 BPM + todos los SFX (`audio/mezcla_final.wav`). Requiere numpy, scipy.
2. `render_video.py previews` — frames de prueba PNG en `previews/`.
3. `render_video.py frames` — render completo de 300 frames en `frames/`.
4. Ensamblado (ffmpeg):

```bash
ffmpeg -framerate 30 -i frames/f_%05d.jpg -i audio/mezcla_final.wav \
  -vf "scale=in_range=full:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset medium -crf 19 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -shortest -movflags +faststart PROMO_CLAUDE_10S.mp4
```

Dependencias Python: `pillow`, `numpy`, `scipy`, `imageio-ffmpeg`.

## Estructura

- `../audio/` — música, SFX y mezcla final.
- `../recursos/fuentes/` — Montserrat Bold / ExtraBold.
- `../recursos/paleta.json`, stills.
- `../frames/` — frames intermedios (regenerables).
