# GUÍA PERMANENTE DEL CANAL — Shorts en español

Esta guía es la referencia fija para todos los videos del canal. Cuando el usuario escriba «crea el siguiente video», seguir este documento sin volver a pedir instrucciones, salvo que pida un cambio explícito.

## 1. Identidad del canal

- Shorts en español inspirados en las ideas de **Joe Dispenza, Bob Proctor y autores similares** de superación personal y espiritualidad.
- Tono: curiosidad, claridad y respeto. El contenido inspira, no promete resultados milagrosos.

## 2. Reglas de fuentes, citas y rigor (obligatorias)

1. **Verificar citas y fuentes**: toda frase atribuida a una persona debe estar textual en una fuente primaria verificable (libro, entrevista, transcripción). No inventar palabras.
2. **No atribuir frases falsamente**: si no hay fuente verificable, no usar comillas ni atribuir.
3. **No presentar creencias espirituales como hechos científicos demostrados**: distinguir siempre ciencia (medible, comprobable) de creencia/espiritualidad (símbolos, metáforas). Incluir una nota o badge cuando corresponda.
4. **Retratos autorizados**: si se nombra a Joe Dispenza o Bob Proctor en narración o en pantalla, debe aparecer una **imagen autorizada y con licencia verificada** de esa persona. **Estado actual: no hay retratos autorizados verificados disponibles**, por lo que **no se nombran en el video**. La inspiración en sus ideas se documenta solo en la guía, el guion y la descripción, con referencia a sus obras.
5. Toda foto usada debe tener licencia verificada y crédito registrado (ver sección 6).

## 3. Formato fijo de cada video

- Vertical **9:16, 1080×1920, 30 fps, 45,00 s exactos**.
- Códecs: **H.264 + AAC, BT.709, MP4 faststart**.
- Narración en **español** (TTS `es-ES-AlvaroNeural`, rate +8 a +14 %).
- **Subtítulos grandes** Montserrat Bold 56 px, máximo 2 líneas, con la palabra activa resaltada (karaoke).
- **Música de fondo** sintetizada original + SFX de transición, con ducking bajo la voz.
- **Cortes rápidos**: crossfade de 0,2–0,3 s entre escenas.

## 4. Estructura constante

1. **Gancho inicial** (0–5 s): pregunta o afirmación que genera curiosidad desde el primer frame.
2. **Desarrollo en escenas** (5–38 s): 3–5 escenas con imágenes que ilustran exactamente lo narrado, sincronizadas.
3. **Cierre con llamado a suscribirse** (38–41 s): pregunta de engagement + «Suscríbete».
4. **Tarjeta final** (41–45 s): resumen de la idea + llamado a suscribirse.

## 5. Identidad visual fija

- **Paleta**: azul `#2196F3`, violeta `#8B5CF6`, dorado `#FFC93C`, blanco `#EBF2FF` sobre fondo `#050818`.
- **Tipografías**: Montserrat Bold (subtítulos, badges) y Montserrat ExtraBold (títulos).
- **Transiciones**: crossfade suave;_flash neón opcional en cortes clave_.
- **Textos en pantalla**: badges de escena, títulos grandes, notas de rigor en dorado.

## 6. Imágenes reales y licencias

- Cada escena debe mostrar **imágenes reales** que ilustren exactamente lo mencionado (cerebro → foto/diagrama de cerebro; manos en agua → foto de manos en agua; etc.), con movimiento Ken Burns (zoom/pan lento).
- Solo material con **licencia verificada**: dominio público, CC0, CC BY o CC BY-SA desde **Wikimedia Commons** u otras fuentes libre verificables.
- Registrar cada foto en `CREDITOS_FOTOS.md`: archivo, autor, licencia, URL de origen y uso en el video. Las fotos CC BY / CC BY-SA requieren atribución visible o en descripción y conservar la licencia de la adaptación.
- **No usar fotos sin licencia verificada ni retratos de personas sin autorización documentada.**
- Si Wikimedia limita peticiones (HTTP 429), esperar ~60 s y reintentar una vez; no saltar a fuentes no verificadas.

## 7. Pipeline de producción (scripts)

Carpeta de cada video: `CANAL_SHORTS/<VIDEO>/` con `audio/`, `recursos/` (fotos, fuentes, paleta, SRT), `proyecto/` (scripts), `previews/`.

1. `proyecto/generate_narration.py` — TTS por segmentos + timings de palabras.
2. `proyecto/build_timeline.py` — línea de tiempo 45,00 s, subtítulos karaoke y SRT.
3. `proyecto/synthesize_audio.py` — música, SFX y mezcla final.
4. `proyecto/render_video.py previews` — frames de prueba.
5. `proyecto/render_video.py frames` — render completo (1350 frames).
6. Ensamblado ffmpeg (ver README del proyecto de video).

## 8. Entrega

- Subir a la rama `vibe/<slug>-<suffix>` del repositorio del canal y abrir **pull request en borrador** con resumen y verificación.
- Entregar: MP4, guion, narración, música, recursos visuales con créditos y scripts editables.
- Actualizar el registro de videos de esta guía con el enlace del PR.

## 9. Registro de videos

| # | Video | PR | Estado |
|---|---|---|---|
| 1 | Primer Short: «Tus pensamientos graban tu realidad» (imágenes reales con licencia) | PR de la rama `vibe/canal-shorts-de1064` | Entregado (borrador) |
| 2 | Segundo Short: «Dos manos y agua tibia» (experimento de percepción, skill `shorts`) | PR de la rama `vibe/segundo-video-de1064` | Entregado (borrador) |
