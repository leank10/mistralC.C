# INFORME TÉCNICO — PARADIGMA_PROCTOR_2D5

## Resultado

- **Archivo:** `PARADIGMA_PROCTOR_2D5.mp4` (8,7 MB)
- **Duración:** 45,00 s exactos
- **Video:** H.264 High, 1080×1920, 9:16, 30 fps, yuv420p, BT.709
- **Audio:** AAC LC, 44,1 kHz, stereo; pico −1,1 dB, media −17,6 dB
- **Contenedor:** MP4 con faststart

## Motor 2.5D (programático)

- **Proyección en perspectiva** pinhole: cada punto tiene `(x, y, z)` de mundo; la cámara proyecta con `s = f / (z + cam_z)`, produciendo paralaje real entre capas.
- **Capas de profundidad:** grilla neón de piso en perspectiva (z −700…700), estrellas en 2 profundidades (z −800…−350), sujeto principal en z = 0, partículas foreground con bokeh (z +280…+420, blur 18).
- **Cámara suave:** paneo sinusoidal y dolly por escena (zoom in en gancho/paradigma, alejamiento en cierre).
- **Volumen extruido:** cerebro y núcleo cubo dibujados en varias capas z con aristas neón y vértices brillantes.
- **Sincronización keyword→imagen:** 17 eventos extraídos de los timings TTS palabra por palabra (`timeline.json → keyword_events`); cada evento dispara la aparición de su keyword grande (popup con scale-in) y del elemento visual correspondiente, con crossfade al siguiente keyword.
- **Subtítulos karaoke:** la palabra activa se resalta en cyan con subrayado según `t0/t1` de cada palabra.

## Pipeline

TTS `edge-tts` → línea de tiempo y eventos → música/SFX sintetizados NumPy con ducking → render 2.5D (1350 frames, multiprocessing) → ffmpeg libx264 CRF 19 + AAC.

## Control de calidad verificado

| Chequeo | Resultado |
|---|---|
| Duración / resolución / códecs | 45,00 s · 1080×1920 · H.264 + AAC ✔ |
| Decodificación completa | Sin errores ✔ |
| Nivel de audio | pico −1,1 dB ✔ |
| Escenas vacías | Ninguna (1,2–2,5 % píxeles brillantes por muestra) ✔ |
| Keywords y subtítulos | Verificados por OCR en previews y frames extraídos del MP4 final (cerebro 12 %/88 %, GRABADOS, PARADIGMA, REPROGRAMAR, tarjeta final) ✔ |
| Atribución | Paradigma presentado como enseñanza de Bob Proctor ✔ |
