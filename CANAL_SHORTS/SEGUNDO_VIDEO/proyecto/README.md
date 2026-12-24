# Proyecto editable — SEGUNDO_SHORT_AGUA_TIBIA

Segundo video del canal (ver `../GUIA_CANAL.md`). Experimento de percepción «dos manos y agua tibia» con fotos reales licenciadas.
45,00 s · 1080×1920 · 30 fps.

## Scripts (en orden)

1. `generate_narration.py` — TTS por segmento + timings de palabras.
2. `build_timeline.py` — línea de tiempo 45,00 s, subtítulos karaoke y SRT.
3. `synthesize_audio.py` — música, SFX y mezcla final (`audio/mezcla_final.wav`). Requiere numpy, scipy.
4. `render_video.py previews` — frames de prueba PNG en `previews/`.
5. `render_video.py frames` — render completo de 1350 frames en `frames/`.
6. Ensamblado (ffmpeg):

```bash
ffmpeg -framerate 30 -i frames/f_%05d.jpg -i audio/mezcla_final.wav \
  -vf "scale=in_range=full:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset medium -crf 19 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -shortest -movflags +faststart SEGUNDO_SHORT_AGUA_TIBIA.mp4
```

Dependencias Python: `edge-tts`, `pillow`, `numpy`, `scipy`, `imageio-ffmpeg`.

## Estructura

- `timeline.json` — escenas, segmentos, palabras con `t0/t1` y tarjeta final.
- `../audio/` — narración por segmento, narración completa, música, SFX y mezcla final.
- `../recursos/fotos/` — fotos reales con licencia; créditos en `../recursos/CREDITOS_FOTOS.md`.
- `../recursos/fuentes/` — Montserrat Bold / ExtraBold.
- `../recursos/subtitulos.srt`, `../recursos/paleta.json`, stills.
- `../frames/` — frames intermedios (regenerables).
