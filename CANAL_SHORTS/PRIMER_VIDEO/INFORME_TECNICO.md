# INFORME TÉCNICO — PRIMER_SHORT_CANAL

## Resultado

- **Archivo:** `PRIMER_SHORT_CANAL.mp4` (13,2 MB)
- **Duración:** 45,00 s exactos
- **Video:** H.264 High, 1080×1920, 9:16, 30 fps, yuv420p, BT.709
- **Audio:** AAC LC, 44,1 kHz, stereo; pico −1,2 dB, media −17,2 dB
- **Contenedor:** MP4 con faststart

## Imágenes reales (requisito principal del canal)

4 fotos reales con licencia verificada, sincronizadas con la narración y con movimiento Ken Burns (zoom/pan lento):

| Escena | Foto | Licencia | Verificación |
|---|---|---|---|
| Gancho + Cerebro | Normal Human Brain (NIH) | Dominio público | API Wikimedia/Openverse |
| Pensamientos | Woman Meditating (Healthy Living, StockSnap) | CC0 1.0 | Openverse API |
| Agua | Woman washing hands (Bill Branson) | Dominio público | API Wikimedia |
| Cierre | Hands holding water balloons (Agnali) | CC0 | API Wikimedia |

Créditos completos en `recursos/CREDITOS_FOTOS.md` y crédito en pantalla por escena.

**Limitación de verificación visual:** el servicio de análisis de imágenes no está disponible en este entorno (error 403); el contenido de las fotos se verificó por metadatos de fuente (título, autor y licencia) y por estadísticas de los frames renderizados, no por inspección visual directa.

## Pipeline

TTS `edge-tts` → línea de tiempo 45,00 s con karaoke → música/SFX NumPy con ducking → render con fotos reales (1350 frames, multiprocessing) → ffmpeg libx264 CRF 19 + AAC.

## Control de calidad verificado

| Chequeo | Resultado |
|---|---|
| Duración / resolución / códecs | 45,00 s · 1080×1920 · H.264 + AAC ✔ |
| Decodificación completa | Sin errores ✔ |
| Nivel de audio | pico −1,2 dB ✔ |
| Escenas con contenido | Ninguna vacía; fotos presentes (brillo/std por muestra) ✔ |
| Textos y créditos | Verificados por OCR en previews y frames extraídos del MP4 final ✔ |
| Licencias | 4/4 fotos con licencia verificada y créditos registrados ✔ |
| Regla de retratos | Dispenza/Proctor no nombrados (sin retratos autorizados verificados) ✔ |
