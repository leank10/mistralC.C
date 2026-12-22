# Proyecto editable — FRECUENCIA_CUANTICA_SHORT

Animación 2D programática (Python + NumPy + Pillow + ffmpeg + edge-tts), estilo «Así se hace».
Todo el video se regenera desde estos scripts.

## Scripts (en orden)

1. `generate_narration.py` — TTS por segmentos + timings de palabras (requiere red).
2. `build_timeline.py` — línea de tiempo, subtítulos y `recursos/subtitulos.srt`.
3. `synthesize_audio.py` — música, SFX y mezcla final (`audio/mezcla_final.wav`).
4. `render_video.py previews` — frames de prueba PNG en `previews/`.
5. `render_video.py frames` — render completo de 1832 frames en `frames/`.
6. Ensamblado (ffmpeg):

```bash
ffmpeg -framerate 30 -i frames/f_%05d.jpg -i audio/mezcla_final.wav \
  -vf "scale=in_range=full:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset medium -crf 19 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -shortest -movflags +faststart FRECUENCIA_CUANTICA_SHORT.mp4
```

## Estructura

- `timeline.json` — tiempos de escenas, segmentos, palabras, subtítulos y textos grandes (fuente única de sincronización).
- `../audio/` — narración por segmento, narración completa, música, SFX y mezcla final.
- `../recursos/` — fuentes Montserrat, subtítulos SRT y stills.
- `../frames/` — frames intermedios (regenerables).
