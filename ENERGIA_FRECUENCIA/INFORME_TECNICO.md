# INFORME TÉCNICO — ENERGIA_FRECUENCIA_SHORT

## Resultado

- **Archivo:** `ENERGIA_FRECUENCIA_SHORT.mp4` (8,2 MB)
- **Duración:** 45,00 s exactos
- **Video:** H.264 High, 1080×1920, 9:16, 30 fps, yuv420p, BT.709
- **Audio:** AAC LC, 44,1 kHz, stereo; pico −1,1 dB, media −14,6 dB
- **Contenedor:** MP4 con faststart

## Diseño

Animación 2D plana programática: formas simples con glow suave, paleta azul (#2196F3), violeta (#8B5CF6) y dorado (#FFC93C) sobre fondo azul oscuro con viñeteado. Transiciones crossfade de 0,3 s entre las 7 escenas. Ritmo rápido (cortes cada 5–9 s, ondas con fase animada).

## Pipeline

TTS `edge-tts` por segmento con rate propio → línea de tiempo 45,00 s con subtítulos karaoke (t0/t1 por palabra) → música ambiental y SFX sintetizados NumPy con ducking bajo la voz → render 2D plano (1350 frames, multiprocessing) → ffmpeg libx264 CRF 19 + AAC.

## Control de calidad verificado

| Chequeo | Resultado |
|---|---|
| Duración / resolución / códecs | 45,00 s · 1080×1920 · H.264 + AAC ✔ |
| Decodificación completa | Sin errores ✔ |
| Nivel de audio | pico −1,1 dB ✔ |
| Escenas vacías | Ninguna (1,3–3,8 % píxeles brillantes en 9 muestras) ✔ |
| Textos y panels | Verificados por OCR en previews y frames extraídos del MP4 final (gancho, E = h·f, CREENCIA ESPIRITUAL, METÁFORA, paneles CIENCIA vs ESPIRITUALIDAD, tarjeta final) ✔ |
| Rigor científico | Ley de atracción y vibraciones presentadas como creencia/metáfora; frecuencia como magnitud física; nota final diferenciar ciencia y espiritualidad ✔ |
