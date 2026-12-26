"""Narracion TTS del Short: como usar Claude Code con mas uso (voz argentina masculina)."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-AR-TomasNeural"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

SEGMENTS = [
    ("01_gancho", "¿Te quedaste sin tokens otra vez? ¿Existe Claude Code ilimitado?", "+12%"),
    ("02_realidad", "No existe ilimitado gratis garantizado. Cuidado con las estafas y las cuentas compartidas.", "+12%"),
    ("03_opciones", "Tus opciones legales: suscripción oficial de Anthropic, API con créditos de pago por uso, o planes Team y Enterprise.", "+12%"),
    ("04_optimizar", "Y optimizá tu consumo: usá el modelo correcto y recortá el contexto para ahorrar tokens.", "+14%"),
    ("05_cta", "¿Querés empezar hoy? Escribime por WhatsApp.", "+12%"),
]

SCENE_START = {"01_gancho": 0.3, "02_realidad": 6.3, "03_opciones": 13.3,
               "04_optimizar": 25.3, "05_cta": 31.3}


async def render_segment(name: str, text: str, rate: str) -> dict:
    for attempt in range(4):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate=rate, boundary="WordBoundary")
            audio = bytearray()
            words = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio.extend(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append({
                        "text": chunk["text"],
                        "offset": chunk["offset"] / 1e7,
                        "duration": chunk["duration"] / 1e7,
                    })
            if not audio:
                raise RuntimeError("sin audio")
            mp3_path = os.path.join(OUT_DIR, f"narr_{name}.mp3")
            with open(mp3_path, "wb") as f:
                f.write(audio)
            with open(os.path.join(OUT_DIR, f"narr_{name}_words.json"), "w") as f:
                json.dump(words, f, ensure_ascii=False, indent=2)
            print(f"{name}: {len(audio)} bytes, {len(words)} palabras (rate {rate})")
            return {"name": name, "text": text, "mp3": mp3_path, "words": words, "rate": rate}
        except Exception as e:
            print(f"{name} intento {attempt + 1} falló: {type(e).__name__}: {e}")
            await asyncio.sleep(3)
    raise RuntimeError(f"No se pudo generar el segmento {name}")


async def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    results = []
    for name, text, rate in SEGMENTS:
        results.append(await render_segment(name, text, rate))
    with open(os.path.join(OUT_DIR, "narration_segments.json"), "w") as f:
        json.dump([{k: v for k, v in r.items() if k != "words"} for r in results], f,
                  ensure_ascii=False, indent=2)
    print("Narración completa generada.")


asyncio.run(main())
