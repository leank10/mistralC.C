# Proyecto editable — SPOT_CLAUDE_CODE_30s

Spot publicitario vertical de 30 s con estética neón/futurista, voz argentina y música electrónica sintetizada.
30,00 s · 1080×1920 · 30 fps.

## Scripts (en orden)

1. `generate_narration.py` — TTS `es-AR-TomasNeural` por segmento + timings de palabras.
   Requiere variable de entorno `SSL_CERT_FILE` apuntando al bundle de certifi si hay proxy con CA propia.
2. `build_timeline.py` — escenas fijas de 30 s, narración desplazada, subtítulos karaoke y SRT.
3. `synthesize_audio.py` — música electrónica 124 BPM, SFX y mezcla final (`audio/mezcla_final.wav`). Requiere numpy, scipy.
4. `render_video.py previews` — frames de prueba PNG en `previews/`.
5. `render_video.py frames` — render completo de 900 frames en `frames/`.
6. Ensamblado (ffmpeg):

```bash
ffmpeg -framerate 30 -i frames/f_%05d.jpg -i audio/mezcla_final.wav \
  -vf "scale=in_range=full:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset medium -crf 19 \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -shortest -movflags +faststart SPOT_CLAUDE_CODE_30s.mp4
```

Dependencias Python: `edge-tts`, `pillow`, `numpy`, `scipy`, `imageio-ffmpeg`.

## Estructura

- `timeline.json` — escenas fijas, segmentos con `t0/t1`, subtítulos y nota legal.
- `../audio/` — narración por segmento, narración completa, música, SFX y mezcla final.
- `../recursos/fuentes/` — Montserrat Bold / ExtraBold.
- `../recursos/subtitulos.srt`, `../recursos/paleta.json`, stills.
- `../frames/` — frames intermedios (regenerables).
