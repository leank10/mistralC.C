# Proyecto editable — ENERGIA_FRECUENCIA_SHORT

Animación 2D plana programática (Python + NumPy + Pillow + ffmpeg + edge-tts).
45,00 s · 1080×1920 · azul/violeta/dorado · subtítulos karaoke.

## Scripts (en orden)

1. `generate_narration.py` — TTS por segmento con rate propio + timings de palabras.
2. `build_timeline.py` — línea de tiempo 45,00 s, subtítulos karaoke y SRT.
3. `synthesize_audio.py` — música, SFX y mezcla final (`audio/mezcla_final.wav`).
4. `render_video.py previews` — frames de prueba PNG en `previews/`.
5. `render_video.py frames` — render completo de 1350 frames en `frames/`.
6. Ensamblado (ffmpeg):

```bash
ffmpeg -framerate 30 -i frames/f_%05d.jpg -i audio/mezcla_final.wav \
  -vf "scale=in_range=full:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset medium -crf 19 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -shortest -movflags +faststart ENERGIA_FRECUENCIA_SHORT.mp4
```

## Estructura

- `timeline.json` — escenas, segmentos (con rate), palabras con `t0/t1` y tarjeta final.
- `../audio/` — narración por segmento, narración completa, música, SFX y mezcla final.
- `../recursos/` — fuentes Montserrat, subtítulos SRT, paleta y stills.
- `../frames/` — frames intermedios (regenerables).
