# INFORME TÉCNICO DE PRODUCCIÓN — CAMPO_CUANTICO_SHORT

## Resultado

- **Archivo:** `CAMPO_CUANTICO_SHORT.mp4` (13,6 MB)
- **Duración:** 45,00 s exactos
- **Video:** H.264 High, 1080×1920, 9:16, 30 fps, yuv420p, BT.709, ~2,2 Mbps
- **Audio:** AAC LC, 44,1 kHz, stereo, 196 kbps
- **Contenedor:** MP4 con `faststart` (optimizado para streaming)

## Pipeline de producción (100 % programático)

1. **Narración:** `edge-tts` 7.4.2, voz `es-ES-AlvaroNeural`, ritmo +12 %, 5 segmentos con timings de palabra por palabra (`WordBoundary`).
2. **Línea de tiempo:** `proyecto/build_timeline.py` — decodifica cada segmento, calcula inicios, alinea la puntuación del guion con las palabras TTS, genera 15 subtítulos (ajuste por ancho real en píxeles, máx. 2 líneas) y `subtitulos.srt`.
3. **Música y SFX:** `proyecto/synthesize_audio.py` — síntesis NumPy: pads armónicos en Re menor (Dm(add9)–B♭–F–Dm), ruido brown tenue, campanas pentatónicas, pulso grave suave; whooshes en cada corte, boom de apertura y destello final. Mezcla con *ducking* de música bajo la voz (−8 dB aprox.) y limitador suave a −1 dBFS.
4. **Animación:** `proyecto/render_video.py` — 6 escenas 2D analíticas (frames independientes y deterministas), partículas con glow (Gaussian blur + screen blending), viñeteado, crossfades de 0,4 s, subtítulos y tarjeta final. Render multiprocessing (5 procesos), 1350 frames.
5. **Ensamblado:** ffmpeg (binario `imageio-ffmpeg` 9.0.2) — libx264 CRF 19 + AAC 192k.

## Control de calidad verificado

| Chequeo | Resultado |
|---|---|
| Duración | 45,00 s ✔ |
| Resolución / aspect | 1080×1920 / 9:16 ✔ |
| Códecs | H.264 + AAC ✔ |
| Decodificación completa | Sin errores ✔ |
| Nivel de audio | media −14,6 dB, pico −1,0 dB ✔ |
| Escenas vacías | Ninguna (1,0–2,5 % píxeles brillantes por muestra) ✔ |
| Subtítulos en MP4 final | Verificados por OCR en frames extraídos ✔ |
| Sincronización voz/subtítulos | Timings palabra por palabra + verificación OCR a t=10 s ✔ |
| Rigor científico | Guion revisado: no atribuye a la física cuántica poder de materializar pensamientos ✔ |

## Notas

- La narración TTS es sintética (voz neural); no se usaron APIs de pago ni créditos.
- La música y los SFX son síntesis original generada por código (sin samples externos).
- Los frames intermedios se pueden regenerar con `proyecto/render_video.py frames`.
