# INFORME TÉCNICO — PARADIGMA_VIRAL_2D5 (v2)

## Resultado

- **Archivo:** `PARADIGMA_VIRAL_2D5.mp4` (18,3 MB)
- **Duración:** 70,00 s (extendida para retención viral)
- **Video:** H.264 High, 1080×1920, 9:16, 30 fps, yuv420p, BT.709, ~1,9 Mbps
- **Audio:** AAC LC, 44,1 kHz, stereo; pico −1,0 dB, media −17,5 dB
- **Contenedor:** MP4 con faststart

## Mejoras v2 sobre la versión anterior

1. **Cold open:** zoom out impactante desde primer plano en los primeros 2,6 s + título cinético LO QUE VES / NO ES LA REALIDAD desde el frame 0.
2. **Voz curiosidad:** rate/pitch por segmento (gancho −6 %/+8 Hz, cierre −2 %/+6 Hz, desarrollo +6–8 %/+2–4 Hz) y pausas con puntos suspensivos.
3. **Diseño:** cerebro con circunvoluciones (gyri), vinilo 2.5D extruido con surcos y rayones, tarjetas-imagen con 5 iconos distintos, pulso de grabación, antes/después loop→flechas.
4. **Movimientos:** órbita de cámara alrededor del núcleo, zoom a la escena del disco, flashes neón en los cortes de escena.
5. **Duración 70 s:** 8 bloques narrativos + tarjeta final de 10 s.

## Motor 2.5D

Proyección pinhole con paralaje por capas z (grilla, estrellas, sujeto z=0, bokeh foreground), objetos extruidos (cerebro, cubo, vinilo), 23 eventos keyword desde timings TTS que disparan popup + visual con crossfade, subtítulos karaoke con palabra activa en cyan y subrayado.

## Control de calidad verificado

| Chequeo | Resultado |
|---|---|
| Duración / resolución / códecs | 70,00 s · 1080×1920 · H.264 + AAC ✔ |
| Decodificación completa | Sin errores ✔ |
| Nivel de audio | pico −1,0 dB ✔ |
| Escenas vacías | Ninguna (1,0–3,2 % píxeles brillantes en 14 muestras) ✔ |
| Hook y tarjeta final | Verificados por OCR en el MP4 final ✔ |
| Desbordes de texto | Título final dividido en 2 líneas balanceadas ✔ |
| Atribución | Paradigma como enseñanza de Bob Proctor ✔ |
