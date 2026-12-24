# INFORME TÉCNICO — SEGUNDO_SHORT_AGUA_TIBIA

## Resultado

- **Archivo:** `SEGUNDO_SHORT_AGUA_TIBIA.mp4` (15,7 MB)
- **Duración:** 45,00 s exactos
- **Video:** H.264 High, 1080×1920, 9:16, 30 fps, yuv420p, BT.709
- **Audio:** AAC LC, 44,1 kHz, stereo; pico −1,0 dB, media −17,2 dB
- **Contenedor:** MP4 con faststart

## Imágenes reales (requisito del canal)

4 fotos reales con licencia verificada, con Ken Burns y crédito en pantalla:

| Escena | Foto | Licencia | Verificación |
|---|---|---|---|
| Gancho / Paso 3 | Woman washing hands (Bill Branson) | Dominio público | API Wikimedia |
| Paso 1 · frío | Ice Bath (cogdogblog) | CC0 1.0 | Openverse API / Flickr |
| Paso 2 · tibia / Cierre | Hands holding water balloons (Agnali) | CC0 | API Wikimedia |
| Explicación | Normal Human Brain (NIH) | Dominio público | Openverse API / Flickr |

**Limitación documentada:** no se encontró una foto licenciada del experimento completo escalonado; las fotos ilustran manos/agua/sistema nervioso y los pasos se identifican con rótulos en pantalla. No se presenta ninguna foto como captura del experimento real. Créditos en `recursos/CREDITOS_FOTOS.md`.

## Pipeline

Mismo pipeline reusable del canal: TTS `edge-tts` → línea de tiempo 45,00 s con karaoke → música/SFX NumPy+SciPy con ducking → render con fotos reales (1350 frames, multiprocessing) → ffmpeg libx264 CRF 19 + AAC.

## Control de calidad verificado

| Chequeo | Resultado |
|---|---|
| Duración / resolución / códecs | 45,00 s · 1080×1920 · H.264 + AAC ✔ |
| Decodificación completa | Sin errores ✔ |
| Nivel de audio | pico −1,0 dB ✔ |
| Escenas con contenido | Ninguna vacía (8 muestras de brillo/std) ✔ |
| Textos, rótulos de pasos, revelación, fuente y seguridad | Verificados por OCR en previews y frames extraídos del MP4 final ✔ |
| Licencias | 4/4 fotos con licencia verificada y créditos registrados ✔ |
| Seguridad de la skill | Nota «solo agua tibia · nunca caliente» en pantalla y en tarjeta final ✔ |
| Rigor | Percepción vs temperatura real distinguidos; fuente citada ✔ |
